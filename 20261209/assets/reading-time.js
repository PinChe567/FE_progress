(() => {
  'use strict';
  const R=window.FEReading,{P,M}=R;
  const {mean,html,svg}=P;
  const phases=['on','off'],labels=['ON 顯示條紋','OFF 全暗'];
  const finite=Number.isFinite;
  const fields=[
    ['全時方向集中度',0,'R1'],['有效行走方向集中度',2,'walking_R1'],['有效行走比例',3,'walking_pct']
  ];
  function heatFigure(host,title,plots,result,method){
    R.group(host,{title,result,method,cols:2,rows:plots.map(([name,heat])=>[name,{heat}])},
      (el,v)=>{el.heat=v.heat;},{});
  }
  function timePlate(host,flies,daily){
    const n=daily?20:8,fly=flies[0];
    const trials=daily?window.BarPosterData.flies[fly.sample]:null;
    const rowIds=daily?trials.map(t=>'T'+t.trial):flies.map(f=>f.sample);
    const plots=fields.map(([name,metric,field])=>{
      const isPct=metric===3;
      const ix=window.BarPosterData.fields.indexOf(field);
      const v=Array.from({length:n},(_,x)=>rowIds.map((_,y)=>{
        if(daily)return trials[y].cells[x][ix];
        const phase=x<6?'on':'off',bin=x<6?x:x-6;
        const each=window.FENotebookOne.flies[flies[y].sample].states[phase].trials;
        const estimate=mean(each.map(t=>t.ten[bin]?.[metric]));
        return finite(estimate)?estimate*(isPct?100:1):null;
      })).flat();
      const t=daily?[-20,-10,0,10,20]:[-60,-40,-20,0,20];
      return [name,{title:name,nx:n,ny:rowIds.length,values:v,lo:0,hi:isPct?100:1,
        unit:isPct?'有效追蹤時間中行走 (%)':'方向集中度 R₁（無單位）',
        meaning:isPct?'藍＝本圖行走較少　紅＝較多':'藍＝本圖較分散　紅＝較集中',
        xl:'相對熄燈時間 (s)',yl:daily?'Trial':'果蠅',yt:M.namedTicks(rowIds),
        xt:t.map(s=>[(s-t[0])/(20-t[0]),s===0?'0 熄燈':String(s).replace('-','−')]),
        divider:daily?.5:.75}];
    });
    const missing=plots[1][1].values.filter(v=>!finite(v)).length,total=n*rowIds.length;
    const caption='有效行走 R₁ 有 '+(total-missing)+'/'+total+' 格可估。'+(missing?'灰格表示該時窗無可用的行走集中度。':'每一格都有可估的行走集中度。');
    const method=daily?'每列一個 trial，以熄燈對齊。取 ON 末 20 秒、OFF 首 20 秒，每 2 秒一格。R₁ 需追蹤至少 1.8 秒，行走 R₁ 另須有行走。':'每列一隻，用 notebook 的 10 秒窗涵蓋完整 ON 60 秒及 OFF 20 秒。各窗先算同隻每個 trial，再平均可估的 trial。';
    heatFigure(host,daily?'熄燈前後：每兩秒的行走與方位':'熄燈前後：每隻果蠅的十秒時程',plots,caption,method);
  }
  function bearings(host,flies){
    const tests=window.CohortBarBearings.tests,windows=['full','win'];
    const profiles=phases.map(phase=>windows.map(win=>{
      const each=flies.map(f=>{
        const t=tests[f.sample],values=t.phases?t.phases[win+'-'+phase]:BarAngleData[f.sample].seconds[win+'-bearing-'+phase].angleSeconds;
        const total=values.reduce((a,b)=>a+b,0);
        return values.map(v=>total?100*v/total:null);
      });
      return P.meanCurve(each,36);
    }));
    const plots=profiles.map((st,i)=>{
      const v=Array.from({length:36},(_,x)=>st.map(a=>a[x])).flat();
      return [labels[i],{title:'條方位的時間分布',values:v,nx:36,ny:2,lo:0,hi:Math.max(0,...v.filter(finite)),
        unit:'每個 10° 箱的時間 (%)',zeroBlank:true,compact:true,
        xl:'條方位 (°)',yl:'分析窗',xt:[[-180,0],[-90,.25],[0,.5],[90,.75],[180,1]].map(([a,x])=>[x,String(a).replace('-','−')]),yt:M.namedTicks(['全期','20 s'])}];
    });
    const front=profiles.map(a=>a[1].slice(15,21).reduce((x,y)=>x+y,0));
    heatFigure(host,'完整刺激期與等長窗的條方位分布',plots,
      '等長窗內，前方 ±30° 的平均停留占 ON '+M.fmt(front[0],1)+'%、OFF '+M.fmt(front[1],1)+'%。',
      '每隻先按各期有效時間換成百分比，再等權平均。全期採 ON 60 秒和 OFF 20 秒，等長窗採 ON 末 20 秒和 OFF 首 20 秒。OFF 沿用虛擬條方位。');
  }
  function trajectories(host,fly){
    const states=window.FENotebookOne.flies[fly.sample].states;
    const tracks=phases.map(ph=>states[ph].trials.map(t=>({id:t.trial,trace:t.trace})));
    const xs=[0],ys=[0];
    for(const phase of tracks)for(const t of phase)for(const p of t.trace)if(p){xs.push(p[8],p[10]);ys.push(p[9],p[11]);}
    const bounds=a=>[Math.min(...a),Math.max(...a)];
    const [x0,x1]=bounds(xs),[y0,y1]=bounds(ys),span=Math.max(x1-x0,y1-y0,2)*1.05;
    const left=(x1+x0-span)/2,bottom=(y1+y0-span)/2,side=164;
    const xp=v=>80+(v-left)*side/span,yp=v=>180-(v-bottom)*side/span;
    const {fig,panels}=R.block(host,'各 trial 的虛擬行走路徑');
    const colors=['#a1b4b9','#176759'];
    for(const [i,records] of tracks.entries()){
      const box=html(panels,'div',null,'read-panel');html(box,'h6',labels[i]);
      const g=svg(box,'svg',{viewBox:'0 0 326 220',role:'img','aria-label':labels[i]+' 的十次虛擬 XY 路徑'});
      svg(g,'rect',{x:80,y:16,width:side,height:side,fill:'white',stroke:'#9fafa9','stroke-width':.8});
      for(const f of [0,.5,1]){
        const x=80+f*side,y=180-f*side;
        svg(g,'text',{x,y:194,'text-anchor':'middle','font-size':10},Math.round(left+f*span));
        svg(g,'text',{x:74,y:y+3,'text-anchor':'end','font-size':10},Math.round(bottom+f*span));
      }
      svg(g,'text',{x:80,y:11,'font-size':10},'虛擬 Y (mm)');
      svg(g,'text',{x:162,y:211,'text-anchor':'middle','font-size':10},'虛擬 X (mm)');
      for(const [k,c] of colors.entries())for(const t of records){
        let d='',move=true;
        for(const a of t.trace){
          if(!a){move=true;continue;}
          d+=(move?'M':'L')+xp(a[8+2*k]).toFixed(1)+','+yp(a[9+2*k]).toFixed(1);move=false;
        }
        const path=svg(g,'path',{d,fill:'none',stroke:c,'stroke-width':k?1:.7,opacity:k?.76:.65});
        svg(path,'title',{},'Trial '+t.id+' · '+(k?'LOWESS':'原始'));
      }
    }
    fig.append(window.FEFigureKey([{label:'原始位置',color:colors[0]},{label:'0.5 秒 LOWESS',color:colors[1]}]));
    const extent=tracks.map(rows=>mean(rows.map(t=>{
      const valid=t.trace.filter(Boolean);if(valid.length<2)return null;
      const first=valid[0],last=valid.at(-1);return Math.hypot(last[8]-first[8],last[9]-first[9]);
    })));
    R.note(fig,'各次起終點的平均直線距離為 ON '+M.fmt(extent[0],1)+' mm、OFF '+M.fmt(extent[1],1)+' mm。',
      '每條線為一個 trial，可追蹤的連續片段分開繪製。兩期的 X、Y 軸使用相同空間尺度。展示約每 0.25 秒取樣，圖中距離依顯示軌跡的首末有效點計算。');
  }
  window.FETimeReadings={timePlate,bearings,trajectories};
})();