/* Compile the figures into the report. No plot or colour key needs a widget at read time. */
(() => {
  'use strict';
  const P=window.FEPlots,M=window.FENotebookMath;
  const {html,svg,chart,mean,meanCurve,range}=P;
  const finite=Number.isFinite;
  const meta=JSON.parse(document.querySelector('#population-cohort').textContent);
  const palette=['#234b89','#6cadd5','#f7f3df','#eea368','#ab2841'];
  const colors=palette.map(hex=>[1,3,5].map(n=>parseInt(hex.slice(n,n+2),16)));
  const scaleLabel=(v,digits=3)=>finite(v)?v.toLocaleString('en-US',{maximumSignificantDigits:digits,useGrouping:false}).replace('-','−'):'—';
  function localScale({values,zeroBlank=false,sqrt=false}){
    let observedMin=Infinity,observedMax=-Infinity,lo=Infinity,hi=-Infinity;
    for(const v of values){
      if(!finite(v))continue;
      observedMin=Math.min(observedMin,v);observedMax=Math.max(observedMax,v);
      if(zeroBlank&&v===0)continue;
      lo=Math.min(lo,v);hi=Math.max(hi,v);
    }
    if(!finite(observedMin))return {mode:'empty',lo:null,hi:null,zeroBlank};
    if(!finite(lo))lo=hi=0;
    const mode=lo===hi?'constant':lo<0&&hi>0?'signed':sqrt?'sqrt':'linear';
    return {lo,hi,observedMin,observedMax,mode,zeroBlank};
  }
  function shade(value,scale){
    if(!finite(value))return [217,222,224];
    const {lo,hi,mode,zeroBlank}=scale;
    if(zeroBlank&&value===0)return [255,255,255];
    if(mode==='constant')return colors[value===0?2:1];
    let f=mode==='signed'?(value<=0?.5*(1-value/lo):.5+.5*value/hi):(value-lo)/(hi-lo);
    f=Math.max(0,Math.min(1,f));
    if(mode==='sqrt')f=Math.sqrt(f);
    const at=f*4,i=Math.min(3,Math.floor(at)),x=at-i;
    return colors[i].map((v,k)=>Math.round(v+(colors[i+1][k]-v)*x));
  }
  function legend(parent,o,scale){
    const el=html(parent,'div',null,'heat-key');el.setAttribute('aria-label','熱圖色階與單位');
    const {mode,lo,hi,observedMin,observedMax,zeroBlank}=scale;
    el.dataset.scale=mode;el.dataset.units=o.unit;
    if(mode!=='empty'){
      el.dataset.min=lo;el.dataset.max=hi;el.dataset.observedMin=observedMin;el.dataset.observedMax=observedMax;
    }
    const coefficient=/^(?:r|ρ|Pearson r)$/i.test(o.unit);
    html(el,'strong',o.legendTitle||(coefficient?'相關係數 '+o.unit:o.unit),'heat-key-name');
    const bar=html(el,'div',null,'heat-ramp'),labels=html(el,'div',null,'heat-ticks');
    const notes=html(el,'div',null,'heat-key-notes');
    if(mode==='empty'||mode==='constant'){
      bar.style.background='rgb('+shade(lo,scale).join(',')+')';
      labels.classList.add('single-tick');
      html(labels,'span',mode==='empty'?'無可估格值':(zeroBlank&&observedMin===0&&hi>0?'所有非零格':'所有有效格')+' = '+scaleLabel(lo));
    }else{
      bar.style.background='linear-gradient(90deg in srgb,'+palette.join(',')+')';
      const mid=mode==='signed'?0:lo+(hi-lo)*(mode==='sqrt'?.25:.5);
      const ticks=[lo,mid,hi];
      let digits=3;
      while(digits<12&&new Set(ticks.map(v=>scaleLabel(v,digits))).size<3)digits++;
      for(const value of ticks)html(labels,'span',scaleLabel(value,digits));
      const signedText=o.signedMeaning||(coefficient?'藍＝負相關　米白＝零　紅＝正相關':'藍＝負值　米白＝零　紅＝正值');
      const reading=mode==='signed'?signedText:o.meaning||'藍＝本圖較低　紅＝本圖較高';
      html(notes,'span',reading+(mode==='sqrt'?'（平方根映色）':''));
    }
    function chip(col,txt){const tag=html(notes,'span',null,'status-chip'),sw=html(tag,'i');sw.style.backgroundColor=col;tag.append(txt);}
    if(zeroBlank)chip('#ffffff','零值');
    chip('#d9dee0','無資料');
    return el;
  }
  function matrix(parent,o){
    const scale=localScale(o);
    const w=346,left=55,top=20,iw=278,ih=o.compact?52:130,h=top+ih+41;
    const g=svg(parent,'svg',{viewBox:'0 0 '+w+' '+h,role:'img','aria-label':o.title+'，'+o.unit,class:'matrix-plot'});
    svg(g,'title',{},o.title+'，'+o.unit+'。下方標示色階。');
    const cv=document.createElement('canvas');cv.width=o.nx;cv.height=o.ny;
    const ctx=cv.getContext('2d'),img=ctx.createImageData(o.nx,o.ny);
    for(let x=0;x<o.nx;x++)for(let y=0;y<o.ny;y++){
      const rgb=shade(o.values[x*o.ny+y],scale);
      img.data.set([...rgb,255],4*((o.ny-1-y)*o.nx+x));
    }
    ctx.putImageData(img,0,0);
    svg(g,'image',{x:left,y:top,width:iw,height:ih,href:cv.toDataURL(),preserveAspectRatio:'none',style:'image-rendering:pixelated'});
    svg(g,'rect',{x:left,y:top,width:iw,height:ih,fill:'none',stroke:'#879691','stroke-width':.7});
    const lab=(x,y,t,anchor='middle',size=10)=>svg(g,'text',{x,y,'text-anchor':anchor,'font-size':size,fill:'#253d36'},t);
    if(o.cellText)for(let x=0;x<o.nx;x++)for(let y=0;y<o.ny;y++){
      const v=o.values[x*o.ny+y],rgb=shade(v,scale);
      const txt=lab(left+iw*(x+.5)/o.nx,top+ih*(1-(y+.5)/o.ny)+4,finite(v)?Number(v).toFixed(o.decimals??2).replace('-','−'):'—','middle',12);
      if(rgb[0]*.30+rgb[1]*.59+rgb[2]*.11<136)txt.setAttribute('fill','white');
    }
    if(finite(o.divider)){
      const x=left+iw*o.divider;
      for(const [stroke,width] of [['#fff',3],['#22352e',1]])svg(g,'line',{x1:x,x2:x,y1:top,y2:top+ih,stroke,'stroke-width':width});
    }
    for(const [p,t] of o.xt)lab(left+p*iw,top+ih+15,t);
    for(const [p,t] of o.yt)lab(left-5,top+(1-p)*ih+3,t,'end');
    lab(left,12,o.yl,'start',11);lab(left+iw/2,top+ih+34,o.xl,'middle',11);
    legend(parent,o,scale);
  }
  function note(fig,result,method){
    const cap=html(fig,'figcaption');
    for(const [tag,value] of [['結論',result],['做法',method]]){
      if(!value)continue;
      const row=html(cap,'p',null,tag==='結論'?'read-result':'read-method');
      html(row,'b',tag);row.append(document.createTextNode(value));
    }
    return cap;
  }
  function block(host,title,cols=2){
    const fig=html(host,'figure',null,'read-figure');html(fig,'h5',title);
    const panels=html(fig,'div',null,'read-panels');panels.style.setProperty('--cols',String(cols));
    return {fig,panels};
  }
  function register(node,stage){
    const src=node.querySelector('figure');
    const result=src?.querySelector('.plot-result')?.textContent;
    if(!src)return {};
    const cap=src.querySelector('figcaption'),method=cap?.querySelector('small')?.textContent;
    const plot=src.querySelector(':scope > svg');if(plot)stage.append(plot);
    const keys=[...src.querySelectorAll('.figure-key')];
    return {result,method,keys,source:src,links:cap?[...cap.querySelectorAll('a')]:[]};
  }
  function group(host,spec,draw,base,setup={}){
    const rows=spec.rows.map(([label,vars])=>{
      const tmp=document.createElement('div');
      draw(tmp,{...base,...vars});
      return {label,tmp,heat:tmp.heat,graph:tmp.graph};
    });
    const {fig,panels}=block(host,spec.title,Math.min(spec.cols||2,rows.length));
    const yBounds=new Map();
    for(const r of rows){
      if(r.graph){
        const {opt,series}=r.graph;
        if(opt.yRange||!opt.yLabel)continue;
        const vals=yBounds.get(opt.yLabel)||[];
        for(const s of series)for(const [i,y] of s.y.entries())if(finite(y)){
          vals.push(y);if(finite(s.error?.[i]))vals.push(y-s.error[i],y+s.error[i]);
          if(s.bounds?.[i])vals.push(...s.bounds[i].filter(finite));
        }
        yBounds.set(opt.yLabel,vals);
      }
    }
    const outputs=[],keys=new Map();
    for(const r of rows){
      const stage=html(panels,'div',null,'read-panel');
      if(r.label)html(stage,'h6',r.label);
      if(r.heat){
        const o=r.heat;
        stage.classList.add('heat-panel');matrix(stage,o);outputs.push({result:o.result,method:o.note,label:r.label});continue;
      }
      if(r.graph){
        const {title,sub,opt,series,overlay}=r.graph,options={...opt};
        if(!options.yRange&&yBounds.has(opt.yLabel))options.yRange=P.niceBounds(yBounds.get(opt.yLabel));
        const g=chart(r.tmp,title,sub,options,series);
        while(overlay.firstChild)g.append(overlay.firstChild);
      }
      const out=register(r.tmp,stage);outputs.push({...out,label:r.label});
      for(const key of out.keys||[])for(const item of [...key.children])keys.set(item.textContent+'|'+item.firstElementChild.outerHTML,item);
    }
    if(keys.size){const key=html(fig,'div',null,'figure-key');key.setAttribute('aria-label','圖例');for(const item of keys.values())key.append(item);}
    const first=outputs[0]||{};
    const result=typeof spec.result==='function'?spec.result(outputs):spec.result||first.result;
    const method=spec.method||first.method;
    note(fig,result,method);
    return fig;
  }
  function captureChart(node,title,sub,opt,series){
    const overlay=document.createElementNS('http://www.w3.org/2000/svg','g');
    node.graph={title,sub,opt,series,overlay};return overlay;
  }
  function notebook(host,kind,samples,daily){
    const data=kind==='grid'?window.FENotebookGrid:window.FENotebookOne;
    const flies=samples.map(id=>({id,...data.flies[id]}));
    const plans=window.readComparisonPlans(kind,flies,daily);
    const fragments=new Map();
    const api={...P,...M,sharedBins:true,chart:captureChart,matrix:(node,o)=>{node.heat=o;},
      slot:(id,controls,draw)=>{
        const defaults=Object.fromEntries(controls.map(([key,,entries])=>[key,Array.isArray(entries[0])?entries[0][0]:'0']));
        const section=document.createDocumentFragment();
        for(const spec of plans[id]||[])group(section,spec,draw,defaults);
        fragments.set(id,section);
      }};
    if(kind==='grid')window.drawGridNotebook(flies,daily,data,api);
    else window.drawOneNotebook(flies,daily,data,api);
    const order=kind==='grid'?['grid-correlations','grid-fit','grid-heat','grid-trials','grid-wave','grid-gain']:
      ['bar-vectors','bar-heat','bar-windows','bar-pairs','bar-axes','bar-sector','bar-angles','bar-motion'];
    for(const id of new Set([...order,...fragments.keys()]))if(fragments.has(id))host.append(fragments.get(id));
  }
  function fromFigures(host,title,figs,method,result,labels){
    const {fig,panels}=block(host,title,Math.min(2,figs.length));
    const results=[],methods=[],keys=new Map(),sources=new Set();
    for(const [i,src] of figs.entries()){
      const stage=html(panels,'div',null,'read-panel');
      const title=labels?.[i]||src.querySelector('h4')?.textContent;if(title)html(stage,'h6',title);
      const wrapper=document.createElement('div');wrapper.append(src);
      const d=register(wrapper,stage);results.push(d.result);methods.push(d.method);
      for(const link of d.links){const n=link.hash.match(/^#paper-ref-(\d+)$/);if(n&&meta.references[n[1]])sources.add(n[1]);}
      for(const key of d.keys)for(const item of [...key.children])keys.set(item.textContent+'|'+item.firstElementChild.outerHTML,item);
      const attached=src.querySelector('.heat-key');if(attached){stage.classList.add('heat-panel');stage.append(attached);}
    }
    if(keys.size){const key=html(fig,'div',null,'figure-key');for(const item of keys.values())key.append(item);}
    const cap=note(fig,result||results.filter(Boolean).slice(0,2).join(' '),method||[...new Set(methods.filter(Boolean))].join(' '));
    const details=cap.querySelector('.read-method');
    if(details&&sources.size){
      const note=document.createElement('span');
      while(details.childNodes.length>1)note.append(details.childNodes[1]);
      for(const n of sources){const ref=meta.references[n];note.append('　');const a=html(note,'a',ref[0]);a.href=ref[1];}
      details.append(note);
    }
    return fig;
  }
  window.FEReading={P,M,meta,localScale,shade,legend,matrix,block,note,group,fromFigures,captureChart,notebook,scaleLabel};
})();
