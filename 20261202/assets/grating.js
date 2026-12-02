'use strict';
const report = FEData["day-data"];
const epochs = report.epochs;
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const state = {view:'trials', fly:'all', trial:'all', metric:'y', pick:null};
const gridSamples = Array.from(new Set(epochs.map(e=>e.fly)));
const gridSpecimens = new Map(epochs.map(e => [e.fly, specimenId(e.date, e.fly)]));
const symbolStyle = {2:{color:'#4f595d',dash:'none',offset:-.11},3:{color:'#935f42',dash:'6 4',offset:0},7:{color:'#315f91',dash:'2 3',offset:.11}};
function sampleName(fly){return gridSpecimens.get(fly);}
function fmt(v,n=1){return Number.isFinite(v)?v.toFixed(n).replace('-','−'):'—';}
function signed(v,n=1){return Number.isFinite(v)?(v>0?'+':'')+fmt(v,n):'—';}
function id2(v){return String(v).padStart(2,'0');}
function svg(tag,attrs={},value=null){
  const e=document.createElementNS(NS,tag);
  for(const [k,v] of Object.entries(attrs)) e.setAttribute(k,v);
  if(value!==null)e.textContent=value;
  return e;
}
function mean(values){return values.reduce((a,b)=>a+b,0)/values.length;}
function ranks(values){
  const indexes=values.map((v,i)=>i).sort((a,b)=>values[a]-values[b]);
  const result=new Array(values.length);
  for(let a=0;a<indexes.length;){
    let b=a+1;
    while(b<indexes.length&&values[indexes[b]]===values[indexes[a]]) b++;
    for(let i=a;i<b;i++) result[indexes[i]]=(a+b-1)/2+1;
    a=b;
  }
  return result;
}
function regression(x,y){
  if(x.length<2)return {r:NaN,m:NaN,b:NaN};
  const mx=mean(x),my=mean(y);
  let xx=0, yy=0, xy=0;
  for(let i=0;i<x.length;i++){
    const dx=x[i]-mx,dy=y[i]-my;
    xx+=dx*dx; yy+=dy*dy; xy+=dx*dy;
  }
  return {r:xx&&yy?xy/Math.sqrt(xx*yy):NaN,m:xx?xy/xx:NaN,b:xx?my-xy/xx*mx:NaN};
}
function stats(rows){
  const x=rows.map(e=>e.x),y=rows.map(e=>e[state.metric]);
  const fit=regression(x,y);
  const aligned=y.map((v,i)=>v*Math.sign(x[i]));
  return {...fit,rho:regression(ranks(x),ranks(y)).r,aligned:mean(aligned),n:rows.length,positive:aligned.filter(v=>v>0).length};
}
function filtered(){
  return epochs.filter(e=>(state.fly==='all'||e.fly===+state.fly) &&
    (state.trial==='all'||e.trial===+state.trial));
}
function trialRows(rows){
  const groups=new Map();
  for(const row of rows){
    const k=row.fly+'-'+row.trial;
    if(!groups.has(k))groups.set(k,[]);
    groups.get(k).push(row);
  }
  return Array.from(groups.values(),batch=>({fly:batch[0].fly,trial:batch[0].trial,
      n:batch.length, rows:batch,fit:stats(batch)}));
}
function key(p){return [p.fly,p.trial,p.epoch||0].join('-');}
function label(p){
  return sampleName(p.fly)+' · trial '+id2(p.trial)+(p.epoch?' · 刺激 '+id2(p.epoch):'');
}
function measure(table,rows,caption){
  table.replaceChildren();
  const c=table.createCaption();c.textContent=caption;
  const thead=table.createTHead().insertRow();
  ['樣本','刺激段','Pearson r','Spearman ρ','斜率','同向段數'].forEach(x=>{
    const th=document.createElement('th');th.scope='col';th.textContent=x;thead.append(th);
  });
  const body=table.createTBody();
  for(const fly of gridSamples){
    const group=rows.filter(e=>e.fly===fly);
    if(!group.length)continue;
    const s=stats(group), tr=body.insertRow();
    [fly,s.n,fmt(s.r,3),fmt(s.rho,3),fmt(s.m,2),s.positive+' / '+s.n].forEach((v,i)=>{
      if(i){tr.insertCell().textContent=v;}else{const h=document.createElement('th');h.scope='row';h.textContent=sampleName(v);tr.append(h);}
    });
  }
}
function niceStep(span,target){
  const raw=span/target;
  const unit=Math.pow(10,Math.floor(Math.log10(raw)));
  return ([1,2,2.5,5,10].find(v=>v*unit>=raw)||10)*unit;
}
function makePlot(host,width,height){
  host.replaceChildren();host.setAttribute('viewBox','0 0 '+width+' '+height);
  host.setAttribute('width',width);host.setAttribute('height',height);
}
function drawPlot(rows,points){
  const host=$('scatter');
  const width=Math.max(270,Math.round(host.parentElement.clientWidth));
  const height=width<460?294:342;
  makePlot(host,width,height);
  const title=state.view==='epochs'?'光柵移動方向與果蠅轉速':'每個完整 trial 的相關係數';
  host.setAttribute('aria-label',title);
  const P={left:width<400?49:58,top:29,right:18,bottom:height-47};
  const isEpoch=state.view==='epochs';
  const xlo=isEpoch?-40:.62,xhi=isEpoch?40:3.38;
  let ymin=-1,ymax=1,step=.5;
  if(isEpoch){
    const vals=rows.map(e=>e[state.metric]);
    const lo=Math.min(0,...vals),hi=Math.max(0,...vals);
    step=niceStep(Math.max(5,hi-lo),5);
    ymin=Math.floor((lo-step*.03)/step)*step;
    ymax=Math.ceil((hi+step*.03)/step)*step;
  }
  const X=x=>P.left+(x-xlo)/(xhi-xlo)*(width-P.right-P.left);
  const Y=y=>P.bottom-(y-ymin)/(ymax-ymin)*(P.bottom-P.top);
  const text=(x,y,val,attrs={})=>host.append(svg('text',{x,y,class:'tick','text-anchor':'middle',...attrs},val));
  const line=(x1,y1,x2,y2,cls,attrs={})=>host.append(svg('line',{x1,y1,x2,y2,class:cls,...attrs}));
  const yLabel=isEpoch?(state.metric==='y'?'果蠅平均轉速（°/s）':'果蠅轉速變化（°/s）'):'Pearson r';
  text(P.left,15,yLabel,{'text-anchor':'start',class:'axis-label'});
  for(let tick=ymin;tick<=ymax+step/10;tick+=step){
    line(P.left,Y(tick),width-P.right,Y(tick),Math.abs(tick)<.0001?'zeroline':'gridline');
    text(P.left-7,Y(tick)+4,fmt(tick,isEpoch?0:1),{'text-anchor':'end'});
  }
  let ticks=isEpoch?[-36,-24,-12,0,12,24,36]:[1,2,3];
  if(width<420&&isEpoch)ticks=[-36,-18,0,18,36];
  for(const tick of ticks){
    if(!isEpoch||tick===0)line(X(tick),P.top,X(tick),P.bottom,'gridline');
    text(X(tick),P.bottom+18,isEpoch?signed(tick,0):id2(tick));
  }
  text((P.left+width-P.right)/2,height-5,isEpoch?'光柵設定速度（°/s，正負號表示方向）':'trial 編號', {class:'axis-label'});
  if(!points.length){text((P.left+width-P.right)/2,(P.top+P.bottom)/2,'目前條件沒有資料');return;}
  const defs=svg('defs');const cp=svg('clipPath',{id:'fe-fit-clip'});
  cp.append(svg('rect',{x:P.left,y:P.top,width:width-P.left-P.right,height:P.bottom-P.top}));defs.append(cp);host.append(defs);
  if(isEpoch){
    for(const fly of gridSamples){
      const subset=rows.filter(e=>e.fly===fly);
      if(subset.length<2)continue;
      const f=stats(subset);
      line(X(-36),Y(f.m*-36+f.b),X(36),Y(f.m*36+f.b),'',{'stroke':symbolStyle[fly].color,'stroke-width':1.4,'stroke-dasharray':symbolStyle[fly].dash,'clip-path':'url(#fe-fit-clip)'});
    }
  }
  const ordered=[...points].sort((a,b)=>
    Number(key(a)===state.pick)-Number(key(b)===state.pick));
  for(const p of ordered){
    const px=isEpoch?p.x:p.trial+symbolStyle[p.fly].offset;
    const py=isEpoch?p[state.metric]:p.fit.r;
    const selected=key(p)===state.pick;
    const radius=isEpoch?4.5:6.5;
    const desc=label(p)+'，'+(isEpoch?'光柵 '+signed(p.x,0)+'，果蠅 '+signed(py)+' °/s':'Pearson r '+fmt(py,3));
    const node=svg('g',{class:'pt'+(selected?' selected':''),transform:'translate('+X(px)+' '+Y(py)+')',role:'button','aria-label':desc,'data-key':key(p),tabindex:(selected||(!state.pick&&p===points[0]))?'0':'-1'});
    node.append(svg('title',{},desc));
    node.append(svg('circle',{r:radius+4,class:'halo','stroke-width':1.2}));
    const style=symbolStyle[p.fly];
    if(p.fly===2)node.append(svg('circle',{r:radius,fill:style.color,'fill-opacity':.78,stroke:style.color,'stroke-width':.7}));
    else if(p.fly===3)node.append(svg('path',{d:'M 0 '+(-radius-1)+' L '+(radius+1)+' 0 L 0 '+(radius+1)+' L '+(-radius-1)+' 0 Z',fill:'#fff','fill-opacity':.85,stroke:style.color,'stroke-width':1.35}));
    else node.append(svg('path',{d:'M 0 '+(-radius-1)+' L '+(radius+1)+' '+radius+' L '+(-radius-1)+' '+radius+' Z',fill:style.color,'fill-opacity':.72,stroke:style.color,'stroke-width':.8}));
    node.append(svg('circle',{r:radius+3,fill:'transparent'}));
    node.addEventListener('click',()=>choose(key(p)));
    node.addEventListener('keydown',e=>{
      if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(key(p));$('pick').focus();}
      if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
        e.preventDefault();const i=points.indexOf(p);
        choose(key(points[(i+(e.key==='ArrowRight'?1:-1)+points.length)%points.length]));$('pick').focus();
      }
    });
    host.append(node);
  }
}
function itemList(pairs){
  const dl=document.createElement('dl');
  for(const [a,b] of pairs){
    const k=document.createElement('dt'),v=document.createElement('dd');k.textContent=a;v.textContent=b;dl.append(k,v);
  }
  return dl;
}
function addText(parent,tag,txt,cls=''){
  const e=document.createElement(tag);e.textContent=txt;if(cls)e.className=cls;parent.append(e);return e;
}
function trace(parent,e){
  addText(parent,'p','果蠅轉速（°/s）。灰底是移動前 1 秒，虛線是光柵開始移動。','trace-title');
  const width=Math.max(245,Math.min(540,Math.round(parent.clientWidth||290))),height=134;
  const graph=svg('svg',{class:'chart trace',width,height,viewBox:'0 0 '+width+' '+height,role:'img','aria-label':'刺激前一秒至開始後五秒的果蠅平均轉速，每點 0.25 秒'});
  const m={l:36,r:9,t:11,b:103};
  const values=e.trace.filter(v=>Number.isFinite(v));
  const extent=Math.max(10,...values.map(Math.abs));
  const max=Math.ceil(extent/(extent>100?50:10))*(extent>100?50:10);
  const X=t=>m.l+(t+1)/6*(width-m.r-m.l),Y=v=>m.b-(v+max)/(2*max)*(m.b-m.t);
  graph.append(svg('rect',{x:X(-1),y:m.t,width:X(0)-X(-1),height:m.b-m.t,fill:'#e9e9e9'}));
  for(const y of [-max,0,max]){
    graph.append(svg('line',{x1:m.l,x2:width-m.r,y1:Y(y),y2:Y(y),class:y===0?'zeroline':'gridline'}));
    graph.append(svg('text',{x:m.l-4,y:Y(y)+4,class:'tick','text-anchor':'end'},fmt(y,0)));
  }
  graph.append(svg('line',{x1:X(0),x2:X(0),y1:m.t,y2:m.b,stroke:'#595959','stroke-dasharray':'3 2'}));
  let path='',previous=false;
  e.trace.forEach((v,i)=>{
    if(v===null){previous=false;return;}
    path+=(previous?' L ':' M ')+X(-.875+i*.25)+' '+Y(v);
    previous=true;
  });
  graph.append(svg('path',{d:path,stroke:'#242424','stroke-width':1.65,fill:'none'}));
  for(const t of [-1,0,2,5])graph.append(svg('text',{x:X(t),y:124,class:'tick','text-anchor':t===5?'end':'middle'},t===5?'5 s':String(t).replace('-','−')));
  parent.append(graph);
}
function detail(p){
  const dest=$('detail-body');dest.replaceChildren();
  if(!p){
    addText(dest,'p',state.view==='epochs'?'點一個刺激段即可查看移動時與移動前的果蠅轉速、行走時間，以及逐 0.25 秒的轉向時程。':'點選一個完整 trial，可查看相關係數與行走速度，再展開其中的 24 個刺激段。','hint');
    return;
  }
  addText(dest,'h3',label(p));
  if(p.epoch){
    dest.append(itemList([['試次時鐘',fmt(p.start,1)+'–'+fmt(p.start+5,1)+' s'],
      ['設定光柵速度',signed(p.x,0)+' °/s'],['控制器位置推算的光柵速度',signed(p.speedAck,1)+' °/s'],
      ['移動期果蠅平均轉速',signed(p.y)+' °/s'],['光柵移動前 1 秒的果蠅轉速',signed(p.base)+' °/s'],
      ['轉速變化（移動時 − 移動前）',signed(p.delta)+' °/s'],['沿刺激方向的校正反應',signed(p.aligned)+' °/s'],
      ['移動段有效時間',fmt(p.valid,2)+' s'],['行走時間占比',fmt(p.walk)+'%'],
      ['行走時平均前進速度',p.walkSpeed===null?'無行走':fmt(p.walkSpeed,2)+' mm/s']]));
    trace(dest,p);
  }else{
    const file=report.trials.find(t=>t.cond==='grid'&&t.date===p.rows[0].date&&t.fly===p.fly&&t.trial===p.trial);
    dest.append(itemList([['刺激段',p.n],['Pearson r',fmt(p.fit.r,3)],['Spearman ρ',fmt(p.fit.rho,3)],['線性回歸斜率',fmt(p.fit.m,2)],['R²',fmt(p.fit.r**2,3)],['同向段數',p.fit.positive+' / '+p.n],['平均同向反應',signed(p.fit.aligned)+' °/s'],['整個 trial 的行走占比',fmt(100*file.walkS/file.valid)+'%'],['行走時平均前進速度',fmt(file.walk?.[0],2)+' mm/s']]));
    const btn=addText(dest,'button','查看這個 trial 的 '+p.n+' 段刺激','action');btn.type='button';btn.id='drill';
    btn.addEventListener('click',()=>{
      state.view='epochs';state.fly=String(p.fly);state.trial=String(p.trial);state.pick=key(p.rows[0]);
      render();$('pick').focus();
    });
  }
}
function choose(k){state.pick=k||null;render();}
function render(){
  const rows=filtered(),trials=trialRows(rows);
  const points=state.view==='epochs'?rows:trials;
  if(!points.some(p=>key(p)===state.pick))state.pick=null;
  for(const k of ['fly','trial','metric'])$(k).value=state[k];
  $('view-epochs').setAttribute('aria-pressed',String(state.view==='epochs'));
  $('view-trials').setAttribute('aria-pressed',String(state.view==='trials'));
  $('plot-title').textContent=state.view==='epochs'?'每點一個 5 秒移動段':'每點一個完整 trial';
  $('plot-count').textContent=trials.length+' 個 trial · '+rows.length+' 段';
  $('graph-note').textContent=state.view==='epochs'?'直線為各隻的線性回歸。正、負值沿用 LED 欄號與球面追蹤座標。點選圖點或從清單選取重疊點。':'每點是同一份 trial 內 24 個刺激段的 Pearson r。點選後可展開該 trial。';
  const select=$('pick');select.replaceChildren(new Option(state.view==='epochs'?'選擇刺激段…':'選擇 trial…',''));
  for(const p of points)select.add(new Option(label(p),key(p)));
  select.value=state.pick||'';
  drawPlot(rows,points);
  detail(points.find(p=>key(p)===state.pick));
  measure($('stats'),rows,'目前範圍的個體內相關');
}
for(const name of ['fly','trial','metric']){
  $(name).addEventListener('change',e=>{state[name]=e.target.value;render();});
}
$('view-epochs').addEventListener('click',()=>{state.view='epochs';state.pick=null;render();});
$('view-trials').addEventListener('click',()=>{state.view='trials';state.pick=null;render();});
$('pick').addEventListener('change',e=>choose(e.target.value));
$('show-all').addEventListener('click',()=>{
  Object.assign(state,{view:'trials',fly:'all',trial:'all',metric:'y',pick:null});render();
});
let prevWidth=0;
new ResizeObserver(entries=>{
  const width=Math.round(entries[0].contentRect.width);
  if(width!==prevWidth){prevWidth=width;render();}
}).observe($('plot-box'));
render();

$('baseline-example').addEventListener('click', () => {
  Object.assign(state, {view:'epochs', fly:'2', trial:'1', metric:'delta', pick:'2-1-2'});
  render();
  $('pick').focus({preventScroll:true});
  $('plot-box').scrollIntoView({block:'start'});
});
