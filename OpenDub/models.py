"""Install only the required data files from SHA-256 pinned downloads."""
from pathlib import Path
import hashlib
import shutil
import tarfile
import zipfile
import urllib.request
import time
import sys

BASE='https://github.com/k2-fsa/sherpa-onnx/releases/download/'
ASR='https://huggingface.co/Systran/faster-whisper-tiny.en/resolve/main/'
FILES={
'tiny/config.json':(ASR+'config.json','14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5'),
'tiny/model.bin':(ASR+'model.bin','1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a'),
'tiny/tokenizer.json':(ASR+'tokenizer.json','929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df'),
'tiny/vocabulary.txt':(ASR+'vocabulary.txt','ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf'),
'tr.zip':('https://argos-net.com/v1/translate-en_zh-1_9.argosmodel','433e7c4f034d87fbe2353161e05f18646d7999452f801a4e1f0378522b9850ab'),
'sep.tar.bz2':(BASE+'source-separation-models/sherpa-onnx-spleeter-2stems-fp16.tar.bz2','d54561979bd2e08a51e7dbd99ac36bb47564e089eefd403636dbca93e811bba2'),
'zip.tar.bz2':(BASE+'tts-models/sherpa-onnx-zipvoice-distill-int8-zh-en-emilia.tar.bz2','77219c8b40f4ee8d73a7f902305ff6c1128ef9b54461c41b4ca6ed890b6c2803'),
'vocos.onnx':(BASE+'vocoder-models/vocos_24khz.onnx','bcb3b970e384161c4d634f0bb9e999ff1c471b34c9bc0b1049a5014065ed3cc0'),
'lexicon-en-us.txt':(BASE+'tts-models/lexicon-en-us.txt','8b67ae549a465eee78f92ecb74644ad90c3c58ce65f19c68baf85878a10ef73a')
}
MAPPING={
'tr.zip':('translate-en_zh-1_9','translate-en_zh-1_9',['model/model.bin','model/shared_vocabulary.json','model/config.json','sentencepiece.model','README.md','metadata.json']),
'sep.tar.bz2':('sherpa-onnx-spleeter-2stems-fp16','sep',['vocals.fp16.onnx','accompaniment.fp16.onnx']),
'zip.tar.bz2':('sherpa-onnx-zipvoice-distill-int8-zh-en-emilia','voice',['encoder.int8.onnx','decoder.int8.onnx','tokens.txt','lexicon.txt'])
}

def valid(file,digest):
    if not file.is_file(): return False
    with file.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()==digest


def download(dest,url,digest,offline=False):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if valid(dest,digest): return
    if offline:
        raise SystemExit(f'本地模型缺失或损坏：{dest}。请联网运行 OpenDub 中的 Start.cmd 修复。')
    part=dest.with_suffix('.part')
    for attempt in range(3):
        try:
            print('获取模型',dest.name,url,flush=True)
            request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 OpenDub/0.1'})
            with urllib.request.urlopen(request,timeout=90) as src, part.open('wb') as f:
                shutil.copyfileobj(src,f,1024*256)
            if not valid(part,digest): raise ValueError('文件校验失败 '+dest.name)
            part.replace(dest)
            return
        except Exception as exc:
            print(exc)
            if attempt==2: raise
            time.sleep(3)


def install(root=Path('models'),offline=False):
    for name,(url,sha) in FILES.items():
        file=root/name
        download(file,url,sha,offline)
        if name not in MAPPING: continue
        orig,folder,items=MAPPING[name]
        flag=root/folder/'.version'
        if flag.exists() and flag.read_text()==sha and all((root/folder/p).is_file() for p in items):
            continue
        print('解压模型',folder,flush=True)
        with (zipfile.ZipFile(file) if name.endswith('zip') else tarfile.open(file)) as ar:
            members=ar.namelist() if isinstance(ar,zipfile.ZipFile) else ar.getnames()
            for rel in items:
                item=next(i for i in members if i.removeprefix('./')==orig+'/'+rel)
                dest=root/folder/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                with (ar.open(item) if isinstance(ar,zipfile.ZipFile) else ar.extractfile(item)) as src, dest.open('wb') as out:
                    shutil.copyfileobj(src,out)
        flag.write_text(sha)

def enhance(root=Path('models')):
    download(root/'speaker.onnx',BASE+'speaker-recongition-models/3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx',
             '98daf9bcf1c8abf3db374fec4c27a5eda7c58705bb3f180d057b085a72a88bb5')
    download(root/'llama.zip','https://github.com/ggml-org/llama.cpp/releases/download/b13504/llama-b13504-bin-win-vulkan-x64.zip',
             'f3901a2d52d93a5f22b30925da3c676938cd695b7c7534fba349d97ea161a608')
    with zipfile.ZipFile(root/'llama.zip') as z:
        for name in z.namelist():
            if name.endswith('.dll') or name=='llama-completion.exe' or name.startswith('LICENSE'):
                z.extract(name,root/'llama')
    download(root/'qwen.gguf','https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen3-4B-Instruct-2507-Q4_K_M.gguf?download=true',
             '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')


if __name__=='__main__':
    install(offline='--offline' in sys.argv)
    if '--enhance' in sys.argv and '--offline' not in sys.argv:
        enhance()
