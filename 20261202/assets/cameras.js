'use strict';
(() => {
  const clips = FEData['film-data'].clips;
  const $ = id => document.getElementById(id);
  const cams = ['led','ball'];
  const loads = new Map();
  window.FEFramePacks = Object.create(null);
  let selected = 0, frames = null, frame = 0, playing = false, clock = 0, anchor = 0, raf = 0, rate = 1, generation = 0;

  function loadPart(key) {
    if (!loads.has(key)) {
      const promise = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = 'media/' + key + '.js';
        script.onload = () => {
          script.remove();
          const pack = window.FEFramePacks[key];
          if (pack) resolve(pack);
          else { loads.delete(key); reject(new Error(key)); }
        };
        script.onerror = () => { script.remove(); loads.delete(key); reject(new Error(key)); };
        document.head.append(script);
      });
      loads.set(key,promise);
    }
    return loads.get(key);
  }
  function lockControls(locked) {
    for(const id of ['film-play','film-prev','film-next','film-range','clip-led','clip-ball']) $(id).disabled=locked;
  }
  function stop() {
    playing=false; cancelAnimationFrame(raf); $('film-play').textContent='播放';
    $('film-play').setAttribute('aria-pressed','false');
  }
  function draw(idx) {
    if (!frames) return;
    const clip=clips[selected];
    frame=Math.max(0,Math.min(frames.led.length-1,idx));
    for (const cam of cams) {
      const img=$('orig-'+cam);
      img.src='data:image/jpeg;base64,'+frames[cam][frame];
      img.dataset.frame=String(clip.cameras[cam].indexes[frame]);
    }
    const t=clip.start+frame/clip.fps;
    $('film-range').value=String(frame);
    $('film-clock').textContent=t.toFixed(2)+' s ／ '+clip.end.toFixed(2)+' s';
    $('film-readout').textContent='前進 '+clip.vf[frame].toFixed(2)+' mm/s　·　轉向 '+(clip.yaw[frame]>0?'+':'')+clip.yaw[frame].toFixed(1)+' °/s'+(clip.key==='pause'&&t>=15&&t<=20?'　·　15–20 秒對照時段':'');
  }
  function step(now) {
    if(!playing || !frames)return;
    const i=anchor+Math.floor((now-clock)*clips[selected].fps*rate/1000);
    if(i>=frames.led.length){draw(frames.led.length-1);stop();return;}
    if(i!==frame) draw(i);
    raf=requestAnimationFrame(step);
  }
  function play() {
    if(!frames)return;
    if(playing){stop();return;}
    if(frame===frames.led.length-1) draw(0);
    playing=true; anchor=frame; clock=performance.now();
    $('film-play').textContent='暫停'; $('film-play').setAttribute('aria-pressed','true');
    raf=requestAnimationFrame(step);
  }
  async function choose(index) {
    stop(); selected=index; frames=null;
    const clip=clips[index], turn=++generation;
    lockControls(true);
    for(const cam of cams) {const im=$('orig-'+cam);im.removeAttribute('src');delete im.dataset.frame;}
    $('film-readout').textContent='載入雙鏡頭畫格…';$('film-clock').textContent='';
    $('film-range').setAttribute('aria-label','trial '+clip.trial+' 片段進度');
    document.querySelectorAll('[data-scene]').forEach((b,i)=>b.setAttribute('aria-pressed',String(index===i)));
    document.querySelectorAll('[data-caption]').forEach((el,i)=>el.hidden=index!==i);
    try {
      const streams=await Promise.all(cams.map(async cam => {
        const pieces=await Promise.all(clip.cameras[cam].parts.map(loadPart));
        const data=pieces.flat();
        if(data.length!==clip.cameras[cam].indexes.length)throw new Error(cam);
        return data;
      }));
      if(turn!==generation)return;
      frames={led:streams[0],ball:streams[1]};
      $('film-range').max=String(frames.led.length-1);
      draw(0);lockControls(false);
    } catch {
      if(turn===generation)$('film-readout').textContent='畫格載入失敗。請確認 media 資料夾完整，再點選片段重試。';
    }
  }
  function saveClip(cam) {
    if(!frames)return;
    const clip=clips[selected], cfg=clip.cameras[cam];
    const jpeg=frames[cam].map(b=>Uint8Array.from(atob(b),s=>s.charCodeAt(0)));
    // AVI headers refer to the original JPEG payloads. Container construction never decodes a pixel.
    const ascii=s=>Uint8Array.from(s,x=>x.charCodeAt(0));
    const u32=n=>{let a=new Uint8Array(4);new DataView(a.buffer).setUint32(0,n,true);return a;};
    function concat(arrays){
      const result=new Uint8Array(arrays.reduce((n,a)=>n+a.length,0));let at=0;
      for(const a of arrays){result.set(a,at);at+=a.length;}return result;
    }
    function chunk(id,body){return concat([ascii(id),u32(body.length),body,new Uint8Array(body.length%2)]);}
    function list(type,children){return chunk('LIST',concat([ascii(type),...children]));}
    const maxSize=Math.max(...jpeg.map(a=>a.length)), n=jpeg.length;
    const avih=new Uint8Array(56), main=new DataView(avih.buffer);
    [Math.round(1e6/clip.fps),maxSize*clip.fps,0,16,n,0,1,maxSize,cfg.w,cfg.h].forEach((v,i)=>main.setUint32(4*i,v,true));
    const strh=new Uint8Array(56), stream=new DataView(strh.buffer);
    strh.set(ascii('vidsMJPG'));stream.setUint32(20,1,true);stream.setUint32(24,clip.fps,true);
    stream.setUint32(32,n,true);stream.setUint32(36,maxSize,true);stream.setUint32(40,0xffffffff,true);
    stream.setInt16(52,cfg.w,true);stream.setInt16(54,cfg.h,true);
    const strf=new Uint8Array(40), bitmap=new DataView(strf.buffer);
    bitmap.setUint32(0,40,true);bitmap.setInt32(4,cfg.w,true);bitmap.setInt32(8,cfg.h,true);
    bitmap.setUint16(12,1,true);bitmap.setUint16(14,24,true);strf.set(ascii('MJPG'),16);
    bitmap.setUint32(20,cfg.w*cfg.h*3,true);
    const header=list('hdrl',[chunk('avih',avih),list('strl',[chunk('strh',strh),chunk('strf',strf)])]);
    const index=new Uint8Array(n*16), dv=new DataView(index.buffer);
    let offset=4;
    const video=jpeg.map((a,i)=>{
      index.set(ascii('00dc'),i*16);dv.setUint32(i*16+4,16,true);dv.setUint32(i*16+8,offset,true);dv.setUint32(i*16+12,a.length,true);
      const packet=chunk('00dc',a);offset+=packet.length;return packet;
    });
    const mv=list('movi',video), ix=chunk('idx1',index);
    const out=new Blob([ascii('RIFF'),u32(4+header.length+mv.length+ix.length),ascii('AVI '),header,mv,ix],{type:'video/x-msvideo'});
    const link=document.createElement('a'),url=URL.createObjectURL(out);
    link.href=url;link.download='B01_trial'+String(clip.trial).padStart(2,'0')+'_'+clip.key+'_'+cam+'.avi';
    document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
  }
  document.querySelectorAll('[data-scene]').forEach((b,i)=>b.addEventListener('click',()=>choose(i)));
  $('film-play').addEventListener('click',play);
  $('film-range').addEventListener('input',e=>{stop();draw(Number(e.target.value));});
  $('film-prev').addEventListener('click',()=>{stop();draw(frame-1);});$('film-next').addEventListener('click',()=>{stop();draw(frame+1);});
  $('film-rate').addEventListener('change',e=>{anchor=frame;clock=performance.now();rate=Number(e.target.value);});
  for(const cam of cams)$('clip-'+cam).addEventListener('click',()=>saveClip(cam));
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  lockControls(true);
  if('IntersectionObserver' in window){
    const observe=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){observe.disconnect();if(!generation)choose(0);}},{rootMargin:'450px'});
    observe.observe($('movies'));
  } else choose(0);
})();
