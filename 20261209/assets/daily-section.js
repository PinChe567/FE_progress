(() => {
  'use strict';
  const root = document.getElementById('daily');
  if (!root) return;
  const tabs = [...root.querySelectorAll('.assay-tabs [role="tab"]')];
  const panels = [...root.querySelectorAll('.daily-assay')];
  const workbench = root.querySelector('#daily-workbench');
  const grid = root.querySelector('#new-grid');
  const bars = root.querySelector('#new-bars');
  const speed = root.querySelector('#daily-speed');
  const records = new Map();
  let current;

  for (const picker of root.querySelectorAll('[data-daily-test]')) {
    const key = picker.dataset.dailyTest;
    for (const option of picker.options) records.set(option.value, key);
    picker.addEventListener('change', () => {
      show(key, picker.value);
      const hash = '#daily-' + key + '-' + picker.value;
      if (location.hash !== hash) history.replaceState(null, '', hash);
    });
  }

  function show(key, id, mode) {
    const panel = document.getElementById('daily-' + key);
    const picker = panel.querySelector('[data-daily-test]');
    if (records.get(id) === key) picker.value = id;
    const sample = picker.value;
    for (const tab of tabs) {
      const active = tab.getAttribute('aria-controls') === panel.id;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
    }
    for (const item of panels) item.hidden = item !== panel;
    for (const summary of panel.querySelectorAll('[data-daily-summary]')) {
      summary.hidden = summary.dataset.dailySummary !== sample;
      const figures=summary.querySelector('.assay-figures');
      if (!summary.hidden && !figures.dataset.activeChart) window.drawAssayFigures(figures,key,[sample],true);
    }
    if (workbench.parentElement !== panel) panel.append(workbench);
    grid.hidden = key !== 'grid';
    bars.hidden = key === 'grid';
    if (sample !== current || mode) {
      if (key === 'grid') window.selectGridSample(sample);
      else window.selectBarSample(sample, mode);
      window.selectSpeedSample(sample);
      current = sample;
    }
  }

  function route(initial) {
    const fragment = location.hash.slice(1);
    const params = new URLSearchParams(location.search);
    const canonical = /^daily-(grid|light|dark|random)(?:-([A-Z]\d+))?$/.exec(fragment);
    let key, sample;
    if (canonical) {
      key = canonical[1];
      sample = canonical[2] || params.get(key === 'grid' ? 'grid' : 'sample');
    } else if (['new','dec02'].includes(fragment)) {
      if (!current) show('grid');
      root.scrollIntoView({block:'start'});
      return;
    } else if (['grid','new-grid'].includes(fragment)) {
      key = 'grid'; sample = params.get('grid');
    } else if (['bars','new-bars','heatmap'].includes(fragment)) {
      sample = params.get('sample'); key = records.get(sample) || 'light';
    } else if (/^(notebook-|published-daily-)[A-Z]\d+$/.test(fragment)) {
      sample=fragment.split('-').at(-1);key=records.get(sample);
    } else if (records.has(fragment)) {
      sample = fragment; key = records.get(sample);
    } else if (fragment === 'speeds') {
      sample = params.get('sample') || params.get('grid') || current;
      key = records.get(sample) || 'grid';
    } else {
      if (!current) show('grid');
      return;
    }
    show(key, sample, fragment === 'heatmap' && key !== 'grid' ? 'heat' : undefined);
    if (fragment === 'speeds') {
      speed.open = true;
      speed.scrollIntoView({block:'start'});
    } else if (initial || !canonical || canonical[2]) {
      document.getElementById('tab-daily-' + key).closest('.assay-tabs').scrollIntoView({block:'nearest'});
    }
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => show(tab.getAttribute('aria-controls').slice(6)));
    tab.addEventListener('keydown', event => {
      const position = {ArrowLeft:i-1, ArrowRight:i+1, Home:0, End:tabs.length-1}[event.key];
      if (position === undefined) return;
      event.preventDefault();
      const next = tabs[(position+tabs.length) % tabs.length];
      next.focus({preventScroll:true});
      next.click();
    });
  });
  window.addEventListener('hashchange', () => route(false));
  route(true);
})();
