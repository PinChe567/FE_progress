'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const phase = byId('light-trial-phase');
  const fly = byId('light-trial-fly');
  const sessions = FEData['landmark-data'].sessions.filter(s => s.group === 'light');
  const ns = 'http://www.w3.org/2000/svg';
  const allColor = '#355d82', walkColor = '#007767';
  const number = (v, digits) => Number.isFinite(v) ? v.toFixed(digits).replace('-', '−') : '—';
  const degrees = value => Number.isFinite(value) ? number(value, 1) + '°' : '—';
  const trialID = n => String(n).padStart(2, '0');

  for (const session of sessions) fly.add(new Option(sessionLabelFor(session), session.key));

  function readTrials(session, scope, stage) {
    return session.rows.map(trial => {
      const s = trial[scope][stage];
      const hasAll = scope === 'full' || trial.paired;
      const hasWalking = scope === 'full' ? s.walkS >= 5 : walkingPair(trial);
      const result = (eligible, r, angle, seconds) => ({
        r: eligible && Number.isFinite(r) ? r : null,
        angle: eligible && r > 1e-12 && Number.isFinite(angle) ? angle : null,
        seconds
      });
      return {trial: trial.trial, all: result(hasAll, s.R, s.angle, s.valid),
              walk: result(hasWalking, s.Rwalk, s.prefWalk, s.walkS)};
    });
  }

  function aggregate(rows, key) {
    let n = 0, radii = 0, x = 0, y = 0, timedX = 0, timedY = 0, seconds = 0;
    for (const row of rows) {
      const obs = row[key];
      if (obs.r === null || obs.seconds <= 0) continue;
      // Every observation here has a preferred angle unless its vector is effectively zero.
      const radians = (obs.angle ?? 0) * Math.PI / 180;
      const dx = obs.r * Math.cos(radians), dy = obs.r * Math.sin(radians);
      n++;
      radii += obs.r; x += dx; y += dy;
      timedX += obs.seconds * dx; timedY += obs.seconds * dy; seconds += obs.seconds;
    }
    return {n, mean: n ? radii / n : null, equal: n ? Math.hypot(x, y) / n : null,
            pooled: seconds ? Math.hypot(timedX, timedY) / seconds : null};
  }

  function tableRow(body, values) {
    const row = body.insertRow(), head = document.createElement('th');
    head.scope = 'row'; head.textContent = values[0]; row.append(head);
    for (const value of values.slice(1)) row.insertCell().textContent = value;
  }

  function svgNode(parent, name, attrs, value) {
    const el = document.createElementNS(ns, name);
    for (const [key, val] of Object.entries(attrs)) el.setAttribute(key, val);
    if (value !== undefined) el.textContent = value;
    parent.append(el);
    return el;
  }

  function drawTrials(parent, rows, metric, title) {
    const w = 460, h = 237, left = 45, right = 443, top = 32, bottom = 185;
    const svg = svgNode(parent, 'svg', {viewBox: '0 0 ' + w + ' ' + h, role: 'img', 'aria-label': title});
    svgNode(svg, 'title', {}, title);
    const text = (x,y,v,align='middle',size=12) =>
      svgNode(svg, 'text', {x,y,'text-anchor':align,'font-size':size,fill:'#334541'},v);
    text(left,18,title,'start',15).setAttribute('font-weight','650');
    const isR = metric === 'r';
    const y = val => bottom - (bottom-top) * (isR ? val : (val+180)/360);
    for (const tick of (isR ? [0,.25,.5,.75,1] : [-180,-90,0,90,180])) {
      const level = y(tick);
      svgNode(svg,'line',{x1:left,x2:right,y1:level,y2:level,stroke:'#d9e2df','stroke-width':1});
      text(left-6,level+4,isR ? String(tick) : tick+'°','end',11);
    }
    for (const [i,row] of rows.entries()) {
      const x = left + ((i+.5)/rows.length)*(right-left);
      text(x,bottom+20,trialID(row.trial));
      for (const [key,color,offset] of [['all',allColor,-4],['walk',walkColor,4]]) {
        const val = row[key][metric];
        if (val === null) continue;
        const cx = x+offset, cy = y(val), rad = 4.4;
        const marker = key === 'all'
          ? svgNode(svg,'circle',{cx,cy,r:rad,fill:'white',stroke:color,'stroke-width':1.8})
          : svgNode(svg,'path',{d:'M '+cx+' '+(cy-rad)+' l '+rad+' '+rad+' -'+rad+' '+rad+' -'+rad+' -'+rad+' z',fill:color});
        svgNode(marker,'title',{},'Trial '+trialID(row.trial)+' · '+(key==='walk'?'有效行走':'全時段')+' · '+(isR?number(val,3):degrees(val)));
      }
    }
    text((left+right)/2,227,'Trial');
  }

  function render() {
    const [scope,stage] = phase.value.split('-');
    const summary = byId('light-trial-summary').tBodies[0];
    summary.replaceChildren();
    for (const s of sessions) {
      const rows = readTrials(s,scope,stage);
      for (const [key,label] of [['all','全時段'],['walk','有效行走']]) {
        const v = aggregate(rows,key);
        tableRow(summary,[specimenId(s.date,s.sid),label,v.n+'/'+rows.length,
          number(v.mean,3),number(v.equal,3),number(v.pooled,3)]);
      }
    }
    const session = sessions.find(s => s.key === fly.value);
    if (!session) return;
    const rows = readTrials(session,scope,stage);
    const body = byId('light-trial-rows').tBodies[0];
    body.replaceChildren();
    for (const row of rows) {
      tableRow(body,[trialID(row.trial),number(row.all.r,3),number(row.walk.r,3),
        degrees(row.all.angle),degrees(row.walk.angle),number(row.all.seconds,2),number(row.walk.seconds,2)]);
    }
    const plot = byId('light-trial-plot');
    plot.replaceChildren();
    drawTrials(plot,rows,'r','每個 trial 的 R₁');
    drawTrials(plot,rows,'angle','每個 trial 的偏好角');
    const caption = byId('light-trial-caption');
    caption.replaceChildren(document.createTextNode(sessionLabelFor(session)+' · '+phase.selectedOptions[0].text+'　'));
    for (const [txt,color] of [['○ 全時段',allColor],['◆ 有效行走',walkColor]]) {
      const key = document.createElement('span'); key.style.color=color; key.textContent=txt;
      caption.append(key,document.createTextNode('　'));
    }
    byId('light-trial-eligibility').textContent = '偏好角 0° 為正前方，−180° 與 +180° 是同一方向。當單一 trial 的 R₁ 接近 0，方向向量很短，偏好角的估計也較不穩定。'+
      (stage==='off' ? '全暗期以原亮條的虛擬位置作參考。' : '')+
      (scope==='full' ? '整段的有效行走 R₁ 與偏好角要求該期累積行走至少 5 秒。'
        : '配對窗使用同一 trial 的亮條末 20 秒與全暗首 20 秒。全時段要求兩窗各有至少 18 秒有效追蹤，有效行走另要求兩窗各累積至少 3 秒行走。')+
      '未達門檻的數值以 — 顯示，圖上略去該點。';
  }

  const csv = [['sample','test','trial','window','phase','valid_s','walking_s',
    'R1_all','R1_walking','preferred_angle_deg_all','preferred_angle_deg_walking']];
  for (const s of sessions) {
    for (const scope of ['full','win']) {
      for (const stage of ['on','off']) {
        for (const r of readTrials(s,scope,stage)) {
          csv.push([specimenId(s.date,s.sid),s.test,r.trial,scope,stage,r.all.seconds,r.walk.seconds,
            r.all.r,r.walk.r,r.all.angle,r.walk.angle]);
        }
      }
    }
  }
  byId('light-trial-export').href = URL.createObjectURL(
    new Blob(['\ufeff'+csv.map(r=>r.join(',')).join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));
  phase.addEventListener('change',render);
  fly.addEventListener('change',render);
  render();
})();
