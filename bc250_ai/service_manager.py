"""Lifecycle management for the two native BC-250 server processes.

Both servers are expected to run concurrently. Heavy model residency is a
separate concern and must be coordinated by the workload layer.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import os
from pathlib import Path
import signal
import socket
import subprocess
import time
from typing import Callable

from .watchdog_manager import WatchdogError, WatchdogManager


class Service(str, Enum):
    LLM_ROUTER = "llm-router"
    IMAGING = "imaging"


class ServiceError(RuntimeError):
    """A service could not be started or stopped safely."""


@dataclass(frozen=True)
class ServiceProfile:
    service: Service
    executable: Path
    port: int
    log_name: str


@dataclass
class RunningService:
    profile: ServiceProfile
    process: subprocess.Popen
    log_handle: object


def default_profiles(home: Path | None = None) -> dict[Service, ServiceProfile]:
    home = home or Path.home()
    llama_server = home / "Projects/llama.cpp/build/bin/llama-server"
    legacy_llama_server = home / "Projects/llama.cpp-v1.2.0/build/bin/llama-server"
    if not llama_server.is_file() and legacy_llama_server.is_file():
        llama_server = legacy_llama_server
    return {
        Service.LLM_ROUTER: ServiceProfile(
            Service.LLM_ROUTER,
            llama_server,
            8080,
            "llama-router.log",
        ),
        Service.IMAGING: ServiceProfile(
            Service.IMAGING,
            home / "Projects/stable-diffusion.cpp/build/bin/sd-server",
            1234,
            "imaging-server.log",
        ),
    }


def build_command(profile: ServiceProfile, home: Path | None = None) -> list[str]:
    """Return the tested clean-start command for a server."""
    home = home or Path.home()

    if profile.service is Service.LLM_ROUTER:
        return [
            str(profile.executable),
            "--models-preset", str(home / "bc250-models.ini"),
            "--models-max", "1",
            "--no-models-autoload",
            "--host", "127.0.0.1",
            "--port", str(profile.port),
        ]

    if profile.service is Service.IMAGING:
        return [
            str(profile.executable),
            "--model-dir", str(home / "Models/Imaging"),
            "--hires-upscalers-dir", str(home / "Models/Imaging/upscale_models"),
            "--backend", "vulkan0",
            "--auto-fit", "on",
            "--flash-attn", "on",
            "--vae-tiling",
            "--vae-tile-size", "512",
            "--upscale-tile-size", "128",
            "--upscale-repeats", "1",
            "--weight-residency-ttl", "60",
            "--weight-staging-ttl", "60",
            "--max-pending-jobs", "1",
            "--listen-ip", "127.0.0.1",
            "--listen-port", str(profile.port),
            "--output-dir",
            str(home / "Projects/stable-diffusion.cpp/results/server"),
            "-v",
        ]

    raise ValueError(f"Unsupported service: {profile.service}")


class ServiceManager:
    """Own independent process groups for the router and imaging server."""

    def __init__(
        self,
        profiles: dict[Service, ServiceProfile] | None = None,
        state_dir: Path | None = None,
        popen: Callable = subprocess.Popen,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
        watchdogs: WatchdogManager | None = None,
    ):
        self.profiles = profiles or default_profiles()
        self.state_dir = state_dir or Path.home() / ".local/state/bc250-ai"
        self.watchdogs = watchdogs or WatchdogManager(
            state_dir=self.state_dir / "watchdogs"
        )
        self._popen = popen
        self._clock = clock
        self._sleep = sleeper
        self._running: dict[Service, RunningService] = {}
        self._exit_events: dict[Service, dict] = {}

    @property
    def running_services(self) -> frozenset[Service]:
        return frozenset(
            service for service, running in self._running.items()
            if running.process.poll() is None
        )

    def take_exit_event(self, service: Service) -> dict | None:
        """Consume the most recent watchdog termination event for a service."""
        return self._exit_events.pop(service, None)

    def start(self, service: Service) -> None:
        current = self._running.get(service)
        if current is not None and current.process.poll() is None:
            return
        if current is not None:
            # The leader may have exited while a child remains in its group.
            self.stop(service)

        profile = self.profiles[service]
        self._validate_executable(profile)
        self._validate_port_available(profile.port)
        if service is Service.IMAGING:
            (Path.home() / "Projects/stable-diffusion.cpp/results/server").mkdir(
                parents=True, exist_ok=True
            )
        self.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        log_path = self.state_dir / f"{profile.log_name}.{time.time_ns()}"
        log_handle = log_path.open("a", encoding="utf-8")

        try:
            process = self._popen(
                build_command(profile),
                stdin=subprocess.DEVNULL,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                start_new_session=True,
                close_fds=True,
            )
        except OSError:
            log_handle.close()
            raise

        self._running[service] = RunningService(profile, process, log_handle)
        if service is Service.IMAGING:
            try:
                self.watchdogs.start_imaging(process.pid)
            except (OSError, WatchdogError) as error:
                self.stop(service)
                raise ServiceError(f"Could not start imaging memory watchdog: {error}") from error

    def reap_exited_services(self) -> None:
        """Clean up exited services while preserving any watchdog termination cause."""
        errors = []
        for service, running in tuple(self._running.items()):
            if running.process.poll() is not None:
                watchdog_key = (
                    "imaging" if service is Service.IMAGING else "llm-worker"
                )
                event = self.watchdogs.termination_event(watchdog_key)
                try:
                    self.stop(service)
                    if event is not None:
                        self._exit_events[service] = event
                except ServiceError as error:
                    errors.append(str(error))
        if errors:
            raise ServiceError("; ".join(errors))

    def sync_llm_worker(self) -> int | None:
        """Synchronise the watchdog with the router's current direct worker."""
        running = self._running.get(Service.LLM_ROUTER)
        if running is None or running.process.poll() is not None:
            self.watchdogs.stop_llm_worker()
            return None
        try:
            return self.watchdogs.sync_llm_worker(running.process.pid)
        except WatchdogError as error:
            raise ServiceError(str(error)) from error

    def wait_until_listening(
        self, service: Service, timeout_seconds: float = 180
    ) -> bool:
        running = self._require_running(service)
        deadline = self._clock() + timeout_seconds
        while self._clock() < deadline:
            if running.process.poll() is not None:
                return False
            if self._can_connect(running.profile.port):
                return True
            self._sleep(0.2)
        return False

    def stop(self, service: Service, timeout_seconds: float = 10) -> None:
        running = self._running.get(service)
        if running is None:
            return

        watchdog_error = None
        try:
            if service is Service.IMAGING:
                self.watchdogs.stop_imaging()
            elif service is Service.LLM_ROUTER:
                self.watchdogs.stop_llm_worker()
        except WatchdogError as error:
            watchdog_error = error

        process = running.process
        process_group = process.pid
        self._signal_group(process_group, signal.SIGTERM)

        try:
            process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            pass

        deadline = self._clock() + timeout_seconds
        while self._group_exists(process_group) and self._clock() < deadline:
            self._sleep(0.1)

        if self._group_exists(process_group):
            self._signal_group(process_group, signal.SIGKILL)
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                raise ServiceError(f"{service.value} did not exit after SIGKILL")

        self._retire_record(service)
        if watchdog_error is not None:
            raise ServiceError(
                f"{service.value} stopped, but its watchdog did not shut down cleanly: "
                f"{watchdog_error}"
            ) from watchdog_error

    def shutdown(self) -> None:
        errors = []
        for service in tuple(self._running):
            try:
                self.stop(service)
            except ServiceError as error:
                errors.append(str(error))
        if errors:
            raise ServiceError("; ".join(errors))

    def _require_running(self, service: Service) -> RunningService:
        running = self._running.get(service)
        if running is None or running.process.poll() is not None:
            raise ServiceError(f"{service.value} is not running")
        return running

    def _retire_record(self, service: Service) -> None:
        running = self._running.pop(service, None)
        if running is not None and not running.log_handle.closed:
            running.log_handle.close()

    @staticmethod
    def _validate_executable(profile: ServiceProfile) -> None:
        path = profile.executable
        if not path.is_file() or not os.access(path, os.X_OK):
            raise ServiceError(f"Server executable missing or not executable: {path}")

    @staticmethod
    def _validate_port_available(port: int) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError as error:
                raise ServiceError(
                    f"127.0.0.1:{port} is already in use; refusing to start a duplicate service"
                ) from error

    @staticmethod
    def _can_connect(port: int) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return True
        except OSError:
            return False

    @staticmethod
    def _signal_group(process_group: int, sig: signal.Signals) -> None:
        try:
            os.killpg(process_group, sig)
        except ProcessLookupError:
            pass

    @staticmethod
    def _group_exists(
        process_group: int, proc_root: Path = Path("/proc")
    ) -> bool:
        for process_dir in proc_root.iterdir():
            if not process_dir.name.isdigit():
                continue
            try:
                stat = (process_dir / "stat").read_text()
            except OSError:
                continue
            closing_parenthesis = stat.rfind(")")
            if closing_parenthesis < 0:
                continue
            fields = stat[closing_parenthesis + 1:].split()
            if len(fields) < 3 or fields[0] in {"Z", "X"}:
                continue
            try:
                process_group_id = int(fields[2])
            except ValueError:
                continue
            if process_group_id == process_group:
                return True
        return False
