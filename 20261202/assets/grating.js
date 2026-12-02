'use strict';
const report = FEData["day-data"];
const epochs = report.epochs;
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const state = {view:'epochs', fly:'all', trial:'all', metric:'y'};
let marks = [], activeMark = null, pinned = false;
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
  if(x.length<2)return {r:NaN,r2:NaN,m:NaN,b:NaN};
  const mx=mean(x),my=mean(y);
  let xx=0, yy=0, xy=0;
  for(let i=0;i<x.length;i++){
    const dx=x[i]-mx,dy=y[i]-my;
    xx+=dx*dx; yy+=dy*dy; xy+=dx*dy;
  }
  const r=xx&&yy?Math.max(-1,Math.min(1,xy/Math.sqrt(xx*yy))):NaN;
  return {r,r2:r*r,m:xx?xy/xx:NaN,b:xx?my-xy/xx*mx:NaN};
}
function stats(rows){
  const x=rows.map(e=>e.x),y=rows.map(e=>e[state.metric]);
  const fit=regression(x,y);
  const aligned=y.map((v,i)=>v*Math.sign(x[i]));
  return {...fit,rho:regression(ranks(x),ranks(y)).r,aligned:mean(aligned),n:rows.length,positive:aligned.filter(v=>v>0).length};
}
function filtered(){
  return epochs.filter(e=>Number.isFinite(e.x) && Number.isFinite(e[state.metric]) &&
    (state.fly==='all'||e.fly===+state.fly) &&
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
  ['樣本','刺激段','Pearson r','Spearman ρ','R²','斜率','同向段數'].forEach(x=>{
    const th=document.createElement('th');th.scope='col';th.textContent=x;thead.append(th);
  });
  const body=table.createTBody();
  for(const fly of gridSamples){
    const group=rows.filter(e=>e.fly===fly);
    if(!group.length)continue;
    const s=stats(group), tr=body.insertRow();
    [fly,s.n,fmt(s.r,3),fmt(s.rho,3),fmt(s.r2,3),fmt(s.m,2),s.positive+' / '+s.n].forEach((v,i)=>{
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
function point(host,p,x,y,stat,description){
  const style=symbolStyle[p.fly], radius=p.epoch?4.5:5.3;
  const mark=svg('g',{class:'pt',transform:'translate('+x+' '+y+')','data-key':key(p),'data-stat':stat,
    role:'button',tabindex:marks.length?'-1':'0','aria-label':label(p)+'，'+description});
  mark.append(svg('circle',{r:radius+3.2,class:'halo','stroke-width':1.5}));
  const attrs={stroke:style.color,'stroke-width':1.15,fill:p.fly===3?'white':style.color,'fill-opacity':.86};
  if(p.fly===2)mark.append(svg('circle',{r:radius,...attrs}));
  else if(p.fly===3)mark.append(svg('path',{d:'M0,-6 L6,0 L0,6 L-6,0Z',...attrs}));
  else mark.append(svg('path',{d:'M0,-6 L6,5 L-6,5Z',...attrs}));
  mark.append(svg('circle',{r:radius+3,fill:'transparent'}));
  const item={p,node:mark,x,y};
  marks.push(item);host.append(mark);
  mark.addEventListener('focus',()=>showPoint(item));
  mark.addEventListener('blur',()=>{if(activeMark===item&&!pinned)hidePoint();});
  mark.addEventListener('keydown',event=>{
    const i=marks.indexOf(item);
    if(event.key==='ArrowRight'||event.key==='ArrowLeft'){
      event.preventDefault();
      marks[(i+(event.key==='ArrowRight'?1:-1)+marks.length)%marks.length].node.focus({preventScroll:true});
    }else if(event.key==='Enter'||event.key===' '){
      event.preventDefault();activate(item);
    }else if(event.key==='Escape'){
      event.preventDefault();hidePoint();
    }
  });
}

// Keep coincident-looking stimuli individually targetable while preserving the fitted x values.
function spreadColumn(column,limit){
  const gap=10, placed=[];
  const candidates=[0];
  for(let v=.8;v<=limit;v+=.8)candidates.push(v,-v);
  for(const item of column.sort((a,b)=>a.y-b.y)){
    const neighbors=placed.filter(p=>item.y-p.y<gap);
    let best=0,score=-1;
    for(const dx of candidates){
      const clearance=Math.min(gap,...neighbors.map(p=>Math.hypot(dx-p.dx,item.y-p.y)));
      if(clearance>score){best=dx;score=clearance;}
      if(clearance>=gap)break;
    }
    item.dx=best; placed.push(item);
  }
  return placed;
}
function chartText(host,x,y,value,attrs={}){
  host.append(svg('text',{x,y,class:'tick','text-anchor':'middle',...attrs},value));
}
function chartLine(host,x1,y1,x2,y2,cls,attrs={}){
  host.append(svg('line',{x1,y1,x2,y2,class:cls,...attrs}));
}
function drawEpochPlot(host,width,rows){
  const height=width<460?325:380, left=width<400?45:56, right=width-23, top=33, bottom=height-49;
  makePlot(host,width,height);
  host.setAttribute('aria-label','每個點是一個光柵移動段。移到點上或使用方向鍵查看刺激明細。');
  const values=rows.map(e=>e[state.metric]);
  const lo=Math.min(0,...values),hi=Math.max(0,...values);
  const step=niceStep(Math.max(5,hi-lo),5);
  const ymin=Math.floor((lo-step*.03)/step)*step, ymax=Math.ceil((hi+step*.03)/step)*step;
  const X=x=>left+(x+40)/80*(right-left), Y=y=>bottom-(y-ymin)/(ymax-ymin)*(bottom-top);
  chartText(host,left,17,state.metric==='y'?'移動期果蠅平均轉速（°/s）':'相對移動前的轉速變化（°/s）',{'text-anchor':'start',class:'axis-label'});
  for(let tick=ymin;tick<=ymax+step/10;tick+=step){
    chartLine(host,left,Y(tick),right,Y(tick),tick===0?'zeroline':'gridline');
    chartText(host,left-7,Y(tick)+4,fmt(tick,0),{'text-anchor':'end'});
  }
  chartLine(host,X(0),top,X(0),bottom,'gridline');
  const tickStep=width<560?12:6;
  for(let v=-36;v<=36;v+=tickStep)chartText(host,X(v),bottom+18,signed(v,0));
  chartText(host,(left+right)/2,height-4,'光柵設定速度（°/s）',{class:'axis-label'});
  if(!rows.length){chartText(host,(left+right)/2,(top+bottom)/2,'目前條件沒有資料');return;}
  const defs=svg('defs'),clip=svg('clipPath',{id:'fe-fit-clip'});
  clip.append(svg('rect',{x:left,y:top,width:right-left,height:bottom-top}));defs.append(clip);host.append(defs);
  for(const fly of gridSamples){
    const batch=rows.filter(e=>e.fly===fly), fit=stats(batch);
    if(!Number.isFinite(fit.m))continue;
    const speeds=batch.map(e=>e.x), x1=Math.min(...speeds),x2=Math.max(...speeds);
    chartLine(host,X(x1),Y(fit.m*x1+fit.b),X(x2),Y(fit.m*x2+fit.b),'',{
      stroke:symbolStyle[fly].color,'stroke-width':1.5,'stroke-dasharray':symbolStyle[fly].dash,'clip-path':'url(#fe-fit-clip)'});
  }
  const columns=new Map();
  for(const p of rows){
    if(!columns.has(p.x))columns.set(p.x,[]);
    columns.get(p.x).push({p,y:Y(p[state.metric])});
  }
  for(const [speed,column] of columns){
    for(const item of spreadColumn(column,Math.min(22,(X(6)-X(0))*.39))){
      point(host,item.p,X(speed)+item.dx,item.y,state.metric,'光柵 '+signed(speed,0)+'、果蠅 '+signed(item.p[state.metric])+' °/s');
    }
  }
}
const coefficients=[
  {name:'Pearson r',field:'r',low:-1},
  {name:'Spearman ρ',field:'rho',low:-1},
  {name:'線性迴歸 R²',field:'r2',low:0}
];
function drawTrialPlot(host,width,trials){
  const stacked=width<690, panelHeight=stacked?175:273;
  const height=stacked?3*panelHeight:panelHeight, panelWidth=stacked?width:width/3;
  makePlot(host,width,height);
  host.setAttribute('aria-label','每個 trial 的 Pearson r、Spearman ρ 及線性迴歸 R²。');
  for(const [i,coef] of coefficients.entries()){
    const ox=stacked?0:i*panelWidth, oy=stacked?i*panelHeight:0;
    const left=ox+36,right=ox+panelWidth-12,top=oy+30,bottom=oy+panelHeight-42;
    const X=t=>left+(t-.63)/2.74*(right-left),Y=v=>bottom-(v-coef.low)/(1-coef.low)*(bottom-top);
    chartText(host,left,oy+16,coef.name,{'text-anchor':'start',class:'axis-label'});
    for(let v=coef.low;v<=1;v+=.5){
      chartLine(host,left,Y(v),right,Y(v),v===0?'zeroline':'gridline');
      chartText(host,left-5,Y(v)+4,fmt(v,1),{'text-anchor':'end'});
    }
    for(const t of [1,2,3])chartText(host,X(t),bottom+17,id2(t));
    chartText(host,(left+right)/2,bottom+35,'trial 編號',{class:'axis-label'});
    for(const t of trials){
      const value=t.fit[coef.field];
      if(Number.isFinite(value))point(host,t,X(t.trial+symbolStyle[t.fly].offset),Y(value),coef.field,coef.name+' '+fmt(value,3));
    }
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
  addText(dest,'h3',label(p));
  if(p.epoch){
    dest.append(itemList([['trial 內時間',fmt(p.start,1)+'–'+fmt(p.start+5,1)+' s'],
      ['光柵設定速度',signed(p.x,0)+' °/s'],['控制器位置推算速度',signed(p.speedAck)+' °/s'],
      ['移動期果蠅平均轉速',signed(p.y)+' °/s'],['移動前 1 秒果蠅轉速',signed(p.base)+' °/s'],
      ['轉速變化',signed(p.delta)+' °/s'],['沿刺激方向的校正反應',signed(p.aligned)+' °/s'],
      ['移動段有效時間',fmt(p.valid,2)+' s'],['行走時間占比',fmt(p.walk)+'%'],
      ['行走時平均前進速度',Number.isFinite(p.walkSpeed)?fmt(p.walkSpeed,2)+' mm/s':'無行走']]));
    trace(dest,p);
  }else{
    const file=report.trials.find(t=>t.cond==='grid'&&t.date===p.rows[0].date&&t.fly===p.fly&&t.trial===p.trial);
    dest.append(itemList([['刺激段',p.n],['Pearson r',fmt(p.fit.r,3)],['Spearman ρ',fmt(p.fit.rho,3)],
      ['線性迴歸 R²',fmt(p.fit.r2,3)],['線性迴歸斜率',fmt(p.fit.m,2)],['同向段數',p.fit.positive+' / '+p.n],
      ['平均同向反應',signed(p.fit.aligned)+' °/s'],['整個 trial 的行走占比',fmt(100*file.walkS/file.valid)+'%'],
      ['行走時平均前進速度',fmt(file.walk?.[0],2)+' mm/s']]));
    addText(dest,'p','點選這個點可展開 '+p.n+' 段刺激。','hint');
  }
}
function placeTooltip(){
  if(!activeMark||window.matchMedia('(max-width: 680px), (pointer: coarse)').matches)return;
  const tip=$('grid-tooltip'), box=activeMark.node.getBoundingClientRect();
  const cx=(box.left+box.right)/2,cy=(box.top+box.bottom)/2;
  if(cy<0||cy>window.innerHeight){hidePoint();return;}
  const gap=15,pad=8;
  const left=cx+gap+tip.offsetWidth<=window.innerWidth-pad?cx+gap:cx-gap-tip.offsetWidth;
  tip.style.left=Math.max(pad,Math.min(left,window.innerWidth-tip.offsetWidth-pad))+'px';
  tip.style.top=Math.max(pad,Math.min(cy-34,window.innerHeight-tip.offsetHeight-pad))+'px';
}
function showPoint(item){
  if(activeMark!==item){
    if(activeMark){activeMark.node.classList.remove('selected');activeMark.node.removeAttribute('aria-describedby');}
    const previous=$('scatter').querySelector('[tabindex="0"]');
    if(previous)previous.setAttribute('tabindex','-1');
    activeMark=item;
    item.node.setAttribute('tabindex','0');item.node.setAttribute('aria-describedby','grid-tooltip');
    item.node.classList.add('selected');
    $('grid-tooltip').hidden=false;
    detail(item.p);
  }
  placeTooltip();
}
function hidePoint(){
  if(activeMark){activeMark.node.classList.remove('selected');activeMark.node.removeAttribute('aria-describedby');}
  activeMark=null;pinned=false;$('grid-tooltip').hidden=true;
}
function nearestMark(event){
  const host=$('scatter'),pt=host.createSVGPoint();
  pt.x=event.clientX;pt.y=event.clientY;
  const local=pt.matrixTransform(host.getScreenCTM().inverse());
  let best=null,dist=event.pointerType==='touch'?19:10;
  for(const item of marks){
    const d=Math.hypot(item.x-local.x,item.y-local.y);
    if(d<dist){dist=d;best=item;}
  }
  return best;
}
function activate(item){
  if(item.p.epoch){pinned=true;showPoint(item);return;}
  state.view='epochs';state.fly=String(item.p.fly);state.trial=String(item.p.trial);
  render();
  const first=marks.find(m=>m.p.epoch===1);
  if(first){first.node.focus({preventScroll:true});pinned=true;showPoint(first);}
}
function render(){
  hidePoint();marks=[];
  const rows=filtered(),trials=trialRows(rows),byEpoch=state.view==='epochs';
  for(const k of ['fly','trial','metric'])$(k).value=state[k];
  $('view-epochs').setAttribute('aria-pressed',String(byEpoch));
  $('view-trials').setAttribute('aria-pressed',String(!byEpoch));
  $('plot-title').textContent=byEpoch?'每點一個 5 秒移動段':'各 trial 的相關與迴歸';
  $('plot-count').textContent=trials.length+' 個 trial · '+rows.length+' 段';
  $('graph-note').textContent=byEpoch?
    '直線為各隻的線性迴歸。同速且轉速接近的點在橫向略微錯開，明細顯示實際設定速度。':
    '每點使用同一 trial 內的刺激段。點選可展開該 trial，方向鍵可逐點查看。';
  const host=$('scatter'),width=Math.max(250,Math.round(host.parentElement.clientWidth));
  if(byEpoch)drawEpochPlot(host,width,rows);else drawTrialPlot(host,width,trials);
  const legend=$('fit-legend');legend.replaceChildren();
  for(const fly of gridSamples){
    const group=rows.filter(e=>e.fly===fly);
    if(!group.length)continue;
    const symbol={2:'●',3:'◇',7:'▲'}[fly],s=stats(group);
    const entry=addText(legend,'span',symbol+' '+sampleName(fly)+(byEpoch?'　R² '+fmt(s.r2,3):''));
    entry.style.color=symbolStyle[fly].color;
  }
  measure($('stats'),rows,'目前範圍的個體內相關與線性迴歸');
}
for(const name of ['fly','trial','metric']){
  $(name).addEventListener('change',event=>{state[name]=event.target.value;render();});
}
$('view-epochs').addEventListener('click',()=>{state.view='epochs';render();});
$('view-trials').addEventListener('click',()=>{state.view='trials';render();});
$('show-all').addEventListener('click',()=>{
  Object.assign(state,{view:'epochs',fly:'all',trial:'all',metric:'y'});render();
});
const scatter=$('scatter');
scatter.addEventListener('pointermove',event=>{
  if(event.pointerType==='touch')return;
  const item=nearestMark(event);
  if(item){
    if(item!==activeMark)pinned=false;
    showPoint(item);
  }else if(!pinned)hidePoint();
});
scatter.addEventListener('pointerleave',()=>{if(!pinned)hidePoint();});
scatter.addEventListener('click',event=>{
  const item=nearestMark(event);
  if(item)activate(item);else hidePoint();
});
document.addEventListener('pointerdown',event=>{
  if(activeMark&&!scatter.contains(event.target)&&!$('grid-tooltip').contains(event.target))hidePoint();
});
window.addEventListener('scroll',()=>{if(activeMark)placeTooltip();},{passive:true});
let prevWidth=0;
new ResizeObserver(entries=>{
  const width=Math.round(entries[0].contentRect.width);
  if(width!==prevWidth){prevWidth=width;render();}
}).observe($('plot-box'));
render();

$('baseline-example').addEventListener('click',()=>{
  Object.assign(state,{view:'epochs',fly:'2',trial:'1',metric:'delta'});
  render();
  $('plot-box').scrollIntoView({block:'center',behavior:'instant'});
  const example=marks.find(m=>m.p.epoch===2);
  if(example){example.node.focus({preventScroll:true});pinned=true;showPoint(example);}
});
