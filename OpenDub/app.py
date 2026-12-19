"""Single-user loopback interface. No remote APIs or hosted scripts."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import os
import secrets
import tempfile
import shutil
import threading
import traceback
import webbrowser
from urllib.parse import unquote
import engine

ROOT=Path(__file__).resolve().parent
KEY=secrets.token_urlsafe(24)
lock=threading.RLock()
state={'phase':'idle','chunks':[]}
worker=None
cancel=threading.Event()
session=None
origin=''


def execute(folder,bed,consent,voice,translation,scene,gain):
    global worker
    def report(text):
        if cancel.is_set(): raise InterruptedError()
        with lock: state['message']=text
    def ready(i,a,b,rows,device):
        with lock:
            state['chunks'].append({'id':i,'a':a,'b':b,'rows':rows})
            state['device']=device
    try:
        if worker is None: worker=engine.Dubbing()
        engine.run(folder,worker,report,ready,consent,bed,voice,translation,scene,gain)
        report('配音完成')
        with lock: state.update(phase='done')
    except InterruptedError:
        with lock: state.update(phase='stopped',message='任务已停止')
    except Exception as exc:
        traceback.print_exc()
        with lock: state.update(phase='error',message=str(exc)[:500] or '处理失败，请查看启动窗口')


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def send(self,body,mime='application/json',code=200,filename=None):
        if isinstance(body,dict):
            body=json.dumps(body,ensure_ascii=False).encode()
        isfile=isinstance(body,Path)
        length=body.stat().st_size if isfile else len(body)
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        if filename: self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
        self.send_header('Content-Length',str(length))
        self.end_headers()
        if isfile:
            with body.open('rb') as f: shutil.copyfileobj(f,self.wfile)
        else: self.wfile.write(body)

    def route(self):
        if self.headers.get('Host')!=origin.split('//')[1]: return ''
        if self.headers.get('Origin',origin)!=origin: return ''
        path=urlsplit(self.path).path
        return path[len(KEY)+2:] if path.startswith('/'+KEY+'/') else ''

    def do_GET(self):
        path=self.route()
        if path in ('index.html','ui.js','style.css','Rain.mp4'):
            mime={'index.html':'text/html; charset=utf-8','ui.js':'text/javascript; charset=utf-8',
                  'style.css':'text/css','Rain.mp4':'video/mp4'}[path]
            return self.send(ROOT/('examples' if path=='Rain.mp4' else 'web')/path,mime)
        with lock:
            data=state.copy()
            data['chunks']=list(data['chunks'])
        if path=='features':
            return self.send(dict(speaker=(engine.MODELS/'speaker.onnx').is_file(),
                                  context=engine.context_ready()))
        if path=='state':
            return self.send(data)
        if data.get('job') and path.startswith(data['job']+'/'):
            name=path.split('/',1)[1]
            file=session/data['job']/name
            if re.fullmatch(r'[0-9]{1,7}\.pcm',name) and file.is_file():
                return self.send(file,'application/octet-stream')
            if data['phase']=='done' and name in ('OpenDub.mp4','OpenDub.srt','mix.wav'):
                return self.send(file,'application/octet-stream',filename=name)
        self.send({},code=404)

    def do_POST(self):
        path=self.route()
        if self.headers.get('X-OpenDub')!='1' or path not in ('start','stop','remix'):
            return self.send({},code=403)
        if path=='stop':
            cancel.set()
            return self.send({})
        try:
            gain=float(self.headers.get('X-Gain','1'))
            if not 0<=gain<=2: raise ValueError()
        except ValueError:
            return self.send({'error':'人声音量范围为 0 到 2 倍'},code=400)
        if path=='remix':
            with lock:
                if state['phase']!='done' or state['job']!=self.headers.get('X-Job'):
                    return self.send({'error':'任务已更换或未完成'},code=409)
                if state.get('gain')!=gain:
                    state['gain']=None
                    try:
                        engine.remix(session/state['job'],len(state['chunks']),gain)
                    except Exception:
                        traceback.print_exc()
                        return self.send({'error':'混音失败，请检查磁盘空间后重试'},code=500)
                    state['gain']=gain
            return self.send({'gain':gain})
        consent=self.headers.get('X-Consent')=='yes'
        if not consent: return self.send({'error':'请确认素材和声音使用权限'},code=403)
        try:
            voice=self.headers.get('X-Voice','auto')
            translation=self.headers.get('X-Translation','context')
            scene=unquote(self.headers.get('X-Scene',''))[:400]
            if voice not in ('auto','single','original') or translation not in ('fast','context'):
                raise ValueError('未知配音设置')
            length=int(self.headers.get('Content-Length','0'))
            subs=int(self.headers.get('X-Srt','0'))
            bed=float(self.headers.get('X-Bed','.85'))
            if not (0<=subs<=2**21 and subs<length<=6*1024**3 and 0<=bed<=1.25):
                raise ValueError('请选择 6 GB 以内的 MP4，字幕不超过 2 MB')
        except ValueError as exc:
            return self.send({'error':str(exc)},code=400)
        job=secrets.token_hex(6)
        with lock:
            if state['phase']=='working':return self.send({'error':'已有任务正在运行'},code=409)
            prev=state.get('job')
            cancel.clear()
            state.clear()
            state.update(phase='working',message='复制到本机临时目录',chunks=[],job=job,gain=gain)
        try:
            if prev: shutil.rmtree(session/prev,ignore_errors=True)
            folder=session/job
            folder.mkdir()
            if subs:(folder/'source.srt').write_bytes(self.rfile.read(subs))
            left=length-subs
            with (folder/'input.mp4').open('wb') as dest:
                while left:
                    block=self.rfile.read(min(left,1024*1024))
                    if not block: raise ValueError('文件读取中断')
                    dest.write(block)
                    left-=len(block)
            threading.Thread(target=execute,args=(folder,bed,consent,voice,translation,scene,gain),daemon=True).start()
            return self.send({'job':job})
        except Exception as exc:
            with lock: state.update(phase='error',message=str(exc))
            self.send({'error':str(exc)},code=400)


if __name__=='__main__':
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory(prefix='OpenDub-',ignore_cleanup_errors=True) as tmp:
        session=Path(tmp)
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            origin=f'http://127.0.0.1:{server.server_port}'
            url=origin+'/'+KEY+'/index.html'
            print('OpenDub 本机地址',url,'\n请保留此窗口。按 Ctrl+C 退出。',flush=True)
            if not os.environ.get('OPENDUB_NO_BROWSER'):webbrowser.open(url)
            try: server.serve_forever()
            except KeyboardInterrupt: cancel.set()
