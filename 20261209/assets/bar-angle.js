/* December 2 per-fly figures. All angular bins and probabilities are calculated before display sampling. */
(() => {
  'use strict';
  const ns='http://www.w3.org/2000/svg';
  const stages={on:'刺激期 ON',off:'全暗期 OFF'};
  const allStages=['on','off'];
  const metricNames={speed_mm_s:'平移速率',speed_deg_s:'轉向速率',speed_ratio:'平移／轉向'};
  const units={speed_mm_s:'mm/s',speed_deg_s:'°/s',speed_ratio:'mm/°'};
  const colors={on:'#216f70',off:'#9a6049',raw:'#a6c1d2',smooth:'#195775'};
  const palette=Array.from({length:33},(_,i)=>window.FEHeatColors.sequential(i/32));
  const svg=(parent,tag,attrs={},str) => {
    const el=document.createElementNS(ns,tag);
    Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,v));
    if(str!==undefined) el.textContent=str;
    parent.append(el);return el;
  };
  function html(parent,tag,cls,str) {
    const el=document.createElement(tag);
    if(cls) el.className=cls;
    if(str!==undefined) el.textContent=str;
    parent.append(el);return el;
  }
  const fmt=(v,d=1)=>Number.isFinite(v)?v.toFixed(d).replace('-','−'):'—';
  const text=(g,x,y,str,anchor='middle')=>svg(g,'text',{x,y,'text-anchor':anchor},str);
  const line=(g,x1,y1,x2,y2,cls='ba-rule')=>svg(g,'line',{x1,y1,x2,y2,class:cls});
  function chart(parent,width,height,desc) {
    const el=svg(parent,'svg',{viewBox:'0 0 '+width+' '+height,role:'img','aria-label':desc,class:'ba-plot'});
    svg(el,'title',{},desc);return el;
  }
  function figure(parent,title) {
    const box=html(parent,'figure','ba-figure');
    html(box,'h5','',title);return box;
  }
  function path(parent,points,color,width,closed=false) {
    let pen=false,d='';
    for(const p of points){
      if(p===null){pen=false;continue;}
      d+=(pen?'L':'M')+p[0].toFixed(2)+' '+p[1].toFixed(2);
      pen=true;
    }
    if(d) svg(parent,'path',{d:d+(closed?'Z':''),fill:'none',stroke:color,'stroke-width':width,'stroke-linecap':'round','stroke-linejoin':'round'});
  }
  const polar=(cx,cy,a,r)=>[cx+r*Math.sin(a*Math.PI/180),cy-r*Math.cos(a*Math.PI/180)];
  function axesPolar(g,cx,cy,r) {
    for(const prop of [.5,1]) svg(g,'circle',{cx,cy,r:r*prop,class:'ba-guide'});
    for(const angle of [-90,0,90,180]){
      const [x,y]=polar(cx,cy,angle,r);
      line(g,cx,cy,x,y);
      const [lx,ly]=polar(cx,cy,angle,r+14);
      text(g,lx,ly+3,angle+'°');
    }
  }
  function headingHistogram(host,state,k,max){
    const g=chart(host,222,207,stages[k]+'條紋方位停留分布，0 度為正前方');
    const cx=111,cy=94,r=68;
    axesPolar(g,cx,cy,r);
    state.pct.forEach((code,i)=>{
      const v=code/1000, a=-180+15*i, rad=r*v/max;
      if(v<=0)return;
      const pts=[polar(cx,cy,a,rad),polar(cx,cy,a+15,rad)];
      const arc='M'+cx+' '+cy+'L'+pts[0].join(' ')+'A'+rad+' '+rad+' 0 0 1 '+pts[1].join(' ')+'Z';
      const shape=svg(g,'path',{d:arc,fill:colors[k],opacity:.8,stroke:'white','stroke-width':.45});
      svg(shape,'title',{},a+'° ～ '+(a+15)+'° · '+fmt(v,2)+'%');
    });
    text(g,cx,199,'外圈 '+fmt(max,0)+'% · 每格 15°');
  }
  function spiral(host,state,k,duration) {
    const g=chart(host,222,207,stages[k]+'虛擬航向隨時間的極座標圖，半徑為秒');
    const cx=111,cy=94,r=68;axesPolar(g,cx,cy,r);
    for(const [i,c,w] of [[1,colors.raw,1.4],[2,colors.smooth,1.2]])
      state.paths.forEach(seg=>path(g,seg.map(p=>polar(cx,cy,p[i]/10,r*p[0]/100/duration)),c,w));
    text(g,cx,199,'內圈 '+fmt(duration/2,0)+' s · 外圈 '+fmt(duration,0)+' s');
  }
  function planeLimits(tr){
    const xs=[0],ys=[0];
    for(const k of allStages) for(const seg of tr[k].paths) for(const p of seg){
      xs.push(p[3]/100,p[5]/100);ys.push(p[4]/100,p[6]/100);
    }
    const minx=Math.min(...xs),maxx=Math.max(...xs),miny=Math.min(...ys),maxy=Math.max(...ys);
    return [(minx+maxx)/2,(miny+maxy)/2,1.1*Math.max(4,maxx-minx,maxy-miny)];
  }
  function plane(host,state,k,bounds) {
    const g=chart(host,222,207,stages[k]+'重建虛擬軌跡，兩階段同尺度 X、Y 軸');
    const [cx,cy,span]=bounds,l=45,t=17,size=139;
    const x=v=>l+size*(.5+(v-cx)/span), y=v=>t+size*(.5-(v-cy)/span);
    for(const prop of [-.5,0,.5]){
      const xv=cx+prop*span,yv=cy+prop*span;
      line(g,x(xv),t,x(xv),t+size);line(g,l,y(yv),l+size,y(yv));
      text(g,x(xv),t+size+13,fmt(xv,0));text(g,l-3,y(yv)+3,fmt(yv,0),'end');
    }
    for(const [i,c,w] of [[3,colors.raw,1.4],[5,colors.smooth,1.35]])
      state.paths.forEach(seg=>path(g,seg.map(p=>[x(p[i]/100),y(p[i+1]/100)]),c,w));
    const first=state.paths[0][0],last=state.paths.at(-1).at(-1);
    svg(g,'circle',{cx:x(first[5]/100),cy:y(first[6]/100),r:2.8,fill:'white',stroke:colors.smooth});
    svg(g,'rect',{x:x(last[5]/100)-2,y:y(last[6]/100)-2,width:4,height:4,fill:colors.smooth});
    text(g,l,10,'Y（mm）','start');text(g,l+size/2,199,'X（mm）');
  }
  window.renderBarRadar=function(parent,id,trial,stage='both'){
    parent.replaceChildren();
    const tr=BarAngleData[id].radar[Number(trial)],bounds=planeLimits(tr);
    const max=Math.max(5,Math.ceil(Math.max(...allStages.flatMap(k=>tr[k].pct))/5000)*5);
    for(const k of stage==='both'?allStages:[stage]){
      const state=tr[k],row=html(parent,'div','ba-radar');
      const head=html(row,'h4','',stages[k]);
      head.dataset.stage=k;
      headingHistogram(figure(row,k==='on'?'條紋方位停留比例':'虛擬參考方位停留比例'),state,k,max);
      spiral(figure(row,'航向隨時間變化'),state,k,k==='on'?60:20);
      plane(figure(row,'平面軌跡'),state,k,bounds);
    }
    parent.append(window.FEFigureKey([{label:'原始軌跡',color:colors.raw,width:1.4},{label:'0.5 秒 LOWESS',color:colors.smooth,width:1.35},
      {label:'軌跡起點',shape:'point',marker:'circle',color:colors.smooth,fill:'white'},{label:'軌跡終點',shape:'point',marker:'square',color:colors.smooth}]));
    html(parent,'p','ba-note','方位分布依有效秒數加權。航向圖的半徑是該階段經過的時間，軌跡約每 0.2 秒顯示一點。每段各從原點起算，ON、OFF 共用座標尺度。');
  };

  function selector(parent,title,opts) {
    const label=html(parent,'label','',title);
    const select=html(label,'select','');
    for(const [key,name] of Object.entries(opts)) select.add(new Option(name,key));
    return select;
  }
  function unpack(codes,n,scale) {
    const a=new Float64Array(n);
    let at=0;
    for(let i=0;i<codes.length;i+=2){at+=codes[i];a[at]=codes[i+1]/scale;}
    return a;
  }
  const xAt=(v,l,w)=>l+w*(v+180)/360;
  function graphLine(parent,title,series,label){
    const fig=figure(parent,title),g=chart(fig,530,135,title+'，'+label);
    const l=51,w=463,t=16,h=69;
    const high=Math.max(.01,...series.flatMap(({v})=>v).filter(Number.isFinite))*1.06;
    for(const prop of [0,.5,1]){
      const y=t+h*(1-prop);
      line(g,l,y,l+w,y);text(g,l-5,y+4,fmt(prop*high,1),'end');
    }
    for(const a of [-180,-90,0,90,180])text(g,xAt(a,l,w),t+h+16,a+'°');
    series.forEach(({v,k,tip})=>{
      const pts=v.map((value,j)=>Number.isFinite(value)?[l+w*(j+.5)/v.length,t+h*(1-value/high)]:null);
      path(g,pts,colors[k],1.5);
      pts.forEach((p,j)=>{
        if(!p)return;
        const mark=svg(g,'circle',{cx:p[0],cy:p[1],r:1.9,fill:colors[k]});
        svg(mark,'title',{},stages[k]+' · '+tip(j));
      });
    });
    text(g,l+w/2,125,label);
  }
  const metricChoice={speed_mm_s:'平移速率（mm/s）',speed_deg_s:'轉向速率（°/s）',speed_ratio:'平移／轉向（mm/°）'};
  function heat(parent,grid,k,opt) {
    const fig=figure(parent,stages[k]+' · '+opt.title),g=chart(fig,420,226,stages[k]+opt.title);
    const {nx,ny,high,logMin,logMax,isSeconds,axis,unit}=opt,l=51,t=15,w=352,h=136;
    const dx=w/nx,dy=h/ny;
    const scale=v=>Math.min(palette.length-1,Math.max(0,Math.round((opt.score(v)-logMin)/(logMax-logMin||1)*(palette.length-1))));
    const raster=document.createElement('canvas');
    raster.width=nx; raster.height=ny;
    const ctx=raster.getContext('2d');
    grid.v.forEach((val,i)=>{
      if(!val)return;
      const col=i%nx,row=Math.floor(i/nx);
      ctx.fillStyle=palette[scale(val)]; ctx.fillRect(col,ny-1-row,1,1);
    });
    svg(g,'rect',{x:l,y:t,width:w,height:h,fill:'#fff',stroke:'#bbc9c5'});
    svg(g,'image',{x:l,y:t,width:w,height:h,href:raster.toDataURL(),preserveAspectRatio:'none',style:'image-rendering:pixelated'});
    for(const v of [-180,-90,0,90,180])text(g,xAt(v,l,w),t+h+15,v+'°');
    if(isSeconds){
      for(const v of [0,5,10,15,20])text(g,l-3,t+h-h*v/21+2,v===20?'≥20':v,'end');
    }else{
      for(const prop of [0,.5,1])text(g,l-3,t+h*(1-prop)+3,fmt(prop*high,high<1?2:1),'end');
    }
    text(g,l,10,unit,'start');text(g,l+w/2,t+h+31,axis);
    const legendLeft=l+52,legendY=t+h+48,legendW=110;
    palette.forEach((c,i)=>svg(g,'rect',{x:legendLeft+i*legendW/palette.length,y:legendY,width:legendW/palette.length+.2,height:6,fill:c}));
    text(g,legendLeft-3,legendY+7,opt.lowLabel,'end');
    text(g,legendLeft+legendW+4,legendY+7,opt.highLabel,'start');
    svg(g,'rect',{x:287,y:legendY-1,width:8,height:8,fill:'#fff',stroke:'#9caaa5'});
    text(g,300,legendY+7,isSeconds?'0 秒':'0%','start');
    const readout=html(fig,'figcaption','ba-cell',opt.caption(k));
    function cell(ix,iy){
      const v=grid.v[iy*nx+ix],a=-180+ix*360/nx;
      const sy=isSeconds?(iy===20?'≥20':iy+'–'+(iy+1)):(fmt(iy*high/ny,high<1?3:1)+'–'+fmt((iy+1)*high/ny,high<1?3:1));
      readout.textContent=a+'° ～ '+(a+360/nx)+'° · '+sy+' '+unit+' · '+fmt(v,isSeconds?2:3)+(isSeconds?' 秒 · '+grid.nt[iy*nx+ix]+' 個 trial':'%');
    }
    let ix=0,iy=0;
    const hit=svg(g,'rect',{x:l,y:t,width:w,height:h,fill:'transparent',tabindex:0,role:'group','aria-label':'格子明細，可移動游標或使用方向鍵'});
    function update(event){
      const rect=hit.getBoundingClientRect();
      ix=Math.max(0,Math.min(nx-1,Math.floor(nx*(event.clientX-rect.left)/rect.width)));
      iy=Math.max(0,Math.min(ny-1,ny-1-Math.floor(ny*(event.clientY-rect.top)/rect.height)));
      cell(ix,iy);
    }
    hit.addEventListener('pointermove',update);hit.addEventListener('pointerdown',update);
    hit.addEventListener('focus',()=>cell(ix,iy));
    hit.addEventListener('keydown',e=>{
      const move={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,-1],ArrowUp:[0,1]}[e.key];
      if(move){e.preventDefault();ix=Math.max(0,Math.min(nx-1,ix+move[0]));iy=Math.max(0,Math.min(ny-1,iy+move[1]));cell(ix,iy);}
    });
    hit.addEventListener('pointerleave',()=>{readout.textContent=opt.caption(k);});
  }
  window.renderBarAngles=function(parent,id,compact=false){
    parent.replaceChildren();
    const fly=BarAngleData[id],toolbar=html(parent,'div','ba-controls');
    const mode=selector(toolbar,'分析圖',{prob:'速度 × 航向機率',sec:'角度 × 平移速率與條件平均'});
    const stage=selector(toolbar,'狀態',{both:'ON 與 OFF',on:stages.on,off:stages.off});
    const metric=selector(toolbar,'速度指標',metricChoice);
    const scope=selector(toolbar,'時間窗',{win:'熄燈前後各 20 秒',full:'兩狀態各取全段'});
    const axis=selector(toolbar,'角度',{bearing:'條紋／虛擬參考方位',heading:'虛擬航向'});
    const result=html(parent,'div','ba-content');
    function draw(){
      const sec=mode.value==='sec',wanted=stage.value==='both'?allStages:[stage.value];
      metric.parentElement.hidden=sec;scope.parentElement.hidden=!sec;axis.parentElement.hidden=!sec;
      result.replaceChildren();
      const axisName=sec&&axis.value==='bearing'?'條紋／虛擬參考方位':'虛擬航向';
      const selected={},grids={};
      for(const k of allStages){
        selected[k]=sec?fly.seconds[scope.value+'-'+axis.value+'-'+k]:fly.probability[k];
        grids[k]=sec?{v:unpack(selected[k].cells,756,1000),nt:unpack(selected[k].nt,756,1)}
          :{v:unpack(selected[k][metric.value].cells,3600,100000)};
      }
      const values=allStages.flatMap(k=>Array.from(grids[k].v)).filter(v=>v>0);
      const score=sec?Math.log1p:Math.log;
      const low=sec?0:Math.min(...values),max=Math.max(...values);
      const cfg={nx:sec?36:72,ny:sec?21:50,high:sec?21:selected.on[metric.value].high,
        logMin:score(low),logMax:score(max),score,isSeconds:sec,axis:axisName,unit:sec?'mm/s':units[metric.value],
        title:sec?'觀察秒數':'時間百分比',lowLabel:sec?'趨近 0 秒':(low<.001?'<0.001':fmt(low,3))+'%',highLabel:fmt(max,2)+(sec?' 秒':'%'),
        caption:k=>sec?'有效追蹤 '+fmt(selected[k].seconds)+' 秒':'納入 '+fmt(selected[k].seconds)+' 秒 · 超出速度上限 '+fmt(selected[k][metric.value].outside,2)+'%'};
      if(compact) {mode.parentElement.hidden=true;stage.parentElement.hidden=true;}
      const legend=html(result,'p','ba-key');
      for(const k of wanted){const lab=html(legend,'span','',stages[k]);lab.style.setProperty('--ba-color',colors[k]);}
      legend.hidden=compact;
      if(!sec&&!compact){
        graphLine(result,'各虛擬航向的停留比例（%）',wanted.map(k=>({k,v:selected[k].occupancy.map(v=>v/10000),
          tip:j=>(-180+j*5)+'° ～ '+(-175+j*5)+'° · '+fmt(selected[k].occupancy[j]/10000,2)+'%'})),axisName);
      }
      const matrix=html(result,'div','ba-heat-row');
      wanted.forEach(k=>heat(matrix,grids[k],k,cfg));
      if(sec){
        graphLine(result,'各角度的平均平移速率（mm/s）',wanted.map(k=>({k,v:selected[k].curve,
          tip:j=>(-180+j*10)+'° ～ '+(-170+j*10)+'° · '+fmt(selected[k].curve[j],2)+' mm/s · '+selected[k].counts[j]+' 個達門檻 trial'})),axisName);
      }
      if(compact) return;
      html(result,'p','ba-note',sec?
        '每格 10° × 1 mm/s，最高列包含 ≥20 mm/s。ON、OFF 共用 log(1＋秒數) 色階，藍色為短、紅色為長，白格為 0 秒。速率曲線先對每個 trial 的角度格按秒數加權，再等權平均；格內每 trial 須 ≥0.2 秒，且至少有 3 個 trial。':
        '沿用原 notebook，每 10 幀分組，位置與速率各做一次 0.5 秒 LOWESS。每格占該狀態納入時間的百分比，分母按 notebook 的原始畫格間隔加總；集中度與補充秒數圖另依追蹤品質篩選。ON、OFF 共用 5° 航向格、50 個速率格、兩期資料合併的第 98 百分位上限與對數色階。藍色為低、紅色為高，白格為 0%。'+
        (metric.value==='speed_ratio'?'原 notebook 將零轉速時的比值記為 0。':''));
    }
    [mode,stage,metric,scope,axis].forEach(el=>el.addEventListener('change',draw));
    draw();
  };
})();
