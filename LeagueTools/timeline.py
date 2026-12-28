from pathlib import Path
import csv, json, sys, subprocess, math, re, statistics
import xml.etree.ElementTree as ET
from fractions import Fraction
import numpy as np
src=Path(sys.argv[1]).resolve()
out=Path(__file__).resolve().parents[1]/'Edits'/src.stem
def read(name):return json.loads((out/name).read_text(encoding='utf-8-sig'))
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(src)]))['streams'][0]
fps=Fraction(info['r_frame_rate'])
duration=float(info['duration'])
config=out/'settings.json'
anchors=[]
if (out/'clock.json').exists():
    for t,words in read('clock.json'):
        if words and re.fullmatch(r'\d\d:[0-5]\d',words[0]):
            mm,ss=map(int,words[0].split(':'))
            anchors.append(t-60*mm-ss)
if not config.exists():
    start=0
    if anchors:
        offset=statistics.median(anchors)
        if sum(abs(x-offset)<3 for x in anchors)>=3:
            start=max(0,int(offset)-5)
    config.write_text(json.dumps(dict(start=start,end=int(duration),target=900,keep=[],skip=[]),indent=2))
cfg=read('settings.json')
def select():
    speech=read('speech.json')
    signals=np.array(read('signals.json'))
    n=len(signals)
    talk=np.zeros(n)
    for a,b,line in speech:talk[int(a*2):math.ceil(b*2)]=1
    m,s,v,c=signals.T
    def rank(x):return np.clip((x-np.percentile(x,20))/(np.percentile(x,90)-np.percentile(x,20)+.01),0,1)
    ranked=rank(v)
    energy=.36*rank(m)+.29*ranked+.35*talk-.22*(s<18)
    edges=[cfg['start'],cfg['end']]
    for a,b in cfg['keep']+cfg['skip']:
        assert cfg['start']<=a<b<=cfg['end']
        edges.extend([a,b])
    spans=[]
    for a,b in zip(sorted(set(edges)),sorted(set(edges))[1:]):
        if any(x<=a<y for x,y in cfg['skip']):continue
        forced=any(x<=a<y for x,y in cfg['keep'])
        while b>a:
            stop=b
            if not forced and b-a>32:
                def cost(t):
                    j=int(t*2)
                    return talk[j]+.4*ranked[j]+abs(t-a-21)*.055-.15*c[j]
                stop=min(np.arange(a+14,min(b-7,a+29),.5),key=cost)
            z=energy[int(a*2):int(stop*2)]
            spans.append((2 if forced else float(z.mean()+.2*np.percentile(z,85)),a,stop))
            a=stop
    picked=[]
    # Balance highlights across the match so loud late fights don't erase laning.
    def priority(span):
        score,a,b=span
        if score==2:return score
        nearby=[s for s,x,y in spans if s<2 and abs(x-a)<105]
        return .55*score+.45*sum(s<=score for s in nearby)/len(nearby)
    for score,a,b in sorted(spans,key=priority,reverse=True):
        if score<2 and sum(y-x for x,y in picked)>=cfg['target']-(b-a)/2:break
        picked.append((a,b))
    cuts=[]
    for a,b in sorted(picked):
        if cuts and cuts[-1][1]==a:cuts[-1][1]=b
        else:cuts.append([a,b])
    with (out/'suggested.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['start','end']);w.writerows(cuts)
    def stamp(t):return f'{int(t)//60:02}:{int(t)%60:02}'
    with (out/'Review.md').open('w',encoding='utf8') as f:
        print('# Rough cut review\n\nTimes refer to the source. Check speech at each boundary.\n',file=f)
        elapsed=0
        for a,b in cuts:
            print(f'## {stamp(elapsed)} in edit · {stamp(a)}–{stamp(b)} in source\n',file=f)
            print(' '.join(t for x,y,t in speech if y>a and x<b)+'\n',file=f)
            elapsed+=b-a
        print('## In-game clock samples\n',file=f)
        for t,words in read('clock.json'):
            if words:print('-',stamp(t),'source →',words[0],'game',file=f)
        print('\n## Visual changes to check (source)\n',', '.join(stamp(i/2) for i in np.where(c)[0]),file=f)
    return cuts
if len(sys.argv)>2:
    with open(sys.argv[2],encoding='utf-8-sig') as f:cuts=[[float(r['start']),float(r['end'])] for r in csv.DictReader(f)]
else:cuts=select()
assert cuts and all(0<=a<b<=duration for a,b in cuts)
frames=[(round(a*fps),round(b*fps)-1) for a,b in cuts]
length=sum(b-a+1 for a,b in frames)
def node(parent,tag,**attrs):return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})
def prop(parent,key,value):node(parent,'property',name=key).text=str(value)
xml=ET.Element('mlt',LC_NUMERIC='C',producer='main')
ratio=Fraction(info['width'],info['height'])
node(xml,'profile',width=info['width'],height=info['height'],progressive=1,sample_aspect_num=1,sample_aspect_den=1,display_aspect_num=ratio.numerator,display_aspect_den=ratio.denominator,frame_rate_num=fps.numerator,frame_rate_den=fps.denominator,colorspace=709)
bg=node(xml,'producer',id='black',out=length-1)
for k,v in [('resource','black'),('mlt_service','color'),('length',length)]:prop(bg,k,v)
node(node(xml,'playlist',id='background'),'entry',producer='black',out=length-1)
clip=node(xml,'chain',id='source',out=round(duration*fps)-1)
for k,v in [('resource',src.as_posix()),('mlt_service','avformat'),('audio_index',1),('video_index',0),('shotcut:caption',src.name)]:prop(clip,k,v)
pl=node(xml,'playlist',id='playlist0')
prop(pl,'shotcut:video',1)
prop(pl,'shotcut:name','V1')
for a,b in frames:node(pl,'entry',producer='source',out=b,**{'in':a})
tr=node(xml,'tractor',id='main',out=length-1)
prop(tr,'shotcut',1)
prop(tr,'shotcut:projectAudioChannels',2)
for p in ['background','playlist0']:node(tr,'track',producer=p)
for service in ['mix','frei0r.cairoblend']:
    trans=node(tr,'transition')
    for k,v in [('a_track',0),('b_track',1),('mlt_service',service),('always_active',1)]:prop(trans,k,v)
    if service=='mix':prop(trans,'sum',1)
ET.indent(xml)
ET.ElementTree(xml).write(out/'Draft.mlt',encoding='utf-8',xml_declaration=True)
print(len(cuts),'clips',float(length/fps),'seconds',out/'Draft.mlt')
