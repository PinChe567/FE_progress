(() => {
  'use strict';
  const names = {light: '固定起始亮條', dark: '固定起始暗條', random: '隨機起始暗條', grid: '光柵'};
  const metrics = {
    walk_mm_s: ['行走段前進速度', 'mm/s'], turn_deg_s: ['轉向段絕對轉速', '°/s'],
    all_turn_deg_s: ['全程絕對轉速', '°/s'], translation_mm_s: ['全程平移速率', 'mm/s']
  };
  const tiers = ['平均', '最快 50%', '最快 20%'];
  const make = (tag, parent, text, cls) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    parent.append(node);
    return node;
  };
  function svg(tag, parent, attrs, text) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key,val] of Object.entries(attrs)) node.setAttribute(key, val);
    if (text != null) node.textContent = text;
    parent.append(node);
    return node;
  }
  function select(parent, label, options) {
    const el = make('label',parent,label + ' ');
    const picker = make('select',el);
    for (const [value, name] of Object.entries(options)) picker.add(new Option(name, value));
    return picker;
  }
  const format = (v, digits=1) => Number.isFinite(v) ? v.toFixed(digits) : '—';
  function stats(values) {
    const vs = values.filter(Number.isFinite);
    if (!vs.length) return {};
    const mean = vs.reduce((a,b)=>a+b,0)/vs.length;
    const sem = vs.length > 1 ? Math.sqrt(vs.reduce((s,v)=>s+(v-mean)**2,0) / (vs.length*(vs.length-1))) : null;
    return {mean, sem};
  }
  function ceiling(max) {
    const target = max/4 || 1, magnitude = 10 ** Math.floor(Math.log10(target));
    const step = [1,2,2.5,5,10].find(v=>v >= target/magnitude) * magnitude;
    return Math.max(1, Math.ceil(max/step))*step;
  }
  const walkPct = r => 100*r.walk_s/r.valid_s;
  const walkTime = r => r.walk_s/r.trials;
  const testName = row => row.sample+' · test '+row.test+(row.operator?' · '+row.operator:'');

  function axes(host, width, height, title, unit, ymax) {
    const g = svg('svg',host,{viewBox:'0 0 '+width+' '+height, role:'img','aria-label':title});
    svg('title',g,{},title);
    const top=23,bottom=height-32,left=45,right=width-19;
    const y=v=>bottom-(bottom-top)*v/ymax;
    svg('text',g,{x:8,y:13},unit);
    for (let i=0;i<=4;i++) {
      const val=ymax*i/4;
      svg('line',g,{x1:left,x2:right,y1:y(val),y2:y(val),class:'cs-gridline'});
      svg('text',g,{x:left-6,y:y(val)+4,'text-anchor':'end'},Number(val.toFixed(2)));
    }
    return {g,y,left,right};
  }
  function errorbar(g, x, y, mean, sem) {
    if (!Number.isFinite(sem)) return;
    const high=y(mean+sem),low=y(Math.max(0,mean-sem));
    svg('path',g,{d:'M'+(x-4)+' '+high+'h8 M'+x+' '+high+'V'+low+' M'+(x-4)+' '+low+'h8',class:'cs-error'});
  }
  function drawSpeed(host, key, rows) {
    const [name,unit]=metrics[key];
    const means=tiers.map((_,i)=>stats(rows.map(r=>r.speeds[key][i])));
    const max=Math.max(0,...rows.flatMap(r=>r.speeds[key].filter(Number.isFinite)),
      ...means.filter(m=>Number.isFinite(m.mean)).map(m=>m.mean+(m.sem||0)));
    const {g,y}=axes(host,440,210,name+'，每隻果蠅在三種速度摘要間配對',unit,ceiling(max));
    const xs=[87,232,375];
    function path(values, cls, label) {
      const points=values.map((v,i)=>Number.isFinite(v) ? xs[i]+','+y(v) : null).filter(Boolean);
      if (!points.length) return;
      const line=svg('polyline',g,{points:points.join(' '),class:cls});
      svg('title',line,{},label+' · '+values.map(v=>format(v,2)).join('／')+' '+unit);
      values.forEach((v,i)=>{
        if (!Number.isFinite(v)) return;
        const dot=svg('circle',g,{cx:xs[i],cy:y(v),r:cls==='cs-mean'?3.8:3.2,class:cls});
        svg('title',dot,{},label+' · '+tiers[i]+' '+format(v,2)+' '+unit);
      });
    }
    rows.forEach(r=>path(r.speeds[key],'cs-test',testName(r)));
    means.forEach((m,i)=>errorbar(g,xs[i],y,m.mean,m.sem));
    path(means.map(m=>m.mean),'cs-mean','納入個體等權平均');
    tiers.forEach((text,i)=>svg('text',g,{x:xs[i],y:200,'text-anchor':'middle'},text));
  }

  function drawActivity(host, rows, measure) {
    const walking=measure==='walk',label=walking?'有效行走比例':'有效轉向比例';
    const value=walking?walkPct:(r=>100*r.turn_s/r.valid_s);
    const {g,y}=axes(host,440,210,label+'，每點代表一隻果蠅','%',100);
    const summary=stats(rows.map(value));
    const step=Math.min(11,160/Math.max(1,rows.length-1));
    rows.forEach((r,i)=>{
      const x=172+(i-(rows.length-1)/2)*step;
      const dot=svg('circle',g,{cx:x,cy:y(value(r)),r:4.1,class:'cs-activity-test'});
      svg('title',dot,{},testName(r)+' · '+format(value(r),2)+'%');
    });
    svg('text',g,{x:172,y:200,'text-anchor':'middle'},'個體（'+rows.length+' 隻）');
    errorbar(g,340,y,summary.mean,summary.sem);
    svg('line',g,{x1:330,x2:350,y1:y(summary.mean),y2:y(summary.mean),class:'cs-mean'});
    svg('text',g,{x:340,y:200,'text-anchor':'middle'},'平均 ± SEM');
  }

  function dataTable(host, rows, metric) {
    const scroller=make('div',host,null,'overview-scroll'), table=make('table',scroller,null,'report-table');
    const head=table.createTHead().insertRow(), unit=metrics[metric][1];
    for (const name of ['test','條件','trial 數','有效追蹤秒／trial','行走秒／trial','行走比例','轉向比例',
                        ...tiers.map(x=>x+'（'+unit+'）')]) make('th',head,name).scope='col';
    const body=table.createTBody();
    for (const row of rows) {
      const tr=body.insertRow();make('th',tr,testName(row)).scope='row';
      for(const x of [names[row.condition],row.trials,format(row.valid_s/row.trials),format(walkTime(row)),
                      format(walkPct(row))+'%',format(100*row.turn_s/row.valid_s)+'%',
                      ...row.speeds[metric].map(v=>format(v,2))]) make('td',tr,x);
    }
  }
  window.renderCohortSpeed = function(host, condition, samples) {
    const rows=window.FECohortSpeed.filter(r=>r.condition===condition && samples.includes(r.sample));
    const previous=Array.from(host.querySelectorAll('.cs-pickers select'),el=>el.value);
    let showTable=host.querySelector('.cs-view details')?.open || false;
    host.replaceChildren();
    const root=make('div',host,null,'cs-view');
    if (!rows.length) { make('p',root,'沒有納入的果蠅。'); return; }
    make('p',root,'彙整所選個體在各自刺激期的活動。Figure 1 C 另用各場次共有的全暗時段檢查行走與轉向。','report-note');
    const opts=make('div',root,null,'cs-pickers');
    const activity=select(opts,'活動指標',{walk:'有效行走比例',turn:'有效轉向比例'});
    const metric=select(opts,'速度指標',Object.fromEntries(Object.entries(metrics).map(([k,v])=>[k,v[0]])));
    const pickers=[activity,metric];
    previous.forEach((value,i)=>{ if (pickers[i]) pickers[i].value=value; });
    const plots=make('div',root);
    function redraw(){
      const oldTable=plots.querySelector('details');
      if (oldTable) showTable=oldTable.open;
      plots.replaceChildren();
      const grid=make('div',plots,null,'cs-facets');
      const act=make('figure',grid,null,'cs-card');
      make('h4',act,activity.selectedOptions[0].text);
      drawActivity(act,rows,activity.value);
      act.append(window.FEFigureKey([{label:'一隻果蠅',shape:'point',marker:'circle',color:'#7b9d93',fill:'#b3cec3'},
        {label:'跨隻平均',color:'#125f54',width:3},act.querySelector('.cs-error')&&{label:'±1 SEM',shape:'sem',color:'#345e54'}]));
      make('figcaption',act,'活動比例以各隻刺激期的有效追蹤秒數為分母。');
      const velocity=make('figure',grid,null,'cs-card');
      make('h4',velocity,metrics[metric.value][0]);
      drawSpeed(velocity,metric.value,rows);
      velocity.append(window.FEFigureKey([{label:'同一隻',color:'#8cb1ad',marker:'circle',width:1.1},
        {label:'跨隻平均',color:'#125f54',marker:'circle',width:3},
        velocity.querySelector('.cs-error')&&{label:'±1 SEM',shape:'sem',color:'#345e54'}]));
      make('figcaption',velocity,'最快 50% 與 20% 依同一隻有效時間中的速度排序。');
      const details=make('details',plots);details.open=showTable;
      make('summary',details,'逐隻資料 · 行走秒數、行走與轉向比例及速度');
      dataTable(details,rows,metric.value);
      make('p',details,'行走比例以一個 test 的總行走秒數除以總有效追蹤秒數。單條每次刺激期為 60 秒，光柵為 255 秒。行走秒數／trial 保留於每隻的紀錄。活動達標篩選使用各 trial 行走比例的中位數。','report-note');
    }
    pickers.forEach(el=>el.addEventListener('change',redraw));
    redraw();
  };
})();
