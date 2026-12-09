(() => {
  'use strict';
  const ns='http://www.w3.org/2000/svg';
  function node(parent,tag,text,cls) {
    const el=document.createElement(tag);
    if(text!=null) el.textContent=text;
    if(cls) el.className=cls;
    parent.append(el); return el;
  }
  function shape(parent,tag,attrs,text) {
    const el=document.createElementNS(ns,tag);
    for(const [key,value] of Object.entries(attrs)) el.setAttribute(key,value);
    if(text!=null) el.textContent=text;
    parent.append(el);return el;
  }
  function result(parent,text) {
    return node(parent,'strong',text,'plot-result');
  }
  function direction(host,samples,daily) {
    const tests=samples.map(id=>window.FCGridTests.find(t=>t.sample===id));
    const fig=node(host,'figure',null,'assay-plot direction-heat');
    node(fig,'h4','光柵左移、靜止、右移時的轉向分布');
    const g=shape(fig,'svg',{viewBox:'0 0 348 189',role:'img','aria-label':'光柵狀態與果蠅左轉、停轉及右轉的百分比熱圖'});
    const labels=['左轉','停轉','右轉'],states=['左移','靜止','右移'];
    const rows=[0,1,2].map(i=>[0,1,2].map(j=>{
      const each=tests.map(t=>t.matrix[i]).filter(row=>row.some(n=>n>0));
      return each.length?each.reduce((v,row)=>v+100*row[j]/row.reduce((a,b)=>a+b,0),0)/each.length:null;
    }));
    const txt=(x,y,s,attrs={})=>shape(g,'text',{x,y,'text-anchor':'middle','font-size':12,...attrs},s);
    labels.forEach((label,j)=>txt(119+79*j,25,label));
    states.forEach((name,i)=>{
      txt(55,57+43*i,name,{'text-anchor':'end'});
      rows[i].forEach((val,j)=>{
        const fill=val===null?'#e4e7eb':window.FEHeatColors.sequential(val/100);
        const cell=shape(g,'rect',{x:81+79*j,y:32+43*i,width:76,height:40,fill});
        const label=val===null?'—':val.toFixed(1)+'%';
        shape(cell,'title',{},'光柵'+name+'，果蠅'+labels[j]+' '+label);
        txt(119+79*j,57+43*i,label,{fill:window.FEHeatColors.textOn(fill),'font-weight':'650'});
      });
    });
    txt(197,182,'每列合計 100%');
    const cap=node(fig,'figcaption');
    if(rows.every(row=>row.every(Number.isFinite))){
      const both=rows[0][0]>rows[0][2]&&rows[2][2]>rows[2][0];
      result(cap,'左移時左轉占 '+rows[0][0].toFixed(1)+'%，右移時右轉占 '+rows[2][2].toFixed(1)+'%。'+(both?'兩個方向都是同向多於逆向。':'至少一個方向的同向比例未超過逆向。'));
    }
    node(cap,'small','原 notebook 的方向矩陣。停轉為 |轉速| ≤3°/s，逐幀轉速取 1 秒移動平均。'+(daily?'':' 各隻先按刺激狀態正規化，再等權平均。'));
  }
  function bar(host,samples,daily) {
    const panel=node(host,'section',null,'report-heat');
    node(panel,'h4',daily?'舊版 Bin10 熱圖 · 速率 × 虛擬航向':'群體熱圖 · 平移速率 × 條紋方位');
    node(panel,'p',daily?'5° 航向 × 50 格速率，兩期共用色階與速率上限。藍低、紅高，白格為零。':
      '每隻先將各期有效追蹤時間換成百分比，再等權平均。共用 10° × 1 mm/s 的格子，藍低、紅高，白格為零。','heat-method');
    const main=node(panel,'div',null,'report-heat-main');
    if(daily) window.renderBarAngles(main,samples[0],true);
    else window.renderMeanBarHeat(main,samples);
  }
  // Equal-area sectors allow probabilities to be compared directly by colour.
  window.drawHeadingDensity=function(host,flies) {
    const fig=node(host,'figure',null,'assay-plot polar-heat');
    node(fig,'h4','60 秒行走向量分布在哪些方位？');
    const rings=4,angles=12,bins=new Float64Array(rings*angles);
    let n=0, windows=0, high=0;
    for(const fly of flies) {
      const trials=fly.trials.filter(t=>Number.isFinite(t.r)&&Number.isFinite(t.angle));
      if(!trials.length)continue;
      n++; windows+=trials.length;
      high+=trials.filter(t=>t.r>=.75).length/trials.length;
      for(const t of trials) {
        const a=Math.floor((((t.angle+180)%360+360)%360)/30);
        const r=Math.min(rings-1,Math.floor(rings*t.r*t.r));
        bins[r*angles+a]+=100/trials.length;
      }
    }
    const cap=node(fig,'figcaption');
    if(!n) { result(cap,'此範圍沒有可估計的 60 秒行走向量。'); return; }
    const g=shape(fig,'svg',{viewBox:'0 0 348 207',role:'img','aria-label':'各隻等權的 60 秒行走向量極座標分布，前方零度，半徑為集中度'});
    fig.insertBefore(g,cap);
    const cx=169,cy=99,R=74;
    const pt=(radius,deg)=>[cx+radius*Math.sin(deg*Math.PI/180),cy-radius*Math.cos(deg*Math.PI/180)].join(',');
    const options={unit:'每隻有效 trial 的平均比例 (%)',zeroBlank:true,values:Array.from(bins,total=>total/n)};
    const scale=window.FEReading.localScale(options);
    for(let j=0;j<rings;j++)for(let k=0;k<angles;k++){
      const lo=R*Math.sqrt(j/rings),hi=R*Math.sqrt((j+1)/rings);
      const a=k*30-180,b=a+30,p=bins[j*angles+k]/n;
      const wedge='M'+pt(hi,a)+' A'+hi+','+hi+' 0 0 1 '+pt(hi,b)+' L'+pt(lo,b)+(lo?' A'+lo+','+lo+' 0 0 0 '+pt(lo,a):'')+' Z';
      const cell=shape(g,'path',{d:wedge,fill:'rgb('+window.FEReading.shade(p,scale).join(',')+')',stroke:'#becbc8','stroke-width':.55});
      shape(cell,'title',{},a+'° 至 '+b+'°，R₁ '+(lo/R).toFixed(2)+'–'+(hi/R).toFixed(2)+'，'+p.toFixed(1)+'%');
    }
    for(const [x,y,label] of [[cx,15,'0° 前方'],[cx,190,'180°'],[66,104,'−90°'],[271,104,'90°']])
      shape(g,'text',{x,y,'text-anchor':'middle','font-size':12},label);
    const key=window.FEReading.legend(fig,options,scale);
    fig.insertBefore(key,cap);
    result(cap,n+' 隻、'+windows+' 個有效向量。每隻先算比例，平均有 '+(100*high/n).toFixed(1)+'% 的 trial 達 R₁ ≥0.75。');
    node(cap,'small','依 Green Fig. 1d 改繪。每個 ON trial 僅一個完整 60 秒窗，半徑為 R₁；0.75 為描述用分界。');
    const ref=node(cap,'a','Green Fig. 1d');ref.href='#paper-ref-2';
  };
  window.drawReportHeat=function(host,kind,samples,daily) {
    if(kind==='grid') direction(host,samples,daily);
    else bar(host,samples,daily);
  };
})();
