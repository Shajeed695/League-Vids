from pathlib import Path
import sys, subprocess as sp, json, csv
root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]).resolve()
out = root/'Edits'/src.stem
out.mkdir(parents=True,exist_ok=True)
models = root/'Models'
mode = sys.argv[2]
def save(name,data):
    (out/name).write_text(json.dumps(data,indent=1),encoding='utf8')
if mode == 'prepare':
    key = [str(src),src.stat().st_size,src.stat().st_mtime_ns]
    meta = out/'source.json'
    if meta.exists() and json.loads(meta.read_text()) != key:
        sys.exit('Source changed. Rename the recording or archive the existing edit directory first.')
    save('source.json',key)
    if not (out/'ready').exists():
        sp.run(['ffmpeg','-v','error','-y','-i',str(src),'-vf','fps=2,scale=320:180','-an','-c:v','mjpeg','-q:v','4',str(out/'scan.avi'),'-vn','-ac','1','-ar','16000',str(out/'voice.wav')],check=True)
        (out/'ready').touch()
elif mode == 'speech':
    from faster_whisper import WhisperModel
    m = WhisperModel(str(models/'tiny.en'),device='cpu',compute_type='int8',cpu_threads=5)
    segments,_=m.transcribe(str(out/'voice.wav'),language='en',beam_size=1,vad_filter=True,condition_on_previous_text=False)
    rows=[]
    for s in segments:
        rows.append([round(s.start,2),round(s.end,2),s.text.strip()])
        if len(rows)%50==0: print(round(s.end),'seconds processed',flush=True)
    save('speech.json',rows)
    print(len(rows),rows[:2])
elif mode == 'ocr':
    import easyocr,cv2,torch
    torch.set_num_threads(3)
    reader=easyocr.Reader(['en'],gpu=False,model_storage_directory=str(models/'ocr'),verbose=False)
    video=cv2.VideoCapture(str(src))
    rows=[]
    for t in range(210,int(video.get(cv2.CAP_PROP_FRAME_COUNT)/video.get(cv2.CAP_PROP_FPS)),120):
        video.set(cv2.CAP_PROP_POS_MSEC,t*1000)
        ok,f=video.read()
        if ok:
            h,w=f.shape[:2]
            roi=f[:round(h*.028),round(w*.956):]
            img=cv2.resize(roi,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
            words=reader.readtext(img,allowlist='0123456789:',detail=0)
            rows.append([t,words])
    save('clock.json',rows)
    print(rows)
