from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import json
import pytest

from bc250_ai.model_config import ModelPreset
from bc250_ai.service_manager import Service
from bc250_ai.workload_manager import RouterClient, RouterModel, WorkloadError, WorkloadManager


class FakeRouter:
    def __init__(self, statuses):
        self.statuses = statuses
        self.loads = []
        self.unloads = []

    def load(self, model_id):
        self.loads.append(model_id)
        self.statuses[model_id] = "loaded"

    def unload(self, model_id):
        self.unloads.append(model_id)
        self.statuses[model_id] = "unloaded"

    def models(self):
        return tuple(
            RouterModel(key, value, ("--port", "12345"))
            for key, value in self.statuses.items()
        )

    def worker_ready(self, model):
        return True


def manager(statuses=None):
    services = Mock()
    services.running_services = frozenset({Service.LLM_ROUTER, Service.IMAGING})
    router = FakeRouter(statuses or {})
    workload = WorkloadManager(
        services,
        router,
        sleeper=lambda _: None,
        clock=Mock(side_effect=[0] * 20),
    )
    return workload, services, router


def test_loads_selected_preset_and_waits_for_loaded_state():
    workload, services, router = manager({"minicpm5": "loaded"})
    services.running_services = frozenset({Service.LLM_ROUTER})

    workload.load_model(
        ModelPreset("minicpm5", Path("/models/m.gguf"), 65536, "MiniCPM5")
    )

    assert router.unloads == ["minicpm5"]
    assert router.loads == ["minicpm5"]
    assert workload.active_model == "minicpm5"



def test_switches_from_current_model_to_selected_preset():
    workload, services, router = manager({"qwen4": "loaded"})
    services.running_services = frozenset({Service.LLM_ROUTER})
    workload.active_model = "qwen4"

    workload.load_model(
        ModelPreset("minicpm5", Path("/models/m.gguf"), 65536, "MiniCPM5")
    )

    assert router.unloads == ["qwen4"]
    assert router.loads == ["minicpm5"]
    assert workload.active_model == "minicpm5"

def test_imaging_handoff_unloads_loaded_language_model():
    workload, _, router = manager({"qwen4": "loaded"})
    workload.active_model = "qwen4"

    workload.prepare_imaging()

    assert router.unloads == ["qwen4"]
    assert workload.active_model is None


def test_load_refuses_when_router_is_not_running():
    workload, services, _ = manager()
    services.running_services = frozenset()

    with pytest.raises(WorkloadError, match="router is not running"):
        workload.load_model(ModelPreset("x", Path("/x"), 1024, "X"))


def test_imaging_handoff_unloads_any_loaded_router_model():
    workload, _, router = manager({"qwen4": "loaded"})

    workload.prepare_imaging()

    assert router.unloads == ["qwen4"]
    assert workload.active_model is None


def test_router_client_load_and_unload_paths():
    requests = []

    def request(req, timeout):
        requests.append((req.full_url, req.method, req.data, timeout))
        return BytesIO(b'{"data":[]}')

    client = RouterClient(request=request)
    client.load("qwen4")
    client.unload("qwen4")

    assert requests[0][0].endswith("/models/load")
    assert requests[1][0].endswith("/models/unload?wait=1")


def test_loading_language_is_refused_while_imaging_server_is_running():
    workload, _, _ = manager()

    with pytest.raises(WorkloadError, match="Stop the imaging server"):
        workload.load_model(ModelPreset("qwen4", Path("/qwen4"), 65536, "Qwen4"))


def test_imaging_can_start_when_router_is_stopped():
    workload, services, router = manager()
    services.running_services = frozenset()

    workload.prepare_imaging()

    assert router.unloads == []
    assert workload.active_model is None


def test_router_model_exposes_dynamic_worker_port():
    payload = {
        "data": [{
            "id": "qwen4",
            "status": {"value": "loaded", "args": ["--port", "43127"]},
        }]
    }
    client = RouterClient(
        request=lambda *_args, **_kwargs: BytesIO(json.dumps(payload).encode())
    )

    model, = client.models()

    assert model.arguments == ("--port", "43127")


def test_worker_health_check_uses_router_assigned_port():
    class HealthResponse(BytesIO):
        status = 200

    requests = []

    def request(req, timeout):
        requests.append((req.full_url, timeout))
        return HealthResponse()

    client = RouterClient(request=request)

    assert client.worker_ready(
        RouterModel("qwen4", "loaded", ("--port", "43127"))
    )
    assert requests == [("http://127.0.0.1:43127/health", 0.5)]
