(() => {
  'use strict';
  const ns = 'http://www.w3.org/2000/svg';
  const conditions = {light:'固定起始亮條', dark:'固定起始暗條', random:'隨機起始暗條'};
  const stages = {full_on:'完整刺激期（60 秒）', full_off:'完整全暗期（20 秒）',
    win_on:'配對窗 · 刺激末 20 秒', win_off:'配對窗 · 全暗首 20 秒'};
  const plots = {r:'三種集中度', angle:'偏好角與集中度', paired:'關燈前後', front:'前方停留與打亂'};
  const primaryPlot = {light:'paired', dark:'front', random:'front'};
  const selections = new WeakMap();
  const inks = ['#468377','#8a648e','#a66c41','#577b9a','#af5572'];
  const average = xs => xs.length ? xs.reduce((s,x)=>s+x,0)/xs.length : null;
  const fmt = (x,places=3) => Number.isFinite(x) ? x.toFixed(places).replace('-','−') : '—';
  const id = row => row.sample+' · T'+row.test+(row.operator?' · '+row.operator:'');

  function html(parent,tag,content,cls) {
    const e=document.createElement(tag);
    if (content!==null) e.textContent=content;
    if (cls) e.className=cls;
    parent.append(e);
    return e;
  }
  function svg(parent,tag,attrs,content) {
    const e=document.createElementNS(ns,tag);
    for (const [k,v] of Object.entries(attrs)) e.setAttribute(k,v);
    if (content!==undefined) e.textContent=content;
    parent.append(e);
    return e;
  }
  function select(toolbar,label,key,options,state) {
    const wrapper=html(toolbar,'label',label);
    const picker=html(wrapper,'select',null);
    picker.dataset.barCohort=key;
    for (const [v,display] of Object.entries(options)) picker.add(new Option(display,v));
    picker.value=state[key];
    return picker;
  }
  function table(host,columns,rows) {
    const wrap=html(host,'div',null,'overview-scroll');
    const t=html(wrap,'table',null,'report-table cb-table');
    const header=t.createTHead().insertRow();
    columns.forEach(s=>html(header,'th',s).scope='col');
    const body=t.createTBody();
    rows.forEach(values=>{
      const row=body.insertRow();
      html(row,'th',values[0]).scope='row';
      values.slice(1).forEach(v=>{row.insertCell().textContent=v;});
    });
  }
  function color(row) {
    const index=window.FECohortBars.filter(r=>r.condition===row.condition).findIndex(r=>r.sample===row.sample);
    return inks[index%inks.length];
  }
  function series(row,state) {
    const obs=row.phases[state.phase][state.mode];
    if (state.plot==='r') return [obs.mean,obs.equal,obs.pooled];
    if (state.plot==='front') return [row.front_pct,row.shuffle_front_pct];
    return [row.phases.win_on[state.mode].mean,row.phases.win_off[state.mode].mean];
  }
  function compareChart(p,rows,state) {
    const front=state.plot==='front';
    const columns=state.plot==='r'?['平均 trial R₁','等權向量','合併時間']:front?['實測','打亂平均']:['ON 末段','OFF 初段'];
    const x=columns.length===3?[42,131,223]:[62,204];
    const ceiling=front?100:1;
    const y=v=>148-122*v/ceiling;
    const note=front?'前方停留（%）':'集中度 R₁';
    svg(p,'text',{x:10,y:15},note);
    for (const step of [0,.25,.5,.75,1]) {
      svg(p,'line',{x1:33,x2:236,y1:y(step*ceiling),y2:y(step*ceiling),stroke:'#dbe4df'});
      svg(p,'text',{x:29,y:y(step*ceiling)+3,'text-anchor':'end'},String(step*ceiling));
    }
    columns.forEach((label,i)=>svg(p,'text',{x:x[i],y:168,'text-anchor':'middle'},label));
    const draw=(values,ink,caption,isMean,both)=>{
      const finite=values.map((v,i)=>Number.isFinite(v)?[x[i],y(v)]:null);
      for (let i=1;i<finite.length;i++) if (finite[i-1]&&finite[i]) {
        svg(p,'line',{x1:finite[i-1][0],y1:finite[i-1][1],x2:finite[i][0],y2:finite[i][1],
          stroke:ink,'stroke-width':isMean?2.8:1.5,'stroke-opacity':isMean?1:.68});
      }
      finite.forEach((pt,i)=>{
        if (!pt) return;
        const m=svg(p,'circle',{cx:pt[0],cy:pt[1],r:isMean?3.6:4.2,fill:isMean?ink:'#fff',stroke:ink,'stroke-width':1.6});
        const value=both ? '全時段 '+fmt(both[0][i])+' ／ 有效行走 '+fmt(both[1][i]) : fmt(values[i],front?1:3);
        svg(m,'title',{},caption+' · '+columns[i]+' '+value);
      });
    };
    const vals=rows.map(row=>series(row,state));
    rows.forEach((row,i)=>draw(vals[i],color(row),id(row),false,
      front?null:['all','walk'].map(mode=>series(row,{...state,mode}))));
    if (rows.length>1) draw(columns.map((_,i)=>average(vals.map(v=>v[i]).filter(Number.isFinite))),'#233e37','test 等權平均',true);
  }
  function polarChart(p,rows,state) {
    const cx=128,cy=89,rad=63;
    [0.5,1].forEach(k=>svg(p,'circle',{cx,cy,r:rad*k,stroke:'#cfdbd6',fill:'none'}));
    svg(p,'line',{x1:cx-rad,x2:cx+rad,y1:cy,y2:cy,stroke:'#d7e1db'});
    svg(p,'line',{x1:cx,x2:cx,y1:cy-rad,y2:cy+rad,stroke:'#d7e1db'});
    [[cx,17,'0° 前'],[cx+rad+22,cy+4,'+90°'],[cx-rad-22,cy+4,'−90°'],[cx,170,'±180° 後']].forEach(([x,y,t])=>{
      svg(p,'text',{x,y,'text-anchor':'middle'},t);
    });
    const vectors=[];
    function vector(vx,vy,ink,summary,title) {
      const x=cx+rad*vx,y=cy-rad*vy;
      svg(p,'line',{x1:cx,y1:cy,x2:x,y2:y,stroke:ink,'stroke-width':summary?2.6:1.55,
        'stroke-dasharray':summary?'4 2':'none'});
      const marker=svg(p,'circle',{cx:x,cy:y,r:summary?3:4,fill:summary?ink:'#fff',stroke:ink,'stroke-width':1.6});
      svg(marker,'title',{},title);
    }
    for (const row of rows) {
      const val=row.phases[state.phase][state.mode];
      if (!val.n || !Number.isFinite(val.pooled)) continue;
      const theta=(val.angle||0)*Math.PI/180;
      const x=val.pooled*Math.sin(theta),y=val.pooled*Math.cos(theta);
      vectors.push([x,y]);
      vector(x,y,color(row),false,id(row)+' · '+fmt(val.angle,1)+'° · R₁ '+fmt(val.pooled));
    }
    if (vectors.length>1) {
      const x=average(vectors.map(v=>v[0])),y=average(vectors.map(v=>v[1]));
      vector(x,y,'#233e37',true,'test 等權平均向量 · R₁ '+fmt(Math.hypot(x,y)));
    }
  }
  const descriptions = {
    r:'每條淺線是一個 test。由左至右分別是先算每個 trial 的 R₁ 再平均、各 trial 的方向向量等權合成、按有效秒數合成。深色粗線為同條件各 test 的等權平均。',
    angle:'每個向量代表一個 test。向量朝向為合併有效秒數後的條紋偏好方位，長度為該 test 的合併 R₁（外圈為 1）。深色虛線是同條件各 test 向量的等權平均。熄燈後的 0° 沿用原條紋位置。',
    paired:'每個 test 先對同批合格 trial 分別平均 ON 末 20 秒與 OFF 首 20 秒的 R₁。淺線為單一 test，深色粗線是同條件的 test 等權平均。',
    front:'每條淺線連接同一個 test 在 60 秒刺激期的實測前方停留及其 1,000 次打亂平均。前方為條紋方位落在 ±30° 內，深色粗線為同條件各 test 等權平均。'
  };

  window.renderCohortBars=function(host,condition,samples) {
    const state=selections.get(host) || {condition,plot:primaryPlot[condition],phase:'full_on',mode:'walk',open:false};
    selections.set(host,state);
    const chosen=window.FECohortBars.filter(r=>r.condition===condition && samples.includes(r.sample));
    host.replaceChildren();
    if (!chosen.length) { html(host,'p','沒有納入的果蠅。','report-note'); return; }
    const toolbar=html(host,'div',null,'cb-tools');
    const {front, ...lightPlots}=plots;
    const kind=select(toolbar,'指標','plot',condition==='light'?lightPlots:plots,state);
    const phase=select(toolbar,'時段','phase',stages,state);
    const mode=select(toolbar,'圖中取樣','mode',{all:'全時段',walk:'有效行走'},state);
    const description=html(host,'p',null,'report-note');
    const grid=html(host,'div',null,'cb-cards');
    const detail=html(host,'details',null,'cb-details');detail.open=state.open;
    html(detail,'summary',condition==='light'?'各隻數值與合格 trial 數':'各隻數值、合格 trial 數與打亂檢定');
    detail.addEventListener('toggle',()=>{state.open=detail.open;});
    const content=html(detail,'div',null);
    if (!state.heatHost) state.heatHost=html(host,'div',null,'cb-heat');
    else host.append(state.heatHost);
    const heat=state.heatHost;
    function refresh(updateHeat) {
      phase.parentElement.hidden=state.plot==='front'||state.plot==='paired';
      mode.parentElement.hidden=state.plot==='front';
      description.textContent=descriptions[state.plot];
      const label=conditions[state.condition];
      grid.replaceChildren();
      if (chosen.length) {
        const card=html(grid,'figure',null,'cb-figure');
        html(card,'h4',label+' · '+chosen.length+' 個 test');
        const plot=svg(card,'svg',{viewBox:'0 0 260 180',role:'img','aria-label':label+' '+plots[state.plot]});
        if (state.plot==='angle') polarChart(plot,chosen,state);
        else compareChart(plot,chosen,state);
        const key=chosen.map(row=>({label:id(row),color:color(row),width:1.5,marker:'circle',fill:'white'}));
        if (plot.querySelector('circle[fill="#233e37"]')) key.push({label:state.plot==='angle'?'平均向量':'個體等權平均',
          color:'#233e37',width:2.8,marker:'circle',dash:state.plot==='angle'?'4 2':null});
        card.append(window.FEFigureKey(key));
      }
      content.replaceChildren();
      const pair=state.plot==='paired';
      if (state.plot!=='front') {
        const lines=[];
        for (const row of chosen) for (const modeName of ['all','walk']) {
          const o=row.phases[state.phase][modeName];
          const label=modeName==='all'?'全時段':'有效行走';
          const on=row.phases.win_on[modeName],off=row.phases.win_off[modeName];
          lines.push(pair?[id(row),label,on.n+'／'+row.n_trials,fmt(on.mean),fmt(off.mean),
              on.mean===null || off.mean===null?'—':fmt(on.mean-off.mean)]
            :[id(row),label,o.n+'／'+row.n_trials,fmt(o.mean),fmt(o.equal),fmt(o.pooled),
              o.angle===null?'—':fmt(o.angle,1)+'°']);
        }
        table(content,pair?['樣本 · Test','取樣','可用配對','ON 末段 R₁','OFF 初段 R₁','ON − OFF']:
          ['樣本 · Test','取樣','可用 trial','平均 trial R₁','等權向量 R₁','合併時間 R₁','合併偏好角'],lines);
        html(content,'p','全階段的有效行走 R₁ 要求該階段行走 ≥5 秒。配對窗的全時段 R₁ 要求兩窗各有 ≥18 秒有效追蹤，行走 R₁ 另要求兩窗各有 ≥3 秒行走。','report-note');
      }
      if (condition!=='light') {
        table(content,['樣本 · Test','實測前方','打亂平均','實測 − 打亂','原始 p','BH 校正 p','繞圈 trial'],
          chosen.map(r=>[id(r),fmt(r.front_pct,1)+'%',fmt(r.shuffle_front_pct,1)+'%',
            fmt(r.front_pct-r.shuffle_front_pct,1)+' 百分點',fmt(r.front_raw_p),fmt(r.front_bh_p),r.loops+'／'+r.n_trials]));
        html(content,'p','每隻的前方停留以單尾打亂檢定比較。BH 校正使用原始 '+window.FECohortBars.length+' 個正式單條 test 的比較家族。繞圈指刺激期內淨轉速絕對值 >360°/min。','report-note');
      }
      if (updateHeat && window.renderCohortBarHeat) window.renderCohortBarHeat(heat,chosen.map(r=>r.sample));
    }
    for (const el of [kind,phase,mode]) {
      el.addEventListener('change',()=>{
        state[el.dataset.barCohort]=el.value;
        refresh(false);
      });
    }
    refresh(true);
  };
})();
