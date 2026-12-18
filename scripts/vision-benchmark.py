#!/usr/bin/env python3
"""Local Qwen4 visual benchmark. Requires Pillow; no network beyond local API."""
import argparse, base64, json, time, urllib.request, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def request(url, data=None):
    req=urllib.request.Request(url, None if data is None else json.dumps(data).encode(), {'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=900) as r: return json.load(r)

def memory():
    paths=[Path('/proc/meminfo'),Path('/proc/pressure/memory')]
    paths += list(Path('/sys/class/drm').glob('card*/device/mem_info_gtt_used'))
    paths += list(Path('/sys/class/drm').glob('card*/device/mem_info_vram_used'))
    return {str(p):p.read_text().strip() for p in paths if p.is_file()}

def fixtures(root):
    root.mkdir(parents=True,exist_ok=True)
    cases=[]
    font=ImageFont.truetype('DejaVuSans.ttf',32)
    def canvas():
        im=Image.new('RGB',(640,480),'white'); return im,ImageDraw.Draw(im)
    def save(im,name):
        p=root/(name+'.png'); im.save(p); return p
    def add(id,ims,prompt,expected): cases.append((id,ims,prompt,expected))
    im,d=canvas()
    for i,c in enumerate(['red','green','blue','yellow']): d.rectangle((30+i*150,120,150+i*150,350),fill=c)
    add('VIS-01',[save(im,'colours')],'Name the four rectangle colours from left to right.',{'colours':['red','green','blue','yellow']})
    im,d=canvas(); d.ellipse((60,60,180,180),fill='red'); d.rectangle((450,60,570,180),fill='blue'); d.polygon([(320,280),(250,420),(390,420)],fill='green')
    add('VIS-02',[save(im,'shapes')],'Name the shape at top left, top right and bottom centre.',{'top_left':'circle','top_right':'square','bottom_centre':'triangle'})
    im,d=canvas(); d.text((40,100),'Serial: ZX-4827-Q',font=font,fill='black'); d.text((40,200),'Voltage: 3.30 V',font=font,fill='black')
    add('VIS-03',[save(im,'ocr')],'Transcribe the serial and voltage number exactly as printed, both as strings.',{'serial':'ZX-4827-Q','voltage':'3.30'})
    im,d=canvas()
    for y,row in enumerate([('Item','Count'),('Alpha','17'),('Beta','29'),('Gamma','8')]):
        for x,s in enumerate(row):
            d.rectangle((40+x*280,40+y*95,320+x*280,135+y*95),outline='black',width=2); d.text((55+x*280,65+y*95),s,font=font,fill='black')
    add('VIS-04',[save(im,'table')],'Extract counts for Alpha, Beta and Gamma as integers.',{'alpha':17,'beta':29,'gamma':8})
    im,d=canvas()
    for i,(s,v) in enumerate([('A',20),('B',45),('C',30)]):
        x=70+i*190; d.rectangle((x,400-v*7,x+100,400),fill='steelblue'); d.text((x+25,410),s,font=font,fill='black'); d.text((x+15,355-v*7),str(v),font=font,fill='black')
    add('VIS-05',[save(im,'chart')],'Which bar is highest, and what is B minus A?',{'highest':'B','difference':25})
    im,d=canvas(); d.rectangle((250,130,390,320),outline='black',width=4); d.text((280,205),'AND',font=font,fill='black'); d.line((70,175,250,175),fill='black',width=4); d.line((70,275,250,275),fill='black',width=4); d.line((390,225,570,225),fill='black',width=4); d.text((35,130),'1',font=font,fill='black'); d.text((35,230),'0',font=font,fill='black')
    add('VIS-06',[save(im,'logic')],'Identify the labelled logic gate and calculate its output bit.',{'gate':'AND','output':0})
    im,d=canvas()
    for i,c in enumerate(['red','green','blue','white']): d.rectangle((i*160,0,i*160+159,479),fill=c)
    clean=save(im,'clean'); d.rectangle((0,220,639,235),fill='black'); bad=save(im,'corrupted')
    add('VIS-07',[bad],'Describe the black defect orientation and count the distinct black bands.',{'orientation':'horizontal','bands':1})
    add('VIS-08',[clean,bad],'Compare image 1 and image 2. Is image 2 different? What colour is the added band?',{'different':True,'band_colour':'black'})
    frames=[]
    for i,x in enumerate([60,250,440]):
        im,d=canvas(); d.ellipse((x,180,x+100,280),fill='red'); frames.append(save(im,f'frame-{i+1}'))
    add('VIS-10',frames,'These three frames are in chronological order. Which direction does the red circle move?',{'direction':'right'})
    return cases

def parse_answer(s):
    s=s.strip(); s=re.sub(r'^```(?:json)?\s*|\s*```$','',s,flags=re.I); return json.loads(s)

def normal(v):
    if isinstance(v,str): return v.strip().casefold()
    if isinstance(v,list): return [normal(x) for x in v]
    if isinstance(v,dict): return {k:normal(x) for k,x in v.items()}
    return v

def equal(a,b):
    if type(a) is not type(b): return False
    if isinstance(a,dict): return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,list): return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return normal(a)==normal(b)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--url',default='http://127.0.0.1:8080'); p.add_argument('--output',type=Path,default=Path('VIS-qwen4.json')); p.add_argument('--photo',type=Path); p.add_argument('--fixtures-only',action='store_true'); p.add_argument('--fresh',action='store_true'); args=p.parse_args()
    cases=fixtures(args.output.parent/'vision-fixtures')
    if args.photo: cases.insert(-1,('VIS-09',[args.photo],'Describe the main subject, setting, colours and any visible anomalies. Distinguish observations from guesses.',None))
    if args.fixtures_only: print('Fixtures generated'); return
    url=args.url.rstrip('/'); metadata=request(url+'/v1/models'); model=metadata['data'][0]['id']; print('Model:',model,flush=True)
    if 'qwen4' not in model.lower(): raise SystemExit('Expected Qwen4 server')
    props=None
    try: props=request(url+'/props')
    except Exception: pass
    result={'model':model,'metadata':metadata,'props':props,'memory_before':memory(),'results':{}}
    if args.output.exists() and not args.fresh:
        old=json.loads(args.output.read_text());
        if old['model']!=model: raise SystemExit('Model mismatch; use --fresh or another output')
        result=old
    def persist():
        tmp=args.output.with_suffix('.tmp'); tmp.write_text(json.dumps(result,indent=2)); tmp.replace(args.output)
    for id,images,prompt,expected in cases:
        if id in result['results'] and 'response' in result['results'][id]: continue
        content=[]
        for image in images:
            import io
            buf=io.BytesIO(); Image.open(image).convert('RGB').save(buf,format='PNG')
            content.append({'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()}})
        if expected is not None: prompt+=' Return only a JSON object with keys '+', '.join(expected)+'.'
        content.append({'type':'text','text':prompt})
        entry={'prompt':prompt,'images':[str(x) for x in images],'expected':expected,'memory_before':memory()}; start=time.monotonic()
        try:
            response=request(url+'/v1/chat/completions',{'model':model,'messages':[{'role':'user','content':content}],'max_tokens':2048,'seed':42,'stream':False}); entry['response']=response
            choice=response['choices'][0]; answer=choice['message'].get('content') or ''; entry['finish_reason']=choice['finish_reason']; entry['pass']=None
            if expected is not None:
                try: entry['actual']=parse_answer(answer); entry['pass']=choice['finish_reason']=='stop' and equal(entry['actual'],expected)
                except (ValueError,TypeError): entry['pass']=False
        except Exception as e: entry['error']=str(e)
        entry['elapsed_seconds']=time.monotonic()-start; entry['memory_after']=memory(); result['results'][id]=entry; persist(); print(id,entry.get('pass'),entry.get('error',''),round(entry['elapsed_seconds'],2),'s',flush=True)
        if 'error' in entry: break
    result['memory_after']=memory(); persist(); print('Saved',args.output)
if __name__=='__main__': main()
