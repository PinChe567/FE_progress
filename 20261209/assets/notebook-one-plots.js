(() => {
  'use strict';
  window.drawOneNotebook=(flies,daily,book,P)=>{
    const {slot,chart,matrix,mean,meanCurve,ids,span,fmt,teal,rust,purple,svg,html,range}=P;
    const isNum=Number.isFinite;
    const coords=[['heading','虛擬航向'],['bar','條的相對方位'],['body_motion_angle','身體座標的移動方向']];
    const rates=[['speed','平移速率'],['angular_speed','角速率'],['speed_ratio','平移／轉向']];
    const measure=[['0','R₁'],['2','有效行走 R₁'],['1','軸向 R₂'],['3','有效行走比例'],['4','平移速率'],['5','角速率']];
    const label=['R₁','R₂','行走 R₁','行走比例 (%)','平移速率 (mm/s)','角速率 (°/s)'];
    const unit=['mm/s','°/s','mm/deg'],phases=['on','off'];
    const phase=['state','階段',[['on','ON 閉迴路'],['off','OFF 全暗']]];
    const coordsCtl=['coord','橫軸',coords],metricCtl=['k','指標',measure];
    const val=(v,k)=>isNum(v)?v*(k===3?100:1):null;
    const phaseName=k=>k==='on'?'ON':'OFF';
    const agree=(arr)=>arr.filter(x=>isNum(x)).length;
    const note='先算各 trial，再在每隻內平均。';
    const key=[{label:'ON 閉迴路',color:teal,marker:'circle'},{label:'OFF 全暗',color:rust,marker:'circle'}];
    const rAxis=[0,1,[0,.25,.5,.75,1]],pct=[0,100,[0,25,50,75,100]];
    const ntr=flies.reduce((s,f)=>s+f.matched.length,0);
    const xlabels=x=>x.map((v,i)=>[i+1,v]);
    function phasePlot(node,title,sub,x,ticks,xr,xlabel,ylabel,rows,result,options={}){
      const series=[];
      for(const [i,ph] of phases.entries()){
        const curves=rows[ph],c=i?rust:teal,avg=meanCurve(curves,x.length),n=ids(x.length).map(j=>curves.filter(a=>isNum(a[j])).length);
        if(!daily&&!options.pointsOnly)curves.forEach((y,j)=>series.push({x,y,name:flies[j].id+' '+phaseName(ph),fly:flies[j].id,color:c,width:.7,opacity:.23}));
        series.push({x,y:avg,name:phaseName(ph),color:c,width:2.4,dots:true,bounds:options.bounds?.[ph],pointsOnly:options.pointsOnly,radius:2.7,
          tip:j=>(options.tip?.(ph,j)||String(x[j]))+' · '+n[j]+' 隻'});
      }
      chart(node,title,sub,{x,xRange:xr,ticks,xLabel:xlabel,yLabel:ylabel,key,result,...options},series);
    }
    const selection=daily?[['trial','資料',[['all','全部 trial'],...flies[0].states.on.trials.map(t=>[String(t.trial),'Trial '+t.trial])]]]:[];
    slot('bar-heat',[coordsCtl,['speed','縱軸',rates],phase,...selection,['scale','色階',[['seconds','有效秒數'],['percent','有效時間比例']]],['transform','映色',daily?[['linear','線性'],['sqrt','平方根']]:[['sqrt','平方根'],['linear','線性']]]],(node,v)=>{
      const k=rates.findIndex(([id])=>id===v.speed),attr=v.coord+'_'+v.speed;
      const h=flies.map(f=>f.states[v.state].heat[attr]),pctMode=v.scale==='percent',native=daily&&(!P.sharedBins||v.trial!=='all'),upper=native?h[0].upper:book.limits[k];
      const chosen=daily&&v.trial!=='all'?h.map(rec=>rec.trial[v.trial]||{sec:0,native:[]}):h;
      const arrays=chosen.map(rec=>{
        if(!rec.sec)return Array(720).fill(null);
        return Array.from(P.unpack(rec[native?'native':'common'],720),s=>pctMode?100*s/rec.sec:s);
      });
      const values=meanCurve(arrays,720),peak=Math.max(0,...values.filter(isNum)),count=agree(chosen.map(o=>o.sec>0?o.sec:null));
      const scaleMax=native&&!pctMode?Math.max(...P.unpack(h[0].native,720)):peak;
      const aLabel=coords.find(c=>c[0]===v.coord)[1],metric=rates[k][1],step=upper/(native?40:39);
      const peakCell=values.indexOf(peak),angleBin=Math.floor(peakCell/40),speedBin=peakCell%40;
      const fraction=mean(chosen.map(rec=>rec.sec?100*P.unpack(rec[native?'native':'common'],720)[peakCell]/rec.sec:null));
      const rateText=!native&&speedBin===39?'≥'+upper:fmt(step*speedBin,1)+'–'+fmt(step*(speedBin+1),1);
      matrix(node,{title:'角度與'+metric+'的熱圖',nx:18,ny:40,values,lo:0,hi:scaleMax||1,sqrt:v.transform==='sqrt',zeroBlank:true,
        xl:aLabel+' (°)',yl:metric+' ('+unit[k]+')',xt:[ [0,'−180'],[.25,'−90'],[.5,'0'],[.75,'90'],[1,'180'] ],
        yt:native?P.ticks(0,upper):[[0,'0'],[.5,Number((20*step).toPrecision(3))],[.9875,'≥'+upper]],unit:pctMode?'各隻有效時間 (%)':daily?'有效秒數 (s)':'平均有效秒數／隻 (s)',
        result:count?'最常見的格子是 '+(-180+20*angleBin)+'° 至 '+(-160+20*angleBin)+'°、'+rateText+' '+unit[k]+'，平均佔有效時間 '+fmt(fraction,1)+'%。':'本窗無有效觀察。',
        
        note:phaseName(v.state)+' · '+count+' 隻，平均可用 '+fmt(mean(chosen.map(rec=>rec.sec)),1)+' 秒。'+(daily?'每格為 20° × 一個速率箱。':'各隻等權。末格收納超出值。')+' 白格為零。',
        detail:(a,b)=>'角度 '+(-180+20*a)+' 至 '+(-160+20*a)+'°，'+(b===39&&!native?'≥'+upper:fmt(b*step,2)+' 至 '+fmt((b+1)*step,2))+' '+unit[k]});
    });
    slot('bar-angles',[coordsCtl,['view','顯示',[['speed','各角度的平均速率'],['time','各角度的觀察秒數']]]],(node,v)=>{
      const support={},rows={},x=range(18,-170,20);const speed=v.view==='speed';
      for(const ph of phases){
        support[ph]=flies.map(f=>ids(18).map(i=>f.states[ph].trials.filter(t=>isNum(t.curve[v.coord][0][i])).length));
        rows[ph]=flies.map((f,j)=>ids(18).map(i=>{
          const arr=f.states[ph].trials.map(t=>t.curve[v.coord]);
          if(!speed)return arr.reduce((s,a)=>s+a[1][i],0);
          return support[ph][j][i]>=3?mean(arr.map(a=>a[0][i])):null;
        }));
      }
      const supported=ph=>meanCurve(rows[ph],18).filter(isNum).length;
      const obs=ph=>mean(rows[ph].map(v=>v.reduce((s,x)=>s+(x||0),0)));
      phasePlot(node,'哪些角度有足夠資料估計行走速度？','每個 20° 箱在一個 trial 需累積 ≥0.2 秒，且每隻至少 3 個 trial 達標才呈現速率。',x,[-180,-90,0,90,180],[-180,180],coords.find(c=>c[0]===v.coord)[1]+' (°)',speed?'平移速率 (mm/s)':'觀察秒數／隻',
        rows,speed?'18 個角度箱中，ON 有 '+supported('on')+' 箱、OFF 有 '+supported('off')+' 箱可估計速率。':'每隻在這組座標的有效時數為 ON '+fmt(obs('on'),1)+' 秒、OFF '+fmt(obs('off'),1)+' 秒。',
        {pointsOnly:speed,tip:(ph,i)=>x[i]+'° · '+support[ph].reduce((s,a)=>s+a[i],0)+' 個達 0.2 s 的 trial'});
    });
    slot('bar-windows',[metricCtl,['win','時間窗',[['ten','每 10 秒'],['half','0–30／30–60 秒'],['split','Notebook 的 80 秒切點']]]],(node,v)=>{
      const k=+v.k,win=v.win,lim=win==='ten'?8:2,x=win==='ten'?[5,15,25,35,45,55,65,75]:[1,2],rows={};
      for(const ph of phases){
        rows[ph]=flies.map(f=>ids(lim).map(j=>{
          const idx=win==='ten'&&ph==='off'?j-6:j;
          if(idx<0||win==='ten'&&ph==='on'&&j>=6)return null;
          return mean(f.states[ph].trials.map(t=>val(t[win][idx]?.[k],k)));
        }));
      }
      const a=meanCurve(rows.on,lim),b=meanCurve(rows.off,lim);
      let result=win==='split'?'ON 約 60 秒、OFF 約 20 秒。80 秒以後的 '+label[k]+' 無可用觀察。':win==='half'?
        'ON 前、後 30 秒的'+label[k]+'依序為 '+fmt(a[0])+'、'+fmt(a[1])+'。OFF 只涵蓋前窗。':
        'ON 第一與最後一個 10 秒窗的'+label[k]+'為 '+fmt(a[0])+'、'+fmt(a[5])+'。OFF 首窗為 '+fmt(b[6])+'。';
      const bounds={};
      if(win==='split'&&daily&&[4,5].includes(k)){
        for(const ph of phases)bounds[ph]=flies[0].states[ph].intervals[String(k)];
        const ci=bounds.on[0];if(ci)result+=' ON 早窗 trial 重抽的 95% 區間 '+fmt(ci[0])+'–'+fmt(ci[1])+'。';
      }
      phasePlot(node,'刺激期與全暗期的時間分布',win==='ten'?'0–60 秒為 ON，60–80 秒為 OFF。空窗保留缺值。':note+'時間相對於各階段起點。',x,
        win==='ten'?[0,20,40,60,80]:xlabels(win==='half'?['前 30 s','30–60 s']:['<80 s','≥80 s']),win==='ten'?[0,80]:[.6,2.4],
        win==='ten'?'自刺激開始 (s)':'各階段時間窗',label[k],rows,result,{bounds,yRange:k<=2?rAxis:k===3?pct:undefined});
    });
    slot('bar-sector',[phase,['metric','量測',['停留比例','淨前進位移','前進總量','後退總量']]],(node,v)=>{
      const j=+v.metric,names=['停留比例 (%)','淨前進 (mm)','前進 (mm)','後退 (mm)'],yy=flies.map(f=>[0,1].map(c=>mean(f.states[v.state].trials.map(t=>t.sector[c][j]))));
      const a=meanCurve(yy,2),x=[1,2],series=flies.map((f,i)=>({x,y:yy[i],name:f.id,color:'#aac1be',width:1,dots:true,radius:2,fly:f.id}));
      chart(node,'條在前方時的停留與位移','0° 為正前方。OFF 使用熄燈時保留的虛擬參考。位移為沿身體前後軸的逐幀位移加總。',{
        x,xRange:[.6,2.4],ticks:xlabels(['±30° 內','±30° 外']),xLabel:phaseName(v.state)+' 期條的方位',yLabel:names[j],yRange:j===0?pct:undefined,
        key:[{label:daily?'本隻':'各隻等權平均',color:teal},{label:'均勻角度期望',color:'#8c7667',dash:'3 2'}].slice(0,j===0?2:1),
        columnReferences:j===0?[100/6,500/6]:undefined,
        result:'±30° 內的'+names[j]+'逐 trial 平均為 '+fmt(a[0],1)+'，區間外為 '+fmt(a[1],1)+'。'},[...(daily?[]:series),{x,y:a,dots:true,name:'平均',color:teal,width:2.7}]);
    });
    slot('bar-axes',[phase,['view','方向',['360° 方位','180° 軸向對折']]],(node,v)=>{
      const ax=+v.view===1,ph=v.state;
      const rows=flies.map(f=>{const d=f.states[ph].directed;return ax?ids(12).map(i=>d[i%6]+d[i%6+6]):d;});
      const obs=meanCurve(rows,12),uniform=ax?100/6:100/12;
      const top=Math.max(uniform,...rows.flat()),R=68,cx=173,cy=91;
      const fig=html(node,'figure',null,'assay-plot'),title=ax?'相反方位對折後的方向分布':'條的方位分布';
      html(fig,'h4',title);const g=svg(fig,'svg',{viewBox:'0 0 348 190',role:'img','aria-label':title});
      const pos=(angle,p)=>[cx+R*Math.sin(angle*Math.PI/180)*p/top,cy-R*Math.cos(angle*Math.PI/180)*p/top];
      for(const pct of [top,uniform])svg(g,'circle',{cx,cy,r:R*pct/top,fill:'none',stroke:pct===top?'#d0dbd8':'#8b7160','stroke-dasharray':pct===top?'none':'3 3'});
      for(const [a,l] of [[0,'0° 前'],[90,'90°'],[180,'180°'],[270,'−90°']]){
        const [xx,yy]=pos(a,top);svg(g,'line',{x1:cx,y1:cy,x2:xx,y2:yy,stroke:'#d5dfda'});
        svg(g,'text',{x:xx+(a===90?21:a===270?-23:0),y:yy+(a===0?-7:a===180?13:3),'text-anchor':'middle','font-size':10},l);
      }
      function line(row,color,width){const pts=ids(12).map(i=>pos(i*30,row[i]).join(','));svg(g,'polygon',{points:pts.join(' '),stroke:color,'stroke-width':width,fill:'none'});}
      if(!daily)rows.forEach(row=>line(row,'#a5bfbd',.9));line(obs,teal,2.4);
      fig.append(window.FEFigureKey([{label:daily?'本隻':'各隻等權平均',color:teal},{label:'均勻分布',color:'#8b7160',dash:'3 3'}]));
      const cap=html(fig,'figcaption'),fa=flies[0].states[ph].axis[0];
      const strength=mean(flies.map(f=>f.states[ph].axis[1]));
      html(cap,'strong',(daily?'本隻 FA 為 '+fmt(fa,1)+'°，FS 為 ':'各隻分別計算的軸向集中度 FS 平均為 ')+fmt(strength,3)+'。','plot-result');
      html(cap,'small','每隻以有效秒數加權 trial。虛線為均勻角分布，外圈 '+fmt(top,1)+'%。FS 衡量對折後偏向單一軸的程度。');
    });
    slot('bar-pairs',[['k','配對指標',measure.filter(([v])=>v!=='5')],['stat','比較',[['ratio','全暗 ÷ 閉迴路'],['delta','全暗 − 閉迴路'],['pair','兩階段原值']]]],(node,v)=>{
      const k=+v.k,ratio=v.stat==='ratio',delta=v.stat==='delta',isPair=v.stat==='pair';
      const obs=(t)=>{const a=val(t.on[k],k),b=val(t.off[k],k);
        if(!isNum(a)||!isNum(b)||ratio&&t.on[k]<=1e-6)return null;return isPair?[a,b]:ratio?b/a:b-a;};
      const reps=daily?flies[0].matched.map(t=>({id:'T'+t.trial,arr:[t]})):flies.map(f=>({id:f.id,arr:f.matched}));
      const rows=reps.map(r=>{const pairs=r.arr.map(obs).filter(v=>v!==null);return isPair?meanCurve(pairs,2):mean(pairs);});
      const eligible=flies.reduce((n,f)=>n+f.matched.filter(t=>obs(t)!==null).length,0);
      const n=rows.filter(r=>isPair?isNum(r[0]):isNum(r)).length;
      const txt='由各階段起點截至共同長度（約 20 秒）。每隻先平均有效 trial 配對，比例分母 ≤10⁻⁶ 留白。';
      const labelN='有效 '+eligible+'/'+ntr+' 對，'+(daily?'同一隻果蠅':n+'/'+flies.length+' 隻')+'。';
      if(isPair){
        const a=meanCurve(rows,2),x=[1,2];chart(node,'等長明暗配對',txt,{x,xRange:[.7,2.3],ticks:xlabels(['ON 首窗','OFF 首窗']),xLabel:'配對時間窗',yLabel:label[k],
          key:[{label:daily?'同一 trial':'同一隻',color:'#a3bcbb'},{label:'平均',color:teal}],result:labelN+' ON '+fmt(a[0])+'，OFF '+fmt(a[1])+'。'},
          [...rows.map((y,i)=>({x,y,fly:daily?flies[0].id:reps[i].id,name:reps[i].id,color:'#a3bcbb',dots:true,radius:2})),{x,y:a,name:'平均',color:teal,width:2.6,dots:true}]);
      }else{
        const xx=ids(reps.length).map(i=>i+1),yx=mean(rows),ref=ratio?1:0;
        chart(node,'等長明暗配對',txt,{x:xx,xRange:[.5,reps.length+.5],ticks:xlabels(reps.map(r=>r.id)),xLabel:daily?'Trial':'果蠅',
          yLabel:ratio?label[k]+' OFF/ON':label[k]+' OFF−ON',ref,key:[{label:daily?'每個 trial':'每隻一點',color:teal,marker:'circle'},{label:'平均',color:purple}],
          result:labelN+' '+(ratio?'平均比值':'平均差值')+'為 '+fmt(yx,3)+'。'},
          [{x:xx,y:rows,dots:true,pointsOnly:true,name:label[k],color:teal,tip:i=>reps[i].id},{x:[.5,reps.length+.5],y:[yx,yx],name:'平均',color:purple,width:1.8},
          {x:[.5],y:[ref],color:'transparent',width:0}]);
      }
    });
    directionVectors(flies,daily,P,phase);
    slot('bar-motion',[phase,['signal','運動量',['平移速率','角速率']]],(node,v)=>{
      const k=(+v.signal)*2,ph=v.state,n=ph==='on'?60:20,x=range(n,.5,1);
      const curves=[k,k+1].map(idx=>meanCurve(flies.map(f=>f.states[ph].motion[idx]),n));
      const raw=curves[0],units=k===0?'mm/s':'°/s';
      chart(node,'整個刺激與全暗期的運動時程','每秒先取各 trial 的時間加權速率，再依序平均 trial、果蠅。LOWESS 在各連續追蹤段內計算。',{
        x,xRange:[0,n],ticks:[0,n/2,n],xLabel:phaseName(ph)+' 起點後秒數',yLabel:(k?'角速率':'平移速率')+' ('+units+')',
        key:[{label:'原始',color:'#95acb7'},{label:'LOWESS 0.5 秒',color:teal}],
        result:'首、末五秒的原始速率依序為 '+fmt(mean(raw.slice(0,5)))+'、'+fmt(mean(raw.slice(-5)))+' '+units+'。'},
        [{x,y:raw,name:'原始',color:'#95acb7',width:1.4},{x,y:curves[1],name:'LOWESS',color:teal,width:2.2}]);
    });
    if(daily)dailyTrajectories(flies[0],P,phase);
  };
  function directionVectors(flies,daily,P,phase){
    const {slot,mean,meanCurve,fmt,chart,teal,rust,purple,html,svg}=P;
    slot('bar-vectors',[phase,['view','讀值',[['compare','先算 trial 與合併軌跡的 R'],['bearing','角度 × R × 行走比例']]],['walk','角度圖取樣',[['all','全有效時間'],['walk','有效行走']],o=>o.view==='bearing']],(node,v)=>{
      const walk=v.walk==='walk',k=walk?2:0,th=walk?7:6,wt=walk?8:9,rows=flies.map(f=>{
        const trials=f.states[v.state].trials;
        let x=0,y=0,w=0;
        for(const t of trials){const a=t.metrics[th]*Math.PI/180,r=t.metrics[k],dt=t.metrics[wt];
          if(!Number.isFinite(r)||!Number.isFinite(t.metrics[th])||!(dt>0))continue;
          x+=r*dt*Math.cos(a);y+=r*dt*Math.sin(a);w+=dt;
        }
        return {id:f.id,avg:mean(trials.map(t=>t.metrics[k])),pool:w?Math.hypot(x,y)/w:null,
          angle:w&&Math.hypot(x,y)>1e-10*w?Math.atan2(y,x)*180/Math.PI:null,activity:mean(trials.map(t=>t.metrics[3])),trials};
      });
      if(v.view==='compare'){
        const summarize=(ts,active)=>{
          const [ri,ai,wi]=active?[2,7,8]:[0,6,9];
          let x=0,y=0,w=0;
          for(const t of ts){const a=t.metrics[ai],r=t.metrics[ri],dt=t.metrics[wi];
            if(!Number.isFinite(r)||!Number.isFinite(a)||!(dt>0))continue;
            x+=dt*r*Math.cos(a*Math.PI/180);y+=dt*r*Math.sin(a*Math.PI/180);w+=dt;
          }
          return [mean(ts.map(t=>t.metrics[ri])),w?Math.hypot(x,y)/w:null];
        };
        const all=rows.map(r=>summarize(r.trials,false)),walks=rows.map(r=>summarize(r.trials,true));
        const total=meanCurve(all,2),active=meanCurve(walks,2),x=[1,2],series=[];
        for(const [values,c,name] of [[all,rust,'全時'],[walks,teal,'有效行走']]){
          if(!daily)values.forEach((y,i)=>series.push({x,y,name:rows[i].id+' '+name,fly:rows[i].id,color:c,opacity:.24,width:.8}));
          series.push({x,y:meanCurve(values,2),name,color:c,width:2.4,dots:true});
        }
        chart(node,'個別 trial 的方向是否彼此抵消？','左欄對各 trial 的 R₁ 取平均，右欄先按有效秒數合併方向向量再取長度。粗線為所選果蠅的平均。',{
          x,xRange:[.6,2.4],ticks:[[1,'逐 trial 平均'],[2,'合併軌跡']],xLabel:v.state.toUpperCase()+' 期',yLabel:'方位集中度 R₁',yRange:[0,1,[0,.25,.5,.75,1]],
          key:[{label:'全時 R₁',color:rust,marker:'circle'},{label:'有效行走 R₁',color:teal,marker:'circle'}],
          result:'逐 trial 平均與合併軌跡的全時 R₁ 分別為 '+fmt(total[0],3)+'、'+fmt(total[1],3)+'。有效行走 R₁ 為 '+fmt(active[0],3)+'、'+fmt(active[1],3)+'。'},series);return;
      }
      const items=daily?rows[0].trials.map(t=>({id:'T'+t.trial,angle:t.metrics[th],r:t.metrics[k],activity:t.metrics[3]})):rows.map(r=>({id:r.id,angle:r.angle,r:r.pool,activity:r.activity}));
      const good=items.filter(t=>Number.isFinite(t.angle)&&Number.isFinite(t.r));
      const fig=html(node,'figure',null,'assay-plot');html(fig,'h4','偏好角、集中度與有效行走比例');
      const g=svg(fig,'svg',{viewBox:'0 0 348 200',role:'group','aria-label':'平均角度對 R₁，點大小按行走比例'});
      for(const pct of [0,.25,.5,.75,1]){const y=155-119*pct;svg(g,'line',{x1:38,x2:329,y1:y,y2:y,stroke:'#d3ded9'});svg(g,'text',{x:32,y:y+3,'text-anchor':'end','font-size':9},String(pct));}
      for(const a of [-180,-90,0,90,180])svg(g,'text',{x:38+(a+180)*291/360,y:172,'text-anchor':'middle','font-size':9},a+'°');
      svg(g,'text',{x:38,y:20,'font-size':10},(walk?'有效行走':'全時')+' R₁');
      svg(g,'text',{x:183,y:192,'text-anchor':'middle','font-size':10},v.state.toUpperCase()+' 圓周平均方位');
      for(const a of good){const xx=38+(a.angle+180)*291/360,yy=155-a.r*119,tip=a.id+' · '+fmt(a.angle,1)+'° · R₁ '+fmt(a.r,3)+' · 行走 '+fmt(100*a.activity,1)+'%';
        const mark=svg(g,'circle',{cx:xx,cy:yy,r:2.2+5*Math.sqrt(a.activity),fill:teal,'fill-opacity':.45,stroke:teal,tabindex:0,'aria-label':tip});
        svg(mark,'title',{},tip);svg(g,'text',{x:xx,y:yy-8,'text-anchor':'middle','font-size':8},a.id);
      }
      fig.append(window.FEFigureKey([0,.25,1].map(v=>({label:'行走 '+(v*100)+'%',color:teal,shape:'point',marker:'circle',radius:2.2+5*Math.sqrt(v)}))));
      const cap=html(fig,'figcaption');html(cap,'strong','有可估方向的'+(daily?' trial':'果蠅')+'為 '+good.length+'/'+items.length+'，平均 R₁ 為 '+fmt(mean(good.map(x=>x.r)),3)+'。','plot-result');
      html(cap,'small',daily?'每點為一個 trial，點大小表示行走比例。+180° 與 −180° 相接。':'每點為一隻。偏好角由合併方向向量取得，點大小為該隻平均行走比例。');
    });
  }
  function dailyTrajectories(f,P,phase){
    const {slot,fmt,chart,span,mean,teal,rust}=P;
    const ts=f.states.on.trials.map(t=>[String(t.trial),'Trial '+t.trial]);
    slot('bar-traces',[phase,['t','紀錄',ts],['field','時序／軌跡',[['speed','平移速率'],['yaw','角速率'],['heading','展開的航向'],['bar','條的方位'],['path','虛擬 XY 路徑']]]],(node,v)=>{
      const t=f.states[v.state].trials.find(t=>t.trial===+v.t),arr=t.trace;
      const vars={speed:[1,2,'平移速率 (mm/s)'],yaw:[3,4,'角速率 (°/s)'],heading:[5,6,'航向 (°)'],bar:[7,null,'條方位 (°)'],path:[9,11,'虛擬 Y (mm)']},[raw,smooth,name]=vars[v.field];
      const path=v.field==='path',bearing=v.field==='bar',x=[],rawY=[],smoothY=[],smoothX=[];
      let prev=null;
      for(const a of arr){
        if(!a||bearing&&prev&&Math.abs(a[7]-prev[7])>180){x.push(0);smoothX.push(0);rawY.push(null);smoothY.push(null);}
        if(a){x.push(path?a[8]:a[0]);smoothX.push(path?a[10]:a[0]);rawY.push(a[raw]);smoothY.push(smooth===null?null:a[smooth]);}
        prev=a;
      }
      const plotted=arr.filter(Boolean),xr=span(path?plotted.flatMap(a=>[a[8],a[10]]):plotted.map(a=>a[0])),duration=t.metrics[9];
      chart(node,'逐 trial 的原始與平滑軌跡','LOWESS 視窗 0.5 秒。曲線約每 0.25 秒取一點供顯示，統計保留全部有效幀。',{
        xRange:xr,ticks:[xr[0],(xr[0]+xr[1])/2,xr[1]].map(t=>[t,Number(t.toFixed(1))]),xLabel:path?'虛擬 X (mm)':'自階段開始 (s)',yLabel:name,
        key:[{label:'逐幀原值（顯示抽樣）',color:'#9fb6bf'},...(smooth===null?[]:[{label:'LOWESS',color:teal}])],
        result:'Trial '+t.trial+' · '+v.state.toUpperCase()+' 有效 '+fmt(duration,1)+' 秒，平均平移速率 '+fmt(t.metrics[4],2)+' mm/s。'},[
        {x,y:rawY,name:'原始',color:'#9fb6bf',width:1},{x:smoothX,y:smoothY,name:'LOWESS',color:teal,width:1.9}]);
    });
  }
})();