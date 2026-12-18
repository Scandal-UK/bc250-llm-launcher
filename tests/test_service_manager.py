import signal
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from bc250_ai.watchdog_manager import WatchdogError
from bc250_ai.service_manager import (
    Service,
    ServiceError,
    ServiceManager,
    ServiceProfile,
    build_command,
    default_profiles,
)


def profiles(tmp_path):
    executable = tmp_path / "server"
    executable.write_text("#!/bin/sh\n")
    executable.chmod(0o755)
    return {
        service: ServiceProfile(
            service, executable,
            8080 if service is Service.LLM_ROUTER else 1234,
            f"{service.value}.log",
        )
        for service in Service
    }


def test_router_command_matches_clean_start(tmp_path):
    profile = ServiceProfile(
        Service.LLM_ROUTER, Path("/bin/llama-server"), 8080, "router.log"
    )

    assert build_command(profile, tmp_path) == [
        "/bin/llama-server",
        "--models-preset", str(tmp_path / "bc250-models.ini"),
        "--models-max", "1",
        "--no-models-autoload",
        "--host", "127.0.0.1",
        "--port", "8080",
    ]


def test_imaging_command_keeps_validated_memory_settings(tmp_path):
    profile = ServiceProfile(
        Service.IMAGING, Path("/bin/sd-server"), 1234, "imaging.log"
    )

    command = build_command(profile, tmp_path)

    assert command[command.index("--weight-residency-ttl") + 1] == "60"
    assert command[command.index("--weight-staging-ttl") + 1] == "60"
    assert command[command.index("--max-pending-jobs") + 1] == "1"
    assert command[command.index("--vae-tile-size") + 1] == "512"


def test_missing_executable_is_rejected(tmp_path):
    profile = ServiceProfile(
        Service.LLM_ROUTER, tmp_path / "missing", 8080, "router.log"
    )
    manager = ServiceManager(
        {Service.LLM_ROUTER: profile}, tmp_path / "state", watchdogs=Mock()
    )

    with pytest.raises(ServiceError, match="missing or not executable"):
        manager.start(Service.LLM_ROUTER)


def test_both_servers_can_run_at_the_same_time(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 1234
    process.poll.return_value = None
    popen = Mock(return_value=process)
    manager = ServiceManager(profiles(tmp_path), tmp_path / "state", popen=popen, watchdogs=Mock())
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)

    manager.start(Service.LLM_ROUTER)
    manager.start(Service.IMAGING)

    assert manager.running_services == frozenset(Service)
    assert popen.call_count == 2
    assert all(call.kwargs["start_new_session"] for call in popen.call_args_list)


def test_start_is_idempotent_for_an_already_running_service(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 1234
    process.poll.return_value = None
    popen = Mock(return_value=process)
    manager = ServiceManager(profiles(tmp_path), tmp_path / "state", popen=popen)
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)

    manager.start(Service.LLM_ROUTER)
    manager.start(Service.LLM_ROUTER)

    popen.assert_called_once()


def test_stopping_one_service_does_not_stop_the_other(tmp_path, monkeypatch):
    router = Mock()
    router.pid = 1234
    router.poll.return_value = None
    imaging = Mock()
    imaging.pid = 5678
    imaging.poll.return_value = None
    popen = Mock(side_effect=[router, imaging])
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state", popen=popen, watchdogs=Mock()
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)
    manager._signal_group = Mock()
    manager._group_exists = Mock(return_value=False)

    manager.start(Service.LLM_ROUTER)
    manager.start(Service.IMAGING)
    manager.stop(Service.LLM_ROUTER)

    assert manager.running_services == {Service.IMAGING}
    manager._signal_group.assert_called_once_with(1234, signal.SIGTERM)


def test_start_uses_separate_log_and_devnull_stdin(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 1234
    process.poll.return_value = None
    popen = Mock(return_value=process)
    manager = ServiceManager(profiles(tmp_path), tmp_path / "state", popen=popen)
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)

    manager.start(Service.LLM_ROUTER)

    kwargs = popen.call_args.kwargs
    assert kwargs["stdin"] == subprocess.DEVNULL
    assert Path(kwargs["stdout"].name).name.startswith("llm-router.log.")
    assert kwargs["stderr"] == subprocess.STDOUT


def test_listener_timeout_does_not_claim_readiness(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 1234
    process.poll.return_value = None
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state", popen=Mock(return_value=process),
        watchdogs=Mock(),
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)
    monkeypatch.setattr(manager, "_can_connect", lambda _port: False)

    manager.start(Service.LLM_ROUTER)

    assert not manager.wait_until_listening(Service.LLM_ROUTER, timeout_seconds=0)


def test_imaging_start_attaches_watchdog_to_server_pid(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 4321
    process.poll.return_value = None
    watchdogs = Mock()
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state",
        popen=Mock(return_value=process), watchdogs=watchdogs,
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)

    manager.start(Service.IMAGING)

    watchdogs.start_imaging.assert_called_once_with(4321)


def test_router_worker_sync_uses_router_pid(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 1234
    process.poll.return_value = None
    watchdogs = Mock()
    watchdogs.sync_llm_worker.return_value = 5678
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state",
        popen=Mock(return_value=process), watchdogs=watchdogs,
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)

    manager.start(Service.LLM_ROUTER)

    assert manager.sync_llm_worker() == 5678
    watchdogs.sync_llm_worker.assert_called_once_with(1234)


def test_stopping_services_stops_their_watchdogs(tmp_path, monkeypatch):
    router = Mock()
    router.pid = 1234
    router.poll.return_value = None
    imaging = Mock()
    imaging.pid = 5678
    imaging.poll.return_value = None
    popen = Mock(side_effect=[router, imaging])
    watchdogs = Mock()
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state", popen=popen, watchdogs=watchdogs
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)
    manager._signal_group = Mock()
    manager._group_exists = Mock(return_value=False)

    manager.start(Service.LLM_ROUTER)
    manager.start(Service.IMAGING)
    manager.stop(Service.LLM_ROUTER)
    manager.stop(Service.IMAGING)

    watchdogs.stop_llm_worker.assert_called_once()
    watchdogs.stop_imaging.assert_called_once()


def test_imaging_start_rolls_back_if_watchdog_cannot_start(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 4321
    process.poll.return_value = None
    watchdogs = Mock()
    watchdogs.start_imaging.side_effect = WatchdogError("cannot launch monitor")
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state",
        popen=Mock(return_value=process), watchdogs=watchdogs,
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)
    manager._signal_group = Mock()
    manager._group_exists = Mock(return_value=False)

    with pytest.raises(ServiceError, match="Could not start imaging memory watchdog"):
        manager.start(Service.IMAGING)

    manager._signal_group.assert_called_once_with(4321, signal.SIGTERM)
    assert manager.running_services == frozenset()


def test_service_stops_even_if_watchdog_cleanup_reports_an_error(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 4321
    process.poll.return_value = None
    watchdogs = Mock()
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state",
        popen=Mock(return_value=process), watchdogs=watchdogs,
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)
    manager._signal_group = Mock()
    manager._group_exists = Mock(return_value=False)
    manager.start(Service.IMAGING)
    watchdogs.stop_imaging.side_effect = WatchdogError("monitor would not exit")

    with pytest.raises(ServiceError, match="stopped, but its watchdog"):
        manager.stop(Service.IMAGING)

    manager._signal_group.assert_called_once_with(4321, signal.SIGTERM)
    assert manager.running_services == frozenset()


def test_process_group_check_ignores_zombie_members(tmp_path):
    zombie = tmp_path / "101"
    zombie.mkdir()
    (zombie / "stat").write_text("101 (server) Z 1 4321 4321")

    assert not ServiceManager._group_exists(4321, tmp_path)


def test_process_group_check_finds_live_descendants(tmp_path):
    child = tmp_path / "102"
    child.mkdir()
    (child / "stat").write_text("102 (server child) S 1 4321 4321")

    assert ServiceManager._group_exists(4321, tmp_path)

def test_reaps_exited_service_leader_and_stops_watchdog(tmp_path, monkeypatch):
    process = Mock()
    process.pid = 1234
    process.poll.return_value = 1
    watchdogs = Mock()
    manager = ServiceManager(
        profiles(tmp_path), tmp_path / "state",
        popen=Mock(return_value=process), watchdogs=watchdogs,
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)
    manager._group_exists = Mock(return_value=False)
    manager._signal_group = Mock()
    manager.start(Service.LLM_ROUTER)
    manager._running[Service.LLM_ROUTER].process.poll.return_value = 1

    manager.reap_exited_services()

    watchdogs.stop_llm_worker.assert_called_once()
    assert Service.LLM_ROUTER not in manager._running
    assert manager.running_services == frozenset()


def test_default_router_path_prefers_current_build_and_falls_back(tmp_path):
    current = tmp_path / "Projects/llama.cpp/build/bin/llama-server"
    legacy = tmp_path / "Projects/llama.cpp-v1.2.0/build/bin/llama-server"
    current.parent.mkdir(parents=True)
    legacy.parent.mkdir(parents=True)
    current.write_text("")
    legacy.write_text("")

    assert default_profiles(tmp_path)[Service.LLM_ROUTER].executable == current

    current.unlink()
    assert default_profiles(tmp_path)[Service.LLM_ROUTER].executable == legacy
