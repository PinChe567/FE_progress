'use strict';
(() => {
  const host = document.getElementById('new-grid');
  if (!host) return;
  const sessions = window.FEGridData?.sessions;
  if (!sessions || !Object.keys(sessions).length) {
    host.textContent = '此場光柵的逐段資料未載入。';
    return;
  }
  const ns = 'http://www.w3.org/2000/svg';
  const svgElement = (tag, attributes, text) => {
    const node = document.createElementNS(ns, tag);
    Object.entries(attributes).forEach(([key, val]) => node.setAttribute(key, val));
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const decimal = (value, digits = 1) => Number.isFinite(value) ? value.toFixed(digits).replace('-', '−') : '—';
  const pad = n => String(n).padStart(2, '0');
  const mean = a => a.reduce((sum, v) => sum + v, 0) / a.length;
  const colors = ['#00695d', '#96502d', '#4d60a0'];
  let data, trials;
  const color = trial => colors[trials.indexOf(trial) % colors.length];
  const response = {raw: 'fly_deg_s', corrected: 'delta_deg_s'};
  host.innerHTML = `
    <h3>光柵速度與果蠅有號轉速</h3>
    <div class="gx-tools">
      <label>Trial <select class="gx-trial"><option value="all">全部 trial</option></select></label>
      <label>轉速 <select class="gx-metric"><option value="raw">各段原始轉速</option><option value="corrected">移動反應扣除前 1 秒基線</option></select></label>
      <label><input type="checkbox" class="gx-show-static" checked>顯示 0 °/s 靜止段</label>
      <span class="gx-readout" aria-live="polite"></span>
    </div>
    <div class="gx-layout">
      <div class="gx-main">
        <svg class="gx-scatter" viewBox="0 0 510 310" role="group" aria-label="光柵速度與果蠅轉速，每點為一次靜止或移動的五秒平均"></svg>
        <div class="gx-legend"></div>
        <div class="gx-point-key"></div>
        <p class="gx-instruction">各點為 5 秒的平均果蠅轉速。同速且接近的點會水平錯開。迴歸線、Pearson、Spearman 與 R² 皆使用移動段。將游標移到點上、輕點或用方向鍵，可查看成對的靜止與移動時程。</p>
      </div>
      <div class="gx-detail">
        <h4 class="gx-name"></h4>
        <p class="gx-time"></p>
        <svg class="gx-trace" viewBox="0 0 322 164" role="img" aria-label="光柵靜止五秒及移動五秒的果蠅有號轉速時程"></svg>
        <div class="gx-baseline-note"></div>
        <div class="gx-pair"></div>
        <dl class="gx-values"></dl>
      </div>
    </div>
    <section class="gx-panel" aria-labelledby="gx-phase-title">
      <h3 id="gx-phase-title">光柵靜止時，果蠅怎麼走、怎麼轉？</h3>
      <p class="gx-instruction">每個 trial 先排定 15 秒靜止適應，接著重複 24 次「靜止 5 秒、移動 5 秒」。第 24 次移動後排定全暗 20 秒。上方 Trial 可切換本表的試次範圍。</p>
      <div class="gx-phases"></div>
      <p class="gx-instruction">行走比例為有效行走秒數除以有效追蹤秒數。轉速按有效追蹤時間加權；有號平均保留轉向方向，絕對轉速反映轉動幅度。</p>
    </section>
    <section class="gx-panel" aria-labelledby="gx-coeff-title">
      <h3 id="gx-coeff-title">各 trial 的相關與線性迴歸</h3>
      <div class="gx-coefficients"></div>
      <p class="gx-instruction">每點使用該 trial 的 24 段資料。點選圖上的 trial，可在上方散點圖查看該次刺激。R² 是含截距線性迴歸可解釋的轉速變異比例。</p>
    </section>
    <section class="gx-panel" aria-labelledby="gx-matrix-title">
      <h3 id="gx-matrix-title">光柵左移、靜止或右移時，果蠅各往哪裡轉？</h3>
      <div class="gx-matrix"></div>
      <p class="gx-instruction">每列的分母是該光柵狀態下的有效畫格。「光柵靜止」取每次移動前 5 秒，起始 15 秒適應與末段全暗另列於上表。果蠅逐幀轉速沿用原 notebook 的 1 秒置中移動平均，|轉速| ≤ 3 °/s 歸為停轉。</p>
    </section>
    <div class="gx-comparisons">
      <section class="gx-panel" aria-labelledby="gx-speed-title">
        <h3 id="gx-speed-title">六種光柵速率的跟隨反應</h3>
        <div class="gx-speeds"></div>
        <p class="gx-instruction gx-speed-note"></p>
      </section>
      <section class="gx-panel" aria-labelledby="gx-half-title">
        <h3 id="gx-half-title">移動前半與後半的轉速變化</h3>
        <div class="gx-halves"></div>
        <p class="gx-instruction">扣除移動前 1 秒的基線，乘上光柵方向。每半段平均 10 個 0.25 秒時間格，再依序平均同一 trial 內的刺激段與各 trial。正值表示往光柵移動方向轉。</p>
      </section>
    </div>`;
  const find = selector => host.querySelector(selector);
  const trialInput = find('.gx-trial'), metricInput = find('.gx-metric');
  const staticInput = find('.gx-show-static');
  const scatter = find('.gx-scatter'), trace = find('.gx-trace');
  const legend = find('.gx-legend');
  find('.gx-baseline-note').append(window.FEFigureKey([
    {label:'靜止',shape:'patch',fill:'#ecefec'},{label:'基線 −1 至 0 s',shape:'patch',fill:'#f8e7b5'},
    {label:'光柵移動',shape:'patch',fill:'#d8eee5'}
  ]));
  const selectedLabel = (trial, epoch) => 'Trial ' + pad(trial) + ' · 刺激 ' + pad(epoch);
  function rank(values) {
    const order = values.map((_, i) => i).sort((a, b) => values[a] - values[b]);
    const ranks = Array(values.length);
    for (let i = 0; i < order.length;) {
      let end = i + 1;
      while (end < order.length && values[order[end]] === values[order[i]]) end++;
      for (let j = i; j < end; j++) ranks[order[j]] = (i + end - 1) / 2;
      i = end;
    }
    return ranks;
  }
  function fit(x, y) {
    const mx = mean(x), my = mean(y);
    let xx = 0, yy = 0, xy = 0;
    for (let i = 0; i < x.length; i++) {
      const dx = x[i] - mx, dy = y[i] - my;
      xx += dx * dx; yy += dy * dy; xy += dx * dy;
    }
    return {r: xx && yy ? Math.max(-1, Math.min(1, xy / Math.sqrt(xx * yy))) : NaN,
      slope: xx ? xy / xx : NaN, mx, my};
  }
  function bounds(values, ticks) {
    const min = Math.min(0, ...values), max = Math.max(0, ...values);
    const target = (max - min || 1) / ticks;
    const power = 10 ** Math.floor(Math.log10(target));
    const step = [1, 2, 2.5, 5, 10].find(n => power * n >= target) * power;
    const lo = step * Math.floor(min / step);
    return {lo, hi: Math.max(lo + step, step * Math.ceil(max / step)), step};
  }
  function offsets(points, sy, limit) {
    const groups = new Map(), positions = new Map();
    for (const point of points) {
      if (!groups.has(point.x)) groups.set(point.x, []);
      groups.get(point.x).push(point);
    }
    for (const [speed, group] of groups) {
      const gap = speed === 0 ? 7 : 10, shifts = [0];
      const maxOffset = speed === 0 ? limit * 1.35 : limit;
      for (let d = .5; d <= maxOffset; d += .5) shifts.push(d, -d);
      const placed = [];
      for (const point of group.sort((a,b)=>sy(a.y)-sy(b.y))) {
        const y = sy(point.y);
        const nearby = placed.filter(p=>y-p.y<gap);
        let best = 0, maximum = -1;
        for (const dx of shifts) {
          const clearance = Math.min(gap, ...nearby.map(p=>Math.hypot(dx-p.dx,y-p.y)));
          if (clearance>maximum) {best=dx; maximum=clearance;}
          if (clearance>=gap) break;
        }
        placed.push({dx:best,y}); positions.set(point,best);
      }
    }
    return positions;
  }
  function line(parent, x1, y1, x2, y2, css) {
    parent.append(svgElement('line', {x1, y1, x2, y2, class: css}));
  }
  function label(parent, x, y, text, anchor = 'middle', css = 'gx-tag') {
    parent.append(svgElement('text', {x, y, 'text-anchor': anchor, class: css}, text));
  }
  function table(title, fields, rows) {
    const el = document.createElement('table');
    el.setAttribute('aria-label', title);
    const header = el.createTHead().insertRow();
    for (const name of fields) {
      const cell = document.createElement('th');
      cell.scope = 'col'; cell.textContent = name; header.append(cell);
    }
    const body = el.createTBody();
    for (const [first, ...values] of rows) {
      const line = body.insertRow(), label = document.createElement('th');
      label.scope = 'row'; label.textContent = first; line.append(label);
      for (const value of values) line.insertCell().textContent = value;
    }
    return el;
  }
  function directionMatrix(selectedTrials) {
    const counts = [[0,0,0],[0,0,0],[0,0,0]];
    for (const trial of selectedTrials) {
      const matrix = data.frame_directions[trial];
      matrix.forEach((row, i) => row.forEach((n, j) => { counts[i][j] += n; }));
    }
    const names = ['光柵左移', '光柵靜止', '光柵右移'];
    const view = table('按光柵方向分列的果蠅轉向畫格比例', ['光柵方向', '果蠅左轉', '果蠅停轉', '果蠅右轉', '畫格數'],
      counts.map((row, i) => {
        const total = row.reduce((sum, n) => sum+n, 0);
        return [names[i], ...row.map(n => total ? decimal(100*n/total,2)+'%' : '—'), total.toLocaleString()];
      }));
    counts.forEach((row, i) => {
      const total = row.reduce((sum,n)=>sum+n,0);
      row.forEach((n, j) => {
        const td = view.tBodies[0].rows[i].cells[j+1];
        const fill = total ? window.FEHeatColors.sequential(n/total) : '#e5e7eb';
        td.style.backgroundColor = fill;
        td.style.color = window.FEHeatColors.textOn(fill);
        td.title = n.toLocaleString()+'／'+total.toLocaleString()+' 畫格';
      });
    });
    find('.gx-matrix').replaceChildren(view,window.FEHeatColors.percentLegend('畫格比例'));
  }
  function phaseTable() {
    const names = {adapt_static:'排程起始適應 · 15 秒', pre_static:'刺激前 · 靜止 5 秒', motion:'刺激 · 移動 5 秒', post_dark:'排程末段全暗 · 20 秒'};
    const summary = data.phases.filter(p => String(p.trial) === trialInput.value).map(p =>
      [names[p.phase], p.n_segments, decimal(p.nominal_s,0), decimal(p.valid_s,1),
       decimal(p.walk_s,1), decimal(p.walk_pct)+'%', decimal(p.signed_deg_s), decimal(p.abs_deg_s)]);
    find('.gx-phases').replaceChildren(table('各階段有效追蹤、行走與轉速',
      ['光柵狀態','段數','排程時間（s）','有效追蹤（s）','有效行走（s）','行走比例','有號轉速（°/s）','絕對轉速（°/s）'],summary));
  }
  function comparisonTables(rows, byTrial) {
    const speeds = [...new Set(rows.map(e => Math.abs(e.grating_deg_s)))].sort((a,b)=>a-b);
    const key = response[metricInput.value];
    const speedRows = speeds.map(v => {
      const matching = rows.filter(e=>Math.abs(e.grating_deg_s)===v);
      const aligned = matching.map(e=>e[key]*Math.sign(e.grating_deg_s));
      return [v, matching.length, decimal(mean(aligned)), aligned.filter(v=>v>0).length+'／'+matching.length];
    });
    find('.gx-speeds').replaceChildren(table('按速率分組的方向校正反應',
      ['速率（°/s）','段數','同向轉速（°/s）','同向段數'],speedRows));
    const mag = rows.map(e=>Math.abs(e.grating_deg_s));
    const aligned = rows.map(e=>e[key]*Math.sign(e.grating_deg_s));
    const r = fit(mag,aligned).r, rho = fit(rank(mag),rank(aligned)).r;
    find('.gx-speed-note').textContent = (key===response.raw?'移動期平均轉速':'扣基線轉速')+
      '乘上光柵方向，同速段等權平均。以光柵速率大小預測同向轉速，Pearson r = '+decimal(r,3)+'，Spearman ρ = '+decimal(rho,3)+'，R² = '+decimal(r*r,3)+'。';
    const halves = byTrial.map(([trial,epochs])=>[pad(trial),epochs.length,
      mean(epochs.map(e=>e.aligned_first_half_deg_s)),mean(epochs.map(e=>e.aligned_second_half_deg_s))]);
    if (halves.length>1) halves.push(['合併',rows.length,mean(halves.map(h=>h[2])),mean(halves.map(h=>h[3]))]);
    find('.gx-halves').replaceChildren(table('方向校正後的轉速變化',
      ['Trial','段數','前 2.5 秒（°/s）','後 2.5 秒（°/s）'],halves.map(([t,n,a,b])=>[t,n,decimal(a),decimal(b)])));
  }
  function coefficientPanels(byTrial) {
    const dest = find('.gx-coefficients');
    dest.replaceChildren();
    const key = response[metricInput.value];
    const series = byTrial.map(([trial, epochs]) => {
      const x=epochs.map(e=>e.grating_deg_s), y=epochs.map(e=>e[key]);
      const r=fit(x,y).r;
      return {trial, r, rho:fit(rank(x),rank(y)).r, r2:r*r};
    });
    for (const [field,name,lo] of [['r','Pearson r',-1],['rho','Spearman ρ',-1],['r2','R²',0]]) {
      const plot=svgElement('svg',{viewBox:'0 0 230 151',role:'group','aria-label':name+'，逐 trial 結果'});
      const X=t=>44+((t-trials[0])/(trials.at(-1)-trials[0] || 1))*162;
      const Y=v=>114-(v-lo)/(1-lo)*72;
      label(plot,13,19,name,'start','gx-axis-text');
      for (const v of (lo===0?[0,.5,1]:[-1,0,1])) {
        line(plot,36,Y(v),217,Y(v),v===0?'gx-zero':'gx-gridline'); label(plot,30,Y(v)+3,v,'end');
      }
      for (const t of trials) label(plot,X(t),134,pad(t));
      for (const item of series) {
        const value=item[field];
        if (!Number.isFinite(value)) continue;
        const node=svgElement('g',{class:'gx-coeff-point',role:'button',tabindex:'0',
          'aria-label':'檢視 trial '+pad(item.trial)+'，'+name+' '+decimal(value,3)});
        node.append(svgElement('title',{},'Trial '+pad(item.trial)+' · '+name+' '+decimal(value,3)));
        node.append(svgElement('circle',{cx:X(item.trial),cy:Y(value),r:9,fill:'transparent'}));
        node.append(svgElement('circle',{cx:X(item.trial),cy:Y(value),r:4.7,fill:color(item.trial)}));
        const open = () => {
          trialInput.value=String(item.trial); draw();
          find('.gx-selected')?.focus({preventScroll:true});
          scatter.scrollIntoView({block:'center'});
        };
        node.addEventListener('click',open);
        node.addEventListener('keydown',e=>{if (e.key==='Enter' || e.key===' ') {e.preventDefault();open();}});
        plot.append(node);
      }
      dest.append(plot);
    }
  }
  function drawTrace(row) {
    trace.replaceChildren();
    const values = row.trace || [];
    const finite = values.filter(Number.isFinite);
    if (!finite.length) {
      label(trace, 143, 70, '此段無可用轉速時程');
      return;
    }
    const step = data.trace_step_s, t0 = data.trace_start_s, t1 = t0 + step * values.length;
    const yRange = bounds(finite, 3);
    const sx = t => 39 + (t - t0) * (312 - 39) / (t1 - t0);
    const sy = v => 124 - (v - yRange.lo) * 88 / (yRange.hi - yRange.lo);
    for (const [left,right,fill] of [[t0,0,'#ecefec'],[-1,0,'#f8e7b5'],[0,t1,'#d8eee5']]) {
      trace.append(svgElement('rect',{x:sx(left),y:35,width:sx(right)-sx(left),height:90,fill}));
    }
    for (let v = yRange.lo; v <= yRange.hi + 1e-8; v += yRange.step) {
      line(trace, sx(t0), sy(v), sx(t1), sy(v), v === 0 ? 'gx-zero' : 'gx-gridline');
      label(trace, 34, sy(v) + 3, Number(v.toFixed(2)), 'end');
    }
    line(trace, sx(0), 34, sx(0), 125, 'gx-zero');
    label(trace, 2, 12, '果蠅轉速（°/s）', 'start', 'gx-axis-text');
    label(trace, (sx(t0) + sx(0)) / 2, 29, '光柵靜止', 'middle', 'gx-tag');
    label(trace, (sx(0) + sx(t1)) / 2, 29, '光柵移動', 'middle', 'gx-tag');
    let path = '', pen = 'M';
    values.forEach((v, i) => {
      if (!Number.isFinite(v)) { pen = 'M'; return; }
      path += pen + sx(t0 + (i + .5) * step).toFixed(2) + ',' + sy(v).toFixed(2) + ' ';
      pen = 'L';
    });
    trace.append(svgElement('path', {d: path, fill: 'none', stroke: color(row.trial), 'stroke-width': 2.1, 'stroke-linejoin': 'round'}));
    for (const tick of [t0, -3, -1, 0, 1, 3, t1]) label(trace, sx(tick), 139, tick);
    label(trace, 175, 158, '相對移動開始時間（秒）', 'middle', 'gx-axis-text');
  }
  function detail(row, isStatic) {
    find('.gx-name').textContent = row.sample + ' · ' + selectedLabel(row.trial, row.epoch) + (isStatic ? ' · 靜止點' : ' · 移動點');
    find('.gx-time').textContent = 'Trial 開始後 ' + decimal(row.static_start_s) + '–' + decimal(row.start_s) + ' 秒靜止，' +
      decimal(row.start_s) + '–' + decimal(row.start_s+5) + ' 秒移動。';
    const pair = table('同一次刺激的靜止及移動比較', ['果蠅指標','靜止 5 秒','移動 5 秒'], [
      ['有號轉速（°/s）',decimal(row.static_deg_s),decimal(row.fly_deg_s)],
      ['絕對轉速（°/s）',decimal(row.static_abs_deg_s),decimal(row.motion_abs_deg_s)],
      ['有效追蹤（s）',decimal(row.static_valid_s,2),decimal(row.motion_valid_s,2)],
      ['有效行走（s）',decimal(row.static_walk_s,2),decimal(row.motion_walk_s,2)],
      ['行走比例',decimal(row.static_walk_pct)+'%',decimal(row.motion_walk_pct)+'%']
    ]);
    find('.gx-pair').replaceChildren(pair);
    const values = [
      ['移動時的光柵設定速度', decimal(row.grating_deg_s) + ' °/s'],
      ['控制器位置推算速度', decimal(row.ack_deg_s) + ' °/s'],
      ['靜止末 1 秒基線轉速', decimal(row.pre_deg_s) + ' °/s'],
      ['扣基線後轉速', decimal(row.delta_deg_s) + ' °/s'],
      ['沿刺激方向的扣基線轉速', decimal(row.aligned_delta_deg_s) + ' °/s'],
      ['移動期行走時的前進速度', Number.isFinite(row.motion_forward_mm_s) ? decimal(row.motion_forward_mm_s,2) + ' mm/s' : '無有效行走'],
    ];
    const dl = find('.gx-values');
    dl.replaceChildren(...values.flatMap(([title, v]) => {
      const term = document.createElement('dt'), value = document.createElement('dd');
      term.textContent = title; value.textContent = v;
      return [term, value];
    }));
    drawTrace(row);
  }
  let activeRow, activeStatic = false;
  function draw() {
    scatter.replaceChildren();
    const key = response[metricInput.value];
    const rows = data.epochs.filter(e => (trialInput.value === 'all' || +trialInput.value === e.trial)
      && Number.isFinite(e.grating_deg_s) && Number.isFinite(e[key]));
    if (!rows.length) {
      find('.gx-readout').textContent = '無合格刺激段';
      find('.gx-detail').hidden = true;
      return;
    }
    find('.gx-detail').hidden = false;
    const vx = rows.map(e => e.grating_deg_s), vy = rows.map(e => e[key]);
    const relation = fit(vx, vy), rho = fit(rank(vx), rank(vy)).r;
    find('.gx-readout').textContent = '移動 ' + rows.length + ' 段　Pearson r ' + decimal(relation.r, 3) +
      '　Spearman ρ ' + decimal(rho, 3) + '　R² ' + decimal(relation.r ** 2, 3) + '　斜率 ' + decimal(relation.slope,2);
    const selectedTrials = trials.filter(t => rows.some(e => e.trial === t));
    const byTrial = selectedTrials.map(t=>[t, rows.filter(e=>e.trial===t)]);
    coefficientPanels(byTrial);
    comparisonTables(rows, byTrial);
    directionMatrix(selectedTrials);
    phaseTable();
    staticInput.disabled = metricInput.value !== 'raw';
    staticInput.parentElement.hidden = staticInput.disabled;
    const showStatic = !staticInput.disabled && staticInput.checked;
    const points = rows.map(row=>({row,isStatic:false,x:row.grating_deg_s,y:row[key]}));
    if (showStatic) {
      for (const row of rows) {
        if (Number.isFinite(row.static_deg_s)) points.push({row,isStatic:true,x:0,y:row.static_deg_s});
      }
    }
    find('.gx-point-key').replaceChildren(window.FEFigureKey([
      {label:staticInput.disabled?'移動段 · 扣基線':'移動段',shape:'point',marker:'circle'},
      showStatic&&{label:'靜止段（0 °/s）',shape:'point',marker:'diamond',fill:'white'},
      Number.isFinite(relation.slope)&&{label:'移動段線性迴歸',color:'#465c52',dash:'6 5'}
    ]));
    const yr = bounds(points.map(p=>p.y), 5), xmax = Math.max(1, ...vx.map(Math.abs));
    const sx = v => 54 + (v + xmax * 1.08) / (2.16 * xmax) * 442;
    const sy = v => 250 - (v - yr.lo) / (yr.hi - yr.lo) * 217;
    for (let v = yr.lo; v <= yr.hi + 1e-8; v += yr.step) {
      line(scatter, 54, sy(v), 496, sy(v), v === 0 ? 'gx-zero' : 'gx-gridline');
      label(scatter, 47, sy(v) + 4, Number(v.toFixed(2)), 'end');
    }
    const speeds = [...new Set([0, ...vx])].sort((a, b) => a - b);
    for (const v of speeds) {
      line(scatter, sx(v), 250, sx(v), 254, 'gx-zero');
      label(scatter, sx(v), 270, v);
    }
    line(scatter, sx(0), 32, sx(0), 250, 'gx-gridline');
    label(scatter, 4, 16, (key === 'fly_deg_s' ? '果蠅平均有號轉速' : '扣基線後果蠅轉速') + '（°/s）', 'start', 'gx-axis-text');
    label(scatter, 275, 295, '光柵設定速度（°/s）', 'middle', 'gx-axis-text');
    if (Number.isFinite(relation.slope)) {
      let left = Math.min(...vx), right = Math.max(...vx);
      if (relation.slope !== 0) {
        const limits = [yr.lo, yr.hi].map(v => (v - relation.my) / relation.slope + relation.mx).sort((a, b) => a - b);
        left = Math.max(left, limits[0]); right = Math.min(right, limits[1]);
      }
      const prediction = v => relation.my + relation.slope * (v - relation.mx);
      line(scatter, sx(left), sy(prediction(left)), sx(right), sy(prediction(right)), 'gx-fit');
    }
    const marks = [], positions = [];
    let selected = null;
    function select(index) {
      if (selected === index) return;
      if (selected !== null) {
        marks[selected].classList.remove('gx-selected');
        marks[selected].setAttribute('tabindex', '-1');
      }
      selected = index;
      marks[index].classList.add('gx-selected');
      marks[index].setAttribute('tabindex', '0');
      activeRow = points[index].row;
      activeStatic = points[index].isStatic;
      detail(activeRow, activeStatic);
    }
    const shifts = offsets(points, sy, (sx(6)-sx(0))*.44);
    points.forEach((point, index) => {
      const {row, isStatic} = point;
      const x = sx(point.x)+shifts.get(point), y = sy(point.y);
      positions.push({x,y});
      const m = svgElement('g', {transform: 'translate(' + x + ',' + y + ')',
        class: isStatic ? 'gx-static-point' : 'gx-point', role: 'button', tabindex: '-1',
        'aria-label': selectedLabel(row.trial, row.epoch) + (isStatic?'，靜止':'，移動') +
          '，光柵 ' + decimal(point.x) + '，果蠅 ' + decimal(point.y) + ' 度每秒'});
      const symbol = isStatic
        ? svgElement('path',{d:'M0,-3.5 L3.5,0 0,3.5 -3.5,0 Z',fill:'#fff',stroke:color(row.trial),'stroke-width':1.4,class:'gx-diamond'})
        : svgElement('circle', {r: 4.3, fill: color(row.trial), class: 'gx-dot'});
      m.append(svgElement('circle', {r: 7.1, class: 'gx-ring'}), symbol);
      m.addEventListener('pointerenter', () => select(index));
      m.addEventListener('focus', () => select(index));
      m.addEventListener('click', () => select(index));
      m.addEventListener('keydown', event => {
        const delta = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1}[event.key];
        if (delta) {
          event.preventDefault();
          marks[(index + delta + marks.length) % marks.length].focus();
        } else if (event.key === ' ' || event.key === 'Enter') {
          event.preventDefault();
          select(index);
        }
      });
      marks.push(m); scatter.append(m);
    });
    // Choose the nearest center even when neighboring symbols' touch targets overlap.
    function selectNearest(event) {
      const inverse = scatter.getScreenCTM()?.inverse();
      if (!inverse) return;
      const local = new DOMPoint(event.clientX,event.clientY).matrixTransform(inverse);
      let best=-1, distance=event.pointerType==='touch' ? 17 : 10;
      positions.forEach(({x,y},i) => {
        const d=Math.hypot(local.x-x,local.y-y);
        if (d<distance) {distance=d;best=i;}
      });
      if (best>=0) select(best);
    }
    scatter.onpointermove = selectNearest;
    scatter.onclick = event => { if (event.detail>0) selectNearest(event); };
    let current = points.findIndex(p => p.row === activeRow && p.isStatic === activeStatic);
    if (current < 0) current = points.findIndex(p => p.row === activeRow);
    select(current < 0 ? 0 : current);
  }
  trialInput.addEventListener('change', draw);
  metricInput.addEventListener('change', draw);
  staticInput.addEventListener('change', draw);
  function selectSample(sample) {
    if (!Object.hasOwn(sessions, sample)) return;
    data = sessions[sample];
    trials = [...new Set(data.epochs.map(row => row.trial))].sort((a,b) => a-b);
    activeRow = null;
    activeStatic = false;
    trialInput.replaceChildren(new Option('全部 trial', 'all'));
    legend.replaceChildren();
    for (const trial of trials) {
      trialInput.add(new Option(pad(trial), trial));
      const entry = document.createElement('span');
      entry.style.setProperty('--gx-point', color(trial));
      entry.textContent = 'Trial ' + pad(trial);
      legend.append(entry);
    }
    draw();
  }
  window.selectGridSample = selectSample;
})();
