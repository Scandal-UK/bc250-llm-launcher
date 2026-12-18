"""Own memory watchdog processes for native inference workers.

The router is a long-lived parent; its dynamically created llama-server child
is the process that must be watched. Imaging has a stable server PID.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from typing import Callable


class WatchdogError(RuntimeError):
    """A watchdog could not be started, tracked, or stopped safely."""


@dataclass
class WatchdogRecord:
    target_pid: int
    expected_comm: str
    process: subprocess.Popen
    log_handle: object
    output_path: Path


class WatchdogManager:
    """Manage one watchdog per workload target without owning the target."""

    def __init__(
        self,
        script_path: Path | None = None,
        state_dir: Path | None = None,
        proc_root: Path = Path("/proc"),
        popen: Callable = subprocess.Popen,
    ):
        self.script_path = script_path or (
            Path(__file__).resolve().parent.parent / "scripts/memory_watchdog.py"
        )
        self.state_dir = state_dir or Path.home() / ".local/state/bc250-ai/watchdogs"
        self.proc_root = proc_root
        self._popen = popen
        self._records: dict[str, WatchdogRecord] = {}

    def start_imaging(self, server_pid: int) -> None:
        self._ensure("imaging", server_pid, "sd-server")

    def sync_llm_worker(self, router_pid: int) -> int | None:
        """Track the router's sole direct llama-server child, if one exists."""
        workers = self._direct_children_with_comm(router_pid, "llama-server")
        if len(workers) > 1:
            raise WatchdogError(
                f"Expected at most one llama-server child of router {router_pid}; "
                f"found {len(workers)}"
            )
        if not workers:
            current = self._records.get("llm-worker")
            if current is not None and self._process_exists(current.target_pid):
                return current.target_pid
            self.stop_llm_worker()
            return None

        worker_pid = workers[0]
        self._ensure("llm-worker", worker_pid, "llama-server")
        return worker_pid

    def stop_imaging(self) -> None:
        self._stop("imaging")

    def stop_llm_worker(self) -> None:
        self._stop("llm-worker")

    def termination_event(self, key: str) -> dict | None:
        """Return the watchdog's structured termination record, if present."""
        record = self._records.get(key)
        if record is None:
            return None
        try:
            lines = record.output_path.read_text().splitlines()
        except OSError:
            return None
        for line in reversed(lines):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("event") == "terminate":
                return event
        return None

    def shutdown(self) -> None:
        errors = []
        for key in tuple(self._records):
            try:
                self._stop(key)
            except WatchdogError as error:
                errors.append(str(error))
        if errors:
            raise WatchdogError("; ".join(errors))

    @property
    def watched_targets(self) -> dict[str, int]:
        return {
            key: record.target_pid
            for key, record in self._records.items()
            if record.process.poll() is None
        }

    def _ensure(self, key: str, pid: int, expected_comm: str) -> None:
        current = self._records.get(key)
        if current is not None:
            target_still_alive = self._process_exists(current.target_pid)
            if current.target_pid == pid and current.process.poll() is None:
                return
            if current.process.poll() is not None:
                if target_still_alive:
                    raise WatchdogError(
                        f"Watchdog for {current.target_pid} exited while its target remains alive"
                    )
                self._retire(key)
            elif current.target_pid != pid and target_still_alive:
                raise WatchdogError(
                    f"Previous worker {current.target_pid} is still alive; "
                    f"refusing to switch watchdog to {pid}"
                )
            else:
                self._stop(key)

        self._validate_target(pid, expected_comm)
        self.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        stamp = time.time_ns()
        output_path = self.state_dir / f"{key}-{pid}-{stamp}.jsonl"
        log_path = self.state_dir / f"{key}-{pid}-{stamp}.log"
        log_handle = log_path.open("a", encoding="utf-8")
        command = [
            sys.executable,
            str(self.script_path),
            str(pid),
            "--expected-comm", expected_comm,
            "--output", str(output_path),
        ]
        try:
            process = self._popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                start_new_session=True,
                close_fds=True,
            )
        except OSError:
            log_handle.close()
            raise

        self._records[key] = WatchdogRecord(
            pid, expected_comm, process, log_handle, output_path
        )

    def _stop(self, key: str, timeout_seconds: float = 4) -> None:
        record = self._records.get(key)
        if record is None:
            return

        process = record.process
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=timeout_seconds)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired as error:
                    raise WatchdogError(
                        f"Watchdog process {process.pid} did not exit after SIGKILL"
                    ) from error

        self._retire(key)

    def _retire(self, key: str) -> None:
        record = self._records.pop(key, None)
        if record is not None and not record.log_handle.closed:
            record.log_handle.close()

    def _validate_target(self, pid: int, expected_comm: str) -> None:
        if pid <= 1:
            raise WatchdogError("Invalid watchdog target PID")
        try:
            actual = (self.proc_root / str(pid) / "comm").read_text().strip()
        except OSError as error:
            raise WatchdogError(f"Watchdog target {pid} does not exist") from error
        if actual != expected_comm:
            raise WatchdogError(
                f"PID {pid} belongs to {actual!r}, expected {expected_comm!r}"
            )

    def _direct_children_with_comm(self, parent_pid: int, expected_comm: str) -> list[int]:
        task_dir = self.proc_root / str(parent_pid) / "task"
        child_pids = set()
        for children_path in task_dir.glob("*/children"):
            try:
                child_pids.update(
                    int(value) for value in children_path.read_text().split()
                )
            except (OSError, ValueError):
                continue

        matching = []
        for child_pid in child_pids:
            try:
                comm = (self.proc_root / str(child_pid) / "comm").read_text().strip()
            except OSError:
                continue
            if comm == expected_comm and self._is_live_process(child_pid):
                matching.append(child_pid)
        return matching

    def _process_exists(self, pid: int) -> bool:
        return self._is_live_process(pid)

    def _is_live_process(self, pid: int) -> bool:
        try:
            stat = (self.proc_root / str(pid) / "stat").read_text()
        except OSError:
            return False
        closing_parenthesis = stat.rfind(")")
        if closing_parenthesis < 0:
            return False
        fields_after_comm = stat[closing_parenthesis + 1:].split()
        return bool(fields_after_comm) and fields_after_comm[0] not in {"Z", "X"}
