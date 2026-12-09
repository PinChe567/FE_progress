(() => {
  'use strict';
  const source = window.CohortBarBearings;
  const labels = {light:'固定亮條', dark:'固定暗條', random:'隨機起始暗條'};
  const stages = {on:'刺激期 ON', off:'全暗期 OFF'};
  const preferences = new WeakMap();
  function add(parent, name, content, className) {
    const node = document.createElement(name);
    if (content !== undefined) node.textContent = content;
    if (className) node.className = className;
    parent.append(node);
    return node;
  }
  function svg(parent, name, attrs, content) {
    const el = document.createElementNS('http://www.w3.org/2000/svg',name);
    Object.entries(attrs).forEach(([k,v]) => el.setAttribute(k,v));
    if (content !== undefined) el.textContent = content;
    parent.append(el);
    return el;
  }
  function select(parent, caption, options) {
    const label = add(parent,'label',caption+' ');
    const box = add(label,'select');
    options.forEach(([value, title]) => box.add(new Option(title,value)));
    return box;
  }
  function percent(test, windowName, state) {
    const units = test.phases ? test.phases[windowName+'-'+state]
      : BarAngleData[test.sample].seconds[windowName+'-bearing-'+state].angleSeconds;
    const total = units.reduce((a,b)=>a+b,0);
    return units.map(v => 100*v/total);
  }
  function computeRows(tests, windowName, state) {
    const rows=tests.map(t=>percent(t,windowName,state));
    return [{label:'個體平均（'+rows.length+' 隻）',group:true,
      values:rows[0].map((_,i)=>rows.reduce((sum,row)=>sum+row[i],0)/rows.length)}];
  }
  function shade(percent) {
    return percent===0 ? '#ffffff' : window.FEHeatColors.sequential(Math.sqrt(percent/100));
  }
  function speedPercent(test,state) {
    const cells = test.speedCells ? test.speedCells[state] :
      BarAngleData[test.sample].seconds['full-bearing-'+state].cells;
    const matrix = new Float64Array(21*36);
    let index=0,total=0;
    for(let i=0;i<cells.length;i+=2){
      index+=cells[i];matrix[index]=cells[i+1];total+=cells[i+1];
    }
    for(let i=0;i<matrix.length;i++) matrix[i]=100*matrix[i]/total;
    return matrix;
  }
  function heatColor(p) {
    return p===0 ? '#ffffff' : window.FEHeatColors.sequential(Math.log1p(100*p)/Math.log1p(10000));
  }
  function meanSpeedEntry(tests) {
    const entry={label:labels[tests[0].condition]+'平均（'+tests.length+' 隻）'};
    for(const stage of Object.keys(stages)) {
      const matrices=tests.map(test=>speedPercent(test,stage));
      entry[stage]=matrices[0].map((_,i)=>matrices.reduce((sum,m)=>sum+m[i],0)/matrices.length);
    }
    return entry;
  }
  function speedMatrix(parent,entry,state){
    const fig=add(parent,'figure',undefined,'cbh-figure');
    add(fig,'figcaption',entry.label+' · '+stages[state]);
    const w=480,h=215,left=49,top=12,dx=11,dy=7.6;
    const g=svg(fig,'svg',{viewBox:'0 0 '+w+' '+h,role:'img',tabindex:'0',
      'aria-label':entry.label+'，'+stages[state]+'平移速率 × 條紋方位。方向鍵可查看各格。'});
    const raster=document.createElement('canvas');
    raster.width=36;raster.height=21;
    const ctx=raster.getContext('2d');
    const values=entry[state];
    for(let speed=0;speed<21;speed++)for(let a=0;a<36;a++){
      ctx.fillStyle=heatColor(values[speed*36+a]);ctx.fillRect(a,20-speed,1,1);
    }
    const im=svg(g,'image',{x:left,y:top,width:dx*36,height:dy*21,href:raster.toDataURL(),
      preserveAspectRatio:'none',style:'image-rendering:pixelated'});
    const text=(x,y,t,anchor='middle')=>svg(g,'text',{x,y,'text-anchor':anchor},t);
    for(const v of [-180,-90,0,90,180])text(left+dx*(v+180)/10,top+dy*21+15,v+'°');
    for(const v of [0,5,10,15,20])text(left-6,top+dy*(20-v)+6,v===20?'≥20':String(v),'end');
    text(8,top-1,'mm/s','start');
    text(left+dx*18,h-5,'條紋相對方位');
    svg(g,'line',{x1:left+dx*18,y1:top,x2:left+dx*18,y2:top+dy*21,stroke:'#8a9c92','pointer-events':'none'});
    const cursor=svg(g,'rect',{width:dx,height:dy,fill:'none','stroke-width':1.5,'pointer-events':'none',visibility:'hidden'});
    const readout=add(fig,'p','指向色格可查看該速度與方位的停留比例。','cbh-readout');
    let a=18,speed=0;
    function inspect(angleBin,speedBin){
      a=Math.max(0,Math.min(35,angleBin));speed=Math.max(0,Math.min(20,speedBin));
      cursor.setAttribute('stroke',window.FEHeatColors.textOn(heatColor(values[36*speed+a])));
      cursor.setAttribute('x',left+dx*a);cursor.setAttribute('y',top+dy*(20-speed));cursor.setAttribute('visibility','visible');
      readout.textContent=(-180+10*a)+'° 至 '+(-170+10*a)+'°　'+(speed===20?'≥20':speed+'–'+(speed+1))+
        ' mm/s　'+values[36*speed+a].toFixed(3)+'%';
    }
    function pointer(e){
      const t=g.createSVGPoint();t.x=e.clientX;t.y=e.clientY;
      const at=t.matrixTransform(g.getScreenCTM().inverse());
      inspect(Math.floor((at.x-left)/dx),20-Math.floor((at.y-top)/dy));
    }
    im.addEventListener('pointermove',pointer);im.addEventListener('click',pointer);
    g.addEventListener('focus',()=>inspect(a,speed));
    g.addEventListener('keydown',e=>{
      const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]};
      if(!moves[e.key])return;e.preventDefault();
      const [da,ds]=moves[e.key];inspect((a+da+36)%36,speed+ds);
    });
  }
  window.renderMeanBarHeat=function(host,samples){
    const tests=samples.map(id=>source.tests[id]);
    const entry=meanSpeedEntry(tests);
    const row=add(host,'div',undefined,'ba-heat-row');
    for(const state of Object.keys(stages)){
      speedMatrix(row,entry,state);
      const fig=row.lastElementChild;
      const title=fig.querySelector('figcaption');
      const heading=document.createElement('h5');heading.textContent=stages[state];fig.prepend(heading);
      const vals=entry[state];let front=0;
      for(let i=0;i<vals.length;i++) if(i%36>=15 && i%36<21)front+=vals[i];
      title.textContent=(state==='on'?'條紋':'熄燈後的虛擬參考')+'在正前方 ±30° 的時間占 '+front.toFixed(1)+'%。';
      title.className='plot-result';fig.append(title);
    }
    const legend=add(host,'div',undefined,'speed-heat-legend');
    for(const p of [0,.01,.1,1,10,100]){
      const item=add(legend,'span',p+'%');item.style.setProperty('--cell',heatColor(p));
    }
  };
  function showMatrix(container, state, rows) {
    const width=490,left=102,right=473,top=10,rowH=22, step=(right-left)/36;
    const bottom=top+rowH*rows.length;
    const figure = add(container,'figure',undefined,'cbh-figure');
    add(figure,'figcaption',stages[state]);
    const g=svg(figure,'svg',{viewBox:'0 0 '+width+' '+(bottom+44),role:'img',tabindex:'0',
      'aria-label':stages[state]+'，各 test 的方位停留時間百分比，方向鍵可查看各格'});
    const text=(x,y,value,anchor='middle',bold=false)=>svg(g,'text',{x,y,'text-anchor':anchor,'font-weight':bold?'700':'400'},value);
    const readout=add(figure,'p',undefined,'cbh-readout');
    let row=0,col=18,focusBox;
    const describe=(r,c)=>rows[r].label+'　'+(-180+c*10)+'° 至 '+(-170+c*10)+'°　'+rows[r].values[c].toFixed(2)+'%';
    function inspect(r,c) {
      row=r;col=c;
      readout.textContent=describe(r,c);
      focusBox.setAttribute('stroke',window.FEHeatColors.textOn(shade(rows[r].values[c])));
      focusBox.setAttribute('x',left+c*step);focusBox.setAttribute('y',top+r*rowH+2);
      focusBox.setAttribute('visibility','visible');
    }
    rows.forEach((r,ri)=>{
      const y=top+ri*rowH;
      text(left-6,y+rowH*.72,r.label,'end',r.group);
      r.values.forEach((v,ci)=>{
        const cell=svg(g,'rect',{x:left+ci*step,y:y+2,width:step+.04,height:rowH-3, fill:shade(v)});
        svg(cell,'title',{},describe(ri,ci));
        cell.addEventListener('pointerenter',()=>inspect(ri,ci));
        cell.addEventListener('click',()=>inspect(ri,ci));
      });
      if (r.group) svg(g,'line',{x1:left,x2:right,y1:y+1,y2:y+1,stroke:'#8ca59b','stroke-width':.7});
    });
    for (const deg of [-180,-90,0,90,180]) {
      const x=left+(deg+180)/10*step;
      svg(g,'line',{x1:x,x2:x,y1:top,y2:bottom+3,stroke:'#a7b4ac','stroke-width':.55,'pointer-events':'none'});
      text(x,bottom+16,deg+'°');
    }
    text((left+right)/2,bottom+36,'條紋相對方位');
    focusBox=svg(g,'rect',{width:step,height:rowH-3,fill:'none','stroke-width':1.4,
      visibility:'hidden','pointer-events':'none'});
    readout.textContent='指向色格可查看該角度的停留比例。';
    g.addEventListener('focus',()=>inspect(row,col));
    g.addEventListener('keydown',e=>{
      const moves={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[-1,0],ArrowDown:[1,0]};
      if (!moves[e.key]) return;
      e.preventDefault();
      const [dr,dc]=moves[e.key];
      inspect(Math.max(0,Math.min(rows.length-1,row+dr)),(col+dc+36)%36);
    });
  }
  window.renderCohortBarHeat = (host, visibleSampleIds) => {
    host.replaceChildren();
    const tests=visibleSampleIds.map(id=>source.tests[id]).filter(Boolean);
    if (!tests.length) return;
    const box=add(host,'section',undefined,'cbh-root');
    add(box,'h4','條紋方位與平移速率');
    add(box,'p','0° 是正前方，熄燈後沿用最後條紋位置作為參考。','report-note');
    const tools=add(box,'div',undefined,'cbh-tools');
    const mode=select(tools,'圖形',[['bearing','方位停留分布'],['speed','平移速率 × 方位熱圖']]);
    const time=select(tools,'時間窗',[['full','完整 ON 與 OFF'],['win','關燈前後各 20 秒']]);
    const saved=preferences.get(host)||{};
    for(const [k,el] of Object.entries({mode,time})){
      el.dataset.cbh=k;
      if([...el.options].some(v=>v.value===saved[k])) el.value=saved[k];
    }
    const legend=add(box,'div',undefined,'cbh-legend');
    const grid=add(box,'div',undefined,'cbh-grid');
    const foot=add(box,'div');
    function draw(){
      const isSpeed=mode.value==='speed';
      preferences.set(host,{mode:mode.value,time:time.value});
      grid.replaceChildren();foot.replaceChildren();legend.replaceChildren();
      time.parentElement.hidden=isSpeed;
      add(legend,'span','停留時間比例（白色 0%，藍低、紅高）');
      for(const v of (isSpeed?[0,.01,.1,1,10,100]:[0,5,20,50,100])){
        const item=add(legend,'span'),swatch=add(item,'i');swatch.style.background=isSpeed?heatColor(v):shade(v);item.append(v+'%');
      }
      if(isSpeed){
        const entry=meanSpeedEntry(tests);
        for(const s of Object.keys(stages)) speedMatrix(grid,entry,s);
        add(foot,'p','完整 ON 60 秒與 OFF 20 秒分開計算。每格涵蓋 10° × 1 mm/s，最高速一列為 ≥20 mm/s。每個 test 先合併各 trial 的有效秒數，再除以同一 test 在該時段的總有效秒數。本實驗將納入的 test 等權平均，每張圖的所有格合計 100%。各圖共用對數色階。','report-note');
      }else{
        for (const s of Object.keys(stages)) showMatrix(grid,s,computeRows(tests,time.value,s));
        add(foot,'p','每個 test 先合併各 trial 同一角度格的有效追蹤秒數，再除以該 test 在此時段的有效追蹤總秒數。每列 36 格合計 100%。條件均值讓每個納入的 test 等權。顏色依百分比的平方根變化，兩圖共用色階。','report-note');
      }
    }
    for(const el of [mode,time])el.addEventListener('change',draw);
    draw();
  };
})();
