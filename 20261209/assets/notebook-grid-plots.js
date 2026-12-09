(() => {
  'use strict';
  window.drawGridNotebook=(flies,daily,book,P)=>{
    const {slot,matrix,chart,mean,meanCurve,range,ids,fmt,span,ticks,namedTicks,colors,teal,purple}=P;
    const pairs=[[0,2],[1,2],[0,3],[1,3]],keys=['sv','sa','fv','fa'];
    const names=['光柵速度','光柵加速度','轉向速度','轉向加速度'],short=['柵速','柵加速','蠅轉速','蠅角加速'];
    const unit=['°/s','°/s²','°/s','°/s²'];
    const pair=['p','變數',pairs.map(([x,y])=>names[x]+' × '+names[y])];
    const m=(fn)=>mean(flies.map(fn));
    const scope=daily?'本隻':flies.length+' 隻等權';
    const xs=book.speeds;
    const finite=Number.isFinite;
    function trend(node,title,note,x,xt,xlabel,ylabel,ys,conclusion,opts={}){
      const av=meanCurve(ys,x.length);
      const traces=flies.map((f,i)=>({x,y:ys[i],name:f.id,fly:f.id,color:'#9bb8c5',width:.9,opacity:.7,dots:true,radius:1.6}));
      const key=[{label:daily?'本隻':'每隻',color:'#9bb8c5'},{label:daily?'本隻數值':'等權平均',color:teal}];
      chart(node,title,note,{x,xRange:opts.xRange||span(x),ticks:xt,xLabel:xlabel,yLabel:ylabel,key,result:conclusion(av),...opts},[
        ...(daily?[]:traces),{x,y:av,color:teal,width:2.6,dots:true,radius:2.5,name:scope}
      ]);
    }
    slot('grid-heat',[pair,['transform','映色',daily?[['linear','線性'],['sqrt','平方根']]:[['sqrt','平方根'],['linear','線性']]]],(node,v)=>{
      const i=+v.p,[x,y]=pairs[i],xr=(daily?flies[0].ranges:book.ranges)[keys[x]],yr=(daily?flies[0].ranges:book.ranges)[keys[y]];
      const normalized=flies.map(f=>{
        const h=P.unpack(f[daily?'native':'common'][i],2500);
        return Array.from(h,(z,k)=>{
          const start=Math.floor(k/50)*50,total=h.slice(start,start+50).reduce((a,b)=>a+b,0);
          return total?100*z/total:null;
        });
      });
      const values=meanCurve(normalized,2500),support=ids(50).map(col=>normalized.filter(h=>finite(h[col*50])).length);
      const occupied=support.filter(n=>n>0).length,peak=Math.max(...values.filter(finite));
      matrix(node,{title:'光柵運動與果蠅轉向的條件分布',nx:50,ny:50,values,lo:0,hi:peak||1,sqrt:v.transform==='sqrt',zeroBlank:true,
        xl:names[x]+' ('+unit[x]+')',yl:names[y]+' ('+unit[y]+')',xt:ticks(...xr),yt:ticks(...yr),unit:'條件機率 (%)',
        result:'50 個光柵分箱中有 '+occupied+' 箱有觀察值。反應最集中的格子佔該箱 '+fmt(peak,1)+'%。',
        note:scope+'。每隻在同一光柵分箱內加總為 100%。白格機率為零，灰欄無刺激紀錄。',
        detail:(a,b)=>names[x]+' '+fmt(xr[0]+(a+.5)*(xr[1]-xr[0])/50,1)+'、'+names[y]+' '+fmt(yr[0]+(b+.5)*(yr[1]-yr[0])/50,1)+' · '+support[a]+' 隻'});
    });
    slot('grid-correlations',[['view','矩陣',[['pearson','Pearson r'],['spearman','Spearman ρ'],['topPearson','高轉速幀 Pearson'],['topSpearman','高轉速幀 Spearman'],['kde','各 trial 的轉速密度與 P95'],['row','刺激給定 → 果蠅方向'],['col','果蠅方向給定 → 刺激']]]],(node,v)=>{
      if(v.view==='kde'){
        const x=book.kdeX,xr=span(x),cut=m(f=>f.cut),kdes=flies.map(f=>meanCurve(f.yawKde,x.length));
        const series=daily?flies[0].yawKde.map((y,i)=>({x,y,name:'Trial '+(i+1),color:colors[i],width:1.2})):
          flies.map((f,i)=>({x,y:kdes[i],name:f.id,fly:f.id,color:'#a7babd',width:1}));
        const avg=meanCurve(kdes,x.length);
        const panel=chart(node,'有號轉速分布與高速門檻','每個 trial 各自估計 Gaussian KDE（Scott 頻寬）。虛線標示每隻 |轉速| 第 95 百分位的平均。',{
          x,xRange:xr,ticks:[xr[0],0,xr[1]].map(v=>[v,Math.round(v)]),xLabel:'果蠅轉速 (°/s)',yLabel:'機率密度 (s/°)',
          result:scope+'的高速門檻為 '+fmt(cut,1)+'°/s。每隻的高轉速相關僅取超過自身門檻的幀。',
          key:[...(daily?series.map((o,i)=>({label:'Trial '+(i+1),color:o.color})):[{label:'每隻',color:'#a7babd'}]),{label:'平均',color:teal},{label:'±高速門檻',color:'#916548',dash:'3 2'}]},
          [...series,{x,y:avg,name:'平均密度',color:teal,width:2.5}]);
        for(const z of [-cut,cut]){const xx=44+288*(z-xr[0])/(xr[1]-xr[0]);if(xx>=44&&xx<=332)P.svg(panel,'line',{x1:xx,x2:xx,y1:24,y2:157,stroke:'#916548','stroke-dasharray':'3 2'});}
        return;
      }
      if(['row','col'].includes(v.view)){
        const row=v.view==='row',stim=['左移','靜止','右移'],turn=['左轉','停轉','右轉'];
        const a=flies.map(f=>ids(9).map(k=>{
          const counts=window.FCGridTests.find(test=>test.sample===f.id).matrix;
          const x=Math.floor(k/3),y=k%3,total=row?counts[x].reduce((s,z)=>s+z,0):counts.reduce((s,r)=>s+r[y],0);
          return total?100*counts[x][y]/total:null;
        }));
        const values=meanCurve(a,9);
        matrix(node,{title:'靜止與移動光柵的條件機率',nx:3,ny:3,values,lo:0,hi:100,cellText:true,decimals:1,
          xl:'光柵狀態',yl:'果蠅轉向',xt:namedTicks(stim),yt:namedTicks(turn),unit:'條件機率 (%)',
          result:(row?'光柵靜止時，果蠅停轉':'果蠅停轉時，光柵靜止')+'的比例為 '+fmt(values[4],1)+'%。',
          note:scope+'。分母為'+(row?'該光柵方向':'該果蠅方向')+'。果蠅停轉門檻 ±3°/s。每次刺激的五秒靜止與五秒移動都納入。',
          detail:(a,b)=>'光柵'+stim[a]+'／果蠅'+turn[b]});return;
      }
      const key=v.view,top=key.startsWith('top'),coeff=key.toLowerCase().endsWith('spearman')?'ρ':'r';
      const values=[2,3].map(i=>m(f=>f[key][0][i]));
      matrix(node,{title:'光柵與果蠅的逐幀相關',nx:1,ny:2,values,lo:-1,hi:1,cellText:true,
        xl:'刺激',yl:'果蠅反應',xt:namedTicks(['光柵速度']),yt:namedTicks(['轉速','轉向加速度']),unit:coeff,
        result:'光柵速度與果蠅轉速的 '+coeff+' 為 '+fmt(values[0],3)+'（'+scope+'）。',
        note:top?'逐隻只留 |轉速| 高於自身第 95 百分位的移動幀。':'每隻用移動幀計算。相關有方向，R² 另見分箱迴歸。',
        detail:(_,y)=>names[0]+' × '+names[y+2]});
    });
    slot('grid-fit',[pair],(node,v)=>{
      const i=+v.p,[x,y]=pairs[i],recs=flies.map(f=>f.regress[i]);
      const series=[],legend=[];
      recs.forEach((r,j)=>{
        const a=r.points.map(p=>p[0]),b=r.points.map(p=>p[1]),color=colors[j%colors.length];
        series.push({x:a,y:b,name:flies[j].id+' 分箱均值',color,error:daily?r.sem:null,pointsOnly:true,dots:true,radius:2,fly:flies[j].id});
        if(finite(r.slope)){const xx=span(a);series.push({x:xx,y:xx.map(t=>t*r.slope+r.intercept),name:flies[j].id+' 迴歸線',color,width:1.25,fly:flies[j].id});}
        legend.push({label:flies[j].id,color});
      });
      const xr=span(recs.flatMap(r=>r.points.map(p=>p[0]))),r2=m(f=>f.regress[i].r2);
      chart(node,'分箱均值與線性迴歸','各隻對 50 個等寬箱中有資料的箱平均做 OLS。點為箱平均，線為該隻的擬合。'+(daily?'誤差線為該箱逐幀值的 SEM。':''),{
        xRange:xr,ticks:[xr[0],(xr[0]+xr[1])/2,xr[1]].map(x=>[x,Number(x.toPrecision(3))]),
        xLabel:names[x]+' ('+unit[x]+')',yLabel:names[y]+' ('+unit[y]+')',key:legend,
        result:'分箱 R² '+(daily?'為':'的跨隻平均為')+' '+fmt(r2,3)+'；'+recs.filter(r=>r.slope>0).length+'/'+flies.length+' 隻斜率為正。'},series);
    });
    slot('grid-trials',[pair,['stat','指標',[['regress','分箱 R²'],['slope','逐幀迴歸斜率'],['pearson','Pearson r'],['spearman','Spearman ρ']]]],(node,v)=>{
      const i=+v.p,[x,y]=pairs[i],label={regress:'R²',slope:'逐幀斜率',pearson:'r',spearman:'ρ'}[v.stat];
      const ys=flies.map(f=>f.trials.map(t=>['regress','slope'].includes(v.stat)?t[v.stat][i]:t[v.stat][x][y]));
      trend(node,'第 1 至 3 個 trial 的追隨變化','同一隻在各 trial 分開計算。三次的差異可描述練習期間變化。',[1,2,3],[1,2,3],'Trial',label,ys,
        a=>'第 1 與第 3 次的'+label+'分別為 '+fmt(a[0],3)+'、'+fmt(a[2],3)+'（'+scope+'）。', {xRange:[.8,3.2]});
    });
    slot('grid-wave',[['view','顯示',[['time','五秒反應熱圖'],['similar','波形相似度'],['trace','各刺激的反應曲線']]],['y','反應',['有號轉速','有號角加速度']],['stim','分組',[['speed','實際光柵速度'],['acc','段內平均光柵加速度']]]],(node,v)=>{
      const y=+v.y,label=y?'轉向加速度 (°/s²)':'轉向速度 (°/s)',t=ids(100).map(i=>5*i/99);
      const acc=v.stim==='acc',sets=acc?flies.map(f=>daily?f.accelNative:f.accelCommon):flies;
      const levels=acc?sets[0].centers:xs,len=levels.length,units=acc?'°/s²':'°/s';
      const stimLabel=acc?'段內平均光柵加速度 ('+units+')':'光柵速度 ('+units+')';
      const avg=levels.map((_,i)=>meanCurve(sets.map(f=>f.waves[i][y]),100));
      const supported=ids(len).filter(i=>avg[i].some(finite));
      const fst=supported[0],lst=supported.at(-1),interval=acc?'箱中心':'光柵速度';
      const read=(v)=>Number(v.toPrecision(3));
      const result='在'+interval+' '+read(levels[fst])+' 與 '+read(levels[lst])+' '+units+'，五秒平均反應為 '+fmt(mean(avg[fst]),1)+'、'+fmt(mean(avg[lst]),1)+'。';
      const note=acc?'用五秒段內速度梯度的平均值分箱。刺激設定為定速移動，箱間差異包含切換瞬間。':'每隻按實測光柵速度對齊五秒段，內插至 100 點，再跨隻等權平均。';
      if(v.view==='trace'){
        const maxLevel=Math.max(1,...levels.map(Math.abs));
        const series=supported.map(i=>({x:t,y:avg[i],name:read(levels[i])+units,color:levels[i]<0?'#385795':'#ad4639',width:1.3,opacity:.48+.47*Math.abs(levels[i])/maxLevel}));
        chart(node,'各刺激的反應時程',note,{x:t,xRange:[0,5],ticks:[0,1,2,3,4,5],xLabel:'移動後秒數',yLabel:label,key:[{label:acc?'負加速度':'左移',color:'#385795'},{label:acc?'正加速度':'右移',color:'#ad4639'}],result},series);return;
      }
      const similar=v.view==='similar',n=similar?len:100;
      const values=ids(n*len).map(k=>{const a=Math.floor(k/len),b=k%len;return similar?mean(sets.map(f=>f.similarity[y][a][b])):avg[b][a];});
      const mx=similar?1:Math.max(1,...values.filter(finite).map(Math.abs));
      const st=namedTicks(levels.map(read)).filter((_,i)=>i===0||i===len-1||i%Math.max(1,Math.floor(len/4))===0);
      const offDiagonal=similar?values.filter((_,k)=>Math.floor(k/len)!==k%len):[];
      matrix(node,{title:similar?'各刺激之間的波形相似度':'不同刺激強度的五秒反應',nx:n,ny:len,values,lo:-mx,hi:mx,
        xl:similar?stimLabel:'移動後秒數',yl:stimLabel,xt:similar?st:ticks(0,5),yt:st,unit:similar?'Pearson r':label,
        result:similar?'不同刺激配對的平均波形相關為 '+fmt(mean(offDiagonal),2)+'，共有 '+supported.length+' 個有資料的條件。':result,
        note:similar?'先在每隻內比較同一組 100 個時間點，再平均實際有兩種條件的果蠅。':note,
        detail:(a,b)=>(similar?read(levels[a])+units:fmt(t[a],2)+' 秒')+' × '+read(levels[b])+units});
    });
    slot('grid-gain',[['view','顯示',[['gain','速度增益'],['lag','時間位移相關']]]],(node,v)=>{
      if(v.view==='gain'){
        const x=xs.slice(6);trend(node,'刺激速度與轉向增益','增益為 |果蠅轉速| ÷ |光柵速度|，各隻逐幀計算後按刺激速率平均。',x,x,'光柵速率 (°/s)','轉向增益',flies.map(f=>f.gain),
          a=>'6 與 36°/s 的平均增益分別為 '+fmt(a[0])+'、'+fmt(a[5])+'。');return;
      }
      const x=range(41,-500,25);
      trend(node,'刺激與轉向的時間位移相關','保留靜止光柵與移動段，限同一連續段內平移。正值表示果蠅較晚；一秒置中平滑會影響峰位。',x,[-500,-250,0,250,500],'時間位移 (ms)','Pearson r',flies.map(f=>f.lag.curve),
        a=>{const peak=Math.max(...a.filter(finite));return '顯示曲線最高 r = '+fmt(peak,3)+'，出現在 '+x[a.indexOf(peak)]+' ms。';});
    });
  };
})();