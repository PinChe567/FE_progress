(() => {
  'use strict';
  const data=window.FEAssayReadouts;
  const ink='#214d46', teal='#08796f', purple='#735497', rust='#ae531f';
  const meta=JSON.parse(document.getElementById('population-cohort').textContent).flies;
  const pi=Math.PI;
  const range=(n,a=0,step=1)=>Array.from({length:n},(_,i)=>a+i*step);
  const finite=Number.isFinite;
  function mean(values) {
    const v=values.filter(finite);
    return v.length ? v.reduce((a,b)=>a+b,0)/v.length : null;
  }
  const meanCurve=(rows,length)=>range(length).map(i=>mean(rows.map(y=>y[i])));
  const textNumber=(v,d=1)=>finite(v)?v.toFixed(d).replace('-','−'):'—';
  const labelFly=f=>f.sample+' · '+f.date.slice(5).replace('-','/')+' test '+f.test;
  function html(parent,tag,txt,cls) {
    const node=document.createElement(tag);
    if (txt!=null) node.textContent=txt;
    if (cls) node.className=cls;
    parent.append(node);
    return node;
  }
  function svg(parent,tag,attrs,text) {
    const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for (const [k,v] of Object.entries(attrs)) node.setAttribute(k,v);
    if (text!=null) node.textContent=text;
    parent.append(node);
    return node;
  }
  const axisText=(p,x,y,text,align='middle')=>svg(p,'text',{x,y,'text-anchor':align,class:'read-axis-text'},text);
  const refs={
    grid: [[1,'Loesche & Reiser · Fig. 5B–D'],[8,'Seelig et al. · Fig. 3d'],[9,'Mano et al. · Fig. 1–2']],
    light: [[2,'Green et al. · Fig. 1c–d、補圖 1'],[7,'Haberkern et al. · Fig. 3']],
    dark: [[4,'Bahl et al. · Fig. 1g–i'],[3,'Groschner et al. · Fig. 5g–i']],
    random: [[4,'Bahl et al. · Fig. 1g–i'],[3,'Groschner et al. · Fig. 5g–i']]
  };
  function card(parent,title,subtitle) {
    const f=html(parent,'figure',null,'assay-plot');
    html(f,'h4',title);
    const plot=svg(f,'svg',{viewBox:'0 0 348 207',role:'group','aria-label':title});
    const caption=html(f,'figcaption');
    html(caption,'small',subtitle);
    return plot;
  }
  function sourceMark(figure, numbers) {
    if (!numbers) return;
    const caption=figure.querySelector('figcaption');
    for(const n of numbers) {
      caption.append(document.createTextNode(' '));
      const link=html(caption,'a','['+n+']');
      link.href='#paper-ref-'+n;
    }
  }
  function niceBounds(vals) {
    const good=vals.filter(finite);
    let lo=Math.min(0,...good), hi=Math.max(0,...good);
    const rough=(hi-lo||1)/3;
    const power=10**Math.floor(Math.log10(rough));
    const step=([1,2,2.5,5,10].find(x=>x*power>=rough)||10)*power;
    lo=Math.floor(lo/step)*step;
    hi=Math.max(lo+step,Math.ceil(hi/step)*step);
    return [lo,hi,range(Math.round((hi-lo)/step)+1,lo,step)];
  }
  function axes(chart,opt,series) {
    const ys=series.flatMap(s=>s.y.concat((s.bounds||[]).flatMap(v=>v||[]),(s.error||[]).flatMap((err,i)=>
      finite(err)&&finite(s.y[i])?[s.y[i]-err,s.y[i]+err]:[])));
    const [lo,hi,yticks]=opt.yRange||niceBounds(ys);
    const left=44,right=332,top=24,bottom=157;
    const x=v=>left+(v-opt.xRange[0])/(opt.xRange[1]-opt.xRange[0])*(right-left);
    const y=v=>bottom-(v-lo)/(hi-lo)*(bottom-top);
    if (opt.shade) {
      const [a,b]=opt.shade;
      svg(chart,'rect',{x:x(a),y:top,width:x(b)-x(a),height:bottom-top,fill:'#e6f0eb'});
    }
    for (const v of yticks) {
      svg(chart,'line',{x1:left,x2:right,y1:y(v),y2:y(v),stroke:'#dce4e0','stroke-width':.8});
      axisText(chart,left-5,y(v)+3,Number(v.toPrecision(3)),'end');
    }
    if (lo<0 && hi>0) svg(chart,'line',{x1:left,x2:right,y1:y(0),y2:y(0),stroke:'#84968e','stroke-dasharray':'3 3'});
    if (finite(opt.ref)) svg(chart,'line',{x1:left,x2:right,y1:y(opt.ref),y2:y(opt.ref),stroke:'#8c7667','stroke-dasharray':'3 3'});
    svg(chart,'path',{d:'M'+left+','+top+'V'+bottom+'H'+right,fill:'none',stroke:'#687976'});
    for (const entry of opt.ticks) {
      const [v,t]=Array.isArray(entry)?entry:[entry,entry];
      svg(chart,'line',{x1:x(v),x2:x(v),y1:bottom,y2:bottom+4,stroke:'#687976'});
      axisText(chart,x(v),bottom+17,t);
    }
    axisText(chart,left,13,opt.yLabel,'start');
    axisText(chart,(left+right)/2,199,opt.xLabel);
    return {x,y};
  }
  function chart(parent,title,subtitle,opt,series) {
    const panel=card(parent,title,subtitle), {x,y}=axes(panel,opt,series);
    const cap=panel.parentElement.querySelector('figcaption');
    if(opt.result) {
      const observation=html(cap,'strong',opt.result,'plot-result');cap.prepend(observation);
    }
    const legend=window.FEFigureKey(opt.key);
    if (opt.phasePairs) legend.classList.add('phase-pairs');
    panel.after(legend);
    sourceMark(panel.parentElement,opt.sources);
    for (const s of series) {
      const arr=s.x||opt.x;
      const group=svg(panel,'g',{'aria-label':s.name,role:'group',class:'read-series',...(s.fly?{'data-fly':s.fly}:{})});
      if(s.name)svg(group,'title',{},s.name);
      let path='',broken=true;
      s.y.forEach((v,i)=>{
        if (!finite(v)) {broken=true;return;}
        path+=(broken?'M':'L')+x(arr[i]).toFixed(2)+','+y(v).toFixed(2);
        broken=false;
      });
      if(path && !s.pointsOnly)svg(group,'path',{d:path,fill:'none',stroke:s.color||ink,opacity:s.opacity??1,
        'stroke-width':s.width??1.4,'stroke-dasharray':s.dash||'none','stroke-linejoin':'round'});
      s.y.forEach((v,i)=>{
        if (!finite(v)) return;
        const xx=x(arr[i]),yy=y(v),err=s.error?.[i];
        if (finite(err)) {
          svg(group,'path',{d:'M'+xx+','+y(v-err)+'V'+y(v+err)+'m-3,0h6 M'+(xx-3)+','+y(v-err)+'h6',
            stroke:s.color||ink,fill:'none','stroke-width':1.1});
        }
        const ci=s.bounds?.[i];
        if(ci?.every(finite)){
          const [bottom,top]=ci.map(y);
          svg(group,'path',{d:'M'+(xx-3)+','+bottom+'h6 M'+xx+','+bottom+'V'+top+' M'+(xx-3)+','+top+'h6',fill:'none',stroke:s.color||ink,'stroke-width':1.4});
        }
        if(!s.dots) return;
        const tip=s.name+' · '+(s.tip?.(i) || (opt.names?.[i]??textNumber(arr[i],2)))+' · '+textNumber(v,opt.digits??2)+' '+(opt.unit||'');
        const dot=svg(group,'circle',{cx:xx,cy:yy,r:s.radius??3.1,fill:s.open?'white':(s.color||ink),
          stroke:s.color||ink,'stroke-width':1.2,tabindex:0,'aria-label':tip});
        svg(dot,'title',{},tip);
      });
    }
    if(opt.columnReferences) {
      opt.columnReferences.forEach((value,i)=>{
        const xx=x(opt.x[i]), yy=y(value), side=i===0?-1:1;
        svg(panel,'line',{x1:xx-8,x2:xx+8,y1:yy,y2:yy,stroke:'#8c7667','stroke-dasharray':'3 2','stroke-width':1.5});
        svg(panel,'text',{x:xx+side*10,y:yy-2,'text-anchor':side<0?'end':'start',fill:'#795c4b',
          'font-size':9,'paint-order':'stroke',stroke:'white','stroke-width':2.2},value.toFixed(1)+'%');
      });
    }
    return panel;
  }
  function referenceLine(host,kind,text) {
    const p=html(host,'p',null,'assay-source');
    for (const [i,[id,name]] of refs[kind].entries()) {
      if (i) p.append(document.createTextNode(' · '));
      const a=html(p,'a',name);
      a.href='#paper-ref-'+id;
    }
    html(host,'p',text,'assay-design-note');
  }
  function perFlyCurve(f,calc,n) {return meanCurve(f.trials.map(calc),n);}
  const seconds=range(24,-.875,.25);
  function grating(host,flies,daily) {
    const curves=[], motionMeans={};
    for(const sign of [-1,1]) {
      const hue=sign>0?rust:purple;
      const name=sign>0?'光柵右移':'光柵左移';
      const parts=[];
      for(const f of flies) {
        const byTrial=f.trials.map(t=>t.events.filter(e=>e.sign===sign).map(e=>e.y));
        const curve=meanCurve(byTrial.map(rows=>meanCurve(rows,24)),24);
        parts.push(curve);
        if(daily) {
          for(const t of f.trials) for(const e of t.events.filter(q=>q.sign===sign)) {
            curves.push({y:e.y,color:hue,opacity:.22,width:1,dash:sign<0?'5 3':null,fly:f.sample,name:name+' · trial '+t.trial+' 刺激 '+e.epoch});
          }
        } else {
          curves.push({y:curve,color:hue,opacity:.35,width:1,dash:sign<0?'5 3':null,fly:f.sample,name:labelFly(f)+' · '+name});
        }
      }
      motionMeans[sign]=mean(meanCurve(parts,24).slice(4));
      curves.push({y:meanCurve(parts,24),color:hue,width:2.7,dash:sign<0?'5 3':null,name:name+'平均'});
    }
    chart(host,'光柵起動時，果蠅往哪裡轉？',
      '1 Hz，0 秒開始移動。保留果蠅左轉和右轉的原始符號。',
      {result:'1 Hz 移動期平均：右移 '+textNumber(motionMeans[1])+'、左移 '+textNumber(motionMeans[-1])+' °/s。'+(motionMeans[1]>0&&motionMeans[-1]<0?'兩向平均皆順著光柵轉。':'兩向平均未都順著光柵轉。'),x:seconds,xRange:[-1,5],ticks:[-1,0,1,2,3,4,5],xLabel:'相對光柵起動時間（s）',yLabel:'有號轉速（°/s）',shade:[0,5],sources:[1],
       key:[{label:'光柵右移平均',color:rust,width:2.7},{label:'光柵左移平均',color:purple,width:2.7,dash:'5 3'},
            {label:daily?'單次刺激':'單隻',color:'#8e9b95',width:1},{label:'移動期',shape:'patch',fill:'#e6f0eb'}]},curves);

    const hz=data.speeds.map(v=>v/36);
    const individual=daily?flies[0].trials.map(t=>({y:t.tune,name:'Trial '+t.trial,fly:flies[0].sample}))
                         :flies.map(f=>({y:perFlyCurve(f,t=>t.tune,6),name:labelFly(f),fly:f.sample}));
    const group=meanCurve(individual.map(v=>v.y),6);
    const sem=group.map((m,i)=>individual.length>1?Math.sqrt(individual.reduce((a,s)=>a+(s.y[i]-m)**2,0)/(individual.length*(individual.length-1))):null);
    chart(host,'追隨轉速如何隨時間頻率改變？',
      '各速度先對齊兩個刺激方向，再取移動 5 秒的平均。',
      {result:'在測試的六個頻率中，'+group.filter(v=>v>0).length+' 個平均順向。0.17 Hz 為 '+textNumber(group[0])+' °/s，1 Hz 為 '+textNumber(group[5])+' °/s。',x:hz,xRange:[.12,1.05],ticks:hz.map(v=>[v,Number(v.toPrecision(3))]),xLabel:'光柵時間頻率（Hz）',yLabel:'順向轉速（°/s）',unit:'°/s',sources:[1],
       key:[{label:daily?'單一 trial':'單隻',color:'#91afa8',marker:'circle'},{label:daily?'本隻平均':'跨隻平均',color:teal,width:2.7,marker:'circle'},
            !daily&&individual.length>1&&{label:'±1 SEM',shape:'sem',color:teal}]},
      [...individual.map(s=>({...s,color:'#91afa8',dots:true,radius:2.3})),{y:group,color:teal,width:2.7,dots:true,name:'平均',error:daily?null:sem}]);
    const earlyLate=daily?flies[0].trials.map(t=>({name:'Trial '+t.trial,fly:flies[0].sample,y:[t.early,t.late]}))
                         :flies.map(f=>({name:labelFly(f),fly:f.sample,y:perFlyCurve(f,t=>[t.early,t.late],2)}));
    paired(host,'最初半秒的反應能維持到最後嗎？','1 Hz。將實測轉速乘上該段的光柵方向。低於零表示淨逆向轉動。',earlyLate,
      ['0–0.5 s','1–5 s'],'實測順向轉速（°/s）',null,daily?'同一 trial':'同一隻',[9]);
    const oi=daily?flies[0].trials.map(t=>({name:'Trial '+t.trial,label:String(t.trial),oi:t.oi,fly:flies[0].sample}))
                  :flies.map(f=>({name:labelFly(f),label:f.sample,oi:mean(f.trials.map(t=>t.oi)),fly:f.sample}));
    const oiSeries=oi.map((o,i)=>({name:o.name,fly:o.fly,x:[i],y:[o.oi],color:teal,dots:true,
                                   tip:()=>daily?'24 段移動':'各 trial 等權'}));
    chart(host,'移動期間有多少轉動是順向的？','視動指數 OI 取順向淨轉角除以總絕對轉角。正值為淨順向，負值為淨逆向。',
      {result:'平均 OI 為 '+textNumber(mean(oi.map(o=>o.oi)),2)+'，'+oi.filter(o=>o.oi>0).length+'/'+oi.filter(o=>finite(o.oi)).length+(daily?' 個 trial':' 隻')+' 為淨順向。',xRange:[-.4,oi.length-.6],ticks:oi.map((o,i)=>[i,o.label]),xLabel:daily?'Trial':'果蠅',
       yLabel:'視動指數 OI',yRange:[-1,1,[-1,-.5,0,.5,1]],sources:[8],digits:3,
       key:[{label:daily?'一個 trial':'一隻的三次 trial 平均',shape:'point',marker:'circle',color:teal},
            {label:'OI = 0',color:'#84968e',width:1,dash:'3 3'}]},oiSeries);
  }
  function paired(host,title,cap,series,labels,yLabel,yRange,unitName,sources,columnReferences) {
    const valid=series.filter(s=>s.y.every(finite));
    const rows=valid.map(s=>({...s,color:'#829e96',width:1.2,dots:true,radius:2.8}));
    if(valid.length)rows.push({name:'配對平均',y:meanCurve(valid.map(s=>s.y),2),color:ink,width:2.6,dots:true,radius:3.6});
    const means=meanCurve(valid.map(s=>s.y),2);
    const digits=yRange?.[1]===1?3:1;
    const unit=yRange?.[1]===1?'':yLabel.includes('（%）')?'%':yLabel.includes('°/s')?' °/s':yLabel.includes('（°）')?'°':'';
    const count=unitName==='同一隻'?' 隻':' 個 trial';
    const more=valid.filter(s=>s.y[1]>s.y[0]).length,less=valid.filter(s=>s.y[1]<s.y[0]).length;
    const values=labels[0]+' '+textNumber(means[0],digits)+unit+'，'+labels[1]+' '+textNumber(means[1],digits)+unit+'。';
    let result=values;
    if(!valid.length)result='沒有兩窗都達門檻的配對。';
    else if(columnReferences) result+= '均勻方位分別為 5.6% 和 16.7%；起始角也會影響前方停留。';
    else if(labels[0]==='0–0.5 s')result+=valid.filter(s=>s.y[0]>0&&s.y[1]<0).length+'/'+valid.length+count+' 先順向、後逆向。';
    else if(labels[0]==='同起點打亂')result+=more+'/'+valid.length+count+' 的實測超過對照。';
    else if(labels[0]==='起始')result+=less+'/'+valid.length+count+' 的末段更靠近正前方。';
    else if(labels[0]==='亮條末 20 s')result+=less+'/'+valid.length+count+' 熄燈後集中度下降。';
    else if(labels[0]==='逐 trial 平均')result+=less+'/'+valid.length+count+' 在合併各次軌跡後集中度下降。';
    chart(host,title,cap,
      {result,x:[0,1],xRange:[-.13,1.13],ticks:[[0,labels[0]],[1,labels[1]]],names:labels,
       xLabel:'',yLabel,yRange,sources,columnReferences,digits:yRange?.[1]===1?3:2,
       key:valid.length?[{label:unitName+'配對',color:'#829e96',width:1.2,marker:'circle'},
                         {label:'配對平均',color:ink,width:2.6,marker:'circle'},
                         columnReferences&&{label:'均勻方位的期望值',color:'#8c7667',width:1.5,dash:'3 2'}]:[]},rows);
  }
  const rRange=[0,1,[0,.25,.5,.75,1]];
  const pctRange=[0,100,[0,25,50,75,100]];
  function polar(host,fly) {
    const valid=fly.trials.filter(t=>finite(t.r)&&finite(t.angle));
    const g=card(host,'各 trial 把亮條維持在哪個方向？','每個向量涵蓋 60 秒。越靠外圈，該 trial 的行走方位越集中。有效向量 '+valid.length+'/'+fly.trials.length+'。');
    sourceMark(g.parentElement,[2]);
    const cap=g.parentElement.querySelector('figcaption');
    cap.prepend(html(cap,'strong','有效各次的平均行走 R₁ 為 '+textNumber(mean(valid.map(t=>t.r)),3)+'。','plot-result'));
    g.after(window.FEFigureKey([{label:'單一 trial 的行走向量',shape:'vector',color:teal},
                                {label:'LED 邊界 ±135°',color:'#a98a71',width:1,dash:'3 3'}]));
    const cx=169,cy=101,R=76;
    for (const ratio of [.5,1]) svg(g,'circle',{cx,cy,r:R*ratio,fill:'none',stroke:'#afc2bb'});
    for (const angle of [0,90,180,-90,135,-135]) {
      const a=angle*pi/180;
      svg(g,'line',{x1:cx,y1:cy,x2:cx+R*Math.sin(a),y2:cy-R*Math.cos(a),stroke:Math.abs(angle)===135?'#a98a71':'#d4dfda','stroke-dasharray':Math.abs(angle)===135?'3 3':'none'});
    }
    axisText(g,cx,17,'0° 前');axisText(g,cx,195,'180°');axisText(g,cx-R-5,cy+4,'−90°','end');axisText(g,cx+R+5,cy+4,'90°','start');
    axisText(g,cx+5,cy-R*.5+4,'0.5','start');
    for(const t of valid) {
      const a=t.angle*pi/180,xx=cx+R*t.r*Math.sin(a),yy=cy-R*t.r*Math.cos(a);
      svg(g,'line',{x1:cx,y1:cy,x2:xx,y2:yy,stroke:'#91b3a9','stroke-width':1});
      const label='trial '+t.trial+' · '+textNumber(t.angle)+'° · 行走 R₁ '+textNumber(t.r,3);
      const mark=svg(g,'circle',{cx:xx,cy:yy,r:3.3,fill:teal,'data-fly':fly.sample,tabindex:0,'aria-label':label});
      svg(mark,'title',{},label);
    }
  }
  function lightBar(host,flies,daily) {
    if(daily) polar(host,flies[0]);
    else {
      window.drawHeadingDensity(host,flies);
      const rows=flies.map(f=>{
        const summary=window.FECohortBars.find(v=>v.sample===f.sample).phases.full_on.walk;
        return {name:labelFly(f),fly:f.sample,y:[summary.mean,summary.pooled]};
      });
      paired(host,'不同 trial 的選角會抵消多少？','完整 60 秒 ON，取達本地 5 秒行走門檻的 trial。兩欄分別為各次 R₁ 平均與依行走時間合併向量的長度。',rows,
        ['逐 trial 平均','合併軌跡'],'有效行走 R₁',rRange,'同一隻');
    }
    const series=[], walkSummary={};
    for(const phase of ['on','off']) for(const mode of ['all','walk']) {
      const state=phase==='on'?'亮條':'熄燈';
      const curves=flies.map(f=>perFlyCurve(f,t=>t[phase][mode].map(o=>o?.r),data.seconds.length));
      if(mode==='walk')walkSummary[phase]=meanCurve(curves,data.seconds.length);
      const n=data.seconds.map((_,i)=>curves.filter(c=>finite(c[i])).length);
      const windows=data.seconds.map((_,i)=>flies.reduce((v,f)=>v+f.trials.reduce((a,t)=>a+(t[phase][mode][i]?.n||0),0),0));
      const hue=phase==='on'?teal:rust;
      if(!daily && mode==='walk') curves.forEach((y,i)=>series.push({name:labelFly(flies[i])+' · '+state,y,color:hue,opacity:.25,width:1,fly:flies[i].sample}));
      series.push({y:meanCurve(curves,data.seconds.length),name:state+' · '+(mode==='walk'?'行走':'全時'),
        color:hue,width:mode==='walk'?2.4:1.5,dash:mode==='walk'?null:'4 3',dots:true,radius:2.7,open:mode==='all',
        tip:i=>data.seconds[i]+' s；'+n[i]+' 隻，'+windows[i]+' 個有效窗'});
    }
    chart(host,'方位能穩定維持幾秒？','行走取前進 ≥0.5 mm/s。每秒移窗，先平均同一 trial 的窗，再平均 trial。熄燈共 20 秒。',
      {result:'行走時，亮條 5 秒窗 R₁ 為 '+textNumber(walkSummary.on[0],3)+'，60 秒窗為 '+textNumber(walkSummary.on.at(-1),3)+'。熄燈只記錄 20 秒。',x:data.seconds,xRange:[3,62],ticks:[5,20,40,60],xLabel:'計算向量的窗長（s）',yLabel:'平均向量長度 R₁',yRange:rRange,digits:3,sources:[2],phasePairs:true,
       key:[{label:'亮條 · 行走',color:teal,width:2.4,marker:'circle'},{label:'亮條 · 全時',color:teal,dash:'4 3',marker:'circle',fill:'white'},
            {label:'熄燈 · 行走',color:rust,width:2.4,marker:'circle'},{label:'熄燈 · 全時',color:rust,dash:'4 3',marker:'circle',fill:'white'},
            !daily&&{label:'單隻行走曲線',color:'#a4b6ac',width:1}]},series);
    const individual=daily?flies[0].trials.filter(t=>t.pair_walk).map(t=>({name:'Trial '+t.trial,fly:flies[0].sample,y:t.pair_walk}))
                         :flies.map(f=>({name:labelFly(f),fly:f.sample,y:meanCurve(f.trials.filter(t=>t.pair_walk).map(t=>t.pair_walk),2)}));
    paired(host,'關燈前後的行走 R₁','本地配對窗各需追蹤 ≥18 秒、行走 ≥3 秒。',individual,
      ['亮條末 20 s','熄燈首 20 s'],'有效行走 R₁',rRange,daily?'同一 trial':'同一隻');
  }
  function darkBar(host,flies,daily,random) {
    const fastTrials=flies.flatMap(f=>f.trials.filter(t=>t.fast)).length;
    for(const field of ['density','bahl']){
      const plot=html(host,'div');
      const cur=predicate=>flies.map(f=>meanCurve(f.trials.filter(t=>t[field]&&predicate(t)).map(t=>t[field]),72));
      const all=cur(()=>true);
      const lines=daily?flies[0].trials.filter(t=>t[field]).map(t=>({name:'Trial '+t.trial,y:t[field],fly:flies[0].sample,color:'#a5b9b2',opacity:.6,width:.9}))
                       :flies.map((f,i)=>({name:labelFly(f),fly:f.sample,y:all[i],color:'#91aaa2',width:1}));
      lines.push({name:'全試次平均',y:meanCurve(all,72),color:teal,width:2.5});
      let note='Bahl 版在連續追蹤段內以最短圓弧插值至 20 Hz。';
      if(field==='density') {
        const fast=cur(t=>t.fast),fastFlies=fast.filter(s=>s.some(finite)).length;
        if(fastTrials) lines.push({name:'達走速門檻試次的平均',y:meanCurve(fast,72),color:rust,width:1.9,dash:'5 3'});
        note='平均前進 ≥4 mm/s 的試次有 '+fastTrials+' 個（'+fastFlies+' 隻）。';
      }
      plot.replaceChildren();
      const span=field==='bahl'?10:30;
      const distribution=meanCurve(all,72);
      const front=distribution.reduce((s,v,i)=>s+(finite(v)&&Math.abs(-177.5+5*i)<span?v:0),0);
      const total=distribution.some(finite);
      const obs=total?'前方 ±'+span+'° 占 '+textNumber(front)+'%，'+(front>100*2*span/360?'高於':'不高於')+'均勻方位參照 '+textNumber(100*2*span/360)+'%。':'缺可用方位資料。';
      chart(plot,'前 20 秒，暗條出現在哪些方位？',
        '每個方位格寬 5°，均勻分布時每格占 1.39%。'+note,
        {result:obs,x:range(72,-177.5,5),xRange:[-180,180],ticks:[-180,-90,0,90,180],xLabel:'暗條方位（°，0° 為前方）',
         yLabel:'停留時間（%／5°）',shade:field==='bahl'?[-10,10]:[-30,30],ref:100/72,sources:[field==='bahl'?4:3],
         key:[{label:daily?'單一 trial':'單隻',color:daily?'#a5b9b2':'#91aaa2',width:1},{label:'全部試次平均',color:teal,width:2.5},
              field==='density'&&fastTrials>0&&{label:'達走速門檻的試次',color:rust,width:1.9,dash:'5 3'},
              {label:'均勻分布',color:'#8c7667',width:1,dash:'3 3'},
              {label:field==='bahl'?'前方 ±10°':'前方 ±30°',shape:'patch',fill:'#e6f0eb'}]},lines);
    }

    const rows=fields=>daily?flies[0].trials.map(t=>({name:'Trial '+t.trial,fly:flies[0].sample,y:fields.map(k=>t[k])}))
      :flies.map(f=>({name:labelFly(f),fly:f.sample,y:meanCurve(f.trials.filter(t=>fields.every(k=>finite(t[k]))).map(t=>fields.map(k=>t[k])),2)}));
    const unit=daily?'同一 trial':'同一隻';
    paired(host,'暗條停在前方的比例','Bahl 欄以 20 Hz、5° 分箱加總前方 ±10°；Groschner 欄累積前方 ±30° 有效時間。均勻參照各占 5.6%、16.7%。',rows(['bahl10','wide']),
      ['前方 ±10°','前方 ±30°'],'前 20 秒停留（%）',pctRange,unit,[4,3],[100*20/360,100*60/360]);
    paired(host,'超過相同起點的打亂對照嗎？','本地對照保留各次起始角並重排 2 秒轉動片段。圖示 1,000 次的期望，個體檢定另用 99,999 次。',rows(['null','obs']),
      ['同起點打亂','實測'],'全 60 秒前方 ±30°（%）',pctRange,unit);
    if(random) paired(host,'從隨機方位開始後有靠近正前方嗎？','左為起始角的絕對值，右為末 20 秒逐幀絕對偏角的時間平均。0° 即正前方。',rows(['start','late']),
      ['起始','末 20 s'],'絕對偏角（°）',[0,180,[0,45,90,135,180]],unit);
  }
  function trialProgress(host,flies) {
    const selected=new Set(flies.map(f=>f.sample));
    const records=window.FEFixationLearning.sessions.filter(f=>selected.has(f.sample));
    for(const key of ['excess','front','walk']){
      const plot=html(host,'div');const excess=key==='excess';
      const rows=records.map(f=>({name:labelFly(f),y:range(10,1).map(n=>f.trials.find(t=>t.trial===n)?.[key]),color:'#a0b2ab',width:1}));
      const paired=records.map(f=>f.estimates[key]).filter(s=>s&&finite(s.delta));
      const delta=mean(paired.map(s=>s.delta));
      plot.replaceChildren();
      const result=paired.length?'末三次相對首三次平均差 '+textNumber(delta)+' 個百分點，'+paired.filter(s=>s.delta>0).length+'/'+paired.length+' 隻增加。重複試次的變化仍無獎賞或訓練對照可判定學習。':'沒有足夠的早、晚配對試次可估計趨勢。';
      chart(plot,'多跑幾次，暗條 fixation 有增加嗎？','細線為每隻在各 trial 的結果。早晚差只納入有合格配對的個體。',
        {result,x:range(10,1),xRange:[.8,10.2],ticks:[1,3,5,7,10],xLabel:'Trial 順序',
         yLabel:excess?'前方超額（個百分點）':'前方 ±30° 佔時（%）',yRange:excess?null:pctRange,
         key:[{label:'單隻',color:'#a0b2ab'},{label:'跨隻平均',color:teal,width:2.7,marker:'circle'}]},
        [...rows,{name:'跨隻平均',y:meanCurve(rows.map(s=>s.y),10),color:teal,width:2.7,dots:true}]);
    }

  }
  function activity(host,flies) {
    const rows=flies.map(f=>window.FECohortSpeed.find(t=>t.sample===f.sample));
    const values=rows.map(f=>100*f.walk_s/f.valid_s);
    const points=values.map((v,i)=>({name:labelFly(flies[i]),x:[i],y:[v],dots:true,color:teal,fly:flies[i].sample}));
    chart(host,'這組果蠅有多少時間在走？','分母為各場的有效追蹤時間。速度 >0.5 mm/s 連續至少 0.2 秒算一次有效行走。',
      {result:'每隻等權後平均 '+textNumber(mean(values))+'% 的追蹤時間在行走，平均每個 trial '+textNumber(mean(rows.map(f=>f.walk_s/f.trials)))+' 秒。',
       xRange:[-.5,rows.length-.5],ticks:rows.map((f,i)=>[i,f.sample]),xLabel:'果蠅',yLabel:'有效行走時間（%）',yRange:pctRange,
       key:[{label:'一隻果蠅',shape:'point',marker:'circle',color:teal}]},points);
  }
  function darkQuality(host,flies,daily) {
    const rows=flies.map(f=>({...data.bahlQuality[f.sample],sample:f.sample}));
    const pass=rows.filter(q=>q.passed);
    const details=html(host,'details',null,'methods assay-qc');
    html(details,'summary','Bahl 的行走與偏轉門檻 · '+pass.length+'/'+rows.length+' 隻符合本地對應值'
      +(daily?'（'+rows[0].sample+'）':''));
    const box=html(details,'div',null,'overview-scroll');
    const table=html(box,'table',null,'report-table');
    const tr=table.createTHead().insertRow();
    ['果蠅','有效記錄 s','平移速度 mm/s','有號前進 mm/s','有號轉速 °/s','用平移判定','改用前進判定'].forEach(s=>html(tr,'th',s).scope='col');
    const body=table.createTBody();
    for(const q of rows) {
      const row=body.insertRow();row.dataset.fly=q.sample;
      html(row,'th',q.sample).scope='row';
      [textNumber(q.seconds),textNumber(q.speed,2),textNumber(q.forward,2),textNumber(q.yaw,2),
        q.passed?'符合':'未達',q.forwardPass?'符合':'未達'].forEach(s=>row.insertCell().textContent=s);
    }
    html(details,'p','Bahl 原文以整場平均走速 ≥1 mm/s，且靜止背景閉迴路的平均有號轉速介於 ±10°/s 作為納入條件。本地合併每場十個 trial 所錄的初始暗、條呈現與末暗，依有效秒數加權。走速主欄用平移量，另列有號前進速度作敏感度比較。試次間休息沒有連續紀錄。','report-note');
  }
  window.FEPlots={chart,paired,polar,grating,lightBar,darkBar,trialProgress,activity,html,svg,range,mean,meanCurve,textNumber,niceBounds,teal,purple,rust};
  window.drawAssayFigures=function(host,kind,samples,daily) {
    host.replaceChildren();
    host.dataset.activeChart='1';
    host.dataset.samples=samples.join(',');
    const anchorKey=daily?'daily-'+samples[0]:'cohort-'+kind;
    const nav=html(host,'nav',null,'plate-jumps');nav.setAttribute('aria-label','本組圖表');
    html(nav,'a','Notebook 圖').href='#notebook-'+(daily?samples[0]:'cohort-'+kind);
    if(samples.length)html(nav,'a','文獻對照與原有圖表').href='#published-'+anchorKey;
    const notebook=html(host,'section',null,'notebook-section');
    notebook.id=daily?'notebook-'+samples[0]:'notebook-cohort-'+kind;
    const groupSamples=daily?samples:meta.filter(f=>f.condition===kind).map(f=>f.sample);
    const scope=html(notebook,'div',null,'nb-scope');
    const notebookBody=html(notebook,'div');
    const selectedKey='nb-'+kind;
    function plotNotebook(selected){
      notebookBody.replaceChildren();
      const ids=selected?samples:groupSamples;
      notebook.dataset.samples=ids.join(',');
      if(ids.length)window.renderNotebookFigures(notebookBody,kind,ids,daily,{chart,html,svg,mean,meanCurve,textNumber,range,teal,purple,rust});
      else html(notebookBody,'p','本頁篩選目前為 0 隻。切換至完整組可看這組資料。');
    }
    if(!daily){
      const label=html(scope,'label','Notebook 圖納入 ');
      const picker=html(label,'select');
      const all=html(picker,'option','全部 '+groupSamples.length+' 隻');all.value='all';
      const sub=html(picker,'option','沿用本頁篩選（'+samples.length+' 隻）');sub.value='filtered';
      picker.value=window.notebookScopes?.[selectedKey]||'all';
      picker.addEventListener('change',()=>{(window.notebookScopes||={})[selectedKey]=picker.value;plotNotebook(picker.value==='filtered');});
      plotNotebook(picker.value==='filtered');
    } else plotNotebook(false);
    if(!samples.length) {
      html(host,'p','此顯示條件沒有納入的 test。','report-note');
      return;
    }
    const flies=samples.map(sample=>({...meta.find(f=>f.sample===sample),trials:data.flies[sample]}));
    const title={grid:'移動光柵的視動反應',light:'亮條航向的方向與穩定性',dark:'固定起始暗條的前方停留',random:'隨機起始暗條的前方停留與末段位置'};
    html(host,'h3','文獻對照 · '+title[kind]+(daily?' · '+labelFly(flies[0]):' · '+flies.length+' 隻')).id='published-'+anchorKey;
    if(kind!=='grid')window.drawReportHeat(host,kind,samples,daily);
    const wrap=html(host,'div',null,'assay-plot-grid');
    if(kind==='grid') {
      window.drawReportHeat(wrap,kind,samples,daily);
      grating(wrap,flies,daily);
    }
    else if(kind==='light') lightBar(wrap,flies,daily);
    else darkBar(wrap,flies,daily,kind==='random');
    if(!daily) {
      if(kind==='dark'||kind==='random')trialProgress(wrap,flies);
      activity(wrap,flies);
    }
    const note={
      grid:'原文 Fig. 5B–D 分兩方向畫有號轉速，合併方向後看頻率調諧，原文用 90° 空間週期、每次移動 3 秒。本批為 36°、5 秒，範圍 0.17–1 Hz。右移與左移轉速在時程圖保留原符號。',
      light:'原文 60 秒窗、每 1 秒移動一次，略去前進 <0.5 mm/s 的時點。這裡每個 60 秒 ON 只有一個完整 60 秒窗，短窗可逐秒滑動。本地 OFF 共 20 秒，ON／OFF 配對另採等長時窗。',
      dark:'Bahl 與 Groschner 的暗條寬 10°，起始角在全周抽取。本批寬 18°，固定 0° 起始。Groschner 主圖每隻至少有 50 個平均前進 ≥4 mm/s 的 trial，本批每隻共 10 個。',
      random:'Bahl 與 Groschner 用 10° 暗條，起點分布於全周。本批 18°，只在 ±90° 內抽起始角，每次刺激途中維持閉迴路。Groschner 主圖每隻至少 50 個達速 trial，本批每隻共 10 個。'
    };
    const methods=html(host,'details',null,'methods plot-sources');html(methods,'summary','原論文圖號與本批差異');
    referenceLine(methods,kind,note[kind]);
    if(kind==='dark'||kind==='random') darkQuality(host,flies,daily);
  };
})();

