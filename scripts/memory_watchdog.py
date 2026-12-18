#!/usr/bin/env python3
"""Guard a single llama.cpp worker or stable-diffusion.cpp server process."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import select
import signal
import time


RAM_LIMIT_MIB = 512
RAM_PRESSURE_PSI_LIMIT_PERCENT = 5.0
RAM_PRESSURE_SWAP_GROWTH_MIB = 1024
FULL_PSI_LIMIT_PERCENT = 10.0
SWAP_GROWTH_LIMIT_MIB = 2048
CONSECUTIVE_SAMPLES = 3
SAMPLE_INTERVAL_SECONDS = 1
TERM_GRACE_SECONDS = 3


def sample(proc_root: Path = Path("/proc")) -> dict:
    meminfo = (proc_root / "meminfo").read_text().splitlines()
    memory = {
        key: int(value.split()[0])
        for key, value in (line.split(":", 1) for line in meminfo)
        if value.split() and value.split()[0].isdigit()
    }
    full = next(
        line for line in (proc_root / "pressure/memory").read_text().splitlines()
        if line.startswith("full ")
    )
    return {
        "time": time.time(),
        "available_mib": memory["MemAvailable"] / 1024,
        "swap_mib": (memory["SwapTotal"] - memory["SwapFree"]) / 1024,
        "full_psi": float(full.split()[1].split("=")[1]),
    }


def update_violations(current: dict, baseline_swap_mib: float, counts: dict) -> tuple[dict, list[str]]:
    swap_growth_mib = current["swap_mib"] - baseline_swap_mib
    low_ram_with_pressure = (
        current["available_mib"] < RAM_LIMIT_MIB
        and (
            current["full_psi"] > RAM_PRESSURE_PSI_LIMIT_PERCENT
            or swap_growth_mib > RAM_PRESSURE_SWAP_GROWTH_MIB
        )
    )
    conditions = {
        "ram": low_ram_with_pressure,
        "psi": current["full_psi"] > FULL_PSI_LIMIT_PERCENT,
        "swap": swap_growth_mib > SWAP_GROWTH_LIMIT_MIB,
    }
    updated = {
        name: counts[name] + 1 if breached else 0
        for name, breached in conditions.items()
    }
    reasons = [
        name for name, count in updated.items()
        if count >= CONSECUTIVE_SAMPLES
    ]
    return updated, reasons


def terminate_target(pidfd: int) -> None:
    signal.pidfd_send_signal(pidfd, signal.SIGTERM)
    poller = select.poll()
    poller.register(pidfd, select.POLLIN)
    if not poller.poll(TERM_GRACE_SECONDS * 1000):
        signal.pidfd_send_signal(pidfd, signal.SIGKILL)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("pid", type=int)
    parser.add_argument("--expected-comm", choices=("llama-server", "sd-server"),
                        default="llama-server")
    parser.add_argument("--output", type=Path,
                        default=Path.home() / "qwen4-memory-16k.jsonl")
    args = parser.parse_args()
    if args.pid <= 1:
        parser.error("Invalid server PID")
    comm_path = Path("/proc") / str(args.pid) / "comm"
    try:
        actual_comm = comm_path.read_text().strip()
    except OSError:
        parser.error("Target process does not exist")
    if actual_comm != args.expected_comm:
        parser.error(f"PID must belong to {args.expected_comm}")
    return args


def main() -> None:
    args = parse_args()
    proc = Path("/proc") / str(args.pid)
    try:
        fd = os.pidfd_open(args.pid)
    except ProcessLookupError:
        return
    try:
        actual_comm = (proc / "comm").read_text().strip()
    except OSError:
        os.close(fd)
        return
    if actual_comm != args.expected_comm:
        os.close(fd)
        return
    try:
        baseline_swap = sample()["swap_mib"]
    except (FileNotFoundError, KeyError, StopIteration):
        os.close(fd)
        return
    counts = {"ram": 0, "psi": 0, "swap": 0}
    print(
        f"Watching {args.expected_comm} PID {args.pid}; "
        f"baseline swap {baseline_swap:.1f} MiB",
        flush=True,
    )

    try:
        with args.output.open("w", buffering=1) as log:
            while proc.exists():
                try:
                    current = sample()
                except (FileNotFoundError, KeyError, StopIteration):
                    break
                counts, reasons = update_violations(current, baseline_swap, counts)
                current["violations"] = counts.copy()
                log.write(json.dumps(current) + "\n")
                print(
                    f"RAM {current['available_mib']:.0f} MiB | "
                    f"swap {current['swap_mib']:.0f} MiB | "
                    f"PSI {current['full_psi']:.2f}%",
                    flush=True,
                )
                if reasons:
                    log.write(json.dumps({
                        "event": "terminate",
                        "reasons": reasons,
                        "time": time.time(),
                        "sample": current,
                    }) + "\n")
                    print("Stopping server: " + ", ".join(reasons), flush=True)
                    try:
                        terminate_target(fd)
                    except ProcessLookupError:
                        pass
                    break
                time.sleep(SAMPLE_INTERVAL_SECONDS)
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
