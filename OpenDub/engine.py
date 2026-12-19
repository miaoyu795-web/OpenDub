"""Local, progressive English → Mandarin dubbing. Times are on the source clock."""
import os
import re
import sys
import json
import subprocess as sp
from pathlib import Path
from functools import cached_property
import wave

import numpy as np
import imageio_ffmpeg
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
MODELS = Path(os.environ.get('OPENDUB_MODELS','models'))
RATE = 44100
FF = imageio_ffmpeg.get_ffmpeg_exe()
CREATE = getattr(sp, "CREATE_NO_WINDOW", 0)
THREADS = min(5, max(1, (os.cpu_count() or 4)//2))


def ff(*args, data=None):
    cmd = [FF, '-hide_banner', '-nostdin', '-loglevel', 'error', '-y', *map(str,args)]
    result = sp.run(cmd, input=data, capture_output=True, creationflags=CREATE)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors='replace')[-500:] or '音视频处理失败')
    return result.stdout


def stamp(t):
    seconds, ms = divmod(round(1000*t), 1000)
    m, s = divmod(seconds,60)
    h, m = divmod(m,60)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def read_srt(s):
    def sec(a):
        h,m,x = a.replace(',','.').split(':')
        return int(h)*3600+int(m)*60+float(x)
    out = []
    for item in re.split(r'\n\s*\n',s.replace('\r','').strip()):
        match = re.search(r'(\d+:\d\d:\d\d[,.]\d+)\s*-->\s*(\d+:\d\d:\d\d[,.]\d+).*\n',item)
        if not match:
            continue
        a,b = map(sec,match.groups())
        lines = [re.sub(r'<[^>]+>','',x).strip() for x in item[match.end():].splitlines()]
        zh = ' '.join(x for x in lines if re.search('[一-鿿]',x))
        en = ' '.join(x for x in lines if not re.search('[一-鿿]',x))
        if not en or b <= a:
            continue
        if b-a>20 or len(en)>360 or len(zh)>180:
            raise ValueError('请将过长的字幕拆成 20 秒以内的短句')
        out.append(dict(a=a,b=b,en=en,zh=zh))
    if not out:
        raise ValueError('请使用 UTF-8 英文 SRT，也可另起一行放中文译文')
    return sorted(out,key=lambda x:x['a'])


def write_srt(path, rows):
    path.write_text('\n'.join(f"{i}\n{stamp(r['a'])} --> {stamp(r['b'])}\n{r['zh']}\n{r['en']}\n"
                      for i,r in enumerate(rows,1)), encoding='utf-8-sig')


def gpu_paths():
    # Keep Windows handles alive while CTranslate2 is loaded.
    handles=[]
    if sys.platform=='win32':
        for p in (Path(sys.prefix)/'Lib/site-packages/nvidia').glob('*/bin'):
            os.environ['PATH']=str(p)+os.pathsep+os.environ['PATH']
            handles.append(os.add_dll_directory(str(p)))
    return handles


DLLS=gpu_paths()


def new_asr(device):
    from faster_whisper import WhisperModel
    return WhisperModel(str(MODELS/'tiny'), device=device, local_files_only=True,
                        cpu_threads=THREADS, compute_type='float16' if device=='cuda' else 'int8')


def gpu_ok():
    if os.environ.get('OPENDUB_CPU'):
        return False
    try:
        # Isolate native library failures, including missing cuDNN components.
        return sp.run([sys.executable, str(Path(__file__).resolve()),'--probe'],
                      stdout=sp.DEVNULL,stderr=sp.DEVNULL,creationflags=CREATE,timeout=35).returncode==0
    except (OSError,sp.TimeoutExpired):
        return False


def match_delivery(y, ref, target):
    """Align duration without changing pitch, then follow broad source emphasis."""
    y=np.asarray(y,dtype=np.float32)
    if len(y)<100 or not np.isfinite(y).all() or np.max(abs(y))<1e-5:
        raise RuntimeError('该句未合成有效语音，请检查字幕或参考声音')
    idx=np.flatnonzero(abs(y)>np.max(abs(y))*.018)
    y=y[max(0,idx[0]-1100):idx[-1]+3000]
    factor=max(.80,len(y)/max(1,target))
    if abs(factor-1)>.035:
        filters=[]
        while factor>2:
            filters.append('atempo=2')
            factor/=2
        filters.append(f'atempo={factor:.6f}')
        raw=ff('-f','f32le','-ar',RATE,'-ac',1,'-i','pipe:0','-af',','.join(filters),
               '-f','f32le','pipe:1',data=y.astype('<f4').tobytes())
        if len(raw)>400:
            y=np.frombuffer(raw,dtype='<f4')
    y=y[:target].copy()
    rms=lambda x: float(np.sqrt(np.mean(np.square(x))+1e-10))
    curve=np.array([rms(x) for x in np.array_split(ref, max(2,min(16,len(ref)//9000)))])
    relative=np.clip(curve/(np.mean(curve)+1e-5),.5,1.6)
    envelope=np.interp(np.linspace(0,1,len(y)),np.linspace(0,1,len(relative)),relative)
    y*=.60+.40*envelope
    y*=min(.86/(max(abs(y))+.00001), np.clip(rms(ref)*1.05,.045,.16)/rms(y))
    n=min(len(y)//2,400)
    if n:
        ramp=np.linspace(0,1,n)
        y[:n]*=ramp
        y[-n:]*=ramp[::-1]
    return y


class Dubbing:
    def __init__(self):
        self.device='cpu'

    @cached_property
    def separator(self):
        import sherpa_onnx as s
        sep=MODELS/'sep'
        model=s.OfflineSourceSeparationSpleeterModelConfig(
            vocals=str(sep/'vocals.fp16.onnx'),accompaniment=str(sep/'accompaniment.fp16.onnx'))
        return s.OfflineSourceSeparation(s.OfflineSourceSeparationConfig(
            model=s.OfflineSourceSeparationModelConfig(spleeter=model,num_threads=THREADS)))

    @cached_property
    def asr(self):
        self.device='cuda' if gpu_ok() else 'cpu'
        return new_asr(self.device)

    @cached_property
    def translator(self):
        import ctranslate2
        import sentencepiece
        m=MODELS/'translate-en_zh-1_9'
        return (sentencepiece.SentencePieceProcessor(model_file=str(m/'sentencepiece.model')),
                ctranslate2.Translator(str(m/'model'), device='cpu', compute_type='int8',intra_threads=THREADS))

    def translate(self,text):
        tok,mt=self.translator
        ids=mt.translate_batch([tok.encode(text,out_type=str)],beam_size=4,max_decoding_length=160)[0]
        result=tok.decode(ids.hypotheses[0]).replace('▁',' ').strip()
        result=result.translate(str.maketrans(',!?','，！？'))
        if not result:
            raise ValueError('翻译结果为空，请检查台词')
        if result[-1] not in '。？！…':
            result+=('？' if text.endswith('?') else '！' if text.endswith('!') else '。')
        return result

    @cached_property
    def tts(self):
        import sherpa_onnx as s
        v=MODELS/'voice'
        cfg=s.OfflineTtsZipvoiceModelConfig(tokens=str(v/'tokens.txt'),
            encoder=str(v/'encoder.int8.onnx'),decoder=str(v/'decoder.int8.onnx'),
            lexicon=f"{v/'lexicon.txt'},{MODELS/'lexicon-en-us.txt'}",vocoder=str(MODELS/'vocos.onnx'))
        return s.OfflineTts(s.OfflineTtsConfig(model=s.OfflineTtsModelConfig(
            zipvoice=cfg,num_threads=THREADS)))

    def speak(self,ref,en,zh,limit):
        import sherpa_onnx as s
        config=s.GenerationConfig()
        config.reference_audio=resample_poly(ref,80,147).astype('float32')
        config.reference_sample_rate=24000
        config.reference_text=en
        config.num_steps=4
        config.extra={'min_char_in_sentence':'30'}
        result=self.tts.generate(zh,config)
        return match_delivery(resample_poly(np.array(result.samples),RATE,result.sample_rate),ref,limit)

    def recognize(self,speech):
        a=resample_poly(speech,160,441).astype('float32')
        def words():
            seq=self.asr.transcribe(a,language='en',beam_size=3,word_timestamps=True,
                  condition_on_previous_text=False,vad_filter=True,
                  vad_parameters=dict(min_silence_duration_ms=400,speech_pad_ms=180))[0]
            return [w for seg in seq for w in seg.words if w.end>w.start]
        try:
            tokens=words()
        except Exception:
            if self.device!='cuda':
                raise
            self.device='cpu'
            self.asr=new_asr('cpu')
            tokens=words()
        groups=[]
        for w in tokens:
            if (not groups or w.start-groups[-1][-1].end>.45 or w.end-groups[-1][0].start>8
                or (groups[-1][-1].word.endswith(('.','!','?')) and w.start-groups[-1][0].start>2.5)):
                groups.append([])
            groups[-1].append(w)
        return [dict(a=max(0,g[0].start-.04), b=g[-1].end+.10,
                     en=''.join(w.word for w in g).strip(),zh='') for g in groups]

    def block(self,x,offset,cues,report,bed):
        report('分离对白与环境声')
        stems=self.separator.process(RATE,np.ascontiguousarray(x.T)).stems
        def arr(stem):
            data=np.asarray(stem.data,dtype=np.float32).T
            return np.pad(data[:len(x)],((0,max(0,len(x)-len(data))),(0,0)))
        speech=arr(stems[0]).mean(axis=1)
        mix=arr(stems[1])*bed
        if cues is None:
            report('识别英语对白')
            rows=self.recognize(speech)
        else:
            rows=[dict(c,a=c['a']-offset,b=c['b']-offset) for c in cues
                  if 0<=c['a']-offset<len(x)/RATE]
        done=[]
        for i,row in enumerate(rows):
            a=max(0,round(row['a']*RATE))
            b=min(len(x),round(row['b']*RATE))
            if b-a<.15*RATE or not row['en']:
                continue
            ref=speech[a:b]
            if np.std(ref)<.001:
                ref=x[a:b].mean(axis=1)
            if np.std(ref)<.001:
                continue
            report(f'翻译与音色合成 · 第 {i+1}/{len(rows)} 句')
            row['zh']=row['zh'] or self.translate(row['en'])
            stop=len(x) if i+1==len(rows) else round(rows[i+1]['a']*RATE)
            limit=max(b-a,min(stop-a-800,b-a+round(.32*RATE)))
            y=self.speak(ref,row['en'],row['zh'],limit)
            mix[a:a+len(y)]+=y[:,None]
            done.append(dict(row,a=a/RATE+offset,b=max(b,a+len(y))/RATE+offset))
        return np.clip(mix,-.99,.99),done


def cut_point(raw,cues,pos):
    # Leave clean dialogue boundaries between progressive playback blocks.
    n=len(raw)
    if n<=RATE*12:
        return n
    if cues is not None:
        split=pos+RATE*9
        for c in cues:
            if round(c['a']*RATE)<split<round(c['b']*RATE):
                split=round(c['b']*RATE)
        return min(n,split-pos)
    candidates=range(8*RATE,11*RATE,RATE//20)
    return min(candidates,key=lambda i: np.mean(raw[i-4410:i+4410]**2))


def write_wav(path,pcm):
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,RATE,0,'NONE',''))
        w.writeframes(pcm)


def run(folder,engine,report,ready,authorized=False,bed=.85):
    if not authorized:
        raise PermissionError('需要先确认有权使用素材及其中的声音')
    folder=Path(folder)
    src=folder/'input.mp4'
    sub=folder/'source.srt'
    cues=read_srt(sub.read_text(encoding='utf-8-sig')) if sub.exists() else None
    report('读取本地音轨')
    # Stream decode to bounded windows. The encoder never needs the full movie in RAM.
    proc=sp.Popen([FF,'-v','error','-nostdin','-protocol_whitelist','file','-f','mov','-i',str(src),'-map','0:a:0','-af',
            'aresample=async=1:first_pts=0','-ar',str(RATE),'-ac','2','-f','f32le','pipe:1'],
            stdout=sp.PIPE,stderr=sp.DEVNULL,creationflags=CREATE)
    pos=0
    buf=b''
    rows=[]
    index=0
    try:
        with wave.open(str(folder/'mix.wav'),'wb') as out:
            out.setparams((2,2,RATE,0,'NONE',''))
            while True:
                size=(31 if cues else 13)*RATE*8
                buf+=proc.stdout.read(size-len(buf))
                if not buf:
                    break
                data=np.frombuffer(buf,'<f4').reshape(-1,2)
                n=cut_point(data,cues,pos)
                if n<1:
                    raise ValueError('字幕时间异常')
                if n<RATE//3:
                    mix,block_rows=data[:n], []
                else:
                    mix,block_rows=engine.block(data[:n],pos/RATE,cues,report,bed)
                pcm=(np.clip(mix,-1,1)*32767).astype('<i2').tobytes()
                out.writeframesraw(pcm)
                write_wav(folder/f'{index}.wav',pcm)
                rows.extend(block_rows)
                ready(index,pos/RATE,(pos+n)/RATE,block_rows,engine.device.upper() if cues is None else 'SRT')
                pos+=n
                buf=buf[8*n:]
                index+=1
        if proc.wait()!=0 or not pos:
            raise ValueError('未能读取音轨，请选有声音的 MP4 文件')
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.stdout.close()
        proc.wait()
    if not rows:
        raise ValueError('没有检测到英文对白。请检查文件，或添加英文 SRT 后重试。')
    report('导出配音视频与双语字幕')
    write_srt(folder/'OpenDub.srt',rows)
    ff('-protocol_whitelist','file','-f','mov','-i',src,'-i',folder/'mix.wav','-map','0:v:0','-map','1:a:0','-map_metadata','-1',
       '-metadata','comment=AI synthesized Mandarin dub | OpenDub','-c:v','copy','-c:a','aac',
       '-b:a','192k','-movflags','+faststart',folder/'OpenDub.mp4')
    return rows


if __name__=='__main__' and sys.argv[1:]==['--probe']:
    import ctranslate2
    if ctranslate2.get_cuda_device_count()==0:
        sys.exit(1)
    asr=new_asr('cuda')
    list(asr.transcribe(np.zeros(16000,np.float32),language='en',beam_size=1)[0])
