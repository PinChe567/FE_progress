(() => {
  'use strict';
  const data = window.FEFixationLearning;
  if (!data?.groups?.length) {
    window.renderFixationLearning = host => { host.textContent = '這四天沒有可進行早晚比較的暗條資料。'; };
    return;
  }
  const ns = 'http://www.w3.org/2000/svg';
  const finite = Number.isFinite;
  const fmt = (value, digits=1) => finite(value) ? value.toFixed(digits).replace('-', '−') : '—';
  const signed = value => finite(value) ? (value>0?'+':'') + fmt(value) : '—';
  const probability = value => finite(value) ? (value < .001 ? '<0.001' : fmt(value,3)) : '—';
  const mean = list => list.reduce((a,b)=>a+b,0)/list.length;
  const unit = key => key==='excess'?' 個百分點':'%';
  const metricNames = Object.fromEntries(data.metrics.map(x=>[x.id,x.label]));
  const conditionNames = Object.fromEntries(data.conditions.map(x=>[x.id,x.label]));
  const el = (parent, tag, content, cls) => {
    const node = document.createElement(tag);
    if (content != null) node.textContent = content;
    if (cls) node.className = cls;
    parent.append(node);
    return node;
  };
  const svg = (parent, tag, attrs, content) => {
    const node = document.createElementNS(ns,tag);
    for (const [key,v] of Object.entries(attrs)) node.setAttribute(key,v);
    if (content != null) node.textContent=content;
    parent.append(node);
    return node;
  };
  function picker(parent,title,items) {
    const label=el(parent,'label',title),select=el(label,'select');
    for(const {id,label:name} of items) select.add(new Option(name,id));
    return select;
  }
  function table(parent,headings,cls) {
    const wrap=el(parent,'div',null,'fl-table-wrap');
    const tab=el(wrap,'table',null,'report-table '+cls);
    const head=tab.createTHead().insertRow();
    for (const name of headings) el(head,'th',name).scope='col';
    return tab.createTBody();
  }
  function addRow(body,first,values) {
    const row=body.insertRow(),h=el(row,'th',first);
    h.scope='row';
    for(const v of values) row.insertCell().textContent=v;
    return row;
  }
  const labelOf = s => [s.sample || s.fly,'test '+s.test,s.operator].filter(Boolean).join(' · ');
  const valueText=(v,key)=>fmt(v)+unit(key);

  // Each session supplies one value per recorded trial. When sessions share a fly,
  // average within the fly at that trial position before averaging across flies.
  function orderSeries(sessions,key) {
    const atIndex=new Map();
    const lines=sessions.map(s=>{
      const points=s.trials.filter(t=>finite(t[key])).map(t=>{
        const x=Number(t.trial);
        if(!atIndex.has(x)) atIndex.set(x,new Map());
        const byFly=atIndex.get(x);
        if(!byFly.has(s.fly)) byFly.set(s.fly,[]);
        byFly.get(s.fly).push(t[key]);
        const extra=[];
        if(finite(t.start_abs)) extra.push('起始距前方 '+fmt(t.start_abs)+'°');
        if(finite(t.walk_pct)) extra.push('行走 '+fmt(t.walk_pct)+'%');
        const tip=[labelOf(s),'trial '+t.trial,valueText(t[key],key),...extra].join(' · ');
        return {x,y:t[key],tip};
      }).sort((a,b)=>a.x-b.x);
      return {points};
    });
    const avg=[...atIndex.entries()].sort((a,b)=>a[0]-b[0]).map(([x,byFly])=>{
      const y=mean([...byFly.values()].map(mean));
      return {x,y,tip:'Trial '+x+' · '+byFly.size+' 隻等權平均  '+valueText(y,key)};
    });
    return {lines,avg};
  }

  function pairedContext(sessions,metric,key) {
    const byFly=new Map();
    for (const s of sessions) {
      const control=s.estimates[key];
      if (!s.estimates[metric] || !control || !finite(control.early) || !finite(control.late)) continue;
      if(!byFly.has(s.fly)) byFly.set(s.fly,[]);
      byFly.get(s.fly).push(control);
    }
    const flies=[...byFly.values()];
    if (!flies.length) return null;
    return {n:flies.length,early:mean(flies.map(a=>mean(a.map(v=>v.early)))),
      late:mean(flies.map(a=>mean(a.map(v=>v.late))))};
  }

  function graph(parent,{heading,lines,avg,xTicks,xRange,yRange,yName,xName,description,byPhase}) {
    const figure=el(parent,'figure');
    el(figure,'h4',heading);
    const W=byPhase?336:590,H=242,left=45,right=W-25,top=22,bottom=184;
    const plot=svg(figure,'svg',{viewBox:'0 0 '+W+' '+H,tabindex:'0',role:'group','aria-label':heading+'。可用左右方向鍵查閱資料點。'});
    const atX=v=>left+(right-left)*(v-xRange[0])/(xRange[1]-xRange[0]);
    const atY=v=>bottom-(bottom-top)*(v-yRange[0])/(yRange[1]-yRange[0]);
    const marks=[];
    const yTicks=yRange[0]<0 ? [-100,-50,0,50,100] : [0,25,50,75,100];
    for (const v of yTicks) {
      svg(plot,'line',{x1:left,x2:right,y1:atY(v),y2:atY(v),class:v===0&&yRange[0]<0?'fl-zero':'fl-gridline'});
      svg(plot,'text',{x:left-6,y:atY(v)+4,'text-anchor':'end'},v);
    }
    svg(plot,'text',{x:left,y:14},yName);
    for(const tick of xTicks) svg(plot,'text',{x:atX(tick[0]),y:bottom+18,'text-anchor':'middle'},tick[1]);
    if(xName) svg(plot,'text',{x:(left+right)/2,y:bottom+42,'text-anchor':'middle'},xName);
    function addSeries(points,group) {
      const active=points.filter(p=>finite(p.x)&&finite(p.y));
      const d=active.map((p,i)=>(i===0 || p.x-active[i-1].x>1?'M':'L')+atX(p.x)+' '+atY(p.y)).join(' ');
      if (d) svg(plot,'path',{d,class:group?'fl-mean-line':'fl-line'});
      for(const p of active){
        const x=atX(p.x),y=atY(p.y);
        const dot=svg(plot,'circle',{cx:x,cy:y,r:group?4:3,class:group?'fl-mean-dot':'fl-dot'});
        svg(dot,'title',{},p.tip);marks.push({x,y,tip:p.tip});
      }
    }
    lines.forEach(s=>addSeries(s.points,false));
    addSeries(avg,true);
    const ring=svg(plot,'circle',{r:6,class:'fl-ring',visibility:'hidden'});
    const readout=el(figure,'output',description,'fl-readout');
    let current=-1;
    function choose(index) {
      if(index<0 || !marks.length) return;
      current=index;
      const m=marks[index];
      ring.setAttribute('cx',m.x);ring.setAttribute('cy',m.y);ring.setAttribute('visibility','visible');
      readout.textContent=m.tip;
    }
    function locate(event) {
      const matrix=plot.getScreenCTM();
      if(!matrix) return;
      const pos=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse());
      let nearest=-1,best=18;
      marks.forEach((m,i)=>{const d=Math.hypot(pos.x-m.x,pos.y-m.y);if(d<best){best=d;nearest=i;}});
      choose(nearest);
    }
    plot.addEventListener('pointermove',locate);plot.addEventListener('click',locate);
    plot.addEventListener('keydown',event=>{
      if(!marks.length || !['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
      event.preventDefault();
      const n=marks.length;
      if(event.key==='Home') choose(0);
      else if(event.key==='End') choose(n-1);
      else if(event.key==='ArrowRight') choose((current+1)%n);
      else choose(current<0?n-1:(current-1+n)%n);
    });
  }

  function renderField(field,g,sessions) {
    field.replaceChildren();
    el(field,'h4',conditionNames[g.condition]+' · 試次順序','fl-subtitle');
    const series=orderSeries(sessions,g.metric);
    if(!series.avg.length) {el(field,'p','此組沒有符合此指標的試次。','report-note');return;}
    const legend=el(field,'div',null,'fl-legend');
    el(legend,'span','每條淺線為一隻果蠅');
    el(legend,'span','個體等權平均');
    const deck=el(field,'div',null,'fl-graphs');
    const rawIndex=sessions.flatMap(s=>s.trials.map(t=>Number(t.trial))).filter(finite);
    const first=Math.min(...rawIndex),last=Math.max(...rawIndex),step=Math.max(1,Math.ceil((last-first)/9));
    const labels=[];
    for(let i=first;i<=last;i+=step) labels.push([i,String(i)]);
    if(labels.at(-1)[0]!==last) labels.push([last,String(last)]);
    const yRange=g.metric==='excess'?[-100,100]:[0,100];
    const yName=g.metric==='excess'?'實測 − 打亂（百分點）':'前方停留（%）';
    graph(deck,{heading:'原始 trial 順序',...series,xTicks:labels,xRange:first===last?[first-1,last+1]:[first,last],
      yRange,yName,xName:'Trial',description:'移到資料點可查該次數值。每個 trial 的平均只納入當次有可用數值的果蠅。'});
    const pairs=(g.fly_effects||[]).filter(e=>finite(e.early)&&finite(e.late));
    if(pairs.length) {
      const phases=[['early','早期'],['mid','中期'],['late','晚期']];
      const phasePoints=(row,owner)=>phases.map(([key,label],x)=>{
        const n=key==='mid'?g.n_mid:g.n_flies;
        const name=owner||('個體等權平均（'+n+' 隻）');
        return {x,y:row[key],tip:name+' · '+label+'  '+valueText(row[key],g.metric)};
      });
      const planned=sessions[0].n_trials,third=Math.max(1,Math.floor(planned/3));
      const span=(a,b)=>a===b?String(a):a+'–'+b;
      const phaseRange='trial '+[span(1,third),span(third+1,planned-third),span(planned-third+1,planned)].join(' ／ ');
      graph(deck,{heading:'同一隻果蠅的早、中、晚期變化',lines:pairs.map(e=>({points:phasePoints(e,e.fly)})),
        avg:phasePoints(g),xTicks:phases.map(([,label],x)=>[x,label]),xRange:[-.25,2.25],yRange,yName,byPhase:true,
        xName:phaseRange,description:'早、中、晚三點可分辨逐期上升與末期回升。各期平均僅計入該期有資料的個體。'});
    }
    const comparisons=[];
    if(g.n_mid>0) comparisons.push('按每隻的早、中、晚期平均檢查，三期依序上升的有 '+g.n_step_up+'／'+g.n_mid+' 隻。');
    if(finite(g.mean_slope)) comparisons.push('從第一個到最後一個 trial，以全部可用試次估計的平均線性變化為 '+signed(g.mean_slope)+' 個百分點。');
    if(g.median_ci?.length===2&&g.median_ci.every(finite)) comparisons.push(
      '個體早晚差的中位數為 '+signed(g.median_delta)+' 個百分點（95% 信賴區間 '+signed(g.median_ci[0])+' 至 '+signed(g.median_ci[1])+'）。');
    if(g.positive_fraction_ci?.length===2&&g.positive_fraction_ci.every(finite)) comparisons.push(
      '排除早晚相同的個體後，上升隻數比例的 95% 信賴區間為 '+fmt(g.positive_fraction_ci[0],0)+'–'+fmt(g.positive_fraction_ci[1],0)+'%。');
    if(comparisons.length) el(field,'p',comparisons.join(''),'report-note');
    const context=[];
    const activity=pairedContext(sessions,g.metric,'walk_pct');
    if(activity) context.push('早期與晚期的行走比例分別為 '+fmt(activity.early)+'% 和 '+fmt(activity.late)+'%（'+activity.n+' 隻）。');
    const starting=g.condition==='random_start'&&pairedContext(sessions,g.metric,'start_abs');
    if(starting) context.push('暗條的平均起始角距分別為 '+fmt(starting.early)+'° 和 '+fmt(starting.late)+'°（'+starting.n+' 隻，0° 在正前方）。');
    if(context.length) el(field,'p',context.join(''),'report-note');
    const details=el(field,'details');
    el(details,'summary','逐場的早、中、晚期數值與可用 trial 數');
    const body=table(details,['樣本 · test','日期','各期可用 trial（早／中／晚）','早期','中期','晚期','晚期 − 早期（百分點）','線性變化（百分點）'],'fl-tests');
    for(const s of sessions) {
      const e=s.estimates[g.metric]||{};
      const third=Math.max(1,Math.floor(s.n_trials/3));
      const validCount=rows=>rows.filter(t=>finite(t[g.metric])).length;
      const counts=[s.trials.slice(0,third),s.trials.slice(third,-third),s.trials.slice(-third)].map(validCount);
      addRow(body,labelOf(s),[s.date,counts.join('／'),
        ...[e.early,e.mid,e.late].map(v=>finite(v)?valueText(v,g.metric):'—'),signed(e.delta),signed(e.slope)]);
    }
  }
  window.renderFixationLearning = function(host, condition, samples, scope) {
    const previous = host.querySelector('select')?.value || 'front';
    host.replaceChildren();
    const controls = el(host,'div',null,'fl-controls');
    const metric = picker(controls,'前方停留指標',data.metrics);
    metric.value = previous;
    const overview = el(host,'div');
    const field = el(host,'div');
    const kind = condition==='random' ? 'random_start' : 'fixed';
    const sessions = data.sessions.filter(s=>s.condition===kind && samples.includes(s.sample));
    function render() {
      overview.replaceChildren(); field.replaceChildren();
      const group = window.PopulationScope.fixationGroup(data,condition,metric.value,samples);
      if(!group || !group.n_flies) {
        el(overview,'p','此範圍沒有可配對早、晚期的果蠅。','report-note');
        return;
      }
      const stage = [group.early,group.mid,group.late].map(value=>valueText(value,group.metric));
      let message = '第 1–3、4–7、8–10 次的平均前方停留'
        + (group.metric==='excess'?'減打亂差值':'比例') + '依序為 ' + stage.join('、') + '。'
        + group.n_flies + ' 隻可以配對，晚期比早期平均變化 ' + signed(group.mean_delta)
        + ' 個百分點（' + group.n_up + ' 隻增加）。';
      if (Number.isFinite(group.p)) message += ' 雙尾符號檢定 p = ' + probability(group.p) + '。';
      if (scope==='all_formal' && Number.isFinite(group.holm_p)
          && !window.PopulationScope.hasExclusions('dark') && !window.PopulationScope.hasExclusions('random')) {
        message += '固定與隨機起始兩項比較的 Holm 校正 p = ' + probability(group.holm_p) + '。';
      }
      el(overview,'p',message,'result-lead');
      renderField(field,group,sessions);
      const method=el(overview,'details');
      el(method,'summary','試次納入與早晚比較方法');
      el(method,'p','前方為暗條在正前方 ±30°。每個 trial 至少有效追蹤 54 秒，行走指標另要求行走 ≥5 秒。早、晚期各至少兩次有效值才進入配對分析。折線按試次順序顯示，群體推論使用每隻的一個早晚差。','report-note');
    }
    metric.addEventListener('change',render);
    render();
  };
})();
