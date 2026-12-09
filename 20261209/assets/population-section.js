(() => {
  'use strict';
  const root = document.getElementById('population');
  if (!root) return;
  const cohort = JSON.parse(root.querySelector('#population-cohort').textContent);
  const tabs = [...root.querySelectorAll('.assay-tabs [role=tab]')];
  const panels = [...root.querySelectorAll('.population-assay')];
  const labels = {
    grid: ['基線校正後順向轉速', '°/s', 2],
    light: ['有效行走 R₁（ON − OFF）', '', 3],
    dark: ['前方停留（實測 − 打亂）', '個百分點', 1],
    random: ['前方停留（實測 − 打亂）', '個百分點', 1]
  };
  const sum = values => values.reduce((s,x)=>s+x,0);
  const avg = values => sum(values)/values.length;
  const fmt = (v,d) => Number.isFinite(v) ? v.toFixed(d).replace('-','−') : '—';
  function add(parent, tag, text, className) {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (className) el.className = className;
    parent.append(el);
    return el;
  }
  function mark(parent, tag, attributes, text) {
    const el = document.createElementNS('http://www.w3.org/2000/svg',tag);
    for (const [key,value] of Object.entries(attributes)) el.setAttribute(key,value);
    if (text != null) el.textContent = text;
    parent.append(el);
    return el;
  }
  function dotplot(host, condition, flies, included, selection) {
    const [label,unit,digits] = labels[condition];
    const records = included.filter(f=>Number.isFinite(f.effect));
    host.replaceChildren();
    if (!records.length) { add(host,'p','目前選取的個體沒有可用的主要指標。'); return; }
    const values = records.map(r=>r.effect), mean = avg(values);
    const n = values.length, up = values.filter(v=>v>0).length;
    const sem = n>1 ? Math.sqrt(sum(values.map(x=>(x-mean)**2))/(n*(n-1))) : null;
    let trend = n+' 隻中有 '+up+' 隻'+({
      grid:'平均順著光柵方向轉',
      light:'在亮條熄滅後行走 R₁ 下降',
      dark:'的實測前方停留高於同起點打亂',
      random:'的實測前方停留高於同起點打亂'
    })[condition]+'，平均為 '+(mean>0?'+':'')+fmt(mean,digits)+(unit?' '+unit:'')+'。';
    if (selection.byOutcome) trend='入選個體的'+label+'平均為 '+(mean>0?'+':'')+fmt(mean,digits)+(unit?' '+unit:'')+'（'+n+' 隻）。';
    const prespecified = cohort.tests.find(t=>t.condition===condition);
    if (prespecified && selection.scope==='activity_pass' && prespecified.sample_ids.length===n
        && prespecified.sample_ids.every(code=>records.some(r=>r.sample===code))
        && !window.PopulationScope.hasExclusions('light') && !window.PopulationScope.hasExclusions('grid')) {
      trend += '達標組預定的單尾符號翻轉檢定 p = '+prespecified.raw_p+'，兩項主要比較的 Holm 校正 p = '+prespecified.holm_p+'。';
    }
    const fig = add(host,'figure',null,'pop-chart');
    add(fig,'h4',label);
    const svg = mark(fig,'svg',{viewBox:'0 0 550 145',role:'group','aria-label':label+'，每個圓點代表一隻果蠅'});
    const pool = flies.map(r=>r.effect).filter(Number.isFinite);
    const allLo = Math.min(0,...pool,mean-(sem||0)), allHi = Math.max(0,...pool,mean+(sem||0));
    const rough = (allHi-allLo||1)/5;
    const unit10 = 10**Math.floor(Math.log10(rough)), normalized=rough/unit10;
    const step = (normalized<1.5 ? 1 : normalized<3 ? 2 : normalized<7.5 ? 5 : 10)*unit10;
    const low = Math.floor(allLo/step)*step, high = Math.max(low+step,Math.ceil(allHi/step)*step);
    const atX = v=>54+(v-low)/(high-low)*467, axisY=98;
    mark(svg,'line',{x1:atX(0),x2:atX(0),y1:7,y2:axisY,class:'pop-zero'});
    mark(svg,'line',{x1:54,x2:521,y1:axisY,y2:axisY,class:'pop-axis'});
    for (let i=0;i<=Math.round((high-low)/step);i++) {
      const val=low+i*step, x=atX(val);
      mark(svg,'line',{x1:x,x2:x,y1:axisY,y2:axisY+4,class:'pop-axis'});
      mark(svg,'text',{x,y:116,'text-anchor':'middle'},Number(val.toFixed(6)).toString().replace('-','−'));
    }
    mark(svg,'text',{x:288,y:139,'text-anchor':'middle'},label+(unit?' ('+unit+')':''));
    fig.append(window.FEFigureKey([
      records.some(f=>f.activity_pass)&&{label:'一隻 · 行走比例中位數 ≥30%',shape:'point',marker:'circle',color:'#497769',fill:'#91b7a9'},
      records.some(f=>!f.activity_pass)&&{label:'一隻 · 行走比例中位數 <30%',shape:'point',marker:'circle',color:'#497769',fill:'white'},
      {label:'個體等權平均',shape:'point',marker:'diamond',color:'#183f35'},
      sem!==null&&{label:'±1 SEM',shape:'sem-x',color:'#183f35'}
    ]));
    const caption = add(fig,'figcaption','');
    if(n===1)trend+=' 只有一隻，無法估計跨隻差異。';
    add(caption,'strong',trend,'plot-result');
    const readout=add(caption,'output','', 'pop-inspect');
    const placed=[];
    for (const fly of records.slice().sort((a,b)=>a.effect-b.effect)) {
      const x=atX(fly.effect);
      const nearby=placed.filter(p=>Math.abs(x-p.x)<12);
      const row=[0,1,-1,2,-2,3,-3,4].find(v=>!nearby.some(p=>p.row===v))??0;
      placed.push({x,row});
      const tip=fly.sample+' · '+fly.date+' · test '+fly.test+' · '+fmt(fly.effect,digits)+(unit?' '+unit:'');
      const dot=mark(svg,'circle',{cx:x,cy:44+row*10,r:4.6,tabindex:0,role:'img','data-sample':fly.sample,
        'data-effect':fly.effect,'aria-label':tip,class:'pop-fly '+(fly.activity_pass?'pop-pass':'pop-low')});
      mark(dot,'title',{},tip);
      const show=()=>{readout.textContent=tip;};
      dot.addEventListener('focus',show); dot.addEventListener('pointerenter',show); dot.addEventListener('click',show);
    }
    const x=atX(mean),y=82;
    if (sem!==null) {
      const x1=atX(mean-sem), x2=atX(mean+sem);
      mark(svg,'path',{d:'M'+x1+','+y+' H'+x2+' M'+x1+','+(y-4)+' v8 M'+x2+','+(y-4)+' v8',class:'pop-sem'});
    }
    const diamond=mark(svg,'path',{d:'M'+x+','+(y-5)+' l5,5 -5,5 -5,-5 Z',class:'pop-mean','data-mean':mean});
    mark(diamond,'title',{},'平均 '+fmt(mean,digits)+(sem===null?'':' ± '+fmt(sem,digits)+' SEM'));
  }
  const aliases = {'combined':'grid','combined-grid':'grid','combined-bars':'light','combined-speed':'grid','dark-learning':'dark'};
  let active;
  function select(condition) {
    const panel = panels.find(el=>el.dataset.assay===condition);
    if (!panel) return;
    active=condition;
    for (const p of panels) p.hidden=p!==panel;
    for (const tab of tabs) {
      const on=tab.getAttribute('aria-controls')===panel.id;
      tab.setAttribute('aria-selected',String(on));tab.tabIndex=on?0:-1;
    }
    const flies=cohort.flies.filter(f=>f.condition===condition);
    window.PopulationScope.mount(panel.querySelector('.pop-scope-mount'),{flies,condition,onChange(selection) {
      const samples=selection.samples;
      const included=flies.filter(f=>samples.includes(f.sample));
      window.drawAssayFigures(panel.querySelector('.assay-figures'),condition,samples,false);
      dotplot(panel.querySelector('.pop-primary'),condition,flies,included,selection);
      const selector=panel.querySelector('.legacy-picker'),target=panel.querySelector('.legacy-mount');
      const modes=condition==='grid'?[['assay','刺激速度、相關與靜止段']]:[['assay','集中度、偏好角與明暗配對']];
      if(condition==='dark'||condition==='random')modes.push(['learn','早、中、晚 trial 的前方停留與打亂差']);
      modes.push(['speed','有效行走時間、比例與速度']);
      const previous=selector.value;
      selector.replaceChildren(...modes.map(([id,name])=>new Option(name,id)));
      if(modes.some(([id])=>id===previous))selector.value=previous;
      function supplemental(){
        target.replaceChildren();
        if(selector.value==='speed')window.renderCohortSpeed(target,condition,samples);
        else if(selector.value==='learn')window.renderFixationLearning(target,condition,samples,selection.scope);
        else if(condition==='grid')window.renderCohortGrid(target,samples);
        else window.renderCohortBars(target,condition,samples);
      }
      selector.onchange=supplemental;supplemental();
    }});
  }
  function linked() {
    const name=location.hash.slice(1);
    const cohortLink=/^(?:notebook-cohort-|published-cohort-)(grid|light|dark|random)$/.exec(name);
    const condition=Object.hasOwn(aliases,name)?aliases[name]:cohortLink?cohortLink[1]:name.startsWith('population-')?name.slice(11):null;
    if (Object.hasOwn(labels,condition)) {
      if (active!==condition) select(condition);
      const panel=root.querySelector('#population-'+condition);
      if (Object.hasOwn(aliases,name)) panel.scrollIntoView({block:'start'});
    } else if (!active) select('grid');
  }
  tabs.forEach((tab,i)=>{
    tab.addEventListener('click',()=>{ select(tab.getAttribute('aria-controls').replace('population-','')); });
    tab.addEventListener('keydown',e=>{
      const targets={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:tabs.length-1};
      if (!Object.hasOwn(targets,e.key)) return;
      e.preventDefault();
      const next=tabs[(targets[e.key]+tabs.length)%tabs.length];
      next.focus({preventScroll:true});next.click();
    });
  });
  window.addEventListener('hashchange',linked);
  linked();
})();
