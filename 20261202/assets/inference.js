'use strict';
(function () {
  const result = FEInference;
  const byId = id => document.getElementById(id);
  const fixed = (n, d = 1) => Number(n).toFixed(d).replace('-', '−');
  const signed = (n, d = 1) => (n > 0 ? '+' : '') + fixed(n, d);
  const probability = n => n < .001 ? n.toPrecision(2) : fixed(n, n < .1 ? 4 : 3);
  const metrics = { mean: '平均', top50: '最快 50%', top20: '最快 20%' };
  function table(id, headings, rows) {
    const el = document.createElement('table');
    el.className = 'data-table';
    const head = el.createTHead().insertRow();
    for (const label of headings) {
      const th = document.createElement('th');
      th.scope = 'col'; th.textContent = label; head.append(th);
    }
    const body = el.createTBody();
    for (const values of rows) {
      const line = body.insertRow();
      for (const [index, value] of values.entries()) {
        const cell = document.createElement(index ? 'td' : 'th');
        if (!index) cell.scope = 'row';
        cell.textContent = value; line.append(cell);
      }
    }
    byId(id).replaceChildren(el);
  }
  function speedTable(id, rows, unit, suffix, digits) {
    table(id, ['速度指標', '新／舊隻數', '新 holder', '舊 holder', '平均差 [95% CI]（' + unit + '）', '原始 p', 'Holm 校正 p', '校正後判定'],
      rows.map(r => [metrics[r.metric], r.n_new + '／' + r.n_old,
        fixed(r['new_mean_' + suffix], digits), fixed(r['old_mean_' + suffix], digits),
        signed(r['delta_new_minus_old_' + suffix], digits) + ' [' + signed(r['ci95_low_' + suffix], digits) + ', ' + signed(r['ci95_high_' + suffix], digits) + ']',
        probability(r.raw_p), probability(r.holm_p), r.marker]));
  }
  function showHolderTest() {
    const condition = byId('hold-cond').value;
    const turningWindow = byId('turn-denominator').value;
    const current = result.holder.filter(r => r.condition === condition);
    const walk = current.filter(r => r.window === 'walk');
    const turn = current.filter(r => r.window === turningWindow);
    const comparable = walk[0].holm_p !== null;
    byId('speed-test-tables').hidden = !comparable;
    if (!comparable) {
      byId('test-summary').textContent = '光柵只有新 holder 的 ' + walk[0].n_new + ' 隻。行走與轉向速度都缺少舊組對照。';
      return;
    }
    const significant = rows => rows.filter(r => r.holm_p < .05).length + '/' + rows.length;
    byId('test-summary').textContent = '目前篩選下，行走速度有 ' + significant(walk) + ' 項、轉向速度有 ' + significant(turn) +
      ' 項達 Holm 校正後 p < 0.05。平均差為新 holder 減舊 holder。';
    byId('turn-test-heading').textContent = '轉向速度（' + (turningWindow === 'turn' ? '轉向段' : '全部有效時間') + '，°/s）';
    speedTable('walk-stat-table', walk, 'mm/s', 'mm_s', 2);
    speedTable('turn-stat-table', turn, '°/s', 'deg_s', 1);
  }
  const matchedConditions = {bright_fixed:'固定起始亮條', dark_fixed:'固定起始暗條', dark_random:'隨機起始暗條'};
  table('matched-activity-summary',
    ['正式單條', '隻數（新／舊）', '行走比例（新／舊）', '行走秒數／trial（新／舊）', '比例差 [95% CI]（百分點）', '原始 p', 'Holm 校正 p'],
    result.matchedWalking.map(r => [matchedConditions[r.condition], r.n_new + '／' + r.n_old,
      fixed(r.new_mean_pct) + '%／' + fixed(r.old_mean_pct) + '%', fixed(r.new_mean_s) + '／' + fixed(r.old_mean_s),
      signed(r.delta_new_minus_old_pp) + ' [' + signed(r.ci95_low_pp) + ', ' + signed(r.ci95_high_pp) + ']',
      probability(r.raw_p), probability(r.holm_p)]));
  function showWalkingTime() {
    const selector = byId('hold-cond');
    const condition = selector.value;
    const label = selector.selectedOptions[0].textContent;
    const seconds = result.walkingTime.find(row => row.condition === condition);
    const proportion = result.walkingProportion.find(row => row.condition === condition);
    const showPct = byId('walking-activity-unit').value === 'percent';
    const r = showPct ? proportion : seconds;
    const chartTitle = showPct ? '有效行走比例' : '每個 trial 的平均有效行走時間';
    const file = 'figures/holder/' + condition + (showPct ? '-walking-proportion.svg' : '-walking-time.svg');
    const figure = byId('figure-walking-time');
    figure.src = file;
    figure.alt = label + '，新舊 holder 每隻果蠅的' + chartTitle + '、組平均與誤差';
    byId('download-walking-time').href = file;
    byId('walking-activity-title').textContent = chartTitle;
    byId('duration-scope-label').textContent = label + ' · 行走比例與時間';
    const flies = result.walkingProportionInputs.filter(row => row.condition === condition);
    const rows = ['new','old'].map(g => {
      const trials = flies.filter(row => row.holder === g).reduce((n, row) => n + row.n_trials, 0);
      const meanSEM = (row, unit) => {
        const mean = row[g + '_mean_' + unit], sem = row[g + '_sem_' + unit];
        return Number.isFinite(mean) ? fixed(mean) + (Number.isFinite(sem) ? ' ± ' + fixed(sem) : '') : '—';
      };
      return [g === 'new' ? '新 holder' : '舊 holder', r['n_' + g], trials, meanSEM(proportion, 'pct'), meanSEM(seconds, 's')];
    });
    table('duration-summary', ['組別', '果蠅數', 'trial 數', '行走比例（% ± SEM）', '行走時間（秒 ± SEM）'], rows);
    const unit = showPct ? ' 個百分點' : ' 秒／trial';
    const suffix = showPct ? 'pp' : 's';
    byId('duration-test-result').textContent = r.raw_p === null
      ? '只有新 holder 有光柵資料，無法計算新舊組間差異。'
      : '新組減舊組 ' + signed(r['delta_new_minus_old_' + suffix]) + unit + '（95% CI ' +
        signed(r['ci95_low_' + suffix]) + ' 至 ' + signed(r['ci95_high_' + suffix]) + '）。原始 p = ' +
        probability(r.raw_p) + '，Holm 校正 p = ' + probability(r.holm_p) + '（' + r.marker + '）。';
    const context = {
      all: '舊組全為單條，新組另外包含 3 隻做 255 秒光柵的果蠅。比例可換算不同的觀察長度，兩組接受的刺激組成仍不同。',
      bars: '兩組刺激期皆為 60 秒。這裡合計亮條、暗條及亮條攝影。B01 有兩場共 20 個 trial，組平均只計一隻。',
      bright: '這裡包括新組兩場亮條攝影，以及舊組熄燈後只記錄 2 秒的場次。頁首另列正式固定亮條、熄燈後 20 秒的比較。',
      dark: '這裡合計固定與隨機起始兩種暗條。頁首可分別查看兩種起始規則下的組間差。',
      grid: '每隻有 3 個光柵 trial。每個 trial 的 255 秒包括靜態適應、靜止與光柵移動期。'
    };
    byId('duration-context').textContent = context[condition];
    byId('duration-show-bars').hidden = condition !== 'all' && condition !== 'grid';
  }
  byId('duration-show-bars').addEventListener('click', () => {
    const selector = byId('hold-cond');
    selector.value = 'bars';
    selector.dispatchEvent(new Event('change', {bubbles:true}));
    byId('duration-scope-label').focus();
  });
  byId('hold-cond').addEventListener('change', showWalkingTime);
  byId('walking-activity-unit').addEventListener('change', showWalkingTime);
  const { fixation, light, grating, group } = result.behavior;
  const dark = fixation.filter(r => r.kind === 'dark' || r.kind === 'random');
  const supported = dark.filter(r => r.supported);
  const best = [...grating].sort((a,b) => b.pct - a.pct)[0];
  const pass = grating.filter(r => r.pass80).length;
  const walking = grating.filter(r => r.activity === 'pass');
  const brightTest = group.find(row => row.outcome.startsWith('light_'));
  const gridTest = group.find(row => row.outcome.startsWith('grating_'));
  const highlight = supported.map(r => r.sample + ' ' + fixed(r.observed) + '%，打亂 ' + fixed(r.expected) +
    '%（' + signed(r.effect) + ' 個百分點），BH p = ' + fixed(r.adjusted_p, 3)).join('；');
  table('evidence-table', ['原本預期', '量化結果', '判讀'], [
    ['暗條停在前方的時間超過打亂對照', highlight || '各隻皆未達校正門檻',
      supported.length + '／' + dark.length + ' 隻暗條果蠅達標。屬單隻證據。'],
    ['亮條熄滅後，行走航向的集中度 R₁ 下降',
      light.map(r => r.sample + ' 全時段 ' + fixed(r.all_on, 2) + ' → ' + fixed(r.all_off, 2) +
        '，有效行走 ' + fixed(r.on, 2) + ' → ' + fixed(r.off, 2) + '（同一批 ' + r.n_pairs + ' 對）').join('。'),
      brightTest.positive_flies + '／' + brightTest.n_flies + ' 隻方向相符。兩隻等權，Holm p = ' + fixed(brightTest.holm_p,2) + '。'],
    ['光柵移動時，至少 80% 刺激段同向',
      grating.map(r => r.sample + ' ' + r.same + '/' + r.n + '（' + fixed(r.pct) + '%）').join('。'),
      pass + '／' + grating.length + ' 隻達標。活動達標者為 ' + walking.filter(r => r.pass80).length + '／' + walking.length +
      ' 隻。' + best.sample + ' 最接近門檻。'],
    ['扣除靜止基線後，果蠅往光柵方向轉',
      grating.map(r => r.sample + ' ' + signed(r.aligned) + '°/s').join('。'),
      gridTest.positive_flies + '／' + gridTest.n_flies + ' 隻為正。組平均 ' + signed(gridTest.mean_fly_effect) + '°/s，Holm p = ' + fixed(gridTest.holm_p,2) + '。']
  ]);
  table('front-evidence', ['樣本', '實測前方時間', '打亂平均', '差（百分點）', '原始 p', 'BH p'],
    fixation.map(r => [r.sample, fixed(r.observed)+'%', fixed(r.expected)+'%', signed(r.effect), probability(r.raw_p), probability(r.adjusted_p)]));
  table('paired-evidence', ['樣本', '可配對 trial', '全時段 ON > OFF', '有效行走 ON > OFF', '全時段 R₁ 差（ON − OFF）', '有效行走 R₁ 差（ON − OFF）'],
    light.map(r => [r.sample, r.n_pairs, r.all_positive + '／' + r.n_pairs, r.n_positive + '／' + r.n_pairs, signed(r.all_effect, 3), signed(r.effect, 3)]));
  ['hold-cond', 'turn-denominator'].forEach(id => byId(id).addEventListener('change', showHolderTest));
  showHolderTest();
  showWalkingTime();
})();

