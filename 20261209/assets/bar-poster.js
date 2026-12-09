(() => {
  "use strict";
  const ns = "http://www.w3.org/2000/svg";
  const layout = { width: 320, height: 218, left: 51, right: 297, top: 13, bottom: 166 };
  const blue = "#42648b";
  const orange = "#ae512a";
  function html(tag, text, cls) {
    const e = document.createElement(tag);
    if (text) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function svg(parent, tag, attrs, text) {
    const e = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs)) e.setAttribute(key, String(value));
    if (text !== undefined) e.textContent = text;
    parent.append(e);
    return e;
  }
  function line(p, x1, y1, x2, y2, color, dash) {
    return svg(p, "line", {x1, y1, x2, y2, stroke: color, "stroke-width": 1,
      ...(dash ? {"stroke-dasharray": dash} : {})});
  }
  function label(p, x, y, message, attrs = {}) {
    svg(p, "text", {x, y, "text-anchor": "middle", ...attrs}, message);
  }
  function fmt(v, digits = 2) { return Number.isFinite(v) ? v.toFixed(digits) : "—"; }
  function chart(grid, title) {
    const box = html("div", null, "bp-panel");
    box.append(html("h5", title));
    grid.append(box);
    return svg(box, "svg", { viewBox: "0 0 320 218", role: "group", tabindex: "0",
      "aria-label": title + "。以方向鍵逐點讀取詳細數值。" });
  }
  function inspect(graph, items, detail) {
    let index = -1;
    function select(i) {
      if (index >= 0) items[index].mark.classList.remove("bp-active");
      index = i;
      if (index < 0) return;
      const entry = items[index];
      entry.mark.classList.add("bp-active");
      detail.textContent = entry.title;
    }
    items.forEach((entry, i) => {
      svg(entry.mark, "title", {}, entry.title);
      entry.mark.addEventListener("pointerenter", () => select(i));
      entry.mark.addEventListener("click", () => select(i));
    });
    graph.addEventListener("focus", () => { if (items.length) select(index >= 0 ? index : 0); });
    graph.addEventListener("blur", () => { if (index >= 0) items[index].mark.classList.remove("bp-active"); });
    graph.addEventListener("keydown", event => {
      if (!items.length) return;
      let next;
      if (event.key === "Home") next = 0;
      else if (event.key === "End") next = items.length - 1;
      else {
        const row = graph.dataset.heat ? 20 : 1;
        const delta = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -row, ArrowDown: row}[event.key];
        if (delta === undefined) return;
        next = Math.max(0, Math.min(index + delta, items.length - 1));
      }
      event.preventDefault();
      select(next);
    });
  }
  const project = (v, a, b, c, d) => c + (Math.min(b, Math.max(a, v)) - a) * (d - c) / (b - a);
  const fieldMap = () => Object.fromEntries(window.BarPosterData.fields.map((f,i) => [f,i]));
  function scatter(grid, rows, detail, mode, ix) {
    const opt = [
      {title: "A　ON 與 OFF 的方位集中度", x: [0,.5,1], y: [0,.5,1], xl: "ON R₁", yl: "OFF R₁"},
      {title: "B　ON 與 OFF 的行走比例", x: [0,50,100], y: [0,50,100], xl: "ON 行走（%）", yl: "OFF 行走（%）"},
      {title: "C　集中度與行走比例的變化", x: [-3,0,3], y: [-8,-4,0,4,8], xl: "log₂ (ON / OFF) R₁", yl: "log₂ (ON / OFF) 行走"}
    ][mode];
    const graph = chart(grid,opt.title);
    const {left, right, top, bottom} = layout;
    const px = v => project(v,opt.x[0],opt.x.at(-1),left,right);
    const py = v => project(v,opt.y[0],opt.y.at(-1),bottom,top);
    if (mode === 2) {
      svg(graph,"rect",{x:px(0),y:py(0),width:right-px(0),height:bottom-py(0),fill:"#f5ecf2"});
      line(graph,px(0),top,px(0),bottom,"#a6b0aa"); line(graph,left,py(0),right,py(0),"#a6b0aa");
    } else line(graph,left,bottom,right,top,"#a6b0aa","4 3");
    line(graph,left,top,left,bottom,"#829189"); line(graph,left,bottom,right,bottom,"#829189");
    for (const x of opt.x) { line(graph,px(x),bottom,px(x),bottom+4,"#829189"); label(graph,px(x),bottom+17,x); }
    for (const y of opt.y) { line(graph,left-4,py(y),left,py(y),"#829189"); label(graph,left-7,py(y)+4,y,{"text-anchor":"end"}); }
    label(graph,(left+right)/2,bottom+39,opt.xl);
    const my=(top+bottom)/2;
    label(graph,13,my,opt.yl,{transform:"rotate(-90 13 "+my+")"});
    const items = [];
    for (const walk of (mode===1 ? [false] : [false,true])) {
      for (const row of rows) {
        const p=row.paired;
        if (!(walk ? p.walk : p.track)) continue;
        const f = walk ? ix.walking_R1 : ix.R1;
        const rOn=p.on[f], rOff=p.off[f], wOn=p.on[ix.walking_pct], wOff=p.off[ix.walking_pct];
        if (mode===2 && (!(rOn>0) || !(rOff>0))) continue;
        const x = mode===0 ? rOn : mode===1 ? wOn : Math.log2(rOn/rOff);
        const y = mode===0 ? rOff : mode===1 ? wOff : Math.log2((wOn+1)/(wOff+1));
        const cx=px(x), cy=py(y), size=3.9;
        const mark = walk ? svg(graph,"polygon",{points:[[cx,cy-size],[cx+size,cy],[cx,cy+size],[cx-size,cy]].map(v=>v.join(",")).join(" "),fill:orange,stroke:orange}) :
          svg(graph,"circle",{cx,cy,r:mode===1?3.5:4.5,fill:mode===1?blue:"white","fill-opacity":mode===1?.85:.22,stroke:blue,"stroke-width":1.6});
        const rLabel = walk ? "有效行走 R₁" : "全時段 R₁";
        const title = "Trial "+row.trial+"｜"+rLabel+"　ON "+fmt(rOn)+"、OFF "+fmt(rOff)+
          "；行走比例　ON "+fmt(wOn,1)+"%、OFF "+fmt(wOff,1)+"%；平均 |轉速|　ON "+fmt(p.on[ix.abs_yaw_deg_s],1)+
          "、OFF "+fmt(p.off[ix.abs_yaw_deg_s],1)+" °/s"+(mode===2?"；log₂ 比值　R₁ "+fmt(x)+"、行走 "+fmt(y):"");
        items.push({mark,title});
      }
    }
    inspect(graph,items,detail);
  }

  const missingColor = "#d4d9d5";
  function heatmap(grid, rows, detail, field, title, ix) {
    const graph = chart(grid,title);
    graph.dataset.heat = "true";
    const isWalk = field==="walking_pct";
    const lo=isWalk?0:.5, hi=isWalk?100:1;
    const left=38,right=307,top=8,bottom=145;
    const dw=(right-left)/20, dh=(bottom-top)/rows.length;
    const items=[];
    rows.forEach((row,k) => {
      label(graph,left-6,top+(k+.5)*dh+3.5,row.trial,{"text-anchor":"end"});
      row.cells.forEach((cell,j) => {
        const value=cell[ix[field]], x=left+j*dw, y=top+k*dh;
        const fill=Number.isFinite(value)?window.FEHeatColors.sequential(project(value,lo,hi,0,1)):missingColor;
        const mark=svg(graph,"rect",{x,y,width:dw+.05,height:dh+.05,fill});
        const start=-20+j*2, end=start+2;
        const title="Trial "+row.trial+"｜"+(j<10?"ON":"OFF")+"，相對關燈 "+start+" 至 "+end+" s；"+
          "追蹤 "+fmt(cell[ix.valid_s])+" s，行走 "+fmt(cell[ix.walking_s])+" s（"+fmt(cell[ix.walking_pct],1)+"%）"+
          "；R₁ "+fmt(cell[ix.R1])+"、有效行走 R₁ "+fmt(cell[ix.walking_R1])+"；平均 |轉速| "+
          fmt(cell[ix.abs_yaw_deg_s],1)+" °/s，轉向佔 "+fmt(cell[ix.turn_pct],1)+"%，轉向時平均 |轉速| "+fmt(cell[ix.turn_speed_deg_s],1)+" °/s。";
        items.push({mark,title});
      });
    });
    line(graph,left+10*dw,top,left+10*dw,bottom,"#ffffff");
    [-20,-10,0,10,20].forEach(t=>label(graph,left+(t+20)*dw/2,bottom+15,t));
    label(graph,(left+right)/2,bottom+33,"相對關燈時間（s）");
    const middle=(top+bottom)/2;
    label(graph,10,middle,"Trial",{transform:"rotate(-90 10 "+middle+")"});
    const bx=73,bw=114,by=197;
    for (let j=0;j<36;j++) svg(graph,"rect",{x:bx+bw*j/36,y:by-8,width:bw/36+.1,height:8,fill:window.FEHeatColors.sequential(j/35)});
    label(graph,bx-6,by,isWalk?"0%":"≤0.5",{"text-anchor":"end"});
    label(graph,bx+bw+5,by,isWalk?"100%":"1",{"text-anchor":"start"});
    svg(graph,"rect",{x:245,y:by-8,width:8,height:8,fill:missingColor});
    label(graph,257,by,"缺值",{"text-anchor":"start"});
    inspect(graph,items,detail);
  }

  window.barPosterTrials = id => window.BarPosterData?.flies?.[id] || [];
  window.renderBarPoster = (parent,id) => {
    const target=typeof parent === "string" ? document.querySelector(parent) : parent;
    if (!target) return;
    target.querySelectorAll(":scope > .bar-poster").forEach(n => n.remove());
    const rows=window.barPosterTrials(id);
    if (!rows.length) return;
    const ix=fieldMap();
    const block=html("section",null,"bar-poster");
    block.append(html("h4",id+" 關燈前後的逐 trial 比較"));
    const n=rows.filter(r=>r.paired.track).length, w=rows.filter(r=>r.paired.walk).length;
    block.append(html("p","關燈前 20 秒和關燈後 20 秒各至少有 18 秒有效追蹤，共 "+n+" 對；兩窗又各至少行走 3 秒，共 "+w+" 對。A、B 中落在對角線上代表 ON、OFF 相等。","bp-note"));
    block.append(window.FEFigureKey([{label:"全時段 R₁",shape:"point",marker:"circle",color:blue,fill:"white"},
      {label:"有效行走 R₁",shape:"point",marker:"diamond",color:orange},{label:"A、B：ON = OFF",color:"#a6b0aa",dash:"4 3"},
      {label:"C：ON 集中度較高、行走比例較低",shape:"patch",fill:"#f5ecf2"}]));
    const grid=html("div",null,"bp-grid");
    const detail=html("output","移到點或色格可讀取數值。用 Tab 聚焦圖，再以方向鍵查看各 trial 或時間格。","bp-detail");
    detail.setAttribute("aria-live","polite");
    for (let i=0;i<3;i++) scatter(grid,rows,detail,i,ix);
    heatmap(grid,rows,detail,"walking_pct","D　每兩秒的行走比例",ix);
    heatmap(grid,rows,detail,"R1","E　每兩秒的全時段 R₁",ix);
    heatmap(grid,rows,detail,"walking_R1","F　每兩秒的有效行走 R₁",ix);
    block.append(grid,detail,html("p","C 的行走百分比先各加 1 再取比值。D–F 每列一個 trial。E、F 共用 R₁ 色階，每格至少追蹤 1.8 秒，F 還須該格有有效行走。","bp-note"));
    target.append(block);
  };
})();
