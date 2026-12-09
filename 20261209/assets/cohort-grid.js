(() => {
  'use strict';
  const ns = 'http://www.w3.org/2000/svg';
  const palette = ['#367e70','#9b6539','#a55671','#5866a3','#217aa0','#828334','#77528c','#a44a37'];
  const colors = Object.fromEntries((window.FCGridTests || []).map((test, i) => [test.sample,palette[i % palette.length]]));
  const pace = [6, 12, 18, 24, 30, 36];
  const bins = Array.from({length:40}, (_, i) => -5 + (i+.5)*.25);
  const format = (value, places=1) => Number.isFinite(value) ? value.toFixed(places).replace('-', '−') : '—';
  const mean = values => {
    const valid = values.filter(Number.isFinite);
    return valid.length ? valid.reduce((sum,x) => sum+x,0)/valid.length : null;
  };
  function el(tag, text, parent, cls) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    if (parent) parent.append(node);
    return node;
  }
  function svg(tag, attrs, parent, caption) {
    const n = document.createElementNS(ns, tag);
    for (const [key,value] of Object.entries(attrs)) n.setAttribute(key, value);
    if (caption != null) n.textContent = caption;
    parent.append(n);
    return n;
  }
  function table(host, name, headings, rows) {
    const wrap = el('div',null,host,'cg-table-wrap');
    const t = el('table',null,wrap,'cg-table');
    t.setAttribute('aria-label',name);
    const head = t.createTHead().insertRow();
    for (const title of headings) el('th',title,head).scope = 'col';
    const body = t.createTBody();
    for (const values of rows) {
      const tr = body.insertRow();
      el('th',values[0],tr).scope = 'row';
      for (const value of values.slice(1)) el('td',value,tr);
    }
    return t;
  }
  function testName(test) {
    const date = test.date ? test.date.slice(5).replace('-','/')+' ' : '';
    return test.sample+' · '+date+'test '+test.test;
  }
  function heading(parent, text) { el('h4', text, parent); }
  function note(parent, text) { el('p',text,parent,'cg-note'); }
  function menu(host, label, items) {
    const box = el('label',label,host,'cg-control');
    const select = el('select',null,box);
    select.setAttribute('aria-label', label);
    items.forEach(([key,text]) => select.add(new Option(text,key)));
    return select;
  }
  function range(values) {
    const finite = values.filter(Number.isFinite);
    const low = Math.min(0,...finite), high = Math.max(0,...finite);
    const base = (high-low || 4)/4;
    const power = 10**Math.floor(Math.log10(base));
    const step = [1,2,2.5,5,10].find(n => n*power>=base)*power;
    const lo = Math.floor(low/step)*step;
    const hi = Math.max(lo+step,Math.ceil(high/step)*step);
    return {lo,hi,step};
  }
  function chart(host, tests, key, trace) {
    host.replaceChildren();
    const x = trace ? bins : pace;
    const width=500, height=225, left=54, right=486, top=32, bottom=177;
    const domain=trace?[-5,5]:[6,36], xr=v=>left+(v-domain[0])/(domain[1]-domain[0])*(right-left);
    const src = tests.map(test => ({
      id:test.sample, values:test[key], color:colors[test.sample]
    }));
    const band=range(src.flatMap(s=>s.values)), yr=v=>bottom-(v-band.lo)/(band.hi-band.lo)*(bottom-top);
    const canvas = svg('svg',{viewBox:'0 0 '+width+' '+height, role:'group',tabindex:'0',
      'aria-label':trace?'各 test 在光柵靜止與移動時的方向校正反應':'各 test 在六種光柵速率下的方向校正反應'},host);
    if (trace) {
      svg('rect',{x:left,y:top,width:xr(0)-left,height:bottom-top,fill:'#f0f1ee'},canvas);
      svg('rect',{x:xr(-1),y:top,width:xr(0)-xr(-1),height:bottom-top,fill:'#f4eacb'},canvas);
      svg('rect',{x:xr(0),y:top,width:right-xr(0),height:bottom-top,fill:'#e8f2ec'},canvas);
      const attrs={'text-anchor':'middle',class:'cg-small'};
      svg('text',{x:xr(-2.75),y:21,...attrs},canvas,'靜止');
      svg('text',{x:xr(2.5),y:21,...attrs},canvas,'移動');
    }
    for (let j=0; j<=Math.round((band.hi-band.lo)/band.step); j++) {
      const v=band.lo+j*band.step;
      svg('line',{x1:left,x2:right,y1:yr(v),y2:yr(v),class:v===0?'cg-zero':'cg-gridline'},canvas);
      svg('text',{x:left-7,y:yr(v)+4,'text-anchor':'end',class:'cg-tick'},canvas,String(+v.toFixed(2)).replace('-','−'));
    }
    svg('text',{x:1,y:17,class:'cg-small'},canvas,'°/s');
    if (trace) svg('line',{x1:xr(0),x2:xr(0),y1:top,y2:bottom,class:'cg-zero'},canvas);
    for (const v of (trace?[-5,-3,-1,0,1,3,5]:pace)) {
      svg('text',{x:xr(v),y:bottom+19,'text-anchor':'middle',class:'cg-tick'},canvas,String(v).replace('-','−'));
    }
    svg('text',{x:(left+right)/2,y:height-4,'text-anchor':'middle',class:'cg-small'},canvas,
      trace?'相對移動開始時間（秒）':'光柵速率（°/s）');
    const average=x.map((_,i)=>mean(src.map(s=>s.values[i])));
    const all=[...src,{id:'Test 等權平均',values:average,color:'#1b3d35'}];
    for (const [index,s] of all.entries()) {
      const group=svg('g',{'aria-label':s.id},canvas);
      const isAvg=index===all.length-1;
      let d='', pen='M';
      s.values.forEach((v,i)=>{
        if (!Number.isFinite(v)) {pen='M';return;}
        d+=pen+xr(x[i]).toFixed(2)+','+yr(v).toFixed(2)+' ';pen='L';
      });
      const curve=svg('path',{d,fill:'none',stroke:s.color,'stroke-width':isAvg?2.9:1.7,opacity:isAvg?1:.78,'stroke-linejoin':'round'},group);
      svg('title',{},curve,s.id);
      if (!trace) {
        s.values.forEach((v,i)=>{
          if (!Number.isFinite(v)) return;
          const mark=svg('circle',{cx:xr(x[i]),cy:yr(v),r:isAvg?3.2:2.7,fill:s.color,opacity:isAvg?1:.84},group);
          svg('title',{},mark,s.id+'，光柵 '+x[i]+' °/s，果蠅 '+format(v,2)+' °/s');
        });
      }
    }
    const guide=svg('line',{x1:0,x2:0,y1:top,y2:bottom,stroke:'#71847b','stroke-width':1,'stroke-dasharray':'3 4','pointer-events':'none'},canvas);
    const readout=el('output',null,host,'cg-readout');
    readout.setAttribute('aria-label','所選位置的各 test 平均轉速');
    let selected=trace?20:0;
    function inspect(i) {
      selected=Math.max(0,Math.min(x.length-1,i));
      const coord=xr(x[selected]);guide.setAttribute('x1',coord);guide.setAttribute('x2',coord);
      const at=trace?'時間 '+format(x[selected],3)+' s':'光柵 '+x[selected]+' °/s';
      readout.textContent=at+'　'+all.map(s=>s.id+' '+format(s.values[selected],1)).join(' · ')+'（°/s）';
    }
    function point(event) {
      const transform=canvas.getScreenCTM();
      if (!transform) return;
      const local=new DOMPoint(event.clientX,event.clientY).matrixTransform(transform.inverse());
      if (local.x<left-4 || local.x>right+4 || local.y<top-4 || local.y>bottom+4) return;
      const value=domain[0]+(local.x-left)/(right-left)*(domain[1]-domain[0]);
      inspect(x.reduce((best,v,i)=>Math.abs(v-value)<Math.abs(x[best]-value)?i:best,0));
    }
    canvas.addEventListener('pointermove',point);
    canvas.addEventListener('click',point);
    canvas.addEventListener('keydown',event=>{
      if (event.key==='ArrowLeft' || event.key==='ArrowRight') {event.preventDefault();inspect(selected+(event.key==='ArrowLeft'?-1:1));}
    });
    inspect(selected);
  }
  function plots(parent, tests, previousMode) {
    const legend=el('div',null,parent,'cg-legend');
    for (const [name,color] of [...tests.map(t=>[t.sample,colors[t.sample]]),['Test 等權平均','#1b3d35']]) {
      const label=el('span',name,legend);
      label.style.setProperty('--cg-series',color);
    }
    const layout=el('div',null,parent,'cg-plots');
    const speedPlot=el('figure',null,layout,'cg-plot');
    heading(speedPlot,'不同光柵速率下的轉向');
    const mode=menu(speedPlot,'移動期轉速',[['speeds','原始轉速'],['corrected_speeds','扣除移動前 1 秒']]);
    mode.className='cg-speed-mode';
    if (previousMode==='corrected_speeds') mode.value=previousMode;
    const speedCanvas=el('div',null,speedPlot);
    const update=()=>chart(speedCanvas,tests,mode.value,false);
    mode.addEventListener('change',update); update();
    el('figcaption','每個 test 在各速率下先將左右移動換成同一方向再平均。正值表示往光柵移動方向轉。',speedPlot);
    const timePlot=el('figure',null,layout,'cg-plot');
    heading(timePlot,'從靜止到移動的轉速變化');
    chart(el('div',null,timePlot),tests,'trace',true);
    timePlot.append(window.FEFigureKey([{label:'靜止',shape:'patch',fill:'#f0f1ee'},
      {label:'基線 −1 至 0 s',shape:'patch',fill:'#f4eacb'},{label:'移動',shape:'patch',fill:'#e8f2ec'}]));
    el('figcaption','每 0.25 秒一格。扣起動前最後 1 秒的平均轉速後，乘上刺激方向符號。每隻先平均同一 trial 的 24 段，再平均三個 trial。',timePlot);
  }
  function associations(parent, tests) {
    heading(parent,'光柵速度與果蠅轉速的關係');
    const h=['樣本與場次','移動段數','Pearson r','Spearman ρ','R²','同向段比例','方向校正後平均變化（°/s）'];
    const rows=tests.map(t=>{
      const pair=(key,k,unit='')=>format(t.raw[key],k)+unit+' ／ '+format(t.corrected[key],k)+unit;
      return [testName(t),t.n_epochs,pair('r',3),pair('rho',3),pair('r2',3),
        pair('same_pct',1,'%'),format(t.aligned_delta_deg_s,1)];
    });
    table(parent,'每個 test 的相關及同向刺激段比例',h,rows);
    note(parent,'每格依序為移動期原始轉速／扣除移動前 1 秒的轉速。每個 test 用場內所有移動段計算一次相關。方向校正後平均變化的正值表示相對基線往光柵方向轉。');
  }
  function phases(parent, tests) {
    heading(parent,'靜止與移動光柵的活動比較');
    const desc=[
      ['有效追蹤時間（s）','valid_s',1,''],
      ['行走比例','walk_pct',1,'%'],
      ['平均絕對轉速（°/s）','abs_deg_s',2,'']
    ];
    const row=(testLabel,records)=>[testLabel,...desc.map(([,k,n,unit])=>{
      const value=phase=>format(mean(records.map(t=>t[phase][k])),n)+unit;
      return value('static')+' ／ '+value('motion');
    })];
    table(parent,'每個 test 的靜止與移動活動', ['樣本與場次',...desc.map(o=>o[0])],
      [...tests.map(test=>row(testName(test),[test])),row('Test 等權平均',tests)]).classList.add('cg-with-average');
    note(parent,'每格依序為靜止 5 秒／移動 5 秒。單一 test 按各期有效追蹤秒數加權，組平均給每個 test 相同權重。靜止期取每次移動前的 5 秒，起始適應與末段全暗另計。');
  }
  function matrix(parent, tests) {
    heading(parent,'光柵左移、靜止或右移時的轉向分布');
    parent.append(window.FEHeatColors.percentLegend('畫格比例'));
    const records=['光柵左移','光柵靜止','光柵右移'].map((kind,i)=>{
      const counts=tests.map(t=>t.matrix[i]), totals=counts.map(row=>row.reduce((a,b)=>a+b,0));
      const perc=[0,1,2].map(j=>mean(counts.map((row,k)=>totals[k]?100*row[j]/totals[k]:null)));
      return {kind,perc,n:totals.filter(v=>v>0).length};
    });
    const t=table(parent,'依光柵狀態比較果蠅轉向比例',
      ['光柵狀態','果蠅左轉','停轉','果蠅右轉','可用果蠅（隻）'],
      records.map(({kind,perc,n})=>[kind,...perc.map(v=>Number.isFinite(v)?format(v,2)+'%':'—'),n]));
    records.forEach(({perc},i)=>perc.forEach((v,j)=>{
      const cell=t.tBodies[0].rows[i].cells[j+1];
      const color=Number.isFinite(v)?window.FEHeatColors.sequential(v/100):'#e7eaed';
      cell.style.backgroundColor=color;
      cell.style.color=window.FEHeatColors.textOn(color);
    }));
    note(parent,'轉速採 1 秒置中移動平均，|轉速| ≤ 3 °/s 歸為停轉。每個 test 先以該光柵狀態的可分類畫格算百分比，再對 test 等權平均。灰底「—」表示無可分類畫格。');
  }
  window.renderCohortGrid=function(host, samples) {
    const speedMode=host.querySelector('.cg-speed-mode')?.value;
    host.replaceChildren();
    host.classList.add('cg-report');
    const tests=(window.FCGridTests || []).filter(t=>samples.includes(t.sample));
    if (!tests.length) {note(host,'目前範圍沒有光柵 test。'); return;}
    associations(host, tests);
    plots(host, tests, speedMode);
    phases(host, tests);
    matrix(host, tests);
  };
})();
