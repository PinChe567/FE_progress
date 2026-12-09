(() => {
  'use strict';
  const host = document.getElementById('new-speed');
  const data = window.FESessionSpeeds;
  if (!host || !data) return;

  const metrics = {
    walk_mm_s: ['行走段前進速度', 'mm/s', '前進速度 >0.5 mm/s 且連續至少 0.2 秒的行走片段。'],
    turn_deg_s: ['轉向段絕對轉速', '°/s', '絕對轉速 >20 °/s 且連續至少 0.1 秒的轉向片段。'],
    all_turn_deg_s: ['全程絕對轉速', '°/s', '刺激呈現期的全部有效時間，含停轉。'],
    translation_mm_s: ['全程平移速度', 'mm/s', '刺激呈現期全部有效時間的二維平移速率，含靜止。']
  };
  const labels = {};
  for (const [id, record] of Object.entries(window.FEGridData.sessions)) {
    const date = record.date.slice(5).replace('-', '/');
    labels[id] = [date, '光柵', 'test '+record.test, record.operator].filter(Boolean).join(' · ');
  }
  if (typeof BarViewData !== 'undefined') {
    const conditions = {light:'固定起始亮條', dark:'固定起始暗條', random:'隨機起始暗條'};
    for (const [id,record] of Object.entries(BarViewData)) {
      const date = record.date.slice(5).replace('-', '/');
      labels[id] = [date, conditions[record.condition], 'test '+record.test, record.operator].filter(Boolean).join(' · ');
    }
  }
  const columns = ['平均', '最快 50%', '最快 20%'];
  const num = (v, digits) => Number.isFinite(v) ? v.toFixed(digits) : '—';
  const pct = (part, total) => total > 0 ? num(100 * part / total, 1) + '%' : '—';
  const element = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  function table(headings) {
    const view = element('div', null, 'overview-scroll');
    const el = element('table', null, 'report-table');
    const header = el.createTHead().insertRow();
    for (const label of headings) {
      const cell = element('th', label); cell.scope = 'col'; header.append(cell);
    }
    view.append(el);
    return {view, body: el.createTBody()};
  }
  function row(body, cells) {
    const tr = body.insertRow();
    cells.forEach((value, i) => {
      const cell = document.createElement(i ? 'td' : 'th');
      if (!i) cell.scope = 'row';
      cell.append(value instanceof Node ? value : String(value));
      tr.append(cell);
    });
    return tr;
  }
  const mean = values => values.reduce((total, val) => total + val, 0) / values.length;
  function stats(values) {
    const valid = values.filter(Number.isFinite);
    if (!valid.length) return {avg: null, sem: null};
    const avg = mean(valid);
    const sem = valid.length > 1
      ? Math.sqrt(valid.reduce((sum, v) => sum + (v - avg) ** 2, 0) / (valid.length - 1) / valid.length) : null;
    return {avg, sem};
  }
  function drawChart(points, unit, sampleName, digits) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 480 236');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', sampleName + ' 各 trial 三種速度與算術平均 ±1 SEM');
    function mark(tag, attrs, text) {
      const el = document.createElementNS(ns, tag);
      for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
      if (text != null) el.textContent = text;
      svg.append(el);
      return el;
    }
    const summary = columns.map((_, i) => stats(points.map(p => p[i])));
    const values = [...points.flat(), ...summary.map(s => s.avg == null ? null : s.avg + (s.sem || 0))].filter(Number.isFinite);
    if (!values.length) {
      mark('text', {x: 240, y: 110, 'text-anchor': 'middle'}, '此場無符合條件的片段');
      return svg;
    }
    const peak = Math.max(...values), approxStep = peak / 4 || 1;
    const scale = 10 ** Math.floor(Math.log10(approxStep));
    const step = [1, 2, 2.5, 5, 10].find(v => v * scale >= approxStep) * scale;
    const ceiling = Math.max(step, Math.ceil(peak / step) * step);
    const x = [100, 259, 412];
    const y = v => 194 - (v / ceiling) * 166;
    mark('text', {x: 15, y: 17}, unit);
    for (let tick = 0; tick < ceiling + step / 2; tick += step) {
      mark('line', {x1: 59, x2: 452, y1: y(tick), y2: y(tick), class: 'ss-grid'});
      mark('text', {x: 50, y: y(tick) + 4, 'text-anchor': 'end'}, Number(tick.toPrecision(3)));
    }
    columns.forEach((name, i) => mark('text', {x: x[i], y: 220, 'text-anchor': 'middle'}, name));
    function series(values, style, radius, tip) {
      const path = values.map((v, i) => Number.isFinite(v) ? (i && Number.isFinite(values[i-1]) ? 'L' : 'M') + x[i] + ' ' + y(v) : '').join(' ');
      mark('path', {d: path, fill: 'none', class: 'ss-' + style});
      values.forEach((v, i) => {
        if (!Number.isFinite(v)) return;
        const circle = mark('circle', {cx: x[i], cy: y(v), r: radius, class: 'ss-' + style});
        const title = document.createElementNS(ns, 'title');
        title.textContent = tip + ' · ' + columns[i] + ' ' + num(v, digits) + ' ' + unit;
        circle.append(title);
      });
    }
    points.forEach((p, i) => series(p, 'trial', 2.7, 'Trial ' + String(i + 1).padStart(2, '0')));
    summary.forEach(({avg, sem}, i) => {
      if (sem == null) return;
      const high = y(avg + sem), low = y(avg - sem), mid = x[i];
      const d = 'M' + mid + ' ' + high + 'V' + low + ' M' + (mid - 6) + ' ' + high + 'h12 M' + (mid - 6) + ' ' + low + 'h12';
      mark('path', {d, fill: 'none', class: 'ss-err'});
    });
    series(summary.map(s => s.avg), 'avg', 4.2, 'Trial 平均');
    return svg;
  }

  host.innerHTML = '<div class="ss-controls"><label>速度指標 <select class="ss-metric"></select></label></div>' +
    '<p class="report-note ss-method"></p><div class="ss-overview"></div>' +
    '<p class="report-note">全場合計先合併這隻果蠅各 trial 的有效時間，再從快到慢取指定比例。行走與轉向比例以刺激呈現期的有效追蹤秒數為分母。</p>' +
    '<div class="ss-inspect"><h4 class="ss-heading"></h4><div class="ss-layout"><figure class="ss-figure"></figure>' +
    '<div class="ss-details"></div></div></div>';
  const el = selector => host.querySelector(selector);
  const metricSelect = el('.ss-metric');
  Object.entries(metrics).forEach(([key, [label]]) => metricSelect.add(new Option(label, key)));
  let fly;

  function inspect() {
    const metric = metricSelect.value, [name, unit] = metrics[metric];
    const digits = unit === '°/s' ? 1 : 2;
    const session = data[fly], points = session.trials.map(t => t[metric]);
    const values = session.trials;
    el('.ss-heading').textContent = fly + ' · ' + labels[fly] + ' · ' + name;
    const figure = el('.ss-figure');
    const chart = drawChart(points, unit, fly, digits);
    const legend = window.FEFigureKey([
      {label:'同一 trial',color:'#adc5b9',marker:'circle',width:1.1},{label:'trial 等權平均',color:'#116559',marker:'circle',width:3.4},
      chart.querySelector('.ss-err')&&{label:'跨 trial ±1 SEM',shape:'sem',color:'#27544a'}]);
    figure.replaceChildren(chart, legend);
    const details = table(['Trial','有效追蹤（s）','行走（s）','行走比例','轉向比例','平均（' + unit + '）', ...columns.slice(1)]);
    values.forEach(t => row(details.body, [String(t.trial).padStart(2, '0'), num(t.times[0], 1), num(t.times[1], 1),
      pct(t.times[1], t.times[0]), pct(t.times[2], t.times[0]), ...t[metric].map(v => num(v,digits))]));
    const summary = columns.map((_, i) => stats(points.map(p => p[i])));
    const foot = element('p', '逐 trial 平均 ± SEM（' + unit + '）　' +
      summary.map((s,i) => columns[i] + ' ' + num(s.avg,digits) + ' ± ' + num(s.sem,digits)).join('；'), 'report-note');
    el('.ss-details').replaceChildren(details.view, foot);
  }
  function update() {
    const metric = metricSelect.value, [, unit, description] = metrics[metric];
    const digits = unit === '°/s' ? 1 : 2;
    el('.ss-method').textContent = description + '「最快 20%」取速度最高的 20% 時間，計算這些時間的平均速度。';
    const overview = table(['範圍','trial 數','行走比例','轉向比例','平均（' + unit + '）', ...columns.slice(1)]);
    const record = data[fly];
    const totals = [0, 1, 2].map(i => record.trials.reduce((sum,t) => sum + t.times[i], 0));
    row(overview.body, ['全場合計', record.trials.length, pct(totals[1],totals[0]), pct(totals[2],totals[0]),
                        ...record.pooled[metric].map(v => num(v,digits))]);
    el('.ss-overview').replaceChildren(overview.view);
    inspect();
  }
  metricSelect.addEventListener('change', update);
  window.selectSpeedSample = id => {
    if (!Object.hasOwn(data,id)) return;
    fly = id;
    update();
  };
})();
