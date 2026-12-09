(() => {
  'use strict';
  const ids=(n)=>Array.from({length:n},(_,i)=>i);
  const fmt=(v,d=2)=>Number.isFinite(v)?v.toFixed(d).replace('-','−'):'無有效值';
  const optionList=(entries)=>Array.isArray(entries[0])?entries:entries.map((v,i)=>[String(i),v]);
  function slot(parent,controls,draw,api) {
    const node=api.html(parent,'div',null,'nb-slot');
    const mount=api.html(node,'div');
    const form=api.html(node,'div',null,'nb-controls');
    const vals={},gates=[];
    for(const [name,label,entries,when] of controls) {
      const el=api.html(form,'label',label+' ');if(when)gates.push([el,when]);
      const input=api.html(el,'select');
      for(const [value,title] of optionList(entries)) {
        const opt=api.html(input,'option',title);opt.value=value;
      }
      vals[name]=input.value;
      input.addEventListener('change',()=>{vals[name]=input.value;refresh();});
    }
    function refresh(){for(const [el,test] of gates)el.hidden=!test(vals);mount.replaceChildren();draw(mount,vals);}
    refresh();
  }
  function unpack(values,n){
    const cells=new Float64Array(n);
    for(let i=0;i<values.length;i+=2) cells[values[i]]=values[i+1];
    return cells;
  }
  const stops=[[34,73,140],[101,169,214],[233,242,242],[248,184,118],[175,34,55]];
  function color(v,lo,hi){
    if(!Number.isFinite(v))return [229,231,229];
    const f=Math.max(0,Math.min(1,(v-lo)/(hi-lo||1)))*4,i=Math.min(3,Math.floor(f));
    return stops[i].map((a,k)=>Math.round(a+(stops[i+1][k]-a)*(f-i)));
  }
  function matrix(host,o,api){
    const {html,svg}=api;
    const fig=html(host,'figure',null,'assay-plot nb-matrix');html(fig,'h4',o.title);
    const plot=svg(fig,'svg',{viewBox:'0 0 360 226',role:'group','aria-label':o.title});
    const l=56,t=22,w=247,h=148;
    const canvas=document.createElement('canvas');canvas.width=o.nx;canvas.height=o.ny;
    const ctx=canvas.getContext('2d'),img=ctx.createImageData(o.nx,o.ny);
    for(let ix=0;ix<o.nx;ix++)for(let iy=0;iy<o.ny;iy++){
      const p=4*((o.ny-1-iy)*o.nx+ix),value=o.values[ix*o.ny+iy];
      const rgb=o.zeroBlank&&value===0?[252,253,250]:o.sqrt&&Number.isFinite(value)?color(Math.sqrt(Math.max(0,value/o.hi)),0,1):color(value,o.lo,o.hi);
      img.data.set([...rgb,255],p);
    }
    ctx.putImageData(img,0,0);
    svg(plot,'image',{x:l,y:t,width:w,height:h,href:canvas.toDataURL(),preserveAspectRatio:'none',style:'image-rendering:pixelated'});
    svg(plot,'rect',{x:l,y:t,width:w,height:h,fill:'none',stroke:'#85938c','stroke-width':.6});
    function lab(x,y,v,anchor='middle',size=9){
      return svg(plot,'text',{x,y,'font-size':size,'text-anchor':anchor,fill:'#263e38'},v);
    }
    if(o.cellText)for(let ix=0;ix<o.nx;ix++)for(let iy=0;iy<o.ny;iy++){
      const v=o.values[ix*o.ny+iy],rgb=color(v,o.lo,o.hi);
      const label=lab(l+w*(ix+.5)/o.nx,t+h*(1-(iy+.5)/o.ny)+3,Number.isFinite(v)?fmt(v,o.decimals??2):'—', 'middle',12);
      if(rgb[0]*.3+rgb[1]*.59+rgb[2]*.11<135)label.setAttribute('fill','#fff');
    }
    for(const [pos,label] of o.xt)lab(l+pos*w,t+h+14,label);
    for(const [pos,label] of o.yt)lab(l-5,t+(1-pos)*h+3,label,'end');
    lab(l,12,o.yl,'start',10);lab(l+w/2,t+h+34,o.xl,'middle',10);
    for(let i=0;i<48;i++)svg(plot,'rect',{x:l+w+8,y:t+(47-i)*h/48,width:8,height:h/48+.3,fill:'rgb('+color(i,0,47).join(',')+')'});
    for(const [fraction,val] of [[0,o.lo],[.5,o.sqrt?o.hi/4:(o.lo+o.hi)/2],[1,o.hi]])lab(l+w+20,t+(1-fraction)*h+3,Number(val.toPrecision(3)),'start',8);
    lab(l,t+h+51,o.unit,'start',9);
    const cap=html(fig,'figcaption');html(cap,'strong',o.result,'plot-result');html(cap,'small',o.note);
    const tip=html(fig,'output','移到格子上查看數值','nb-tip');
    const hit=svg(plot,'rect',{x:l,y:t,width:w,height:h,fill:'transparent',tabindex:0,role:'group','aria-label':'熱圖格值，可用方向鍵移動'});
    let ix=0,iy=0;
    function show(){const v=o.values[ix*o.ny+iy];tip.textContent=o.detail(ix,iy)+' · '+(Number.isFinite(v)?fmt(v,o.digits??2)+' '+o.unit:'無資料');}
    hit.addEventListener('pointermove',ev=>{
      const point=new DOMPoint(ev.clientX,ev.clientY).matrixTransform(plot.getScreenCTM().inverse());
      ix=Math.max(0,Math.min(o.nx-1,Math.floor((point.x-l)/w*o.nx)));
      iy=Math.max(0,Math.min(o.ny-1,Math.floor((1-(point.y-t)/h)*o.ny)));
      show();
    });
    hit.addEventListener('focus',show);
    hit.addEventListener('keydown',ev=>{
      const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,-1],ArrowUp:[0,1]}[ev.key];if(!delta)return;
      ev.preventDefault();ix=Math.max(0,Math.min(o.nx-1,ix+delta[0]));iy=Math.max(0,Math.min(o.ny-1,iy+delta[1]));show();
    });
    return fig;
  }
  const ticks=(lo,hi)=>[0,.5,1].map(t=>[t,Number((lo+t*(hi-lo)).toPrecision(3))]);
  const namedTicks=names=>names.map((v,i)=>[(i+.5)/names.length,v]);
  function span(xs){
    const val=xs.filter(Number.isFinite);
    if(!val.length)return [0,1];
    const lo=Math.min(...val),hi=Math.max(...val);
    return hi>lo?[lo,hi]:[lo-1,hi+1];
  }
  const colors=['#276d89','#986f23','#a54c69','#5e70a8','#518750','#87569e','#9f5734','#487979'];
  window.FENotebookMath={ids,fmt,span,colors,unpack,ticks,namedTicks,color};
  window.renderNotebookFigures=(host,kind,samples,daily,base)=>{
    const data=kind==='grid'?window.FENotebookGrid:window.FENotebookOne;
    const flies=samples.map(id=>({id,...data.flies[id]}));
    const intro=base.html(host,'div',null,'nb-heading');
    base.html(intro,'h4',kind==='grid'?'Light grid notebook｜光柵追隨與動態':'One dimension notebook｜方向、行走與明暗轉換');
    base.html(intro,'p',daily?'本次紀錄，圖中可切換指標。':'每隻果蠅先獨立計算，各隻等權。圖下方可切換指標。');
    const grid=base.html(host,'div',null,'assay-plot-grid nb-figures');
    const api={...base,ids,fmt,span,colors,unpack,ticks,namedTicks,
      slot:(_id,controls,draw)=>slot(grid,controls,draw,base),matrix:(node,opts)=>matrix(node,opts,base)};
    if(kind==='grid')window.drawGridNotebook(flies,daily,data,api);
    else window.drawOneNotebook(flies,daily,data,api);
  };
})();