(function () {
  'use strict';
  const ns = 'http://www.w3.org/2000/svg';
  const all = '#498096', walk = '#0b6958', grey = '#697577';
  const pad = n => String(n).padStart(2,'0');
  const fmt = (n, places = 1) => Number.isFinite(n) ? n.toFixed(places).replace('-', '−') : '—';
  const deg = val => Number.isFinite(val) ? fmt(val)+'°' : '—';

  function html(parent, tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== null) e.textContent = text;
    if (cls) e.className = cls;
    parent.append(e);
    return e;
  }
  function node(parent, tag, a, text) {
    const e = document.createElementNS(ns,tag);
    for (const [key,val] of Object.entries(a)) e.setAttribute(key,val);
    if (text !== undefined) e.textContent = text;
    parent.append(e);
    return e;
  }
  function table(parent, headings, rows) {
    const t = html(html(parent,'div',null,'bar-table-scroll'),'table',null);
    const head = t.createTHead().insertRow();
    headings.forEach(h => html(head,'th',h).scope='col');
    const body = t.createTBody();
    rows.forEach(values => {
      const tr=body.insertRow();
      html(tr,'th',values[0]).scope='row';
      for (const value of values.slice(1)) tr.insertCell().textContent=value;
    });
    return t;
  }
  function axes(host, title, {xlim,ylim,xticks,yticks,xlab,ylab,xfmt=String}) {
    const fig=html(host,'figure',null,'bar-figure');
    html(fig,'h4',title);
    const svg=node(fig,'svg',{role:'img',viewBox:'0 0 445 227',class:'bar-plot','aria-label':title});
    node(svg,'title',{},title);
    const left=48,right=427,top=19,bottom=175;
    const X=v=>left+(v-xlim[0])/(xlim[1]-xlim[0])*(right-left);
    const Y=v=>bottom-(v-ylim[0])/(ylim[1]-ylim[0])*(bottom-top);
    for (const tick of yticks) {
      node(svg,'line',{x1:left,x2:right,y1:Y(tick),y2:Y(tick),stroke:'#dae4df'});
      node(svg,'text',{x:left-5,y:Y(tick)+4,'text-anchor':'end'},tick);
    }
    for (const tick of xticks) node(svg,'text',{x:X(tick),y:bottom+17,'text-anchor':'middle'},xfmt(tick));
    node(svg,'text',{x:(left+right)/2,y:218,'text-anchor':'middle'},xlab);
    node(svg,'text',{x:left,y:12},ylab);
    return {svg,X,Y};
  }
  function dot(plot,x,y,color,label,filled=true,dx=0) {
    if (!Number.isFinite(y)) return;
    const marker=node(plot.svg,'circle',{cx:plot.X(x)+dx,cy:plot.Y(y),r:3.8,stroke:color,'stroke-width':1.6,fill:filled?color:'white'});
    node(marker,'title',{},label);
  }
  function phases(fly, key) {
    const [scope,stage] = key.split('-');
    return Object.entries(fly.trials).map(([no,trial])=>{
      const s=trial[scope][stage];
      const observed=(i,j,time,allowed)=>({r:allowed?s[i]:null,angle:allowed?s[j]:null,sec:s[time]});
      return {no:+no,all:observed(3,5,0,scope==='states'||trial.paired),
        walk:observed(4,6,1,scope==='states'||trial.walkPaired)};
    });
  }
  function summarize(rows,key) {
    const m=rows.map(r=>r[key]).filter(d=>d.r!==null && d.sec>0);
    if (!m.length) return [0,null,null,null];
    let sum=0,x=0,y=0,tx=0,ty=0,seconds=0;
    for (const d of m) {
      const t=(d.angle??0)*Math.PI/180, vx=d.r*Math.cos(t),vy=d.r*Math.sin(t);
      sum+=d.r; x+=vx; y+=vy; tx+=vx*d.sec; ty+=vy*d.sec; seconds+=d.sec;
    }
    return [m.length,sum/m.length,Math.hypot(x,y)/m.length,Math.hypot(tx,ty)/seconds];
  }
  window.renderBarConcentration = function(parent,id) {
    parent.replaceChildren();
    const fly=BarViewData[id];
    const controls=html(parent,'div',null,'bar-toolbar');
    const label=html(controls,'label','時段');
    const chosen=html(label,'select',null);
    for (const [v,n] of [['states-on','刺激 60 秒'],['states-off','全暗 20 秒'],['windows-on','配對窗 · 刺激末 20 秒'],['windows-off','配對窗 · 全暗首 20 秒']]) chosen.add(new Option(n,v));
    const center=html(parent,'div',null);
    function draw() {
      const rows=phases(fly,chosen.value);
      center.replaceChildren();
      table(center,['取樣','可用 trial','逐 trial 平均 R₁','等權合成向量 R₁','合併時間 R₁'],['all','walk'].map((k,i)=>{
        const [n,...vals]=summarize(rows,k);
        return [i?'有效行走':'全時段',n+'／'+rows.length,...vals.map(v=>fmt(v,3))];
      }));
      html(center,'p','先算各 trial 的 R₁ 再平均，可看單次的集中度。後兩欄把方向也算進去，分別讓各 trial 等權，或讓各秒等權。','bar-method');
      const duo=html(center,'div',null,'bar-views bar-pair');
      const numbers=rows.map(r=>r.no);
      for (const [metric,name] of [['r','逐 trial 航向集中度'],['angle','逐 trial 偏好角']]) {
        const r=metric==='r';
        const plot=axes(duo,name,{xlim:[.6,Math.max(...numbers)+.4],ylim:r?[0,1]:[-180,180],xticks:numbers,
          yticks:r?[0,.25,.5,.75,1]:[-180,-90,0,90,180],xlab:'Trial',ylab:r?'R₁':'偏好角（°）',xfmt:pad});
        for (const row of rows) {
          dot(plot,row.no,row.all[metric],all,'Trial '+pad(row.no)+' · 全時段 '+fmt(row.all[metric],3),false,-3.2);
          dot(plot,row.no,row.walk[metric],walk,'Trial '+pad(row.no)+' · 有效行走 '+fmt(row.walk[metric],3),true,3.2);
        }
      }
      center.append(window.FEFigureKey([{label:'全時段',shape:'point',marker:'circle',color:all,fill:'white'},
                                       {label:'有效行走',shape:'point',marker:'circle',color:walk}]));
      html(center,'p','0° 為正前方，−180° 和 +180° 為同一方向。','bar-method');
      const details=html(center,'details',null);
      html(details,'summary','各 trial 集中度、偏好角與秒數');
      table(details,['Trial','全時段 R₁','有效行走 R₁','全時段偏好角','行走偏好角','追蹤（s）','行走（s）'],
        rows.map(r=>[pad(r.no),fmt(r.all.r,3),fmt(r.walk.r,3),deg(r.all.angle),deg(r.walk.angle),fmt(r.all.sec,2),fmt(r.walk.sec,2)]));
    }
    chosen.addEventListener('change',draw);
    draw();
  };

  function course(plot,mean,sem,color) {
    const poly=(series)=>series.map((value,i)=>plot.X(2.5+5*i)+','+plot.Y(value));
    const top=poly(mean.map((v,i)=>Math.min(180,v+sem[i])));
    const bottom=poly(mean.map((v,i)=>Math.max(0,v-sem[i]))).reverse();
    node(plot.svg,'polygon',{points:top.concat(bottom).join(' '),fill:color,opacity:.12});
    node(plot.svg,'polyline',{points:poly(mean).join(' '),fill:'none',stroke:color,'stroke-width':2.2});
  }
  window.renderBarControl = function(parent,id) {
    parent.replaceChildren();
    const fly=BarViewData[id],f=fly.fixation, control=BarControls[id];
    html(parent,'h4','實測與同起點打亂對照');
    table(parent,['指標','實測','打亂平均','打亂 95% 範圍','單尾 p','BH 校正 p'],
      [['正前方停留（%）',fmt(f.observed_pct),fmt(f.null_mean_pct),fmt(f.null_low_pct)+'–'+fmt(f.null_high_pct),fmt(f.p_one_tailed,3),fmt(f.p_BH,3)],
      ['逐 trial 平均 R₁',fmt(f.R1,3),fmt(control.nullR[0],3),'—','—','—'],
      ['逐 trial 平均有效行走 R₁',fmt(f.walking_R1,3),fmt(control.nullR[1],3),'—','—','—']]);
    const sameDay=Object.values(BarViewData).filter(record=>record.date===fly.date).length;
    html(parent,'p','每個 trial 保留起始方位，將 2 秒轉向片段打亂次序並隨機反轉方向，共 1,000 次。前方指條紋在正前方 ±30° 以內。BH 校正涵蓋 '+fly.date.slice(5).replace("-","/")+' 當日 '+sameDay+' 場單條實驗。','bar-method');
    if (fly.condition!=='random') return;
    const rows=Object.entries(fly.trials).map(([n,r])=>({n:+n,start:r.start,late:r.windows.on}));
    html(parent,'h4','隨機起始角與刺激末段方位');
    const duo=html(parent,'div',null,'bar-views bar-pair');
    const points=axes(duo,'起始角與末 20 秒偏好角',{xlim:[-90,90],ylim:[-180,180],xticks:[-90,-45,0,45,90],
      yticks:[-180,-90,0,90,180],xlab:'記錄的起始角（°）',ylab:'末 20 秒偏好角（°）'});
    rows.forEach(r=>dot(points,r.start,r.late[5],walk,'Trial '+pad(r.n)+' · '+deg(r.start)+' → '+deg(r.late[5])));
    const path=axes(duo,'暗條與正前方的平均角距',{xlim:[0,60],ylim:[0,180],xticks:[0,15,30,45,60],yticks:[0,45,90,135,180],
      xlab:'刺激時間（秒）',ylab:'平均絕對角距（°）'});
    course(path,...control.expected,grey);
    course(path,...control.observed,walk);
    path.svg.after(window.FEFigureKey([{label:'實測平均 ±1 SEM',shape:'band',color:walk},
                                      {label:'打亂平均 ±1 SEM',shape:'band',color:grey}]));
    html(parent,'p','每 5 秒一點，SEM 以 trial 為單位。'+rows.filter(r=>Math.abs(r.late[5])<30).length+'／'+rows.length+' 個 trial 的末段偏好角落在前方 ±30°。','bar-method');
    const details=html(parent,'details',null);
    html(details,'summary','各 trial 隨機起始角與末 20 秒方位');
    table(details,['Trial','起始角','末段偏好角','末段平均角距','末段前方停留'],rows.map(r=>[pad(r.n),deg(r.start),deg(r.late[5]),deg(r.late[8]),fmt(r.late[7])+'%']));
  };
})();
