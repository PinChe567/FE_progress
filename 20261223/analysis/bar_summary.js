// Pre-render with the same chart and heatmap helpers as the rest of the report.
({rows,light})=>{
  const R=window.FEReading,{chart,mean,meanCurve,teal,rust,purple}=R.P;
  const ids=Object.keys(rows), n=ids.length, flies=Object.values(rows), single=n===1;
  const metric=['全時 R₁','行走 R₁','軸向 R₂'], unit=[0,1,[0,.25,.5,.75,1]];
  const fig={}, phases=['on','off'];
  function graph(title,opt,series){
    const node=document.createElement('div');
    const svg=chart(node,title,'',{digits:3,key:[{label:title,color:teal}],...opt},series);
    svg.setAttribute('aria-label',title);
    return svg.outerHTML;
  }
  function paired(vals,k,labels,axis){
    const opts={x:[1,2],xRange:[.7,2.3],ticks:labels.map((x,i)=>[i+1,x]),names:labels,
                yLabel:metric[k],yRange:unit,xLabel:axis};
    const series=single?[]:vals.map((y,i)=>({y,name:ids[i],fly:ids[i],color:'#a3bcbb',dots:true,radius:2,width:1.15}));
    series.push({y:meanCurve(vals,2),name:single?ids[0]:'平均',color:teal,width:2.6,dots:true});
    return graph(metric[k]+' · '+labels.join(' / '),opts,series);
  }
  for(const key of ['full','win','pair']){
    const labels=key==='full'?['ON 60 s','OFF 20 s']:key==='win'?['ON 末 20 s','OFF 首 20 s']:['ON 首窗','OFF 首窗'];
    fig[key]=metric.map((name,k)=>paired(flies.map(f=>phases.map(p=>f[p][key].y[k])),k,labels,
              key==='pair'?'配對時間窗':light?'逐 trial 平均':'合併軌跡'));
  }
  if(light)return fig;
  fig.half=[0,1].map(k=>paired(flies.map(f=>f.on.half.map(r=>r.y[k])),k,['前 30 s','後 30 s'],'ON 期'));
  fig.ten=metric.map((m,k)=>{
    const x=[5,15,25,35,45,55,65,75],series=[];
    for(const p of phases){
      const values=flies.map(f=>f[p].ten.map(e=>e.y[k])),color=p==='on'?teal:rust;
      const t=p==='on'?x.slice(0,6):x.slice(6);
      if(!single)values.forEach((y,i)=>series.push({x:t,y,name:ids[i],fly:ids[i],color,width:.8,opacity:.25}));
      series.push({x:t,y:meanCurve(values,t.length),name:p.toUpperCase(),tip:j=>t[j]+' s',color,width:2.4,dots:true,radius:2.7});
    }
    return graph('合併軌跡 · '+m,{x,xRange:[0,80],ticks:[0,20,40,60,80],xLabel:'自刺激開始 (s)',yLabel:m,yRange:unit},series);
  });
  fig.change=metric.flatMap((m,k)=>[true,false].map(ratio=>{
    const y=flies.map(f=>{
      const a=f.on.pair.y[k],b=f.off.pair.y[k];
      return a==null||b==null||(ratio&&a<=1e-6)?null:ratio?b/a:b-a;
    });
    const x=ids.map((_,i)=>i+1),ref=ratio?1:0,avg=mean(y),label=m+(ratio?' OFF/ON':' OFF−ON');
    return graph(label,{x,xRange:[.5,n+.5],ticks:x.map((v,i)=>[v,ids[i]]),names:ids,ref,
      xLabel:'果蠅',yLabel:label},[
        {x,y,dots:true,pointsOnly:true,name:m,color:teal},
        {x:[.5,n+.5],y:[avg,avg],name:'平均',color:purple,width:1.8},
        {x:[.5],y:[ref],name:'參考值',color:'transparent',width:0}]);
  }));
  fig.bearing=[0,1].flatMap(k=>phases.map(ph=>{
    const series=flies.map((f,i)=>{
      const v=f[ph].full,angle=v.angles[k],percent=100*v.y[3];
      return {x:[angle],y:[v.y[k]],name:ids[i],fly:ids[i],pointsOnly:true,dots:true,
        radius:2.2+5*Math.sqrt(v.y[3]),color:teal,tip:()=>angle.toFixed(1)+'° · 行走 '+percent.toFixed(1)+'% · R₁'};
    });
    const node=document.createElement('div');
    node.innerHTML=graph(metric[k]+' · '+ph.toUpperCase(),{x:[-180,180],xRange:[-180,180],ticks:[-180,-90,0,90,180].map(t=>[t,t+'°']),
       xLabel:ph.toUpperCase()+' 圓周平均方位',yLabel:metric[k],yRange:unit},series);
    const svg=node.firstChild;
    svg.querySelectorAll('circle').forEach((dot,i)=>{
      dot.setAttribute('fill-opacity','.44');
      R.P.svg(svg,'text',{x:dot.getAttribute('cx'),y:+dot.getAttribute('cy')-8,'text-anchor':'middle','font-size':8},ids[i]);
    });
    return svg.outerHTML;
  }));
  {
    const plots=['全時方向集中度','有效行走方向集中度'].map((title,k)=>{
      const values=single?phases.flatMap(ph=>flies[0][ph].two.map(b=>b?.y[k]??null)):Array.from({length:8},(_,i)=>flies.map(f=>(i<6?f.on.ten[i]:f.off.ten[i-6]).y[k])).flat();
      const heat={title,values,nx:single?20:8,ny:n,compact:single,unit:'方向集中度 R₁（無單位）',meaning:'藍＝較分散　紅＝較集中',
         xl:'相對熄燈時間 (s)',yl:'果蠅',yt:R.M.namedTicks(ids),divider:.75,
         xt:[-60,-40,-20,0,20].map(t=>[(t+60)/80,t===0?'0 熄燈':String(t).replace('-','−')])};
      if(single){
        heat.yt=[[.5,'合併']]; heat.yl=''; heat.divider=.5;
        heat.xt=[-20,-10,0,10,20].map(t=>[(t+20)/40,t===0?'0 熄燈':String(t).replace('-','−')]);
      }
      return [title,{heat}];
    });
    const node=document.createElement('div');
    R.group(node,{title:'合併軌跡',cols:2,rows:plots},(el,v)=>{el.heat=v.heat},{});
    fig.heat=node.querySelector('.read-panels').innerHTML;
  }
  return fig;
}
