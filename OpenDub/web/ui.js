'use strict';
const $=id=>document.getElementById(id), v=$('vid'), msg=$('message');
const time=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(Math.floor(t%60)).padStart(2,'0');
let file,sub,job='',busy=false,mode=false,ctx,chunks=[],rows=[],waiting=false,active=-1,auto=false;
const cache=new Map(), voices=new Map();
for(let i=0;i<41;i++){
  const bar=document.createElement('i'), x=Math.abs(i-20);
  bar.style.height=(6+(1-x/21)*(53+29*Math.cos(i*1.9)))+'px';
  bar.style.opacity=1-x/24; $('wave').append(bar);
}
function enable(){
  $('run').disabled=!busy&&(!file||!$('consent').checked||!v.duration);
  $('run').classList.toggle('busy',busy);
  $('run').textContent=busy?'停止处理':'生成中文配音';
  for(const id of ['open','demo','bed','consent','loadSrt','clearSrt'])$(id).disabled=busy;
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
  if(busy||!f)return;
  if(f.size>6*1024**3||!f.name.toLowerCase().endsWith('.mp4')){msg.textContent='请选择 6 GB 以内的 MP4';return}
  reset(); $('clearSrt').click(); $('consent').checked=false;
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
  fetch(key+'/'+c.id+'.wav').then(r=>{if(!r.ok)throw Error();return r.arrayBuffer()})
    .then(b=>ctx.decodeAudioData(b)).then(b=>{if(key===job)cache.set(c.id,b)})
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
          const node=ctx.createBufferSource();node.buffer=b;node.connect(ctx.destination);
          node.start(ctx.currentTime+Math.max(0,c.a-t),Math.max(0,t-c.a));voices.set(j,node);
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
  for(const [tag,txt] of [['time',time(row.a)],['strong',row.zh],['span',row.en]]){
    const el=document.createElement(tag);el.textContent=txt;button.append(el);
  }
  button.onclick=()=>{ctx.resume();switchMode(true);v.currentTime=row.a;v.play()};
  $('lines').append(button);$('count').textContent=rows.length;
}
const headers={'X-OpenDub':'1'};
$('run').onclick=async()=>{
  if(busy){await fetch('stop',{method:'POST',headers});return}
  reset(); v.currentTime=0;
  ctx??=new AudioContext();ctx.resume();busy=auto=true;enable();msg.textContent='准备本地音轨…';
  try{
    const data=await fetch('start',{method:'POST',headers:{...headers,'X-Srt':sub?.size||0,
        'X-Consent':$('consent').checked?'yes':'no','X-Bed':$('bed').value/100},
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
