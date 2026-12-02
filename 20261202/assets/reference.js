'use strict';
(()=>{
const $=id=>document.getElementById(id);
const screen=FEData["screen-data"];
const landmark=FEData["landmark-data"];
const sessions=new Map(landmark.sessions.map(s=>[s.key,s]));
const kind={dark:'單暗條',random:'單暗條・隨機起始',light:'單亮條',film:'行為攝影'};
const f=(x,d=1)=>Number.isFinite(x)?x.toFixed(d).replace('-','−'):'—';
const pad=n=>String(n).padStart(2,'0');
const stateName=k=>k==='on'?'刺激期 ON':'全暗期 OFF';
let summary='pairs',panel='radar';
function show(name,visible){$(name).hidden=!visible;}
function buttons(selector,key,attr){document.querySelectorAll(selector).forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[attr]===key)));}
function inject(im,id,alt){
 const source=FEFigures[id];
 if(!source)throw Error('Missing report figure: '+id);
 if(im.dataset.ref!==id){im.src=source;im.dataset.ref=id;}
 im.alt=alt;
}
function filter(){
 const v=$('screen-filter').value;let count=0;
 document.querySelectorAll('#screen-main tr[data-screen-id]').forEach(r=>{
  const show=v==='all'||v==='pass'&&r.dataset.tier==='pass'||v==='highlight'&&r.dataset.highlight==='1'||v==='review'&&r.dataset.tier!=='pass';
  r.hidden=!show;if(show)count++;
 });
 $('screen-count').textContent=count+' / 9 場';
}
$('screen-filter').addEventListener('change',filter);
function renderRandomTable(number) {
  const session = landmark.sessions.find(s => s.group === 'random' && s.sid === Number(number));
  const body = $('random-points-body');
  const rows = document.createDocumentFragment();
  let forward = 0;
  for (const trial of session.rows) {
    const late = trial.win.on;
    if (Math.abs(late.angle) < 30) forward++;
    const row = document.createElement('tr');
    const key = document.createElement('th');
    key.scope = 'row';
    key.textContent = pad(trial.trial);
    row.append(key);
    for (const value of [trial.init, late.angle, late.absAngle, late.front]) {
      row.insertCell().textContent = f(value, 1);
    }
    rows.append(row);
  }
  body.replaceChildren(rows);
  $('random-points-title').textContent = sessionLabelFor(session) + ' 的 ' + session.rows.length + ' 個 trial';
  $('random-outcome').textContent = '末 20 秒的平均方位落在前方 ' + forward + '/' + session.rows.length + ' 個 trial。';
}

function cohort(){
 const k=$('group-dark').value,scope=$('group-scope').value,rand=$('rand-fly').value;
 const compare=summary==='pairs'||summary==='heading';
 show('group-dark-label',compare);show('group-scope-label',compare);show('rand-fly-label',summary==='random');
 buttons('[data-summary]',summary,'summary');
 show('fixation-method',summary==='fixation');show('random-method',summary==='random');
 if(summary==='random')renderRandomTable(rand);
 let id='group-'+summary,cap,alt;
 if(compare){
  id+='-'+k+'-'+scope;
  const cs=Object.values(screen.bar).filter(s=>(s.group===k||s.group==='light')&&(scope==='all'||s.tier==='pass'));
  const counts='亮條 '+cs.filter(s=>s.group==='light').length+' 隻，暗條 '+cs.filter(s=>s.group===k).length+' 隻。';
  if(summary==='pairs'){alt='單亮條與暗條關燈前後的全時段 R₁、有效行走 R₁ 與行走時間比例';cap=counts+' 由左至右為全時段 R₁、有效行走 R₁ 及行走時間。圖上標示各指標的配對 trial 數。細線與圓點代表單隻，粗線與菱形代表各隻等權平均。';}
  else{alt='刺激期條紋方位分布、全時段 R₁ 與有效行走 R₁';cap=counts+' 左圖的 0° 為正前方，色帶為 trial 間 ±1 SEM。中、右圖每點一個 trial，黑線為中位數。分母為記錄數，分子為可計算的 trial 數。';}
 }else if(summary==='fixation'){
  alt='六隻果蠅的前方時間、全時段 R₁ 及有效行走 R₁ 與各自的打亂對照';
  cap='左、中圖的藍線與右圖的綠線為實測，灰線為 1,000 次打亂的平均。右圖用同一批合格 trial 比較實測與打亂後的有效行走 R₁。左圖的星號是 B01 前方停留的 BH 校正結果（p = 0.018）。';
 }else{
  id+='-'+rand;alt='起始角與刺激末 20 秒方位的散點圖，以及條紋距正前方的角度時程';
  cap='每點一個 trial。右圖色帶為 10 個 trial 間的 ±1 SEM。0° 代表暗條位於果蠅正前方。';
 }
 inject($('group-figure'),id,alt);$('group-cap').textContent=cap;
}
document.querySelectorAll('[data-summary]').forEach(b=>b.addEventListener('click',()=>{summary=b.dataset.summary;cohort();}));
['group-dark','group-scope','rand-fly'].forEach(id=>$(id).addEventListener('change',cohort));
function trialList(s,a){
 const tab=document.createElement('table');tab.className='data-table';
 const row=tab.createTHead().insertRow();
 for(const col of ['trial','行走時間','刺激期偏好角','整段刺激 R₁','整段刺激有效行走 R₁','配對窗 R₁（ON → OFF）','配對窗有效行走 R₁（ON → OFF）','繞圈']){
  const h=document.createElement('th');h.scope='col';h.textContent=col;row.append(h);
 }
 const body=tab.createTBody();
 s.rows.forEach(r=>{
  const x=a.byTrial.find(v=>v.no===r.trial),tr=body.insertRow();tr.dataset.trial=String(r.trial);
  const button=document.createElement('button');button.className='row-link';button.type='button';button.textContent=pad(r.trial);
  button.addEventListener('click',()=>{panel='radar';selectValue('track-trial',String(r.trial));$('direction').scrollIntoView({block:'start'});});
  const head=document.createElement('th');head.scope='row';head.append(button);tr.append(head);
  const pair=field=>['on','off'].map(stage=>f(r.win[stage][field],2)).join(' → ');
  const vals=[f(x.walk)+'%'+(x.walk>=20?' ✓':''),f(r.full.on.angle)+'°',f(r.full.on.R,2),f(r.full.on.Rwalk,2),r.paired?pair('R'):'—',walkingPair(r)?pair('Rwalk'):'—',x.circle?'是':'否'];
  vals.forEach(v=>{const c=tr.insertCell();c.textContent=v;});
 });
 const wrap=document.createElement('div');wrap.className='scroll';wrap.append(tab);$('screen-trials').replaceChildren(wrap);
}
let lastSession=null;
function individual(){
 const key=$('track-session').value,s=sessions.get(key),a=screen.bar[key],t=Number($('track-trial').value);
 const chosen=$('notebook-stage').value,stages=chosen==='both'?['on','off']:[chosen],metric=$('notebook-metric').value;
 buttons('[data-panel]',panel,'panel');show('notebook-metric-label',panel==='heat');show('notebook-stage-label',panel!=='poster');show('trial-pick-label',panel==='radar'||$('extra-charts').open);
 const host=$('notebook-figs');host.replaceChildren();
 host.className='notebook-figs '+(panel==='heat'&&stages.length===2?'two-heat':'');
 const sessionLabel=sessionLabelFor(s)+' · '+kind[s.group]+' · test '+s.test.slice(-2);
 const add=(id,alt,details)=>{
   const fig=document.createElement('figure'),b=document.createElement('button'),im=new Image();
   b.type='button';b.className='chart-zoom';b.dataset.zoom='';b.setAttribute('aria-label','放大'+alt);inject(im,id,alt);b.append(im);fig.append(b);host.append(fig);
   if(details){const cap=document.createElement('figcaption');cap.textContent=details;fig.append(cap);}
 };
 let caption;
 if(panel==='poster'){
  add('poster-'+key,sessionLabel+'，ON/OFF 配對散點與時間熱圖');
  caption='A、C 的空心圓是全時段 R₁，綠色菱形是有效行走 R₁。B 為行走時間，C 為 ON/OFF 比值（行走各加 1 個百分點）。D–F 每格 2 秒，0 秒關燈。E、F 使用相同 R₁ 色階，有效行走時間為零的格子顯示灰色。';
 }else if(panel==='heat'){
  for(const st of stages)add('heat-'+key+'-'+metric+'-'+st,sessionLabel+'，'+stateName(st)+' 的速度機率熱圖');
  caption='上圖為每 5° 的航向停留比例。下圖色階為該狀態總有效時間的百分比（對數）。ON、OFF 共用速度範圍與色階，圖內標示超過顯示上限的時間。';
 }else{
  const full=s.rows.find(r=>r.trial===t).full;
  for(const st of stages){
   const v=full[st];
   add('radar-'+key+'-'+pad(t)+'-'+st,sessionLabel+'，trial '+pad(t)+'，'+stateName(st)+' 的方位、航向與軌跡',
       stateName(st)+'　全時段 R₁ '+f(v.R,2)+'　有效行走 R₁ '+f(v.Rwalk,2)+'（行走 '+f(v.walkS,1)+' 秒）');
  }
  const v=a.byTrial[t-1];caption='trial '+pad(t)+' 行走 '+f(v.walk)+'%。左為條紋方位停留比例（OFF 為虛擬方位），中央為航向隨時間的變化，右為平面軌跡。淺藍是原始值，深藍是 LOWESS。';
 }
 $('notebook-cap').textContent=sessionLabel+'。'+caption;
 if(lastSession!==key){trialList(s,a);lastSession=key;}
}
document.querySelectorAll('[data-panel]').forEach(b=>b.addEventListener('click',()=>{panel=b.dataset.panel;individual();}));
['track-session','track-trial','notebook-stage','notebook-metric'].forEach(id=>$(id).addEventListener('change',individual));
$('extra-charts').addEventListener('toggle',()=>show('trial-pick-label',panel==='radar'||$('extra-charts').open));
function selectValue(id,v){const s=$(id);s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}));}
function gridFigure(){
 const k=$('grid-ref-sample').value,t=$('grid-ref-trial').value,a=screen.grid[k];
 inject($('grid-reference'),'grid-'+k+'-'+t,specimenId(a.date,a.sid)+' 光柵方向與果蠅轉向的逐幀一致率');
}
['grid-ref-sample','grid-ref-trial'].forEach(id=>$(id).addEventListener('change',gridFigure));
document.querySelectorAll('[data-inspect]').forEach(b=>b.addEventListener('click',()=>{
 const key=b.dataset.inspect;
 if(screen.grid[key]){
   $('view-trials').click();selectValue('fly',String(screen.grid[key].sid));selectValue('trial','all');selectValue('grid-ref-sample',key);selectValue('grid-ref-trial','all');$('grating').scrollIntoView({block:'start'});
 }else{panel='radar';selectValue('track-session',key);selectValue('track-trial','1');selectValue('notebook-stage','on');$('direction').scrollIntoView({block:'start'});}
}));
const dialog=$('drawing-dialog'),full=$('drawing-full');
function enlarge(im){
 if(!im?.src)return;full.src=im.src;full.alt=im.alt;$('drawing-title').textContent=im.alt;dialog.showModal();
}
document.addEventListener('click',e=>{const z=e.target.closest('[data-drawing],[data-zoom]');if(z)enlarge(z.querySelector('img'));});
$('drawing-close').addEventListener('click',()=>dialog.close());dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});
filter();cohort();individual();gridFigure();
})();
