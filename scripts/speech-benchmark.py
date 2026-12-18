import argparse, json, time, wave, threading, resource, re
from pathlib import Path
from piper import PiperVoice
from faster_whisper import WhisperModel

p=argparse.ArgumentParser(); p.add_argument('--models',type=Path,default=Path.home()/'Models/Speech'); p.add_argument('--output',type=Path,default=Path.home()/'speech-results'); p.add_argument('--threads',type=int,default=4); a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)

def snapshot():
    m={k:int(v.split()[0]) for k,v in (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines()) if k in ('MemAvailable','SwapTotal','SwapFree')}
    s=Path('/proc/self/status').read_text(); m['rss_kib']=int(re.search(r'VmRSS:\s+(\d+)',s)[1]); m['psi']=Path('/proc/pressure/memory').read_text(); m['vmstat']={k:int(v) for k,v in (l.split() for l in Path('/proc/vmstat').read_text().splitlines()) if k in ('pswpin','pswpout')}; return m
results=[]
def measure(name,fn):
    samples=[snapshot()]; stop=threading.Event()
    def poll():
        while not stop.wait(.2): samples.append(snapshot())
    t=threading.Thread(target=poll); t.start(); start=time.monotonic()
    try: value=fn()
    finally: stop.set(); t.join(); samples.append(snapshot())
    elapsed=time.monotonic()-start
    r={'case':name,'seconds':elapsed,'before':samples[0],'after':samples[-1],'peak_rss_kib':max(s['rss_kib'] for s in samples),'min_available_kib':min(s['MemAvailable'] for s in samples),'samples':samples}; results.append(r); print(name,round(elapsed,3),'s',flush=True); save(); return value,r

def save(): (a.output/'speech.json').write_text(json.dumps({'threads':a.threads,'results':results},indent=2))
texts={'short':'The quick brown fox jumps over the lazy dog.','long':('The purpose of this experiment is to measure speech synthesis and recognition on a local computer. We want to understand the memory requirements and processing time before combining these components with a language model. Each measurement is recorded independently so that we can compare the results. ')*5,'technical':'The Vulkan backend uses shared memory. The application exposes an HTTPS API and uses asynchronous methods, dependency injection, and a concurrent dictionary.'}
voice,_=measure('piper-load',lambda:PiperVoice.load(str(a.models/'en_GB-alan-medium.onnx')))
files={}
for key,text in texts.items():
    path=a.output/(key+'.wav'); files[key]=path
    def synth():
        with wave.open(str(path),'wb') as w: voice.synthesize_wav(text,w)
    _,r=measure('TTS-'+key,synth)
    with wave.open(str(path),'rb') as w: duration=w.getnframes()/w.getframerate()
    r.update(audio_seconds=duration,rtf=r['seconds']/duration,text=text); save()
for i in range(5):
    def repeat():
        with wave.open(str(a.output/'repeat.wav'),'wb') as w: voice.synthesize_wav(texts['short'],w)
    measure('TTS-repeat-'+str(i+1),repeat)
model,_=measure('whisper-load-with-piper',lambda:WhisperModel(str(a.models/'whisper-base.en'),device='cpu',compute_type='int8',cpu_threads=a.threads,local_files_only=True))
def words(s): return re.findall(r"[a-z0-9]+(?:'[a-z]+)?",s.lower())
def wer(ref,hyp):
    x,y=words(ref),words(hyp); row=list(range(len(y)+1))
    for i,u in enumerate(x,1):
        nxt=[i]
        for j,v in enumerate(y,1): nxt.append(min(row[j]+1,nxt[-1]+1,row[j-1]+(u!=v)))
        row=nxt
    return row[-1]/max(1,len(x))
for key in list(texts)+['short']*5:
    def transcribe():
        segments,_=model.transcribe(str(files[key]),language='en',beam_size=5); return ' '.join(s.text.strip() for s in segments)
    text,r=measure('STT-'+key,transcribe)
    with wave.open(str(files[key]),'rb') as w: duration=w.getnframes()/w.getframerate()
    r.update(transcript=text,reference=texts[key],wer=wer(texts[key],text),audio_seconds=duration,rtf=r['seconds']/duration); save()
# Keep both objects alive through the final measurement.
print('Combined resident memory:',snapshot(),flush=True)
print('Results:',a.output/'speech.json')
