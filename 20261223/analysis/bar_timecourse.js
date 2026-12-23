(()=>{
"use strict";
const records=JSON.parse(document.getElementById('tp-data').textContent);
const pi=Math.PI,rad=pi/180,mean=xs=>xs.reduce((a,v)=>a+v,0)/xs.length;
const fmt=(x,d=1)=>Number.isFinite(x)?x.toFixed(d).replace('-','−'):'—';
const wrap=x=>((x+180)%360+360)%360-180;
const aval=a=>fmt(a)+'°';
const tid=t=>'T'+t.trial;
const num=x=>Number(x.toFixed(2));
const views=[];
function summary(keys,back,second){
 const people=[];
 let n=0, seconds=0;
 for(const k of keys){
   const rows=[];
   for(const t of records[k]){
     const q=second<0?[t.initial,back?180-Math.abs(t.initial):Math.abs(t.initial),0]:t.seconds[second];
     if(!q||q[0]===null)continue;
     rows.push(q);seconds+=q[2];n++;
   }
   if(rows.length)people.push([mean(rows.map(d=>Math.cos(d[0]*rad))),mean(rows.map(d=>Math.sin(d[0]*rad))),mean(rows.map(d=>d[1]))]);
 }
 if(!people.length)return null;
 const c=mean(people.map(v=>v[0])),s=mean(people.map(v=>v[1]));
 const r=Math.min(1,Math.hypot(c,s));
 return {sec:second,n,N:people.length,seconds,r,angle:r>1e-9?Math.atan2(s,c)/rad:null,
         sd:r>1e-9&&n>1?Math.sqrt(-2*Math.log(r))/rad:null,err:mean(people.map(v=>v[2]))};
}
function table(v){
 const blocks=[[-1,0],[1,5],[5,10],[10,20],[20,40],[40,60]];
 const html=blocks.map(([a,b])=>{
   const set=a<0?[v.start]:v.stats.slice(a,b).filter(Boolean);
   const col=f=>mean(set.map(q=>q[f]).filter(Number.isFinite));
   return '<tr><th scope="row">'+(a<0?'設定起點':a+'–'+b+' s')+'</th><td>'+aval(col('err'))+'</td><td>'+fmt(col('r'),3)+'</td><td>'+aval(col('sd'))+'</td></tr>';
 }).join('');
 v.el.querySelector('.tp-stats').innerHTML='<table><caption>全程摘要 · 各時段取逐秒數值的平均，首秒另見圖中取樣數</caption><thead><tr><th>時間</th><th>距目標角度</th><th>集中度 R</th><th>圓形 SD</th></tr></thead><tbody>'+html+'</tbody></table>';
}
const L=57,W=459,B=L+W,X=a=>L+W*(a+180)/360,T=121,H=733,bot=T+H,RL=548,RW=78;
const ink='#24413e',sub='#496360',grid='#dbe5e3';
const txt=(x,y,s,size=13,fill=sub,weight=450,anchor='middle')=>'<text x="'+num(x)+'" y="'+num(y)+'" font-size="'+size+'" font-weight="'+weight+'" text-anchor="'+anchor+'" fill="'+fill+'">'+s+'</text>';
const line=(x,y,a,b,c,w=1,more='')=>'<line x1="'+num(x)+'" y1="'+num(y)+'" x2="'+num(a)+'" y2="'+num(b)+'" stroke="'+c+'" stroke-width="'+w+'" '+more+'/>';
const rect=(x,y,w,h,c)=>'<rect x="'+num(x)+'" y="'+num(y)+'" width="'+num(w)+'" height="'+num(h)+'" fill="'+c+'"/>';
const dot=(x,y,r,c,border='white',edge=1)=>'<circle cx="'+num(x)+'" cy="'+num(y)+'" r="'+r+'" fill="'+c+'" stroke="'+border+'" stroke-width="'+edge+'"/>';
// Rendering uses signed offsets from the displayed centre. Keep physical
// bearings for readouts, CSV exports, distances and all circular statistics.
const plotted=(a,back)=>back?wrap(a-180):a;
const bearing=(x,back)=>back?(Math.abs(x)===180?'0':x===0?'180':(x<0?'+':'')+fmt(wrap(x+180),0)):(x>0?'+':'')+fmt(x,0);
function track(t,end,Y,back){
 let out='',prev=null,last=0;
 const gaps=new Set(t.breaks);
 for(let j=1;j<Math.min(t.track.length,end*20+1);j++){
   const a=t.track[j]===null?null:plotted(t.track[j],back),y=Y(j/20);
   if(a===null){prev=null;continue;}
   if(gaps.has(j))prev=null;
   if(prev!==null&&Math.abs(a-prev)>180){
     const edge=prev>0?180:-180;
     const yy=last+(y-last)*(edge-prev)/wrap(a-prev);
     out+='L'+X(edge)+','+num(yy)+'M'+X(-edge)+','+num(yy);
   }
   out+=(prev===null?'M':'L')+num(X(a))+','+num(y);
   prev=a;last=y;
 }
 return out;
}
function errorArc(angle,sd,y,col){
 if(sd===null)return '';
 const lo=angle-sd,hi=angle+sd;
 let marks='';
 const bar=(a,b)=>line(X(a),y,X(b),y,col,1.25);
 if(sd>=180)return bar(-180,180);
 if(lo< -180)marks=bar(-180,hi)+bar(lo+360,180);
 else if(hi>180)marks=bar(lo,180)+bar(-180,hi-360);
 else marks=bar(lo,hi);
 for(const u of [lo,hi])marks+=line(X(wrap(u)),y-2.5,X(wrap(u)),y+2.5,col,1.25);
 return marks;
}
function draw(v){
 const e=v.el,back=v.back,keys=v.keys;
 const warm=back?'#aa4015':'#00695f',pale=back?'#fbede2':'#e4f4ee',faint=back?'#d28c67':'#62a59a';
 const end=v.end,Y=t=>T+H*t/end,show=v.show;
 const chosen=e.querySelector('.tp-trial').value;
 const n=keys.length*10;
 const heading=(v.kind==='random'?'隨機起始':'固定起始')+'  ·  '+(back?'Anti-fixation':'Fixation');
 const pieces=['<svg class="tp-chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 646 938" width="646" height="938" role="img" tabindex="0" font-family="Arial,Microsoft JhengHei,sans-serif" aria-label="'+heading+'，水平為條紋角度，時間由上往下"><title>'+heading+' · '+keys.join('、')+'</title>',rect(0,0,646,938,'#fff'),
  txt(15,22,heading,17,warm,700,'start'),txt(628,22,keys.join('、')+'   ·   '+n+' trials',13,ink,550,'end'),
  line(17,45,43,45,faint,2),txt(50,49,'各 trial',12,sub,450,'start'),
  dot(129,45,4,warm),txt(140,49,'逐秒圓形平均',12,sub,450,'start'),
  show?line(246,45,279,45,warm,1.5)+line(246,42,246,48,warm,1.3)+line(279,42,279,48,warm,1.3)+txt(287,49,'±1 圓形 SD',12,sub,450,'start'):'',
  rect(415,38,21,13,pale),txt(445,49,back?'目標 135° ≤ |θ| ≤ 180°':'目標 |θ| < 30°',12,sub,500,'start'),
  txt(288,79,'暗條相對角度 (°)',14,ink,650),txt(587,79,'集中度 R',13,ink,650),txt(27,79,'時間',12,ink,600),txt(27,96,'(s)',12,sub),
  rect(RL,T,RW,H,'#f3f6f6')];
 const arcs=back?[[-45,45]]:[[-30,30]];
 for(const [lo,hi] of arcs)pieces.push(rect(X(lo),T,X(hi)-X(lo),H,pale));
 for(let a=-180;a<=180;a+=60){
    if(a!==0)pieces.push(line(X(a),T,X(a),bot,grid,.8));
    const s=bearing(a,back)+'°';
    pieces.push(txt(X(a),105,s,12.5,ink,550),txt(X(a),bot+22,s,12.5,ink,550));
 }
 for(const r of [0,.5,1]){
    pieces.push(line(RL+r*RW,T,RL+r*RW,bot,'#d5e0de',.8,r===.5?'stroke-dasharray="3 3"':''),txt(RL+r*RW,105,String(r),12,ink),txt(RL+r*RW,bot+22,String(r),12,ink));
 }
 const step=end===60?5:end===20?2:1;
 for(let s=0;s<=end;s+=step){
   const y=Y(s);pieces.push(txt(39,y+4,s,13,ink,500,'end'),line(L,y,B,y,grid,.9),line(RL,y,RL+RW,y,grid,.9));
 }
 let emphasis='',starts='';
 for(const k of keys)for(const t of records[k]){
    const name=k+' '+tid(t);
    const picked=name===chosen;
    const color=picked?'#243d88':faint;
    const opacity=picked?1:chosen ? .13 : n<=10 ? .54 : .26;
    const d=track(t,end,Y,back);
    const p='<path class="tp-trace" data-fly="'+k+'" data-trial="'+t.trial+'" d="'+d+'" fill="none" stroke="'+color+'" stroke-linejoin="round" stroke-linecap="round" stroke-width="'+(picked?2.3:1.18)+'" opacity="'+opacity+'"><title>'+name+'</title></path>';
    if(picked)emphasis=p;else pieces.push(p);
    starts+=line(X(plotted(t.initial,back)),T-6,X(plotted(t.initial,back)),T+1,color,picked?2.6:1.4,'opacity="'+(picked?1:.73)+'"');
 }
 pieces.push(starts,emphasis,line(X(0),T,X(0),bot,'#32494e',1.55,'stroke-dasharray="6 5"'));
 let rr='',dots='',bars='';
 for(let s=0;s<end;s++){
    const q=v.stats[s];
    if(!q)continue;
    const y=Y(s+.5),rx=RL+RW*q.r;
    rr+=(!s||!v.stats[s-1]?'M':'L')+num(rx)+','+num(y);
    dots+=dot(rx,y,2.4,warm,'white',.6);
    if(q.angle===null)continue;
    if(show)bars+=errorArc(plotted(q.angle,back),q.sd,y,warm);
    dots+='<g class="tp-mean" data-second="'+s+'" data-angle="'+q.angle.toFixed(6)+'" data-n="'+q.n+'"><title>'+s+'–'+(s+1)+' s　'+aval(q.angle)+'　SD '+aval(q.sd)+'　R '+fmt(q.r,3)+'　n = '+q.n+'</title>'+dot(X(plotted(q.angle,back)),y,3.6,warm,'white',1.05)+'</g>';
 }
 pieces.push('<g class="tp-errors" opacity="'+(chosen ? .35 : .75)+'">'+bars+'</g>','<path d="'+rr+'" fill="none" stroke="'+warm+'" stroke-width="1.6"/>',dots,
   txt(14,900,back?'上緣短線為設定起點。中央虛線為正後方 180°，兩端均為 0°。':'上緣短線為設定起點。中央虛線為正前方 0°，兩端均為正後方。',12.4,sub,450,'start'),
   txt(14,921,'首秒有效 '+(v.stats[0]?.n||0)+'/'+n+' 次。缺測處留白，R 越接近 1 代表方向越集中。',12.4,sub,450,'start'),
   '<g class="tp-hover" visibility="hidden"><line x1="45" x2="632" y1="0" y2="0" stroke="#52677d" stroke-width="1.2" stroke-dasharray="2 3"/></g></svg>');
 const host=e.querySelector('.tp-svg');host.innerHTML=pieces.join('');
 const svg=host.firstElementChild;
 svg.addEventListener('pointermove',event=>{
   const y=(event.clientY-svg.getBoundingClientRect().top)*938/svg.getBoundingClientRect().height;
   const s=Math.floor((y-T)/H*end);
   indicate(v,s>=0&&s<end?s:-1);
 });
 svg.addEventListener('pointerleave',()=>indicate(v,-1));
 svg.addEventListener('keydown',event=>{
    if(event.key==='Escape'){indicate(v,-1);return;}
    if(!['ArrowUp','ArrowDown'].includes(event.key))return;
    event.preventDefault();indicate(v,Math.max(0,Math.min(end-1,(v.cursor??-1)+(event.key==='ArrowDown'?1:-1))));
 });
 indicate(v,-1);
}
function indicate(current,s){
 for(const v of views){
   if(v!==current&&(!current.group||!v.group||v.kind!==current.kind))continue;
   const line=v.el.querySelector('.tp-hover');
   if(!line)continue;
   const out=v.el.querySelector('.tp-readout');
   const active=s>=0&&s<v.end;
   v.cursor=active?s:-1;
   line.setAttribute('visibility',active?'visible':'hidden');
   if(active)line.setAttribute('transform','translate(0 '+(T+H*(s+.5)/v.end)+')');
   if(!active){
     out.innerHTML='<span>移到圖上或按 ↑ ↓ 查看每秒數值'+(v.group?'，兩欄同步對時':'')+'。</span><span>選取 trial 只加深該線，平均與誤差棒維持原樣。</span>';
     continue;
   }
   const q=v.stats[s];
   out.innerHTML='<b>'+s+'–'+(s+1)+' 秒　'+(q?'平均 '+aval(q.angle)+'　SD '+aval(q.sd)+'　R '+fmt(q.r,3):'無有效資料')+'</b>'+
      (q?'<span>距目標 '+aval(q.err)+'　N = '+q.N+'　n = '+q.n+'　每次有效 '+fmt(q.seconds/q.n,2)+' s</span>':'');
 }
}
function refresh(v){
 const who=v.el.querySelector('.tp-who')?.value;
 v.keys=who?[who]:v.ids;
 const menu=v.el.querySelector('.tp-trial');
 menu.innerHTML='<option value="">全部</option>'+v.keys.map(k=>'<optgroup label="'+k+'">'+records[k].map(t=>'<option>'+k+' '+tid(t)+'</option>').join('')+'</optgroup>').join('');
 v.start=summary(v.keys,v.back,-1);
 v.stats=Array.from({length:60},(_,i)=>summary(v.keys,v.back,i));
 v.el.querySelector('.sample-size').textContent='N = '+v.keys.length+' · n = '+(10*v.keys.length);
 table(v);draw(v);
}
function download(content,name,mime){
 const url=URL.createObjectURL(new Blob([content],{type:mime}));
 const a=document.createElement('a');a.href=url;a.download=name;a.click();
 setTimeout(()=>URL.revokeObjectURL(url),15000);
}
function csv(v){
 const title=['start_s','end_s','fly_N','valid_trial_n','circular_mean_deg','circular_sd_deg','R','mean_distance_to_target_deg','target_center_deg','mean_valid_s_per_trial',...v.keys.flatMap(k=>records[k].map(t=>k+'_'+tid(t)+'_deg'))];
 const rows=[title.join(',')];
 for(let i=-1;i<60;i++){
   const q=i===-1?v.start:v.stats[i];
   const values=v.keys.flatMap(k=>records[k].map(t=>i<0?t.initial:t.seconds[i]?.[0]));
   rows.push([i<0?'initial':i,i+1,q?.N||0,q?.n||0,q?.angle,q?.sd,q?.r,q?.err,v.back?180:0,i>=0&&q?q.seconds/q.n:'',...values].join(','));
 }
 return '\ufeff'+rows.join('\r\n');
}
for(const el of document.querySelectorAll('.tp-widget')){
 const v={el,ids:el.dataset.keys.split(','),kind:el.dataset.condition,group:!!el.querySelector('.tp-who'),back:el.dataset.zone==='back',end:60,show:true};
 views.push(v);
 const prefix=()=>[v.kind,v.back?'anti-fixation':'fixation',v.keys.join('-')].join('_');
 el.querySelector('.tp-who')?.addEventListener('change',()=>refresh(v));
 el.querySelector('.tp-trial').addEventListener('change',()=>draw(v));
 for(const sel of ['.tp-window','.tp-spread']){
   el.querySelector(sel).addEventListener('change',()=>{
     for(const w of views){
       if(w!==v&&(!w.group||!v.group||w.kind!==v.kind))continue;
       w.end=Number(el.querySelector('.tp-window').value);
       w.show=el.querySelector('.tp-spread').checked;
       w.el.querySelector('.tp-window').value=String(w.end);
       w.el.querySelector('.tp-spread').checked=w.show;
       draw(w);
     }
   });
 }
 el.querySelector('.tp-save').addEventListener('click',()=>{
   const svg=el.querySelector('.tp-chart').cloneNode(true);
   svg.querySelector('.tp-hover').remove();
   download(new XMLSerializer().serializeToString(svg),prefix()+'_'+v.end+'s.svg','image/svg+xml;charset=utf-8');
 });
 el.querySelector('.tp-csv').addEventListener('click',()=>download(csv(v),prefix()+'_60s.csv','text/csv;charset=utf-8'));
 refresh(v);
}
})();
