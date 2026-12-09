(() => {
  'use strict';
  const stops = ['#294898', '#397dbb', '#69b2d3', '#b2dfdf', '#ffec99',
    '#fdb660', '#f27d47', '#d84535', '#a51f36'];
  const rgb = hex => [1,3,5].map(i => parseInt(hex.slice(i,i+2),16));
  const anchors = stops.map(rgb);
  // Include all nine anchors exactly and reuse the colours when drawing dense heatmaps.
  const ramp = Array.from({length:257}, (_, i) => {
    const position = i/32;
    const a = Math.min(anchors.length-2, Math.floor(position));
    const fraction = position-a;
    return '#' + anchors[a].map((channel,j) =>
      Math.round(channel + (anchors[a+1][j]-channel)*fraction).toString(16).padStart(2,'0')
    ).join('');
  });
  function sequential(t) {
    return ramp[Math.round(256*Math.max(0, Math.min(1,t)))];
  }
  function textOn(hex) {
    const [r,g,b] = rgb(hex).map(c => {
      const v = c/255;
      return v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4;
    });
    const light = .2126*r + .7152*g + .0722*b;
    return (light+.05)/.05 > 1.05/(light+.05) ? '#000000' : '#ffffff';
  }
  function percentLegend(caption) {
    const box = document.createElement('figure');
    box.className = 'fe-heat-key';
    const label = document.createElement('figcaption');
    label.textContent = caption;
    const scale = document.createElement('div');
    const bar = document.createElement('div');
    bar.className = 'fe-heat-ramp';
    bar.setAttribute('aria-hidden','true');
    bar.style.backgroundImage = 'linear-gradient(to right,' + stops.join(',') + ')';
    const ticks = document.createElement('div');
    ticks.className = 'fe-heat-ticks';
    for (const value of [0,25,50,75,100]) {
      const tick = document.createElement('span');
      tick.textContent = value + '%';
      ticks.append(tick);
    }
    scale.append(bar,ticks); box.append(label,scale);
    return box;
  }
  window.FEHeatColors = Object.freeze({sequential,textOn,percentLegend});
})();
