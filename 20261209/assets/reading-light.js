(() => {
  'use strict';
  const {P,M,block,note,matrix}=window.FEReading;
  const {mean,html,svg,teal,rust}=P, {fmt,ids}=M;
  const finite=Number.isFinite, phases=['on','off','transfer'];
  const titles={on:'ON 末 20 秒 · ON 峰為 0°',off:'OFF 首 20 秒 · OFF 峰為 0°',transfer:'同一段 OFF · 沿用 ON 峰',full:'完整 ON 60 秒 · 各 trial 的 ON 峰為 0°'};
  const colors=['#205e7d','#af6539','#43866e','#88649a','#7a722b','#b04c68','#5369a8','#388784','#98533c','#605785'];
  const wrap=v=>(v+540)%360-180;
  const equal=(sets,fn)=>mean(sets.map(set=>mean(set.map(fn))));
  const numberOf=sets=>sets.reduce((n,set)=>n+set.length,0);
  const meanAt=(rows,i)=>mean(rows.map(a=>a[i]));
  const read=(trial,k)=>trial[k==='transfer'?'off':k];
  const delta=(trial,k)=>k==='transfer'?wrap(trial.on.peak-trial.off.peak):0;
  const shift=(trial,k)=>-delta(trial,k)/10;
  const cycle=(i,n)=>(i%n+n)%n;
  function averagePath(paths){
    const n=Math.max(0,...paths.map(p=>p.length));
    return ids(n).map(i=>{
      const points=paths.map(p=>p[i]).filter(Boolean);
      return points.length?[mean(points.map(p=>p[0])),mean(points.map(p=>p[1]))]:null;
    });
  }
  function pathsFor(sets,k,daily){
    const perFly=sets.map(trials=>trials.map(t=>{
      const a=delta(t,k)*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
      return read(t,k).xy.map(p=>p?[p[0]*c-p[1]*s,p[0]*s+p[1]*c]:null);
    }));
    return daily?perFly[0]:perFly.map(averagePath);
  }
  function timeMap(sets,k){
    const n=k==='full'?60:20, nz=36;
    const byFly=sets.map(trials=>{
      const sums=Array(n*nz).fill(0), counts=Array(n).fill(0);
      for(const t of trials){
        const hist=read(t,k).time,d=shift(t,k);
        hist.forEach((column,x)=>{
          if(!column)return;
          counts[x]++;
          for(const [bin,value] of column)sums[x*nz+cycle(bin+d,nz)]+=value;
        });
      }
      return sums.map((v,i)=>counts[Math.floor(i/nz)]?v/counts[Math.floor(i/nz)]:null);
    });
    return {title:titles[k],nx:n,ny:nz,values:ids(n*nz).map(i=>meanAt(byFly,i)),
      zeroBlank:true,xl:'窗起點後時間 (s)',yl:'相對方位 (°)',xt:M.ticks(0,n),yt:angleTicks(),
      unit:'該秒有效追蹤時間 (%)'};
  }
  function angleTicks(){
    return [-180,-90,0,90,170].map(x=>[(x+185)/360,x===-180?'±180':String(x)]);
  }
  function speedMap(sets,k){
    const sums=sets.map(trials=>{
      const pooled=Array(36*16).fill(0);
      for(const t of trials)for(const [bin,v] of read(t,k).speedHeat){
        const a=cycle(Math.floor(bin/16)+shift(t,k),36);
        pooled[a*16+bin%16]+=v;
      }
      return pooled.map(x=>trials.length?x/trials.length:null);
    });
    return {title:titles[k],nx:36,ny:16,values:ids(36*16).map(i=>meanAt(sums,i)),zeroBlank:true,
      xl:'相對方位 (°)',yl:'平移速率 (mm/s)',xt:angleTicks(),yt:[0,5,10,15].map(x=>[(x+.5)/16,x===15?'≥15':String(x)]),
      unit:'該窗有效追蹤時間 (%)'};
  }
  function drawTracks(parent,paths,labels,limit,title){
    const s=svg(parent,'svg',{viewBox:'0 0 254 243',role:'img','aria-label':title+'，果蠅球面重建軌跡，單位毫米'}),base=108,margin=23,size=164;
    const px=v=>margin+size/2+size*v/(2*limit),py=v=>base-size*v/(2*limit);
    const line=(x1,y1,x2,y2,stroke,dash)=>svg(s,'line',{x1,y1,x2,y2,stroke,'stroke-width':.8,'stroke-dasharray':dash||'none'});
    const label=(x,y,str,anchor='middle')=>svg(s,'text',{x,y,'text-anchor':anchor,'font-size':9},str);
    for(const v of [-limit,0,limit]){
      line(px(v),py(-limit),px(v),py(limit),'#d6dfd9',v===0?'3 3':null);
      line(px(-limit),py(v),px(limit),py(v),'#d6dfd9',v===0?'3 3':null);
      label(px(v),py(-limit)+13,String(v));label(px(-limit)-4,py(v)+3,String(v),'end');
    }
    label(px(0),14,'↑ 對齊方向 0°');label(px(0),226,'橫向位移 (mm)');label(px(limit)+2,py(limit)-4,'縱向 (mm)','end');
    for(const [j,path] of paths.entries()){
      let d='',gap=true;
      for(const pt of path){
        if(!pt){gap=true;continue;}
        d+=(gap?'M':'L')+px(pt[0]).toFixed(2)+','+py(pt[1]).toFixed(2);gap=false;
      }
      const c=colors[j%colors.length],g=svg(s,'g',{'aria-label':labels[j]});svg(g,'title',{},labels[j]);
      svg(g,'path',{d,fill:'none',stroke:c,'stroke-width':1.25,opacity:.8});
      const end=path.at(-1);
      if(end)svg(g,'circle',{cx:px(end[0]),cy:py(end[1]),r:2.2,fill:c});
    }
    svg(s,'circle',{cx:px(0),cy:py(0),r:2.8,fill:'white',stroke:'#283e34','stroke-width':1.1});
  }
  function angularTracks(sets,k,daily,flyNames){
    const byFly=sets.map(ts=>ts.map(t=>{
      const angle=-delta(t,k)*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle);
      return read(t,k).vectors.map(v=>v?[v[0]*c-v[1]*s,v[0]*s+v[1]*c]:null);
    }));
    const curves=daily?byFly[0]:byFly.map(averagePath);
    const names=daily?sets[0].map(t=>'T'+t.number):flyNames;
    const series=curves.map((path,j)=>{
      const x=[],y=[];
      let previous=null;
      path.forEach((v,i)=>{
        const a=v&&Math.hypot(v[0],v[1])>1e-6?wrap(Math.atan2(v[1],v[0])*180/Math.PI):null;
        if(finite(previous)&&finite(a)&&Math.abs(a-previous)>180){x.push(i+.5);y.push(null);}
        x.push(i+.5);y.push(a);previous=a;
      });
      return {x,y,name:names[j],color:colors[j%colors.length],width:1.15,opacity:.85};
    });
    return [titles[k],{xRange:[0,20],ticks:[0,5,10,15,20],xLabel:'窗起點後時間 (s)',yLabel:'相對方位 (°)',yRange:[-180,180,[-180,-90,0,90,180]],ref:0,
      key:names.map((label,i)=>({label,color:colors[i%colors.length]}))},series];
  }
  function peakPanels(host,sets,daily,flyNames,keys){
    const {fig,panels}=block(host,keys.length===1?'完整 ON 的峰值對齊軌跡與角度時程':'把每次 trial 的峰值轉到正上方，果蠅怎麼走？',keys.length===1?2:3);
    if(!daily&&keys.length>1)fig.id='population-light-peak-tracks';
    const paths=keys.map(k=>pathsFor(sets,k,daily));
    const max=Math.max(1,...paths.flat(2).filter(Boolean).map(p=>Math.max(Math.abs(p[0]),Math.abs(p[1]))));
    const step=10**Math.floor(Math.log10(max)),limit=Math.ceil(max/step)*step;
    const labels=daily?sets[0].map(t=>'T'+t.number):flyNames;
    for(const [i,k] of keys.entries()){
      const el=html(panels,'div',null,'read-panel');html(el,'h6',titles[k]);drawTracks(el,paths[i],labels,limit,titles[k]);
    }
    if(keys.length===1){
      const el=html(panels,'div',null,'read-panel heat-panel');html(el,'h6','完整 ON · 每秒各角度佔時');matrix(el,timeMap(sets,'full'));
    }
    fig.append(window.FEFigureKey([...labels.map((label,i)=>({label,color:colors[i%colors.length]})),{label:'起點',marker:'circle',shape:'point',fill:'white',color:'#283e34'},{label:'終點',marker:'circle',shape:'point',color:'#43594d'}]));
    const n=numberOf(sets);
    const result=keys.length===1?'完整 ON 的 '+n+' 個 trial 中，平均有 '+fmt(equal(sets,t=>t.full.near),1)+'% 的時間落在該次峰值 ±30°。':
      n+' 個等長配對中，熄燈前後的峰位平均相差 '+fmt(equal(sets,t=>t.transfer.drift),1)+'°。中、右圖使用完全相同的 OFF 位移。';
    note(fig,result,'每次將平滑後的虛擬條方位分成 10° 一箱，累加有效追蹤秒數，停留最久的箱中心為該窗 0°。以球面位移重建平面路徑，將起點移到原點並旋轉，保留毫米比例。線段只接續有效追蹤。'+(daily?'每條線是一個 trial。':'每條線是一隻果蠅的平均軌跡，各時點對該隻可用 trial 等權。'));
  }
  function pairedPlot(label,values,names,bounds){
    const x=[0,1],avg=[0,1].map(i=>mean(values.map(p=>p[i]))),color='#9eb6ab';
    return [label,{x,xRange:[-.35,1.35],ticks:[[0,'ON 末 20 s'],[1,'OFF 首 20 s']],xLabel:'同一 trial 配對',yLabel:label.includes('預測')?'方向維持分數':label,yRange:bounds,key:[{label:'配對',color,marker:'circle'},{label:'平均',color:teal,marker:'circle',width:2.8}]},[
      ...values.map((y,i)=>({x,y,name:names[i],color,dots:true,width:1,radius:2})),{x,y:avg,name:'平均',color:teal,dots:true,width:2.8,radius:3.4}]];
  }
  function pairValues(sets,daily,fn){
    return daily?sets[0].map(fn):sets.map(ts=>[0,1].map(i=>mean(ts.map(t=>fn(t)[i]))));
  }
  window.renderLightPreference=(host,flies,daily,plotFamily)=>{
    const ids_=flies.map(f=>f.sample);
    const sets=flies.map(f=>window.FEAssayReadouts.flies[f.sample].map(t=>({...t.preference,number:t.trial,pair:t.pair_walk,all:t.pair_all})));
    const matched=sets.map(ts=>ts.filter(t=>t.on&&t.off)),full=sets.map(ts=>ts.filter(t=>t.full));
    const names=daily?sets[0].map(t=>'T'+t.number):ids_,label=daily?'Trial':'果蠅';
    const x=ids(names.length).map(i=>i+1);
    const opt={x,xRange:[.5,names.length+.5],ticks:x.map((v,i)=>[v,names[i]]),xLabel:label};
    const dots=(ys,name,color)=>({x,y:ys,name,color,pointsOnly:true,dots:true,radius:2.8});
    const stageKey=[{label:'ON',marker:'circle',shape:'point',color:teal},{label:'OFF',marker:'circle',shape:'point',color:rust}];
    const get=(fn)=>daily?sets[0].map(fn):sets.map(ts=>mean(ts.map(fn)));
    const qualityR=get(t=>t.full?.r??null),qualityW=get(t=>t.full?.rw??null);
    const descriptive=[['完整 ON · 每次先算集中度 R₁',{...opt,yLabel:'R₁',yRange:[0,1,[0,.25,.5,.75,1]],key:[{label:'全時間',marker:'circle',shape:'point',color:teal},{label:'有效行走',marker:'circle',shape:'point',color:rust}]},[dots(qualityR,'全時間',teal),dots(qualityW,'有效行走',rust)]]];
    if(daily)descriptive.unshift(['各 trial 實際停留最久的角度',{...opt,yLabel:'實際峰位 (°)',yRange:[-180,180,[-180,-90,0,90,180]],key:stageKey},[dots(get(t=>t.on?.peak??null),'ON 峰',teal),dots(get(t=>t.off?.peak??null),'OFF 峰',rust)]]);
    else descriptive.unshift(['同一 trial，ON 與 OFF 峰位差多遠？',{...opt,yLabel:'峰位差 (°)',yRange:[0,180,[0,45,90,135,180]],key:[{label:'各隻的平均最短角差',marker:'circle',shape:'point',color:teal}]},[dots(get(t=>t.transfer?.drift??null),'ON/OFF 峰位差',teal)]]);
    plotFamily(host,'每個 trial 有自己的偏好方向嗎？','峰位取等長 20 秒內停最久的 10° 方位箱。R₁ 量化整段 60 秒對單一方向的集中度（0–1），行走版至少 5 秒有效行走。本圖按 trial 計算。'+(daily?'':'各隻分開取 trial 平均。'),
      '完整亮條期間，全時間 R₁ 平均 '+fmt(mean(qualityR),3)+'，有效行走 R₁ 平均 '+fmt(mean(qualityW),3)+'。',descriptive);
    const splits=sets.map(ts=>ts.filter(t=>t.cvOn&&t.cvOff)),score=t=>[t.cvOn.score,t.cvOff.score],drift=t=>[t.cvOn.drift,t.cvOff.drift];
    const sp=pairValues(splits,daily,score),sn=daily?splits[0].map(t=>'T'+t.number):names;
    const good=sp.filter(p=>p.every(finite)),ncv=numberOf(splits),nFull=numberOf(sets.map(ts=>ts.filter(t=>t.cvFull)));
    const scoreText=ncv?'ON 與 OFF 的維持分數為 '+fmt(mean(good.map(p=>p[0])),3)+'、'+fmt(mean(good.map(p=>p[1])),3)+'；'+good.filter(p=>p[0]>p[1]).length+'/'+good.length+(daily?' 個 trial':' 隻')+'在 ON 較高。':'這筆紀錄沒有同時達到兩期行走門檻的 trial。';
    const cvS=get(t=>t.cvFull?.score??null),cvD=get(t=>t.cvFull?.drift??null);
    plotFamily(host,'前半段選的方位，後半段還守得住嗎？','只取有效行走。前半段找出停最久的角度，再以後半段各幀和該峰的角差計算平均 cos（角差）。接近 +1 表示守住原方向，0 表示平均投影為零，−1 表示轉到對側。每半窗需追蹤 ≥90%、行走 ≥15%。',
      '完整 ON 可評估 '+nFull+' 個 trial，前後兩半的平均峰位差 '+fmt(mean(cvD),1)+'°。等長 ON／OFF 有 '+ncv+' 個配對。'+scoreText,[
      ['完整 ON · 前 30 秒預測後 30 秒',{...opt,yLabel:'方向維持分數',yRange:[-1,1,[-1,-.5,0,.5,1]],key:[{label:'前半峰位對後半投影',marker:'circle',shape:'point',color:teal}]},[dots(cvS,'完整 ON',teal)]],
      pairedPlot('等長窗 · 前 10 秒預測後 10 秒',sp,sn,[-1,1,[-1,-.5,0,.5,1]]),
      pairedPlot('兩半峰位差 (°)',pairValues(splits,daily,drift),sn,[0,180,[0,45,90,135,180]])],3);
    const comparisons=[['全時間 R₁','all'],['有效行走 R₁','pair']];
    const paired=sets.map(ts=>ts.filter(t=>t.pair)),rPairs=pairValues(paired,daily,t=>t.pair).filter(p=>p.every(finite));
    plotFamily(host,'同一個 trial，亮著和熄燈時的方向各有多集中？','ON 末 20 秒與 OFF 首 20 秒配對。R₁ 與峰值朝哪裡無關。兩窗都需追蹤 ≥18 秒；行走版另需兩窗各行走 ≥3 秒。各隻內 trial 等權。',
      numberOf(paired)+' 個有效行走配對；ON 與 OFF 行走 R₁ 分別為 '+fmt(mean(rPairs.map(p=>p[0])),3)+'、'+fmt(mean(rPairs.map(p=>p[1])),3)+'。',comparisons.map(([title,key])=>{
      const eligible=sets.map(ts=>ts.filter(t=>t[key]));
      return pairedPlot(title,pairValues(eligible,daily,t=>t[key]),daily?eligible[0].map(t=>'T'+t.number):names,[0,1,[0,.25,.5,.75,1]]);
    }));
    peakPanels(host,matched,daily,ids_,phases);
    plotFamily(host,'相對角度隨時間的軌跡','每秒以有效秒數加權算圓周平均角，±180° 的接縫斷線。'+(daily?'每條線是一個 trial。':'每條線是一隻果蠅的軌跡，每秒先將各 trial 對齊後的方向向量等權平均，再讀取角度。'),
      '左、中圖以各自最常停留的方向為 0°。沿用 ON 的方向看同一段 OFF，有 '+fmt(equal(matched,t=>t.transfer.near),1)+'% 的時間仍在原方向 ±30° 內。',phases.map(k=>angularTracks(matched,k,daily,ids_)),3);
    const onNear=equal(matched,t=>t.on.near),offNear=equal(matched,t=>t.off.near),fixed=equal(matched,t=>t.transfer.near);
    plotFamily(host,'峰值對齊後，偏好方位何時維持、何時偏離？','每一欄是一秒，顏色為當秒落在各 10° 相對角度的時間百分比。每秒需追蹤 ≥0.9 秒。先在每隻內等權平均 trial，再對果蠅等權。各圖有自己的色階。OFF 角度由球的轉動推算。',
      '各自找峰時，ON／OFF 在峰值 ±30° 的佔時為 '+fmt(onNear,1)+'%／'+fmt(offNear,1)+'%。熄燈後若沿用原本 ON 峰，佔時為 '+fmt(fixed,1)+'%。',phases.map(k=>[titles[k],timeMap(matched,k)]),3);
    const slow=k=>equal(matched,t=>read(t,k).speedHeat.filter(([bin])=>bin%16===0).reduce((z,cell)=>z+cell[1],0));
    plotFamily(host,'峰值附近的停留，出現在什麼行走速率？','橫軸是相對峰位，縱軸是平移速率（每格 1 mm/s，末格含所有 ≥15 mm/s）。每個 trial 先換算成該窗總時間百分比，含停步，再按隻平均。各自對齊會讓最高佔時的角度落在 0°。',
      '平移低於 1 mm/s 的時間在 ON 佔 '+fmt(slow('on'),1)+'%，在 OFF 佔 '+fmt(slow('off'),1)+'%。右圖可讀出這些慢速或停步時段偏離原 ON 峰多少。',phases.map(k=>[titles[k],speedMap(matched,k)]),3);
    peakPanels(host,full,daily,ids_,['full']);
  };
})();
