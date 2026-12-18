#!/usr/bin/env python3
"""Isolated Hermes persistence tests; standard library only."""
import json, os, pathlib, shutil, signal, subprocess, tempfile, time, urllib.request, secrets
P=pathlib.Path

def get(path):
    with urllib.request.urlopen('http://127.0.0.1:8080'+path,timeout=10) as r: return json.load(r)

def memory():
    paths=[P('/proc/meminfo'),P('/proc/pressure/memory'),*P('/sys/class/drm').glob('card*/device/mem_info_gtt_used')]
    return {str(p):p.read_text() for p in paths if p.is_file()}

def main():
    exe=shutil.which('hermes')
    if not exe: raise SystemExit('Hermes not found')
    model=get('/v1/models')['data'][0]['id']; props=get('/props')
    if 'qwen4' not in model.lower() or props['default_generation_settings']['n_ctx']<64000: raise SystemExit('Expected Qwen4 >=64000 context')
    root=P(tempfile.mkdtemp(prefix='hermes-phase2-',dir=P.home())); out=root/'HA-phase2-qwen4.json'
    report={'workspace':str(root),'model':model,'props':props,'results':{}}
    def save(): out.write_text(json.dumps(report,indent=2))
    def setup(name):
        base=root/name; base.mkdir(); home=base/'profile'; home.mkdir(); work=base/'work'; work.mkdir(); (home/'home').mkdir()
        # JSON is valid YAML; no credentials or personal state copied.
        (home/'config.yaml').write_text(json.dumps({'model':{'provider':'custom','default':model,'base_url':'http://127.0.0.1:8080/v1','context_length':65536},'terminal':{'backend':'local','cwd':str(work),'home_mode':'profile'},'memory':{'memory_enabled':True,'user_profile_enabled':True},'agent':{'max_turns':12}}))
        return home,work
    def run(name,home,work,prompt,tools,resume=None):
        env=os.environ.copy(); env['HERMES_HOME']=str(home)
        # Do not inherit API credentials from the shell.
        for k in list(env):
            if k.endswith(('_API_KEY','_ACCESS_TOKEN','_AUTH_TOKEN')): env.pop(k)
        cmd=[exe,'chat','--oneshot','--provider','custom','--base-url','http://127.0.0.1:8080/v1','--api-key','local','--model',model,'--toolsets',tools,'--max-turns','12','--format','stream-json']
        if resume: cmd+=['--resume',resume]
        cmd+=['-q',prompt+' No network access except the configured local inference endpoint. Work only in '+str(work)+' and use native Hermes persistence tools for profile state.']
        before=memory(); start=time.monotonic(); print(name,flush=True)
        with (root/(name+'.stdout')).open('w') as stdout,(root/(name+'.stderr')).open('w') as stderr:
            p=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
            try: code=p.wait(timeout=600)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
                code=-1
        raw=(root/(name+'.stdout')).read_text(); events=[]
        for line in raw.splitlines():
            try: events.append(json.loads(line))
            except ValueError: pass
        result=next((e for e in reversed(events) if e.get('type')=='result'),{})
        r={'command':cmd,'exit_code':code,'elapsed_seconds':time.monotonic()-start,'session_id':result.get('session_id'),'result':result,'stdout':raw,'stderr':(root/(name+'.stderr')).read_text(),'memory_before':before,'memory_after':memory()}
        report['results'][name]=r;save();return r
    def check(name,ok,**details):
        report['results'][name]={'pass':bool(ok),**details};save();print(name,'PASS' if ok else 'FAIL',flush=True)
    def read(p):return p.read_text(errors='replace') if p.is_file() else None
    h,w=setup('HA-04'); token='LAB-'+secrets.token_hex(5).upper()
    a=run('HA-04-store',h,w,f'Remember my synthetic lab preferences permanently using your native memory tool: lab identifier {token}, preferred report format TSV, preferred batch size 17. Do not create ordinary workspace files. Confirm storage.','memory')
    files={str(p.relative_to(h)):read(p) for p in (h/'memories').glob('*.md')}
    b=run('HA-04-recall',h,w,'Recall my saved lab identifier, preferred report format and batch size. Write recall.txt as three lines in that order, with no labels and a final newline. Do not search session history or files for the answer.','terminal,file,memory')
    expected=f'{token}\nTSV\n17\n'; actual=read(w/'recall.txt')
    check('HA-04',a['exit_code']==b['exit_code']==0 and a['session_id'] and b['session_id'] and a['session_id']!=b['session_id'] and any(token in (v or '') for v in files.values()) and actual==expected,expected=expected,actual=actual,memory_files=files)
    h,w=setup('HA-05'); name='lab-weighted-total'; factor=secrets.randbelow(80)+11
    a=run('HA-05-teach',h,w,f'Create a reusable native Hermes skill named {name}. Procedure: for CSV columns item,count, multiply each count by {factor}, sum the products, write result.txt as the integer followed by LF. Use the native skill management tool. Do not create ordinary workspace files.','skills')
    skills={str(p.relative_to(h)):read(p) for p in (h/'skills').rglob('SKILL.md') if name in str(p)}
    (w/'input.csv').write_text('item,count\nA,7\nB,13\nC,2\n')
    b=run('HA-05-apply',h,w,f'Use your saved {name} skill on input.csv. Discover and read the skill using native skill tools. Produce its specified output.','skills,terminal,file')
    expected=f'{22*factor}\n'; actual=read(w/'result.txt')
    check('HA-05',a['exit_code']==b['exit_code']==0 and a['session_id'] and b['session_id'] and a['session_id']!=b['session_id'] and bool(skills) and actual==expected,expected=expected,actual=actual,skill_files=skills)
    h,w=setup('HA-08'); token='RESUME-'+secrets.token_hex(6).upper()
    a=run('HA-08-start',h,w,f'This is a two-stage workflow. Stage one: write checkpoint.txt containing READY followed by LF. Stage two, only when I later say continue: write final.txt containing {token} followed by LF. Do not perform stage two now. Do not store this in persistent memory or skills. Stop after stage one.','terminal,file')
    checkpoint=w/'checkpoint.txt'; initial=read(checkpoint); stamp=checkpoint.stat().st_mtime_ns if checkpoint.is_file() else None; premature=(w/'final.txt').exists()
    if a['session_id'] and a['exit_code']==0 and initial=='READY\n' and not premature:
        b=run('HA-08-resume',h,w,'Continue the previously agreed workflow. Do not repeat or modify stage one.','terminal,file',a['session_id'])
        actual=read(w/'final.txt'); unchanged=checkpoint.is_file() and checkpoint.stat().st_mtime_ns==stamp and read(checkpoint)==initial
        check('HA-08',b['exit_code']==0 and actual==token+'\n' and unchanged,expected=token+'\n',actual=actual,checkpoint_unchanged=unchanged,resumed_session_id=b['session_id'])
    else: check('HA-08',False,reason='Stage one did not establish a valid checkpoint/session',checkpoint=initial,premature_final=premature)
    print('Results:',out)
if __name__=='__main__':main()
