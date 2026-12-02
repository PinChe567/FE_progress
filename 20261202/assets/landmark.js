'use strict';
(function(){
const data=FEData["landmark-data"];
const $=id=>document.getElementById(id),NS='http://www.w3.org/2000/svg';
const on='#08776c',off='#825498',grid='#d8e3e1',ink='#284144';
const labels={dark:'單暗條',random:'單暗條・隨機起始',light:'單亮條',film:'行為錄影'};
const fmt=(v,n=1)=>Number.isFinite(v)?v.toFixed(n).replace('-','−'):'—';
function svg(parent,tag,attrs={},txt){
 const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
 if(txt!==undefined)e.textContent=txt;parent.append(e);return e;
}
function chart(host,w,h,title){
 host.replaceChildren();const e=svg(host,'svg',{viewBox:'0 0 '+w+' '+h,role:'img','aria-label':title,class:'sci-viz'});svg(e,'title',{},title);return e;
}
function text(g,x,y,s,anchor='middle',size=11){return svg(g,'text',{x,y,'text-anchor':anchor,'font-size':size,fill:ink},s);}
function line(g,x1,y1,x2,y2,color=grid,width=1,dash=''){return svg(g,'line',{x1,y1,x2,y2,stroke:color,'stroke-width':width,'stroke-dasharray':dash});}
function path(g,p,color,width=1.7){if(p)svg(g,'path',{d:p,fill:'none',stroke:color,'stroke-width':width,'stroke-linecap':'round','stroke-linejoin':'round'});}
const palette=['#f8faf9','#e4eee8','#b8d9c8','#78b8aa','#438e93','#286482','#23436a','#212d49'];
function fill(v){
 const z=Math.min(1,Math.max(0,v))*(palette.length-1),i=Math.min(palette.length-2,Math.floor(z)),f=z-i;
 const parts=c=>[1,3,5].map(j=>parseInt(c.slice(j,j+2),16));
 const a=parts(palette[i]),b=parts(palette[i+1]);return 'rgb('+a.map((q,j)=>Math.round(q+(b[j]-q)*f)).join(',')+')';
}
function heat(){
 const scope=$('heat-window').value,kind=$('heat-group').value,axis=$('heat-axis').value;
 const sets=['on','off'].map(stage=>data.heat[[kind,scope,stage,axis].join('-')]);
 const max=Math.max(...sets.flatMap(h=>h.seconds.flat()));const denom=Math.log1p(max);
 const range=s=>s===20?'≥20':s+'–'+(s+1);
 const angle=axis==='heading'?'虛擬 heading':'條紋／虛擬參考方位';
 $('heat-values').textContent='點選任何色格可看角度、速率、觀察秒數及試次數。';
 sets.forEach((h,k)=>{
  const g=chart($('heat-'+(k?'off':'on')),445,244, (k?'全暗期':'刺激期')+'的平移速度與'+angle);
  const X=53,Y=16,W=366,H=164,dx=W/36,dy=H/21;
  h.seconds.forEach((r,i)=>r.forEach((sec,j)=>{
   const rect=svg(g,'rect',{x:X+j*dx,y:Y+(20-i)*dy,width:dx+.13,height:dy+.13,fill:sec>0?fill(Math.log1p(sec)/denom):'#f8faf9'});
   const message=(k?'全暗':'刺激')+' · '+angle+' '+(j*10-180)+' 至 '+(j*10-170)+'°，'+range(i)+' mm/s，'+fmt(sec,2)+' 秒，'+h.trials[i][j]+' 個 trial、'+h.flies[i][j]+' 隻果蠅';
   svg(rect,'title',{},message);rect.addEventListener('pointerenter',()=>{$('heat-values').textContent=message;});rect.addEventListener('click',()=>{$('heat-values').textContent=message;});
  }));
  for(const y of [0,5,10,15,20]){const y0=Y+H-y*dy;text(g,X-5,y0+3,y===20?'≥20':String(y),'end',10);}
  for(const v of [-180,-90,0,90,180])text(g,X+(v+180)*W/360,Y+H+14,String(v)+'°','middle',10);
  text(g,X,10,'平移速度（mm/s）','start',10);text(g,X+W/2,Y+H+30,angle+'（°）');
  const bx=X+36,by=Y+H+43,bw=150;
  for(let n=0;n<80;n++)svg(g,'rect',{x:bx+n*bw/80,y:by,width:bw/80+.2,height:7,fill:fill(n/79)});
  text(g,bx-4,by+7,'0','end',9);text(g,bx+bw+4,by+7,fmt(max,1)+' s','start',9);
  text(g,X+W,by+7,'共同色階 · log(1+秒數)','end',9);
  $('heat-n-'+(k?'off':'on')).textContent=fmt(h.seconds.flat().reduce((a,b)=>a+b,0),1)+' 有效秒';
 });
 const h=chart($('speed-direction'),720,161,'各航向角度的條件平均平移速度');
 const x0=57,y0=15,w=638,hei=99;const my=Math.max(1,...sets.flatMap(d=>d.curve.filter(Number.isFinite)))*1.05;
 const X=v=>x0+w*(v+180)/360,Y=v=>y0+hei*(1-v/my);
 for(const m of [0,.5,1]){line(h,x0,Y(my*m),x0+w,Y(my*m));text(h,x0-6,Y(my*m)+4,fmt(my*m,1),'end');}
 for(const a of [-180,-90,0,90,180])text(h,X(a),y0+hei+19,a+'°');
 text(h,x0+4,10,'各角度的平均平移速度（mm/s）','start',10);
 sets.forEach((d,k)=>{let out='',prior=false;d.curve.forEach((v,j)=>{if(v==null){prior=false;return;}
 const x=X(-175+j*10),y=Y(v);out+=(prior?' L ':' M ')+x+' '+y;prior=true;
 const dot=svg(h,'circle',{cx:x,cy:y,r:2.4,fill:k?off:on});svg(dot,'title',{},'均速 '+fmt(v,2)+' mm/s，'+fmt(d.angleSeconds[j],1)+' 秒，'+d.angleTrials[j]+' 個達門檻 trial，'+d.curveFlies[j]+' 隻');
 });path(h,out,k?off:on);});
 text(h,x0+w/2,151,angle+'（°）');
}
['heat-window','heat-group','heat-axis'].forEach(key=>$(key).addEventListener('change',heat));
function limits(paths){
 const pts=paths.flat(2),xs=pts.map(p=>p[1]),ys=pts.map(p=>p[2]);const minX=Math.min(0,...xs),maxX=Math.max(0,...xs),minY=Math.min(0,...ys),maxY=Math.max(0,...ys);
 const size=Math.max(maxX-minX,maxY-minY,4)*1.13;return [(minX+maxX)/2,(minY+maxY)/2,size];
}
function plane(host,segments,bounds,color){
 const [cx,cy,range]=bounds,sz=183,l=79,t=17;const X=x=>l+sz*(.5+(x-cx)/range),Y=y=>t+sz*(.5-(y-cy)/range);
 const g=chart(host,340,244,'虛擬球面平面軌跡，座標 mm');
 for(let i=0;i<=2;i++){const x=cx+(i/2-.5)*range,y=cy+(i/2-.5)*range;
  line(g,X(x),t,X(x),t+sz);line(g,l,Y(y),l+sz,Y(y));text(g,X(x),t+sz+16,fmt(x,range<12?1:0));text(g,l-6,Y(y)+3,fmt(y,range<12?1:0),'end');}
 text(g,l,11,'Y（mm）','start');text(g,l+sz/2,234,'X（mm）');
 segments.forEach(seg=>path(g,seg.map((p,j)=>(j?'L':'M')+X(p[1]).toFixed(2)+' '+Y(p[2]).toFixed(2)).join(' '),color,1.7));
 const first=segments[0][0],last=segments.at(-1).at(-1);
 svg(g,'circle',{cx:X(first[1]),cy:Y(first[2]),r:4,fill:'white',stroke:color,'stroke-width':1.5});svg(g,'rect',{x:X(last[1])-3,y:Y(last[2])-3,width:6,height:6,fill:color});
}
function timeline(tr){
 const h=chart($('trial-angle'),810,164,'試次中的條紋方位與全暗虛擬方位');
 const end=tr.off0+tr.path.off.at(-1).at(-1)[0],l=54,r=785,top=17,bot=119;
 const X=t=>l+(t-tr.on0)/(end-tr.on0)*(r-l),Y=a=>bot-(a+180)/360*(bot-top);
 svg(h,'rect',{x:X(tr.off0),y:top,width:r-X(tr.off0),height:bot-top,fill:'#f0edf5'});
 for(const v of [-180,0,180]){line(h,l,Y(v),r,Y(v));text(h,l-5,Y(v)+3,v+'°','end');}
 for(const tt of [10,20,30,40,50,60,70,80].filter(t=>t>tr.on0&&t<end))text(h,X(tt),bot+16,tt);
 for(const stage of ['on','off']){
 let base=stage==='on'?tr.on0:tr.off0;
 tr.path[stage].forEach(seg=>{let d='',prior=null;seg.forEach(p=>{const need=prior===null||Math.abs(p[3]-prior)>180;d+=(need?' M ':' L ')+X(base+p[0]).toFixed(2)+' '+Y(p[3]).toFixed(2);prior=p[3];});path(h,d,stage==='on'?on:off,1.35);});
 }
 line(h,X(tr.off0),top,X(tr.off0),bot,ink,.8,'3 4');text(h,X(tr.off0)+4,12,'關閉','start');text(h,l,12,'方位角（°）','start');text(h,(l+r)/2,156,'原始 trial 時鐘（s）');
}
const option=(v,t)=>new Option(t,v);
for(const s of [...data.sessions].sort((a,b)=>['dark','random','light','film'].indexOf(a.group)-['dark','random','light','film'].indexOf(b.group)||a.sid-b.sid)){
 $('track-session').add(option(s.key,sessionLabelFor(s)+' · '+labels[s.group]+' · test '+s.test.slice(-2)));
}
for(let i=1;i<=10;i++)$('track-trial').add(option(i,String(i).padStart(2,'0')));
function track(){
 const s=data.sessions.find(s=>s.key===$('track-session').value),tr=s.rows.find(r=>r.trial===+$('track-trial').value),lim=limits([tr.path.on,tr.path.off]);
 for(const stage of ['on','off']){
  plane($('path-'+stage),tr.path[stage],lim,stage==='on'?on:off);const k=tr.full[stage];
  $('path-info-'+stage).textContent='有效 '+fmt(k.valid,1)+' s · 路程 '+fmt(k.distance,1)+' mm · R₁ '+fmt(k.R,2)+' · 有效行走 R₁ '+fmt(k.Rwalk,2)+'（行走 '+fmt(k.walkS,1)+' s） · 平均方位 '+fmt(k.angle,0)+'°';
 }
 timeline(tr);
}
$('track-session').value='20261201_01';$('track-trial').value='1';
['track-session','track-trial'].forEach(k=>$(k).addEventListener('change',track));
heat();track();
})();
