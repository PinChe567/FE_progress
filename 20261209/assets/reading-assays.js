(() => {
  'use strict';
  const R=window.FEReading,{P,M,meta}=R;
  const {html,svg,chart,mean,meanCurve,range,teal,purple,rust}=P,{fmt,ids}=M;
  const finite=Number.isFinite;
  const source=window.FEAssayReadouts,phase=['on','off'];
  const phaseName=['ON 顯示條紋','OFF 全暗'];
  const axes=[[-180,'−180'],[-90,'−90'],[0,'0'],[90,'90'],[180,'180']];
  const angleTicks=axes.map(([v,s])=>[(v+180)/360,s]);
  const samplesOf=(records)=>records.map(r=>r.sample);
  const plotFamily=(host,title,method,result,rows,columns=2)=>R.group(host,{title,method,result,cols:columns,rows:rows.map((r,i)=>[r[0],{index:i}])},
    (el,v)=>{const r=rows[v.index];if(r[1].values)el.heat=r[1];else R.captureChart(el,r[0],method,r[1],r[2]);},{});
  const countUnit=daily=>daily?'個 trial':'隻';
  function estimates(host,kind,flies,daily){
    const key={grid:'effect',light:'delta_r',dark:'excess',random:'excess'}[kind];
    const label={grid:'實測順向轉速 (°/s)',light:'行走 R₁（ON − OFF）',dark:'前方佔時超過打亂量 (pp)',random:'前方佔時超過打亂量 (pp)'}[kind];
    const method={grid:'每段取五秒移動期間的平均有號轉速，乘光柵方向（左 −1、右 +1），再對速度與 trial 等權。正值表示順向。',light:'同一 trial 用 ON 末 20 秒配 OFF 首 20 秒。兩窗各需有效追蹤 ≥18 秒並有效行走 ≥3 秒。',dark:'前方為 ±30°。每個 trial 的 60 秒觀察值減去保留相同起點的打亂期望。',random:'每個 trial 一開始抽一次起始角，實測前方 ±30° 佔時減去同起點打亂期望。'}[kind];
    const numb=kind==='light'?3:1;
    const items=daily?flies[0].trials.map(t=>({id:'T'+t.trial,v:t[key]})):flies.map(f=>({id:f.sample,v:f.effect}));
    const x=ids(items.length).map(i=>i+1),ys=items.map(p=>p.v),avg=mean(ys),unit=daily?'Trial':'果蠅';
    const xr=[.55,Math.max(1.45,items.length+.45)];
    const series=[{x,y:ys,dots:true,pointsOnly:true,color:teal,name:unit,tip:j=>items[j].id}];
    const keys=[{label:daily?'單一 trial':'每隻一點',marker:'circle',shape:'point',color:teal}];
    if(items.length>1){
      keys.push({label:'平均',color:purple,width:2.1});
      series.push({x:xr,y:[avg,avg],color:purple,name:'平均',width:2.1});
    }
    keys.push({label:'零效應',color:'#8c7667',dash:'3 3'});
    const opt={x,xRange:xr,ticks:x.map((v,j)=>[v,items[j].id]),xLabel:unit,yLabel:label,ref:0,key:keys};
    const f=flies[0];const pval=v=>v<.0001?'<0.0001':Number(v.toPrecision(4));
    const result=daily?(f.effective_trials+' 個可評估 trial 中有 '+f.consistent_trials+' 個與預期同向。效應 '+fmt(f.effect,numb)+'，個體 Holm p = '+pval(f.holm20)+'。'):
      ((items.length===1?'僅 '+items[0].id+' 入選，其效應為 ':'入選 '+items.length+' 隻的平均效應為 ')+
       fmt(avg,numb)+({grid:' °/s',light:'',dark:' 個百分點',random:' 個百分點'}[kind])+'。');
    plotFamily(host,daily?'本次紀錄的主要反應':'符合預期方向個體的主要反應',method+
      (daily?' 個體檢定對 21 隻共同做 Holm 校正。':' 以主要效應大於零選取個體，這組數值描述入選後的反應幅度。'),
      result,[[daily?'逐 trial':'入選果蠅',opt,series]]);
  }
  function literature(host,kind,flies,daily){
    const data=flies.map(f=>({...f,trials:source.flies[f.sample]})),tmp=document.createElement('div');
    if(kind==='grid')P.grating(tmp,data,daily);
    else if(kind==='light')P.lightBar(tmp,data,daily);
    else {P.darkBar(tmp,data,daily,kind==='random');P.trialProgress(tmp,data);}
    const figs=[...tmp.querySelectorAll('figure')],take=(title,i,j,method,labels)=>R.fromFigures(host,title,figs.slice(i,j),method,null,labels);
    if(kind==='grid'){
      take('光柵起動與不同頻率的追隨轉向',0,2,null,['起動前後的有號轉速','六種時間頻率的順向轉速']);
      take('早晚反應與視動指數',2,4,null,['起動後的早、晚時窗','視動指數 OI']);return;
    }
    if(kind==='light'){
      take('觀察窗拉長後，方向仍集中嗎？',daily?1:2,daily?2:3,null,['不同窗長的全時與行走 R₁']);
      return;
    }
    take('暗條方位分布與兩種文獻取樣法',0,2,'兩圖限前 20 秒。左圖加總各方向的有效秒數，右圖將同一連續段以 20 Hz 插值後分到相同的 5° 箱。',['Groschner · 有效時間加權','Bahl · 20 Hz 等間距取樣']);
    take('前方停留與同起點打亂對照',2,4,null,['前方 ±10° 與 ±30°','相同起點的打亂與實測']);
    let j=4;if(kind==='random'){take('隨機起始後是否靠近正前方？',j,++j,null,['起始角與末段方位']);}
    take('重複 trial 後的前方定位',j,j+3,'逐次比較實測前方佔時與同起點打亂。早、晚期分別取前、末三次，保留有合格配對的個體。無獎賞訓練對照，變化僅描述 trial 趨勢。',['超過打亂的停留量','全有效時間的前方佔時','只看有效行走']);
  }
  function directions(host,ids_){
    const rows=window.FCGridTests.filter(f=>ids_.includes(f.sample));
    const vals=ids(9).map(k=>{const x=Math.floor(k/3),y=k%3;return mean(rows.map(f=>{const a=f.matrix[y],sum=a.reduce((a,b)=>a+b,0);return sum?100*a[x]/sum:null;}));});
    const heat={title:'光柵靜止與移動時的轉向',nx:3,ny:3,values:vals,lo:0,hi:100,cellText:true,decimals:1,
      xt:M.namedTicks(['左轉','停轉','右轉']),yt:M.namedTicks(['左移','靜止','右移']),xl:'果蠅轉向',yl:'光柵狀態',unit:'同一光柵狀態內的時間幀 (%)'};
    const opt={x:[0,1],xRange:[-.3,1.3],ticks:[[0,'靜止 5 s'],[1,'移動 5 s']],xLabel:'刺激階段',yLabel:'有效行走比例 (%)',yRange:[0,100,[0,25,50,75,100]],key:[{label:'單隻',color:'#9cbab1'},{label:'平均',color:teal,width:2.5,marker:'circle'}]};
    const yy=rows.map(f=>[f.static.walk_pct,f.motion.walk_pct]),avg=meanCurve(yy,2);
    plotFamily(host,'同樣是五秒，光柵靜止與移動時有何不同？','左圖先在每隻內按該行光柵狀態正規化，每行合計 100%。停轉為 |轉速| ≤3°/s。右圖使用完整五秒的有效追蹤時長。','靜止時有 '+fmt(vals[4],1)+'% 的幀屬停轉。行走比例在靜止與移動時分別為 '+fmt(avg[0],1)+'% 與 '+fmt(avg[1],1)+'%。',[
      ['轉向的條件分布',heat],['有效行走比例',opt,[...rows.map((f,i)=>({y:yy[i],name:f.sample,color:'#9cbab1',width:1})),{y:avg,name:'平均',color:teal,width:2.5,dots:true}]]]);
  }
  function gratingEpochs(host,flies,daily){
    const selected=samplesOf(flies),tests=window.FCGridTests.filter(f=>selected.includes(f.sample));
    const x=[1,2,3],ys=tests.map(f=>[f.raw.r,f.raw.rho,f.raw.r2]),avg=meanCurve(ys,3);
    const coefficients={x,xRange:[.7,3.3],ticks:[[1,'Pearson r'],[2,'Spearman ρ'],[3,'R²']],xLabel:'每個五秒移動段一筆',yLabel:'係數',yRange:[-1,1,[-1,-.5,0,.5,1]],key:[{label:'單隻',color:'#a8bcb4',marker:'circle'},{label:'平均',color:teal,marker:'circle'}]};
    const curves=[...ys.map((y,i)=>({x,y,pointsOnly:true,dots:true,name:tests[i].sample,color:'#a8bcb4',radius:2})),{x,y:avg,pointsOnly:true,dots:true,radius:4,name:'平均',color:teal}];
    plotFamily(host,'逐刺激段的光柵速度 × 果蠅轉速','每隻用五秒移動段的平均實測轉速，對有號光柵速度計算 Pearson r、Spearman ρ 與含截距的線性迴歸 R²，再對果蠅等權。',
      '逐段 Pearson r、Spearman ρ 和 R² 分別為 '+avg.map(v=>fmt(v,3)).join('、')+'。',[['移動段',coefficients,curves]]);
    if(!daily)return;
    const epochs=window.FEGridData.sessions[selected[0]].epochs;
    const tmp=document.createElement('div'),colors=[rust,teal];
    const stages=['靜止五秒','移動五秒'];
    const tags=(e,j)=>'Trial '+e.trial+' · 刺激 '+e.epoch+' · '+stages[j]+'｜本段光柵 '+fmt(j?e.grating_deg_s:0,0)+' °/s，果蠅 '+fmt(j?e.fly_deg_s:e.static_deg_s,1)+' °/s｜同組靜止 '+fmt(e.static_deg_s,1)+'、移動 '+fmt(e.fly_deg_s,1)+' °/s｜移動期間行走 '+fmt(e.motion_walk_pct,1)+'%';
    const datasets=stages.map((name,j)=>({x:epochs.map(e=>j?e.grating_deg_s:0),y:epochs.map(e=>j?e.fly_deg_s:e.static_deg_s),name,color:colors[j],pointsOnly:true,dots:true,radius:j?2.5:2,tip:i=>tags(epochs[i],j)}));
    const g=chart(tmp,'靜止與移動的實測轉速','',{xRange:[-40,40],ticks:[-36,-18,0,18,36],xLabel:'有號光柵速度 (°/s)',yLabel:'果蠅轉速 (°/s)',key:stages.map((label,j)=>({label,color:colors[j],marker:'circle'}))},datasets);
    g.querySelectorAll('.read-series').forEach((series,j)=>series.querySelectorAll('circle').forEach((dot,i)=>{
      const ep=epochs[i];dot.dataset.stim=tags(ep,j);dot.dataset.wave=ep.trace.join(',');dot.dataset.stimSelected=j===0&&i===0?'1':'0';dot.setAttribute('tabindex',j===0&&i===0?'0':'-1');
    }));
    const target=R.fromFigures(host,'每一次光柵刺激的轉向',Array.from(tmp.querySelectorAll('figure')),
      '每組刺激各畫一個五秒靜止點與一個五秒移動點。游標移到點上可讀取該筆紀錄與其十秒時程。',
      epochs.length+' 個移動段中，有 '+epochs.filter(e=>e.grating_deg_s*e.fly_deg_s>0).length+' 個的平均轉向與光柵同向。',['靜止和移動同圖比較']);
    const tooltip=html(target,'output',null,'stim-observation');target.insertBefore(tooltip,target.querySelector('figcaption'));tooltip.setAttribute('aria-live','polite');
    html(tooltip,'span',target.querySelector('[data-stim]').dataset.stim);
    const trace=svg(tooltip,'svg',{viewBox:'0 0 260 74',role:'img','aria-label':'該刺激前後十秒的有號轉速'});
    svg(trace,'line',{x1:30,x2:245,y1:36,y2:36,stroke:'#b8c4bc'});
    svg(trace,'line',{x1:137.5,x2:137.5,y1:12,y2:54,stroke:'#9a826c','stroke-dasharray':'3 2'});
    svg(trace,'path',{'data-wave-line':'',fill:'none',stroke:teal,'stroke-width':1.4});
    svg(trace,'text',{x:3,y:10,'font-size':9,'data-wave-scale':''});
    for(const [x,s] of [[30,'−5 s'],[137.5,'0 起動'],[245,'+5 s']])svg(trace,'text',{x,y:68,'text-anchor':'middle','font-size':9},s);
  }
  function activity(host,flies,daily){
    const selected=samplesOf(flies),rows=window.FECohortSpeed.filter(f=>selected.includes(f.sample));
    const r=rows[0],records=daily?window.FESessionSpeeds[r.sample].trials.map(t=>({id:'T'+t.trial,speeds:t})):rows.map(f=>({id:f.sample,speeds:f.speeds}));
    const opts=[['walk_mm_s','有效行走時的前進速率','mm/s'],['turn_deg_s','有效轉向時的角速率','°/s'],['translation_mm_s','全有效時間的平移速率','mm/s'],['all_turn_deg_s','全有效時間的角速率','°/s']];
    const plots=opts.map(([k,title,unit])=>{
      const ys=records.map(r=>r.speeds[k]),x=[0,1,2];
      return [title,{x,xRange:[-.25,2.25],ticks:[[0,'全部'],[1,'最快 50%'],[2,'最快 20%']],xLabel:'依速率排序',yLabel:title+' ('+unit+')',key:[{label:records[0].id.startsWith('T')?'同一 trial':'同一隻',color:'#a8bcb4'},{label:'平均',color:teal,marker:'circle',width:2.5}]},
        [...ys.map((y,i)=>({x,y,name:records[i].id,color:'#a8bcb4',width:1,dots:true,radius:1.7})),{x,y:meanCurve(ys,3),dots:true,color:teal,width:2.5,name:'平均'}]];
    });
    const perTrial=records[0].id.startsWith('T');
    const times=perTrial?records.map(v=>v.speeds.times):rows.map(f=>[f.valid_s/f.trials,f.walk_s/f.trials]);
    const x=records.map((_,i)=>i+1),xr=[.5,Math.max(1.5,x.length+.5)];
    const walking=[['有效行走時長','平均每 trial 行走 (s)',times.map(t=>t[1])],['有效行走比例','有效追蹤中行走 (%)',times.map(t=>t[0]>0?100*t[1]/t[0]:null)]];
    const timePlots=walking.map(([name,unit,y])=>[name,{x,xRange:xr,ticks:x.map((j,i)=>[j,records[i].id]),xLabel:perTrial?'Trial':'果蠅',yLabel:unit,
      yRange:unit.endsWith('(%)')?[0,100,[0,25,50,75,100]]:undefined,key:[{label:perTrial?'單一 trial':'單隻',color:teal,shape:'point',marker:'circle'},{label:'平均',color:purple}]},
      [{x,y,name:name,color:teal,dots:true,pointsOnly:true},{x:xr,y:[mean(y),mean(y)],color:purple,name:'平均'}]]);
    plots.unshift(...timePlots);
    plotFamily(host,'有效行走時間與速度分布','每隻的有效行走比例用行走秒數除以有效追蹤秒數。各圖依同一場內速度排序，比較全部、最快一半與最快五分之一。有效行走採原週報的平滑前進速率門檻。',
      '平均每個 trial 有 '+fmt(mean(rows.map(f=>f.walk_s/f.trials)),1)+' 秒有效行走，占有效追蹤時間 '+fmt(100*mean(rows.map(f=>f.walk_s/f.valid_s)),1)+'%。',plots);
  }
  function decode(codes,n,den=1){
    const a=new Float64Array(n);let i=0;
    for(let j=0;j<codes.length;j+=2){i+=codes[j];a[i]=codes[j+1]/den;}
    return a;
  }
  function barHeat(host,flies,daily){
    const id=flies[0].sample,sets=samplesOf(flies),labels=['平移速率','轉向速率','平移／轉向比'],units=['mm/s','°/s','mm/deg'];
    const spec=(title,vals,nx,ny,range,yl,unit)=>({title,values:vals,nx,ny,lo:0,hi:Math.max(0,...vals.filter(finite)),sqrt:true,zeroBlank:true,xl:'虛擬航向 (°)',yl,unit,xt:angleTicks,yt:M.ticks(0,range)});
    if(daily){
      const prob=BarAngleData[id].probability,variants=[];
      for(const [i,k] of ['speed_mm_s','speed_deg_s','speed_ratio'].entries())for(const [j,ph] of phase.entries()){
        const d=prob[ph][k],a=decode(d.cells,3600,100000),vals=ids(3600).map(t=>a[(t%50)*72+Math.floor(t/50)]);
        variants.push([labels[i]+' · '+phaseName[j],spec(labels[i],vals,72,50,d.high,labels[i]+' ('+units[i]+')','該階段時間 (%)')]);
      }
      plotFamily(host,'原版 Bin10 航向熱圖','原 notebook 每 10 幀合成一點，位置及速度使用 0.5 秒 LOWESS。每格為 5° × 一個速率箱。兩期用共同的第 98 百分位速率上限；色階為各期時間百分比。','平移速率超出縱軸上限的時間為 ON '+fmt(prob.on.speed_mm_s.outside,1)+'%、OFF '+fmt(prob.off.speed_mm_s.outside,1)+'%。',variants);
    }
    const rows=phase.map((ph,j)=>{
      const v=sets.map(code=>{const t=window.CohortBarBearings.tests[code];const cells=t.speedCells?t.speedCells[ph]:BarAngleData[code].seconds['full-bearing-'+ph].cells;
        const a=decode(cells,756),total=a.reduce((x,y)=>x+y,0);return ids(756).map(i=>total?100*a[(i%21)*36+Math.floor(i/21)]/total:null);});
      const vals=meanCurve(v,756),g=spec(phaseName[j],vals,36,21,21,'平移速率 (mm/s)','該階段有效時間 (%)');g.xl='條紋方位 (°)';g.yt=[[0,'0'],[.5,'10'],[.975,'≥20']];return [phaseName[j],g];
    });
    plotFamily(host,'條紋方位與平移速率的明暗比較','10° × 1 mm/s 分箱，最上列包含 ≥20 mm/s。每隻先轉為各階段的時間百分比，再對果蠅取平均。','最常見的一格在 ON、OFF 分別占 '+fmt(rows[0][1].hi,1)+'%、'+fmt(rows[1][1].hi,1)+'% 的有效時間。',rows);
  }
  function legacyWindows(host,fly){
    const data=BarAngleData[fly.sample].seconds,rows=[];
    for(const [windowName,scope] of [['full','完整階段'],['win','熄燈前後 20 秒']]){
      for(const [coordinate,name] of [['bearing','條方位'],['heading','虛擬航向']]){
        for(const [j,ph] of phase.entries()){
          const cell=data[windowName+'-'+coordinate+'-'+ph],a=decode(cell.cells,756,1000);
          const values=ids(756).map(i=>a[(i%21)*36+Math.floor(i/21)]);
          rows.push([scope+' · '+name+' · '+ph.toUpperCase(),{title:name+'與平移速率',values,nx:36,ny:21,
            lo:0,hi:Math.max(...values),sqrt:true,zeroBlank:true,xl:name+' (°)',yl:'平移速率 (mm/s)',
            xt:angleTicks,yt:[[0,'0'],[10/21,'10'],[20.5/21,'≥20']],unit:'有效觀察時間 (s)'}]);
        }
      }
    }
    plotFamily(host,'不同方位與速率一共觀察了幾秒？',
      '沿用原逐場 10° × 1 mm/s 的分箱，將有效觀察秒數加總。完整期為 ON 60 秒、OFF 20 秒，等長窗為 ON 末 20 秒與 OFF 首 20 秒。各圖色條標出該時窗實際觀察到的秒數範圍。',
      '熄燈前後的等長窗各累積 '+fmt(data['win-bearing-on'].seconds,1)+' 與 '+fmt(data['win-bearing-off'].seconds,1)+' 秒有效追蹤。',rows);
  }
  function pooledWindows(host,flies){
    const samples=samplesOf(flies),records=window.FECohortBars.filter(f=>samples.includes(f.sample)),rows=[];
    for(const [w,windowName] of [['full','完整階段'],['win','熄燈前後 20 秒']]){
      for(const [j,ph] of phase.entries()){
        const vals=records.map(f=>f.phases[w+'_'+ph]);
        const groups=[['all','全時',rust],['walk','有效行走',teal]],x=[0,1,2],series=[];
        for(const [measure,label,color] of groups){
          const ys=vals.map(v=>['mean','equal','pooled'].map(k=>v[measure][k]));
          if(records.length>1)ys.forEach((y,i)=>series.push({x,y,name:records[i].sample,color,width:.8,opacity:.28}));
          series.push({x,y:meanCurve(ys,3),name:label,color,width:2.2,dots:true});
        }
        rows.push([windowName+' · '+phaseName[j],{x,xRange:[-.18,2.18],xLabel:'集中度算法',yLabel:'方位集中度 R₁',
          ticks:[[0,'逐次取 R'],[1,'等權合成'],[2,'按秒合成']],yRange:[0,1,[0,.25,.5,.75,1]],
          key:groups.map(([,label,color])=>({label,color,marker:'circle'}))},series]);
      }
    }
    const gap=mean(records.map(f=>f.phases.full_on.walk).filter(v=>finite(v.mean)&&finite(v.pooled)).map(v=>v.mean-v.pooled));
    plotFamily(host,'原逐場行走門檻下的三種 R₁',
      '逐次取 R 使用各 trial 向量長度的平均，另兩種算法先合成向量，再取長度。等權合成給每個 trial 相同權重，按秒合成按各 trial 的有效時長加權。完整 ON 的行走版要求每次至少行走 5 秒。',
      '完整 ON 的行走 R₁，逐次平均減按秒合成為 '+fmt(gap,3)+'。偏好角分散時，合成向量會彼此抵消。',rows);
  }
  function landmarkShapes(host,flies,daily){
    const {fig,panels}=R.block(host,'條紋方位的分布有幾個峰？',1);
    const keys=[['unimodal_pva','單峰（向量）'],['unimodal_fit','單峰（擬合）'],['bimodal_fit','雙峰'],['uncertain','擬合邊界'],['unclassified','未分類'],['activity','活動不足'],['tracking','追蹤不足']];
    const plot=html(panels,'div',null,'read-panel');
    const g=svg(plot,'svg',{viewBox:'0 0 348 198',role:'img','aria-label':'各隻在七種方位分類中的試次比例'});
    const across=flies.map(f=>meta.fitCategories[f.sample]);
    for(const x of [0,25,50,75,100]){
      const pos=86+2.3*x;svg(g,'line',{x1:pos,x2:pos,y1:10,y2:163,stroke:'#e0e7e1'});
      svg(g,'text',{x:pos,y:176,'text-anchor':'middle','font-size':10},x);
    }
    svg(g,'text',{x:201,y:192,'text-anchor':'middle','font-size':10},'全部 trial 中的比例 (%)');
    keys.forEach(([key,label],i)=>{
      const y=17+23*i,each=across.map(a=>100*a.filter(x=>x===key).length/a.length);
      svg(g,'text',{x:80,y:y+3,'text-anchor':'end','font-size':10},label);
      if(!daily)each.forEach((v,k)=>{
        const dot=svg(g,'circle',{cx:86+2.3*v,cy:y+(k-(each.length-1)/2)*1.45,r:2.6,fill:'#a8bdb3'});
        svg(dot,'title',{},flies[k].sample+' · '+label+' '+fmt(v,0)+'%');
      });
      const xpos=86+2.3*mean(each);
      svg(g,'path',{d:'M'+xpos+' '+(y-3.8)+'l3.8 3.8 -3.8 3.8 -3.8 -3.8z',fill:teal});
    });
    fig.append(window.FEFigureKey([!daily&&{label:'單隻',color:'#a8bdb3',shape:'point',marker:'circle'},
      {label:daily?'本隻各分類的比例':'果蠅等權平均',color:teal,shape:'point',marker:'diamond'}]));
    const ts=across.flat(),single=ts.filter(k=>k.startsWith('unimodal')).length,bi=ts.filter(k=>k==='bimodal_fit').length;
    const cap=R.note(fig,ts.length+' 個 trial 中，'+single+' 個呈單峰、'+bi+' 個呈雙峰。單峰也可能落在側方或後方。',
      '依 Haberkern Fig. 3，先篩平移 >2 mm/s 占時 >20% 的 trial，再用 20° 箱、平均向量與單／雙峰模型分類。擬合採每秒中點與 399 次參數自助抽樣。');
    const method=cap.querySelector('.read-method'),part=document.createElement('span');
    while(method.childNodes.length>1)part.append(method.childNodes[1]);part.append('　');
    const link=html(part,'a','Haberkern et al. (2019)');link.href=meta.references[7][1];method.append(part);
  }
  function trialTracks(host,f){
    const phaseData=window.FENotebookOne.flies[f.sample].states;
    const rows=[],frac=[];
    for(const field of [{key:1,name:'平移速率',unit:'mm/s'},{key:3,name:'角速率',unit:'°/s'},{key:7,name:'條的方位',unit:'°'}]){
      for(const [i,ph] of phase.entries()){
        const trials=phaseData[ph].trials,n=ph==='on'?60:20,dy=trials.length,vals=Array(n*dy).fill(null);
        trials.forEach((t,y)=>{const bins=Array.from({length:n},()=>[]);for(const x of t.trace||[])if(x&&x[0]>=0&&x[0]<n)bins[Math.floor(x[0])].push(x[field.key]);
          bins.forEach((a,j)=>{if(a.length){if(field.key===7){const xx=mean(a.map(v=>Math.cos(v*Math.PI/180))),yy=mean(a.map(v=>Math.sin(v*Math.PI/180)));if(Math.hypot(xx,yy)>1e-10)vals[j*dy+y]=Math.atan2(yy,xx)*180/Math.PI;}else vals[j*dy+y]=mean(a);}});
        });
        const max=Math.max(0,...vals.filter(finite));rows.push([field.name+' · '+phaseName[i],{title:field.name,nx:n,ny:dy,values:vals,lo:field.key===7?-180:0,hi:field.key===7?180:max,sqrt:field.key!==7,zeroBlank:field.key!==7,xl:'階段起點後 (s)',yl:'Trial',unit:field.name+' ('+field.unit+')',xt:M.ticks(0,n),yt:[[.05,'1'],[.45,'5'],[.95,'10']],signedMeaning:field.key===7?'藍＝負角　米白＝正前方　紅＝正角':undefined}]);
      }
    }
    plotFamily(host,'十次 trial 的運動與條方位時程','每列一個 trial。以顯示用軌跡（約 0.25 秒一點）作一秒摘要，方位取圓周均值。前面各項統計使用全部有效幀。ON 與 OFF 各自定色，跨期比較請讀各自的數值刻度。','十次試驗依序排列。ON 有效行走比例由首三次平均 '+fmt(100*mean(phaseData.on.trials.slice(0,3).map(t=>t.metrics[3])),1)+'% 到末三次 '+fmt(100*mean(phaseData.on.trials.slice(-3).map(t=>t.metrics[3])),1)+'%。',rows);
  }
  window.compileReadingPlate=(kind,samples,daily)=>{
    const host=document.createElement('div'),flies=samples.map(s=>meta.flies.find(f=>f.sample===s));
    estimates(host,kind,flies,daily);
    if(kind==='grid'){directions(host,samples);gratingEpochs(host,flies,daily);}
    if(kind==='light')window.renderLightPreference(host,flies,daily,plotFamily);
    literature(host,kind,flies,daily);
    if(kind!=='grid'){
      if(kind!=='light')pooledWindows(host,flies);
      landmarkShapes(host,flies,daily);
      window.FETimeReadings.timePlate(host,flies,daily);
      if(kind!=='light'){
        if(daily)legacyWindows(host,flies[0]);else window.FETimeReadings.bearings(host,flies);
        barHeat(host,flies,daily);
      }
    }
    R.notebook(host,kind,samples,daily);
    activity(host,flies,daily);
    if(daily&&kind!=='grid'){trialTracks(host,flies[0]);window.FETimeReadings.trajectories(host,flies[0]);}
    host.querySelectorAll('svg [tabindex]:not([data-stim])').forEach(n=>n.removeAttribute('tabindex'));
    return host.innerHTML;
  };
})();
