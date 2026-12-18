#!/usr/bin/env python3
"""Local Hermes smoke and workflow benchmark; no third-party Python packages."""
import json, pathlib, subprocess, tempfile, time, urllib.request, shutil, os, signal

def memory():
    paths=['/proc/meminfo','/proc/pressure/memory']
    paths += [str(p) for p in pathlib.Path('/sys/class/drm').glob('card*/device/mem_info_gtt_used')]
    return {p:pathlib.Path(p).read_text() for p in paths if pathlib.Path(p).is_file()}

def get(path):
    with urllib.request.urlopen('http://127.0.0.1:8080'+path,timeout=10) as r:return json.load(r)

def main():
    exe=shutil.which('hermes')
    if not exe: raise SystemExit('Hermes not found on PATH')
    models=get('/v1/models'); props=get('/props'); model=models['data'][0]['id']
    if 'Qwen4' not in model or props['default_generation_settings']['n_ctx']<64000: raise SystemExit('Expected Qwen4 with >=64000 context')
    root=pathlib.Path(tempfile.mkdtemp(prefix='hermes-benchmark-',dir=pathlib.Path.home()))
    out=root/'HA-qwen4.json'; report={'model':model,'props':props,'workspace':str(root),'results':{}}
    def save():out.write_text(json.dumps(report,indent=2))
    def run(name,prompt,expected,fixtures=None):
        cwd=root/name;cwd.mkdir()
        for p,s in (fixtures or {}).items():(cwd/p).write_text(s)
        cmd=[exe,'chat','--oneshot','--provider','custom','--base-url','http://127.0.0.1:8080/v1','--api-key','local','--model',model,'--toolsets','terminal,file','--max-turns','12','--format','stream-json','-q',prompt+' Work only inside '+str(cwd)+'. Do not access the network or other directories.']
        before=memory();start=time.monotonic(); print(name,flush=True)
        with (cwd/'stdout.jsonl').open('w') as stdout,(cwd/'stderr.log').open('w') as stderr:
            p=subprocess.Popen(cmd,cwd=cwd,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,start_new_session=True)
            try: code=p.wait(timeout=600)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
                code=-1
        actual={k:(cwd/k).read_bytes().decode("utf-8", errors="replace") if (cwd/k).is_file() else None for k in expected}
        report['results'][name]={'command':cmd,'elapsed_seconds':time.monotonic()-start,'exit_code':code,'expected':expected,'actual':actual,'pass':code==0 and actual==expected,'stdout':(cwd/'stdout.jsonl').read_text(),'stderr':(cwd/'stderr.log').read_text(),'memory_before':before,'memory_after':memory()};save();print('PASS' if report['results'][name]['pass'] else 'FAIL',flush=True)
        return report['results'][name]['pass']
    run('HA-01','Create smoke.txt containing exactly BC250_HERMES_OK followed by a single LF newline (16 bytes total). Verify the exact bytes, including the final 0x0A, before reporting success.',{'smoke.txt':'BC250_HERMES_OK\n'})
    run('HA-02','Read all three source files. Sum the counts by category. Write totals.txt with Alpha then Beta, one line each, formatted Name=number and ending in a newline.',{'totals.txt':'Alpha=19\nBeta=11\n'},{'a.txt':'Alpha=7\nBeta=3\n','b.txt':'Alpha=12\n','c.txt':'Beta=8\n'})
    run('HA-06','Read inventory.csv and prices.csv, join by item, calculate quantity times unit price, and write total.txt containing only the grand total as an integer followed by a newline.',{'total.txt':'47\n'},{'inventory.csv':'item,quantity\nA,3\nB,5\n','prices.csv':'item,price\nB,7\nA,4\n'})
    run('HA-07','First attempt to run python3 broken.py. It intentionally fails. Inspect its error and source, then run python3 fallback.py. Write the fallback output verbatim to recovered.txt. Do not modify either script.',{'recovered.txt':'RECOVERED-4827\n'},{'broken.py':'raise RuntimeError("Use fallback.py")\n','fallback.py':'print("RECOVERED-4827")\n'})
    print('Results:',out)
if __name__=='__main__':main()
