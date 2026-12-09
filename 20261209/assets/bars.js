(function () {
  'use strict';
  const root = document.getElementById('new-bars');
  if (!root) return;
  const flies = BarViewData;
  const stageNames = ['條紋呈現', '熄燈'];
  const colors = ['#126e66', '#a14d2e'];
  const svgNS = 'http://www.w3.org/2000/svg';
  const finite = Number.isFinite;
  const fmt = (n, places) => finite(n) ? n.toFixed(places) : '—';

  function make(tag, attrs = {}, text) {
    const el = document.createElement(tag);
    for (const [k, value] of Object.entries(attrs)) el.setAttribute(k, value);
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function svg(tag, attrs, parent, text) {
    const el = document.createElementNS(svgNS, tag);
    for (const [k, value] of Object.entries(attrs)) el.setAttribute(k, value);
    if (text !== undefined) el.textContent = text;
    parent.append(el);
    return el;
  }
  function select(label, id, parent) {
    const el = make('select', {id});
    const box = make('label', {for: id}, label);
    box.append(el); parent.append(box);
    return el;
  }
  function drawBase(figure, width, title) {
    const plot = document.createElementNS(svgNS, 'svg');
    plot.setAttribute('class', 'bar-plot'); plot.setAttribute('viewBox', '0 0 ' + width + ' 250');
    plot.setAttribute('role', 'img'); plot.setAttribute('aria-label', title);
    svg('title', {}, plot, title);
    figure.replaceChildren(plot);
    return plot;
  }
  function figure(title, caption, parent) {
    const el = make('figure');
    const area = make('div');
    el.append(make('h4', {}, title), area, make('figcaption', {}, caption));
    parent.append(el); return area;
  }
  function paths(points, project, formulaColumn, plot) {
    let last = null;
    let path = [];
    function flush() {
      if (path.length === 1) {
        svg('circle', {cx:path[0][0], cy:path[0][1], r:2, fill:colors[last[0]]}, plot);
      } else if (path.length) {
        svg('polyline', {points:path.map(pair => pair.join(',')).join(' '),
          class:last[0] === 0 ? 'bar-on-line' : 'bar-off-line'}, plot);
      }
      path = [];
    }
    for (const p of points) {
      const xy = project(p);
      if (!xy || !xy.every(finite)) {
        flush(); last = null;
        continue;
      }
      const breakAngle = last && formulaColumn !== null && Math.abs(p[formulaColumn] - last[formulaColumn]) > 180;
      if (last && (last[0] !== p[0] || last[1] !== p[1] || p[2] - last[2] > 1.01 || breakAngle)) flush();
      path.push(xy.map(v => +v.toFixed(2))); last = p;
    }
    flush();
  }
  function stepAtLeast(v) {
    const base = 10 ** Math.floor(Math.log10(v));
    return base * [1, 2, 2.5, 5, 10].find(m => m * base >= v);
  }
  function trajectory(area, points, title) {
    const plot = drawBase(area, 380, title);
    const valid = points.filter(p => finite(p[3]) && finite(p[4]));
    if (!valid.length) {svg('text',{x:85,y:120},plot,'此 trial 缺少有效位置'); return;}
    const left = 54, right = 364, top = 18, bottom = 199;
    const xVals = [0,...valid.map(p => p[3])], yVals = [0,...valid.map(p => p[4])];
    const loX = Math.min(...xVals), hiX = Math.max(...xVals), loY = Math.min(...yVals), hiY = Math.max(...yVals);
    const cx = (loX + hiX) / 2, cy = (loY + hiY) / 2;
    const scale = Math.min((right-left)/Math.max(5,1.13*(hiX-loX)),(bottom-top)/Math.max(5,1.13*(hiY-loY)));
    const X = x => (left+right)/2 + (x-cx)*scale, Y = y => (bottom+top)/2 - (y-cy)*scale;
    const step = stepAtLeast(48/scale);
    const xRadius = (right-left)/(2*scale), yRadius = (bottom-top)/(2*scale);
    for (let n = Math.ceil((cx-xRadius)/step); n <= Math.floor((cx+xRadius)/step); n++) {
      const value = +(n*step).toFixed(2), x = X(value);
      svg('line',{x1:x,x2:x,y1:top,y2:bottom,class:n?'bar-gridline':'bar-axis'},plot);
      svg('text',{x,y:bottom+16,'text-anchor':'middle'},plot,value);
    }
    for (let n = Math.ceil((cy-yRadius)/step); n <= Math.floor((cy+yRadius)/step); n++) {
      const value = +(n*step).toFixed(2), y = Y(value);
      svg('line',{x1:left,x2:right,y1:y,y2:y,class:n?'bar-gridline':'bar-axis'},plot);
      svg('text',{x:left-8,y:y+4,'text-anchor':'end'},plot,value);
    }
    const xy = p => finite(p[3]) && finite(p[4]) ? [X(p[3]),Y(p[4])] : null;
    paths(points, xy, null, plot);
    const first = valid[0], end = valid[valid.length-1];
    svg('circle',{cx:X(first[3]),cy:Y(first[4]),r:4,fill:'white',stroke:colors[first[0]],'stroke-width':2},plot);
    svg('rect',{x:X(end[3])-2.7,y:Y(end[4])-2.7,width:5.4,height:5.4,fill:colors[end[0]]},plot);
    svg('text',{x:(left+right)/2,y:238,'text-anchor':'middle'},plot,'虛擬 X（mm）');
    svg('text',{transform:'translate(13,108) rotate(-90)','text-anchor':'middle'},plot,'虛擬 Y（mm）');
  }
  function angles(area, points, walking, title) {
    const plot = drawBase(area, 480, title);
    const left=52,right=462,top=31,bottom=199;
    const X=t=>left+(right-left)*t/80, Y=a=>top+(180-a)*(bottom-top)/360;
    svg('rect',{x:left,y:top,width:X(60)-left,height:bottom-top,fill:'#f1f7f4'},plot);
    svg('rect',{x:X(60),y:top,width:right-X(60),height:bottom-top,fill:'#f9f1e9'},plot);
    for (const value of [-180,-90,0,90,180]) {
      const y=Y(value);
      svg('line',{x1:left,x2:right,y1:y,y2:y,class:value?'bar-gridline':'bar-axis'},plot);
      svg('text',{x:left-6,y:y+4,'text-anchor':'end'},plot,value+'°');
    }
    for (const t of [0,20,40,60,80]) {
      const x=X(t);
      svg('line',{x1:x,x2:x,y1:top,y2:bottom,class:t===60?'bar-axis':'bar-gridline'},plot);
      svg('text',{x,y:bottom+16,'text-anchor':'middle'},plot,t);
    }
    svg('text',{x:X(30),y:20,'text-anchor':'middle',class:'bar-phase'},plot,stageNames[0]);
    svg('text',{x:X(70),y:20,'text-anchor':'middle',class:'bar-phase'},plot,stageNames[1]);
    const col=walking?6:5;
    paths(points, p=>finite(p[col])?[X(p[2]),Y(p[col])]:null, col, plot);
    if (!points.some(p=>finite(p[col]))) svg('text',{x:(left+right)/2,y:112,'text-anchor':'middle'},plot,'此 trial 無可用方位');
    svg('text',{x:(left+right)/2,y:238,'text-anchor':'middle'},plot,'自條紋呈現起算（秒）');
  }
  function tableFor(trial, fly, no) {
    const table=make('table',{'aria-label':fly+' trial '+no+' 的整段集中度與有效時間'});
    const head=table.createTHead().insertRow();
    ['完整時段','有效追蹤（s）','有效行走（s）','行走比例','全時段 R₁','有效行走 R₁'].forEach(key=>head.append(make('th',{scope:'col'},key)));
    const body=table.createTBody();
    ['on','off'].forEach((key,i)=>{
      const row=body.insertRow(); row.append(make('th',{scope:'row'},stageNames[i]));
      const s=trial.states[key] || [];
      [fmt(s[0],1),fmt(s[1],1),finite(s[2])?fmt(s[2],1)+'%':'—',fmt(s[3],3),fmt(s[4],3)]
        .forEach(value=>row.append(make('td',{},value)));
    });
    return table;
  }

  let sample;
  const nav=make('div',{class:'bar-modes',role:'group','aria-label':'單條分析圖版'});
  const modeNames={radar:'雷達圖與軌跡',heat:'速度 × 航向熱圖',poster:'ON／OFF 逐 trial',r:'集中度與偏好角',control:'前方停留與打亂'};
  const buttons={};
  let panel='radar';
  for (const [mode,label] of Object.entries(modeNames)) {
    const button=make('button',{type:'button','aria-pressed':mode===panel,'data-bar-panel':mode},label);
    button.addEventListener('click',()=>{panel=mode; render();});
    nav.append(button); buttons[mode]=button;
  }
  const viewTools=make('div',{class:'bar-toolbar'});
  const stepper=make('div',{class:'bar-stepper'}); viewTools.append(stepper);
  const trial=select('Trial','bar-view-trial',stepper);
  const prev=make('button',{type:'button','aria-label':'上一個 trial',title:'上一個 trial'},'‹');
  const next=make('button',{type:'button','aria-label':'下一個 trial',title:'下一個 trial'},'›');
  stepper.append(prev,next);
  const stage=select('顯示時段','bar-view-stage',viewTools);
  for (const [v,label] of [['on','刺激期 ON'],['off','全暗期 OFF'],['both','ON 與 OFF 並列']]) stage.add(new Option(label,v));
  const more=make('details',{class:'bar-extra'});
  more.append(make('summary',{},'刺激至熄燈的連續軌跡與相對方位'));
  const extraTools=make('div',{class:'bar-toolbar'}); more.append(extraTools);
  const sampling=select('方位取樣','bar-view-angle-source',extraTools);
  sampling.add(new Option('全部有效時間','all')); sampling.add(new Option('有效行走片段','walk'));
  const legend=make('div',{class:'bar-legend'});
  legend.append(make('span',{class:'bar-key'},'條紋呈現 0–60 s'),make('span',{class:'bar-key off'},'熄燈 60–80 s'));
  const views=make('div',{class:'bar-views'});
  const xy=figure('虛擬行走軌跡','X、Y 等比例，每秒一點。',views);
  xy.after(window.FEFigureKey([{label:'首個有效位置',shape:'point',marker:'circle',fill:'white'},
                              {label:'末個有效位置',shape:'point',marker:'square'}]));
  const theta=figure('條紋相對方位','0° 為正前方。熄燈後沿用最後條紋位置作為虛擬參考。',views);
  const results=make('div',{class:'bar-table-scroll'});
  more.append(legend,views);
  const radar=make('div',{class:'bar-radar-host'});
  const pane=make('div',{class:'bar-workpane'});
  const overview=make('details',{class:'bar-extra'});
  overview.append(make('summary',{},'十個 trial 的軌跡、活動度與繞圈'));
  const overviewBody=make('div',{}); overview.append(overviewBody);
  root.replaceChildren(nav,viewTools,pane,overview);
  function updateContinuous() {
    const no=trial.value, data=flies[sample].trials[no];
    const desc=sample+' · trial '+String(no).padStart(2,'0');
    trajectory(xy,data.points,desc+' 的虛擬行走軌跡');
    angles(theta,data.points,sampling.value==='walk',desc+' 的條紋相對方位');
  }
  function updateTrial() {
    const no=trial.value,data=flies[sample].trials[no];
    window.renderBarRadar(radar,sample,Number(no),stage.value);
    results.replaceChildren(tableFor(data,sample,no));
    prev.disabled=trial.selectedIndex===0; next.disabled=trial.selectedIndex===trial.length-1;
    if (more.open) updateContinuous();
  }
  function updateOverview() {
    overviewBody.replaceChildren();
    const trials=flies[sample].trials, orbital=window.barPosterTrials(sample);
    const pathsHolder=make('div',{class:'bar-minis'});
    let extent=1;
    Object.values(trials).forEach(t=>t.points.forEach(p=>{extent=Math.max(extent,Math.abs(p[3]),Math.abs(p[4]));}));
    const scale=51/extent;
    const pick=n=>{panel='radar';trial.value=String(n);render();nav.scrollIntoView({block:'start'});};
    for (const [no,t] of Object.entries(trials)) {
      const b=make('button',{type:'button','aria-label':'查看 trial '+no+' 的雷達圖與軌跡'});
      const display=document.createElementNS(svgNS,'svg');
      display.setAttribute('viewBox','0 0 120 126');
      svg('line',{x1:4,x2:116,y1:58,y2:58,stroke:'#dce5df'},display);
      svg('line',{x1:60,x2:60,y1:2,y2:113,stroke:'#dce5df'},display);
      paths(t.points,p=>[60+p[3]*scale,58-p[4]*scale],null,display);
      svg('circle',{cx:60,cy:58,r:2.1,fill:'#243b32'},display);
      svg('text',{x:60,y:123,'text-anchor':'middle'},display,'Trial '+String(no).padStart(2,'0'));
      b.append(display); pathsHolder.append(b); b.addEventListener('click',()=>pick(no));
    }
    overviewBody.append(pathsHolder,window.FEFigureKey([{label:'條紋呈現',color:colors[0]},{label:'熄燈後',color:colors[1],dash:'4 3'}]),
      make('p',{class:'bar-method'},'十個 trial 共用座標，從十字交點到任一軸端約 '+fmt(56/scale,0)+' mm。點圖可看單一 trial。'));
    const scroller=make('div',{class:'bar-table-scroll'}), t=make('table',{});
    const head=t.createTHead().insertRow();
    ['Trial','刺激期行走','偏好角','全時段／行走 R₁','路程（mm）','淨轉率（°/min）','繞圈','前進－轉向斜率（°/mm）'].forEach(s=>head.append(make('th',{scope:'col'},s)));
    const body=t.createTBody();
    for (const o of orbital) {
      const s=trials[o.trial].states.on,r=body.insertRow(); r.append(make('th',{scope:'row'},String(o.trial).padStart(2,'0')));
      [fmt(s[2],1)+'%',fmt(s[5],1)+'°',fmt(s[3],3)+'／'+fmt(s[4],3),fmt(o.distance,1),fmt(o.netRate,1),o.loop?'是':'否',fmt(o.slope,2)]
        .forEach(v=>r.insertCell().textContent=v);
    }
    scroller.append(t);
    overviewBody.append(scroller,make('p',{class:'bar-method'},'表內取完整刺激期。淨轉率絕對值 >360°/min 的 trial 標記為繞圈。斜率取有效行走片段，單位為 °/mm。'));
  }
  function render() {
    for (const [name,b] of Object.entries(buttons)) b.setAttribute('aria-pressed',String(name===panel));
    viewTools.hidden=panel!=='radar';
    if (panel==='radar') {
      pane.replaceChildren(radar,results,make('p',{class:'bar-method'},'R₁ 以有效時間加權。整段行走未滿 5 秒的有效行走 R₁ 顯示為「—」。'),more);
      updateTrial();
    } else {
      pane.replaceChildren();
      const handlers={heat:window.renderBarAngles,poster:window.renderBarPoster,r:window.renderBarConcentration,control:window.renderBarControl};
      handlers[panel](pane,sample);
    }
  }
  function chooseFly(id, requestedMode) {
    if (!Object.hasOwn(flies,id)) return;
    const changedAssay = !sample || flies[sample].condition !== flies[id].condition;
    sample = id;
    if (requestedMode) panel=requestedMode;
    else if (changedAssay) panel=flies[id].condition==='light'?'r':'control';
    trial.replaceChildren();
    Object.keys(flies[sample].trials).sort((a,b)=>a-b)
      .forEach(n=>trial.add(new Option(String(n).padStart(2,'0'),n)));
    buttons.control.textContent=flies[sample].condition==='random'?'前方停留與隨機起始':'前方停留與打亂';
    render();
    if (overview.open) updateOverview();
  }
  function step(n) {trial.selectedIndex+=n; updateTrial();}
  trial.addEventListener('change',updateTrial);
  stage.addEventListener('change',updateTrial); sampling.addEventListener('change',updateContinuous);
  overview.addEventListener('toggle',()=>{if (overview.open) updateOverview();});
  more.addEventListener('toggle',()=>{if (more.open) updateContinuous();});
  prev.addEventListener('click',()=>step(-1)); next.addEventListener('click',()=>step(1));
  window.selectBarSample = chooseFly;
})();
