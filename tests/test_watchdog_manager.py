import signal
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from bc250_ai.watchdog_manager import WatchdogError, WatchdogManager


def fake_proc(proc_root, pid, comm, children=None, state="S"):
    process_dir = proc_root / str(pid)
    process_dir.mkdir(parents=True)
    (process_dir / "comm").write_text(comm)
    (process_dir / "stat").write_text(f"{pid} ({comm}) {state} 1 1 1")
    if children is not None:
        task_dir = process_dir / "task" / str(pid)
        task_dir.mkdir(parents=True)
        (task_dir / "children").write_text(" ".join(map(str, children)))


def manager(tmp_path, popen):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    return WatchdogManager(
        script_path=tmp_path / "memory_watchdog.py",
        state_dir=tmp_path / "state",
        proc_root=proc_root,
        popen=popen,
    ), proc_root


def test_imaging_watchdog_uses_server_pid_and_process_validation(tmp_path):
    popen = Mock()
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    popen.return_value = process
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 123, "sd-server")

    watchdogs.start_imaging(123)
    watchdogs.start_imaging(123)

    assert watchdogs.watched_targets == {"imaging": 123}
    popen.assert_called_once()
    command = popen.call_args.args[0]
    assert command[1].endswith("memory_watchdog.py")
    assert command[2:5] == ["123", "--expected-comm", "sd-server"]
    assert popen.call_args.kwargs["start_new_session"] is True


def test_imaging_rejects_a_non_sd_server_pid(tmp_path):
    watchdogs, proc_root = manager(tmp_path, Mock())
    fake_proc(proc_root, 123, "bash")

    with pytest.raises(WatchdogError, match="expected 'sd-server'"):
        watchdogs.start_imaging(123)


def test_router_worker_discovery_ignores_unrelated_children(tmp_path):
    popen = Mock()
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    popen.return_value = process
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server", [101, 102])
    fake_proc(proc_root, 101, "python")
    fake_proc(proc_root, 102, "llama-server")

    assert watchdogs.sync_llm_worker(100) == 102
    assert watchdogs.watched_targets == {"llm-worker": 102}


def test_router_with_no_worker_does_not_start_watchdog(tmp_path):
    popen = Mock()
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server", [])

    assert watchdogs.sync_llm_worker(100) is None
    popen.assert_not_called()


def test_router_with_multiple_workers_fails_closed(tmp_path):
    popen = Mock()
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server", [101, 102])
    fake_proc(proc_root, 101, "llama-server")
    fake_proc(proc_root, 102, "llama-server")

    with pytest.raises(WatchdogError, match="found 2"):
        watchdogs.sync_llm_worker(100)

    popen.assert_not_called()


def test_worker_change_replaces_only_its_watchdog(tmp_path, monkeypatch):
    processes = []
    def start_process(*args, **kwargs):
        process = Mock()
        process.pid = 900 + len(processes)
        process.poll.return_value = None
        processes.append(process)
        return process

    watchdogs, proc_root = manager(tmp_path, start_process)
    fake_proc(proc_root, 100, "llama-server", [101])
    fake_proc(proc_root, 101, "llama-server")
    watchdogs.sync_llm_worker(100)

    fake_proc(proc_root, 102, "llama-server")
    (proc_root / "100" / "task" / "100" / "children").write_text("102")
    (proc_root / "101" / "stat").write_text("101 (llama-server) Z 1 1 1")
    monkeypatch.setattr("bc250_ai.watchdog_manager.os.killpg", Mock())
    watchdogs.sync_llm_worker(100)

    assert watchdogs.watched_targets == {"llm-worker": 102}
    assert len(processes) == 2
    processes[0].wait.assert_called_once()


def test_exited_watchdog_is_reported_if_target_is_still_alive(tmp_path):
    popen = Mock()
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    popen.return_value = process
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server", [101])
    fake_proc(proc_root, 101, "llama-server")
    watchdogs.sync_llm_worker(100)

    process.poll.return_value = 1
    with pytest.raises(WatchdogError, match="exited while its target remains alive"):
        watchdogs.sync_llm_worker(100)


def test_zombie_worker_is_not_selected(tmp_path):
    popen = Mock()
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server", [101])
    fake_proc(proc_root, 101, "llama-server", state="Z")

    assert watchdogs.sync_llm_worker(100) is None
    popen.assert_not_called()


def test_stopping_watchdog_signals_its_own_process_group(tmp_path, monkeypatch):
    popen = Mock()
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    popen.return_value = process
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 123, "sd-server")
    killpg = Mock()
    monkeypatch.setattr("bc250_ai.watchdog_manager.os.killpg", killpg)

    watchdogs.start_imaging(123)
    watchdogs.stop_imaging()

    killpg.assert_called_once_with(900, signal.SIGTERM)
    process.wait.assert_called_once()
    assert watchdogs.watched_targets == {}


def test_missing_router_child_keeps_monitoring_a_live_orphan(tmp_path):
    popen = Mock()
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    popen.return_value = process
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server", [101])
    fake_proc(proc_root, 101, "llama-server")
    watchdogs.sync_llm_worker(100)

    (proc_root / "100" / "task" / "100" / "children").write_text("")

    assert watchdogs.sync_llm_worker(100) == 101
    assert watchdogs.watched_targets == {"llm-worker": 101}
    popen.assert_called_once()


def test_worker_change_waits_for_previous_worker_to_exit(tmp_path):
    popen = Mock()
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    popen.return_value = process
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server", [101])
    fake_proc(proc_root, 101, "llama-server")
    watchdogs.sync_llm_worker(100)

    fake_proc(proc_root, 102, "llama-server")
    (proc_root / "100" / "task" / "100" / "children").write_text("102")

    with pytest.raises(WatchdogError, match="Previous worker 101 is still alive"):
        watchdogs.sync_llm_worker(100)

    assert watchdogs.watched_targets == {"llm-worker": 101}
    popen.assert_called_once()


def test_router_worker_discovery_checks_all_router_threads(tmp_path):
    popen = Mock()
    process = Mock()
    process.pid = 900
    process.poll.return_value = None
    popen.return_value = process
    watchdogs, proc_root = manager(tmp_path, popen)
    fake_proc(proc_root, 100, "llama-server")
    fake_proc(proc_root, 101, "llama-server")
    thread_children = proc_root / "100" / "task" / "200"
    thread_children.mkdir(parents=True)
    (thread_children / "children").write_text("101")

    assert watchdogs.sync_llm_worker(100) == 101
    assert watchdogs.watched_targets == {"llm-worker": 101}
