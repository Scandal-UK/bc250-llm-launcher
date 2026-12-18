#!/usr/bin/env python3
import argparse
import json
import os
import signal
import time
from pathlib import Path


def sample():
    mem = {k: int(v.split()[0]) for k, v in (line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines()) if v.split() and v.split()[0].isdigit()}
    full = next(line for line in Path('/proc/pressure/memory').read_text().splitlines() if line.startswith('full '))
    return {'time': time.time(), 'available_mib': mem['MemAvailable']/1024, 'swap_mib': (mem['SwapTotal']-mem['SwapFree'])/1024, 'full_psi': float(full.split()[1].split('=')[1])}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('pid', type=int)
    parser.add_argument('--output', type=Path, default=Path.home()/'qwen4-memory-16k.jsonl')
    args = parser.parse_args()
    if args.pid <= 1:
        parser.error('Invalid server PID')
    proc = Path('/proc')/str(args.pid)
    if (proc/'comm').read_text().strip() != 'llama-server':
        parser.error('PID must belong to llama-server')
    fd = os.pidfd_open(args.pid)
    baseline = sample()['swap_mib']
    counts = dict(ram=0, psi=0, swap=0)
    print(f'Watching llama-server PID {args.pid}; baseline swap {baseline:.1f} MiB', flush=True)
    with args.output.open('w', buffering=1) as log:
        while proc.exists():
            s = sample()
            conditions = {'ram': s['available_mib'] < 512, 'psi': s['full_psi'] > 10, 'swap': s['swap_mib']-baseline > 2048}
            for key, bad in conditions.items():
                counts[key] = counts[key]+1 if bad else 0
            s['violations'] = counts.copy()
            log.write(json.dumps(s)+'\n')
            print(f"RAM {s['available_mib']:.0f} MiB | swap {s['swap_mib']:.0f} MiB | PSI {s['full_psi']:.2f}%", flush=True)
            reasons = [k for k,v in counts.items() if v >= 3]
            if reasons:
                log.write(json.dumps({'event':'terminate','reasons':reasons,'time':time.time()})+'\n')
                print('Stopping server: '+', '.join(reasons), flush=True)
                try:
                    signal.pidfd_send_signal(fd, signal.SIGTERM)
                    import select
                    poll = select.poll()
                    poll.register(fd, select.POLLIN)
                    if not poll.poll(3000):
                        signal.pidfd_send_signal(fd, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(1)
    os.close(fd)

if __name__ == '__main__':
    main()
