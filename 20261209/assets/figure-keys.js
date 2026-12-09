/* Draw the same marks used in the plots, with real text labels beside them. */
(() => {
  'use strict';
  function mark(parent, tag, attributes) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    parent.append(node);
    return node;
  }

  function symbol(item) {
    const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    icon.setAttribute('class', 'figure-key-icon');
    icon.setAttribute('viewBox', '0 0 34 17');
    icon.setAttribute('width', '34');
    icon.setAttribute('height', '17');
    icon.setAttribute('aria-hidden', 'true');
    icon.setAttribute('focusable', 'false');
    const color = item.color || '#214d46';
    const stroke = {stroke: color, 'stroke-width': item.width ?? 1.6, fill: 'none'};
    if (item.dash) stroke['stroke-dasharray'] = item.dash;
    const shape = item.shape || 'line';
    if (shape === 'patch') {
      mark(icon, 'rect', {x:4,y:3,width:26,height:11,fill: item.fill || color,stroke:item.edge || '#97aaa1','stroke-width':0.8});
    } else if (shape === 'sem' || shape === 'sem-x') {
      const d = shape === 'sem' ? 'M17 2V15 M12 2H22 M12 15H22' : 'M4 8.5H30 M4 4.5V12.5 M30 4.5V12.5';
      mark(icon, 'path', {...stroke,d});
    } else if (shape === 'band') {
      mark(icon,'path',{d:'M2 8 Q10 2 17 4 T32 2 V10 Q25 13 17 11 T2 15Z',fill:color,opacity:.18});
      mark(icon,'path',{...stroke,d:'M2 11 Q10 6 17 7.5 T32 6'});
    } else if (shape === 'vector') {
      mark(icon,'path',{...stroke,d:'M4 14L28 3'});
      mark(icon,'circle',{cx:28,cy:3,r:2.3,fill:color});
    } else if (shape === 'line') {
      mark(icon,'line',{...stroke,x1:2,x2:32,y1:8.5,y2:8.5});
    }
    if (item.marker) {
      const point = {stroke:color,'stroke-width':1.45,fill:item.fill || color};
      if (item.marker === 'circle') mark(icon,'circle',{...point,cx:17,cy:8.5,r:item.radius??3.4});
      if (item.marker === 'square') mark(icon,'rect',{...point,x:13.8,y:5.3,width:6.4,height:6.4});
      if (item.marker === 'diamond') mark(icon,'path',{...point,d:'M17 4L21.5 8.5L17 13L12.5 8.5Z'});
    }
    return icon;
  }

  window.FEFigureKey = function(entries) {
    const key = document.createElement('div');
    key.className = 'figure-key';
    key.setAttribute('role', 'group');
    key.setAttribute('aria-label', '圖例');
    for (const entry of entries) {
      if (!entry) continue;
      const item = document.createElement('span');
      item.className = 'figure-key-item';
      item.append(symbol(entry), document.createTextNode(entry.label));
      key.append(item);
    }
    return key;
  };
})();
