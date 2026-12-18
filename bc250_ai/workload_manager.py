"""Coordinate model residency through the llama.cpp router API."""
from __future__ import annotations

from dataclasses import dataclass
import json
import time
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .model_config import ModelPreset
from .service_manager import Service, ServiceManager


class WorkloadError(RuntimeError):
    """A model workload could not reach a safe, known state."""


@dataclass(frozen=True)
class RouterModel:
    model_id: str
    status: str
    arguments: tuple[str, ...] = ()


class RouterClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8080",
        request: Callable = urlopen,
    ):
        self.base_url = base_url.rstrip("/")
        self._request = request

    def models(self) -> tuple[RouterModel, ...]:
        payload = self._get_json("/models")
        models = []
        for item in payload.get("data", []):
            status = item.get("status", {})
            arguments = status.get("args", []) if isinstance(status, dict) else []
            if isinstance(arguments, str):
                arguments = arguments.split()
            models.append(RouterModel(
                item.get("id", ""),
                status.get("value", "unknown") if isinstance(status, dict) else str(status),
                tuple(str(argument) for argument in arguments),
            ))
        return tuple(models)

    def load(self, model_id: str) -> None:
        self._post_json("/models/load", {"model": model_id})

    def unload(self, model_id: str) -> None:
        self._post_json("/models/unload?wait=1", {"model": model_id})

    def worker_ready(self, model: RouterModel) -> bool:
        port = _worker_port(model.arguments)
        if port is None:
            return False
        try:
            request = Request("http://127.0.0.1:" + str(port) + "/health")
            with self._request(request, timeout=0.5) as response:
                return response.status == 200
        except OSError:
            return False

    def _get_json(self, path: str) -> dict:
        return self._send(Request(self.base_url + path))

    def _post_json(self, path: str, payload: dict) -> dict:
        request = Request(
            self.base_url + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        return self._send(request)

    def _send(self, request: Request) -> dict:
        try:
            with self._request(request, timeout=5) as response:
                return json.load(response)
        except HTTPError as error:
            body = error.read().decode(errors="replace")
            if error.code == 400 and "already running" in body.lower():
                return {}
            raise WorkloadError(f"Router returned HTTP {error.code}: {body}") from error
        except (OSError, URLError, ValueError) as error:
            raise WorkloadError(f"Router request failed: {error}") from error


class WorkloadManager:
    """Manage router model loading and safe unload before imaging hand-off.

    The router and imaging daemons may coexist. Heavy model residency is
    serialised: imaging is not offered as ready until the active LLM is unloaded.
    """

    def __init__(
        self,
        services: ServiceManager,
        router: RouterClient | None = None,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.services = services
        self.router = router or RouterClient()
        self._sleep = sleeper
        self._clock = clock
        self.active_model: str | None = None

    def load_model(self, preset: ModelPreset, timeout_seconds: float = 180) -> None:
        self.services.reap_exited_services()
        self._require_router()
        self._stop_imaging_before_language()
        self.unload_model(timeout_seconds)
        self._wait_until_no_loaded_models(timeout_seconds)
        try:
            self.router.load(preset.preset_id)
            self._wait_for_model(preset.preset_id, timeout_seconds)
        except WorkloadError:
            raise
        self.active_model = preset.preset_id

    def unload_model(self, timeout_seconds: float = 60) -> None:
        if self.active_model is None:
            self._unload_reported_models(timeout_seconds)
            return
        model_id = self.active_model
        statuses = {model.model_id: model.status.lower() for model in self.router.models()}
        if statuses.get(model_id) in {"loaded", "loading"}:
            self.router.unload(model_id)
            self._wait_until_unloaded(model_id, timeout_seconds)
        self.active_model = None

    def prepare_imaging(self, timeout_seconds: float = 60) -> None:
        """Clear heavyweight language residency before an imaging workload."""
        self.services.reap_exited_services()
        if Service.LLM_ROUTER not in self.services.running_services:
            self.active_model = None
            return
        self.unload_model(timeout_seconds)
        self._wait_until_no_loaded_models(timeout_seconds)

    def _stop_imaging_before_language(self) -> None:
        if Service.IMAGING in self.services.running_services:
            raise WorkloadError(
                "Stop the imaging server after its current job has finished before loading a language model"
            )

    def _require_router(self) -> None:
        if Service.LLM_ROUTER not in self.services.running_services:
            raise WorkloadError("LLM router is not running")

    def _wait_for_model(self, model_id: str, timeout_seconds: float) -> None:
        deadline = self._clock() + timeout_seconds
        last_status = "not reported"
        while self._clock() < deadline:
            for model in self.router.models():
                if model.model_id == model_id:
                    last_status = model.status
                    if model.status.lower() == "loaded" and self.router.worker_ready(model):
                        return
            self._sleep(0.5)
        raise WorkloadError(
            f"Model {model_id} did not become loaded within {timeout_seconds}s "
            f"(last status: {last_status})"
        )

    def _unload_reported_models(self, timeout_seconds: float) -> None:
        for model in self.router.models():
            if model.status.lower() in {"loaded", "loading"}:
                self.router.unload(model.model_id)
                self._wait_until_unloaded(model.model_id, timeout_seconds)

    def _wait_until_unloaded(self, model_id: str, timeout_seconds: float) -> None:
        deadline = self._clock() + timeout_seconds
        while self._clock() < deadline:
            statuses = {model.model_id: model.status.lower() for model in self.router.models()}
            if statuses.get(model_id) not in {"loaded", "loading"}:
                return
            self._sleep(0.5)
        raise WorkloadError(f"Model {model_id} did not unload within {timeout_seconds}s")

    def _wait_until_no_loaded_models(self, timeout_seconds: float) -> None:
        deadline = self._clock() + timeout_seconds
        while self._clock() < deadline:
            if not any(model.status.lower() in {"loaded", "loading"} for model in self.router.models()):
                self.active_model = None
                return
            self._sleep(0.5)
        raise WorkloadError("Language model residency did not clear for imaging hand-off")


def _worker_port(arguments: tuple[str, ...]) -> int | None:
    for index, argument in enumerate(arguments):
        if argument == "--port" and index + 1 < len(arguments):
            try:
                return int(arguments[index + 1])
            except ValueError:
                return None
        if argument.startswith("--port="):
            try:
                return int(argument.partition("=")[2])
            except ValueError:
                return None
    return None
