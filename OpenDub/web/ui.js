'use strict';
const $=id=>document.getElementById(id), v=$('vid'), msg=$('message');
const time=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(Math.floor(t%60)).padStart(2,'0');
let file,sub,job='',busy=false,mode=false,ctx,chunks=[],rows=[],waiting=false,active=-1,auto=false;
const cache=new Map(), voices=new Map();
let gain=1, voiceBus, mixBus, drag, exporting=false;
const dial=$('dial');
function volume(x){
  if(exporting)return;
  gain=Math.min(2,Math.max(0,Math.round(x*100)/100));
  dial.style.setProperty('--arc',gain*135+'deg');
  dial.setAttribute('aria-valuenow',gain);
  dial.setAttribute('aria-valuetext',gain+' 倍');
  $('multiple').textContent=gain.toFixed(2)+'×';
  if(voiceBus)voiceBus.gain.setTargetAtTime(gain,ctx.currentTime,.008);
}
volume(1);
dial.onpointerdown=e=>{
  dial.setPointerCapture(e.pointerId);
  drag={x:e.clientX,y:e.clientY,gain};
};
dial.onpointermove=e=>{
  if(drag)volume(drag.gain+(drag.y-e.clientY+e.clientX-drag.x)/120);
};
dial.onlostpointercapture=dial.onpointercancel=dial.onpointerup=()=>{drag=null};
dial.addEventListener('wheel',e=>{e.preventDefault();volume(gain-Math.sign(e.deltaY)*.05)},{passive:false});
dial.ondblclick=$('unity').onclick=()=>volume(1);
dial.onkeydown=e=>{
  const values={Home:0,End:2,ArrowLeft:gain-.05,ArrowDown:gain-.05,ArrowRight:gain+.05,ArrowUp:gain+.05};
  if(e.key in values){e.preventDefault();volume(values[e.key])}
};
function setupMix(){
  if(voiceBus)return;
  voiceBus=ctx.createGain();voiceBus.gain.value=gain;
  mixBus=ctx.createGain();mixBus.gain.value=.25;
  voiceBus.connect(mixBus);
  const limiter=ctx.createWaveShaper();
  limiter.curve=Float32Array.from({length:32769},(_,i)=>{
    const x=(i-16384)/4096;
    return Math.abs(x)<=.8?x:Math.sign(x)*(.8+.18*Math.tanh((Math.abs(x)-.8)/.18));
  });
  mixBus.connect(limiter).connect(ctx.destination);
}
for(let i=0;i<41;i++){
  const bar=document.createElement('i'), x=Math.abs(i-20);
  bar.style.height=(6+(1-x/21)*(53+29*Math.cos(i*1.9)))+'px';
  bar.style.opacity=1-x/24; $('wave').append(bar);
}
let configured=false;
$('translation').onchange=()=>{$('sceneBox').hidden=$('translation').value!=='context'};
fetch('features').then(r=>r.json()).then(f=>{
  $('voice').options[0].disabled=!f.speaker;
  $('translation').options[0].disabled=!f.context;
  if(!f.speaker)$('voice').value='original';
  if(!f.context)$('translation').value='fast';
  if(!f.speaker||!f.context)$('tip').textContent='增强模型未装齐。运行 Enhance.cmd 后重启即可启用。';
  $('translation').onchange();configured=true;enable();
}).catch(()=>{msg.textContent='无法读取模型配置，请重启配音台'});
function enable(){
  $('run').disabled=exporting||!busy&&(!configured||!file||!$('consent').checked||!v.duration);
  $('run').classList.toggle('busy',busy);
  $('run').textContent=busy?'停止处理':'生成中文配音';
  for(const id of ['open','demo','bed','voice','translation','scene','consent','loadSrt','clearSrt'])$(id).disabled=busy;
}
function silence(){
  voices.forEach(s=>s.stop()); voices.clear();
}
function switchMode(on){
  mode=on; v.muted=on; silence();
  $('original').classList.toggle('on',!on); $('dub').classList.toggle('on',on);
  if(!on&&waiting){waiting=false;v.play()}
}
function reset(){
  waiting=auto=false; v.pause(); switchMode(false); job=''; cache.clear();
  chunks=[];rows=[];active=-1;
  $('progress').style.width='0'; $('downloads').hidden=true; $('dub').disabled=true;
  $('lines').textContent=''; $('caption').textContent=''; $('count').textContent='0'; $('device').textContent='';
}
function load(f){
  if(busy||exporting||!f)return;
  if(f.size>6*1024**3||!f.name.toLowerCase().endsWith('.mp4')){msg.textContent='请选择 6 GB 以内的 MP4';return}
  reset(); $('scene').value=''; $('clearSrt').click(); $('consent').checked=false;
  if(v.src.startsWith('blob:')) URL.revokeObjectURL(v.src);
  file=f;v.src=URL.createObjectURL(f); $('empty').hidden=true; $('name').textContent=f.name;
  $('play').disabled=$('seek').disabled=true; msg.textContent='正在读取视频';enable();
}
v.onloadedmetadata=()=>{
  $('total').textContent=time(v.duration);$('seek').max=v.duration;
  $('play').disabled=$('seek').disabled=false;
  msg.textContent='可预览原声';enable();
};
v.onerror=()=>{msg.textContent='无法播放，请使用 H.264 格式 MP4';file=null;enable()};
$('open').onclick=()=>$('file').click();
$('file').onchange=e=>{load(e.target.files[0]);e.target.value=''};
$('demo').onclick=async()=>{const f=await fetch('Rain.mp4');load(new File([await f.blob()],'Rain.mp4',{type:'video/mp4'}))};
document.ondragover=e=>e.preventDefault();
document.ondrop=e=>{e.preventDefault();load(e.dataTransfer.files[0])};
$('loadSrt').onclick=()=>$('srt').click();
$('srt').onchange=e=>{
  if(!e.target.files.length)return;
  sub=e.target.files[0];$('loadSrt').textContent=sub.name;$('clearSrt').hidden=false;
};
$('clearSrt').onclick=()=>{sub=null;$('srt').value='';$('loadSrt').textContent='＋ 英文字幕（可选）';$('clearSrt').hidden=true};
$('bed').oninput=()=>$('percent').textContent=$('bed').value+'%';
$('consent').onchange=enable;
$('original').onclick=()=>{auto=false;switchMode(false)};
$('dub').onclick=()=>{ctx.resume();switchMode(true)};
function play(){
  if(!file)return;
  if(ctx)ctx.resume();
  auto=false;
  if(waiting){waiting=false;return}
  if(v.paused){v.play().catch(()=>msg.textContent='请点击播放')}else v.pause();
}
$('play').onclick=v.onclick=play;
v.onpause=v.onseeking=v.onwaiting=silence;
$('seek').oninput=()=>{v.currentTime=+$('seek').value;silence()};
function buffer(c){
  if(!c||cache.has(c.id))return;
  const key=job;
  cache.set(c.id,null);
  fetch(key+'/'+c.id+'.pcm').then(r=>{if(!r.ok)throw Error();return r.arrayBuffer()})
    .then(b=>{
      if(key!==job)return;
      const data=new Float32Array(b), n=data.length/3;
      const bed=ctx.createBuffer(2,n,44100),dub=ctx.createBuffer(1,n,44100);
      bed.copyToChannel(data.subarray(0,n),0);bed.copyToChannel(data.subarray(n,2*n),1);
      dub.copyToChannel(data.subarray(2*n),0);
      cache.set(c.id,[bed,dub]);
    })
    .catch(()=>{if(key===job){switchMode(false);cache.delete(c.id);msg.textContent='音轨读取失败，请切换中文重试'}});
}
function sync(){
  const t=v.currentTime;
  if(mode&&!v.ended){
    const i=chunks.findIndex(c=>c.a<=t&&t<c.b);
    if(i>=0){
      for(const n of cache.keys())if(Math.abs(n-i)>2)cache.delete(n);
      for(const n of voices.keys())if(n<i-1||n>i+1){voices.get(n).stop();voices.delete(n)}
      buffer(chunks[i]);buffer(chunks[i+1]);
    }
    if(i<0||!cache.get(i)){
      if(!v.paused&&(busy||i>=0)){waiting=true;v.pause()}
    }else{
      if(waiting){waiting=false;v.play().catch(()=>msg.textContent='点击播放继续')}
      if(!v.paused&&!v.seeking&&v.readyState>=3){
        for(const j of [i,i+1]){
          const c=chunks[j],b=cache.get(j);
          if(!b||voices.has(j)||c.a>t+.5)continue;
          const when=ctx.currentTime+Math.max(0,c.a-t);
          const pair=b.map((track,k)=>{
            const node=ctx.createBufferSource();node.buffer=track;node.connect(k?voiceBus:mixBus);
            node.start(when,Math.max(0,t-c.a));return node;
          });
          voices.set(j,{stop:()=>pair.forEach(n=>n.stop())});
        }
      }
    }
  }
  $('now').textContent=time(t);$('seek').value=t;$('play').textContent=waiting?'…':v.paused?'▶':'Ⅱ';
  let index=rows.findIndex(r=>r.a<=t&&r.b>t);
  if(active!==index){
    $('lines').children[active]?.classList.remove('active');
    $('lines').children[index]?.classList.add('active');
    active=index;$('caption').textContent=rows[index]?.zh||'';
  }
  requestAnimationFrame(sync);
}
sync();
function addRow(row){
  rows.push(row);
  const button=document.createElement('button');
  for(const [tag,txt] of [['time',time(row.a)+(row.speaker?' · '+row.speaker:'')],['strong',row.zh],['span',(row.fallback?'[快速翻译] ':'')+row.en]]){
    const el=document.createElement(tag);el.textContent=txt;button.append(el);
  }
  button.onclick=()=>{ctx.resume();switchMode(true);v.currentTime=row.a;v.play()};
  $('lines').append(button);$('count').textContent=rows.length;
}
const headers={'X-OpenDub':'1'};
$('run').onclick=async()=>{
  if(busy){await fetch('stop',{method:'POST',headers});return}
  reset(); v.currentTime=0;
  ctx??=new AudioContext();setupMix();ctx.resume();busy=auto=true;enable();msg.textContent='准备本地音轨…';
  try{
    const data=await fetch('start',{method:'POST',headers:{...headers,'X-Srt':sub?.size||0,
        'X-Gain':gain,'X-Voice':$('voice').value,'X-Translation':$('translation').value,
        'X-Scene':encodeURIComponent($('scene').value),'X-Consent':$('consent').checked?'yes':'no','X-Bed':$('bed').value/100},
        body:new Blob(sub?[sub,file]:[file])}).then(r=>r.json());
    if(!data.job)throw Error(data.error||'无法创建任务');
    job=data.job;
    while(busy){
      const state=await fetch('state').then(r=>r.json());
      if(job!==state.job)throw Error('另一窗口已开始新任务');
      msg.textContent=state.message;
      for(const c of state.chunks.slice(chunks.length)){
        chunks.push(c);c.rows.forEach(addRow);
        $('progress').style.width=Math.min(100,c.b/v.duration*100)+'%';
        $('device').textContent=state.device==='SRT'?'使用字幕':'英语识别 · '+state.device;
        $('dub').disabled=false;
        if(auto&&c.id===0){switchMode(true);auto=false;waiting=true}
      }
      if(state.phase!=='working'){
        if(state.phase==='done'){
          for(const [id,f] of [['mp4','OpenDub.mp4'],['wav','mix.wav'],['subtitle','OpenDub.srt']])$(id).href=job+'/'+f;
          $('downloads').hidden=false;
        }else{waiting=false;v.pause();switchMode(false)}
        break;
      }
      await new Promise(r=>setTimeout(r,380));
    }
  }catch(e){msg.textContent=e.message;waiting=false;v.pause();switchMode(false)}
  finally{busy=false;enable()}
};

for(const id of ['wav','mp4'])$(id).onclick=async e=>{
  e.preventDefault();
  if(exporting||busy)return;
  exporting=true;enable();
  msg.textContent='正在导出 · '+gain.toFixed(2)+'×';
  try{
    const result=await fetch('remix',{method:'POST',headers:{...headers,'X-Job':job,'X-Gain':gain}}).then(r=>r.json());
    if(result.gain!==gain)throw Error(result.error||'导出失败');
    const link=document.createElement('a');
    link.href=$(id).href;link.download='';link.click();
    msg.textContent='已准备下载 · '+gain.toFixed(2)+'×';
  }catch(error){msg.textContent=error.message}
  finally{exporting=false;enable()}
};
