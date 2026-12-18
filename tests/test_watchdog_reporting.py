import json
import signal
from unittest.mock import Mock

from bc250_ai.watchdog_manager import WatchdogManager
from bc250_ai.service_manager import Service, ServiceManager, ServiceProfile


def fake_proc(proc_root, pid, comm):
    process_dir = proc_root / str(pid)
    process_dir.mkdir(parents=True)
    (process_dir / "comm").write_text(comm)
    (process_dir / "stat").write_text(f"{pid} ({comm}) S 1 1 1")


def test_watchdog_manager_reads_structured_termination_event(tmp_path):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    fake_proc(proc_root, 123, "sd-server")
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    manager = WatchdogManager(
        script_path=tmp_path / "memory_watchdog.py",
        state_dir=tmp_path / "state",
        proc_root=proc_root,
        popen=Mock(return_value=process),
    )

    manager.start_imaging(123)
    record = manager._records["imaging"]
    event = {
        "event": "terminate",
        "reasons": ["ram"],
        "sample": {"available_mib": 230, "swap_mib": 2822, "full_psi": 6.53},
    }
    record.output_path.write_text(json.dumps(event) + "\n")

    assert manager.termination_event("imaging") == event


def test_watchdog_manager_returns_none_without_termination_event(tmp_path):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    fake_proc(proc_root, 123, "sd-server")
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    manager = WatchdogManager(
        script_path=tmp_path / "memory_watchdog.py",
        state_dir=tmp_path / "state",
        proc_root=proc_root,
        popen=Mock(return_value=process),
    )

    manager.start_imaging(123)

    assert manager.termination_event("imaging") is None


def test_service_manager_preserves_watchdog_event_when_reaping(tmp_path, monkeypatch):
    executable = tmp_path / "sd-server"
    executable.write_text("#!/bin/sh\n")
    executable.chmod(0o755)
    profile = ServiceProfile(Service.IMAGING, executable, 1234, "imaging.log")
    process = Mock()
    process.pid = 4321
    process.poll.return_value = -signal.SIGTERM
    watchdogs = Mock()
    event = {
        "event": "terminate",
        "reasons": ["ram"],
        "sample": {"available_mib": 230, "swap_mib": 2822, "full_psi": 6.53},
    }
    watchdogs.termination_event.return_value = event
    manager = ServiceManager(
        {Service.IMAGING: profile},
        tmp_path / "state",
        popen=Mock(return_value=process),
        watchdogs=watchdogs,
    )
    monkeypatch.setattr(manager, "_validate_port_available", lambda _port: None)
    manager._group_exists = Mock(return_value=False)
    manager._signal_group = Mock()

    manager.start(Service.IMAGING)
    manager._running[Service.IMAGING].process.poll.return_value = -signal.SIGTERM
    manager.reap_exited_services()

    assert manager.take_exit_event(Service.IMAGING) == event
    assert manager.take_exit_event(Service.IMAGING) is None
