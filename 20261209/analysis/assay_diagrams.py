"""Labelled, to-scale LED patterns and analysis windows for the two assay chapters."""
from functools import lru_cache
from html import escape
from math import cos, radians, sin


INK = '#243b36'
MUTED = '#536b64'
TEAL = '#126f65'
ORANGE = '#a64b29'
LIGHT = '#d5ece0'
DARK = '#23322f'
RULE = '#80978f'
NAMES = {'grid':'移動光柵', 'light':'固定起始亮條', 'dark':'固定起始暗條', 'random':'隨機起始暗條'}
VIEW = '0 0 396 171'


def text(x, y, value, *, size=12, anchor='start', color=INK, bold=False):
    weight = ' font-weight="650"' if bold else ''
    return (f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size:g}"'
            f' fill="{color}"{weight}>{escape(value)}</text>')


def line(x1, y1, x2, y2, color=RULE, width=1):
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{color}" stroke-width="{width:g}"/>'


def box(x, y, w, h, fill, stroke='none'):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" stroke="{stroke}"/>'


def path(d, stroke, fill='none', width=1):
    return f'<path d="{d}" stroke="{stroke}" fill="{fill}" stroke-width="{width:g}" stroke-linejoin="round"/>'


def bracket(x1, x2, y, cap, color=RULE):
    return path(f'M{x1:g} {y+cap:g}V{y:g}H{x2:g}V{y+cap:g}', color)


def arrow(x1, x2, y, color):
    sign = 1 if x2>x1 else -1
    return (line(x1,y,x2,y,color,1.8)
            +path(f'M{x2-5*sign:g} {y-3:g}L{x2:g} {y:g}L{x2-5*sign:g} {y+3:g}',color,width=1.8))


def wedge(cx, cy, radius, degrees, color, fill):
    angle = radians(degrees)
    dx, dy = radius*sin(angle), radius*cos(angle)
    return path(f'M{cx:g} {cy:g}L{cx-dx:.2f} {cy-dy:.2f}A{radius:g} {radius:g} 0 0 1 {cx+dx:.2f} {cy-dy:.2f}Z',color,fill)


def display(kind):
    x, w, y, h = 30, 336, 49, 23
    col = lambda i: x + i*w/120
    centre = col(60)
    parts = [text(8,18,'LED 展開圖',size=14,bold=True),text(94,18,'270° 視野',color=MUTED),
             box(274,9,12,10,LIGHT,RULE),text(291,18,'亮'),box(325,9,12,10,DARK),text(342,18,'暗')]
    if kind == 'grid':
        bright = [(i,min(i+8,120)) for i in range(8,120,16)]
        bg, fg = DARK, LIGHT
        parts += [bracket(col(48),col(64),43,5),text(col(56),38,'週期 36°',anchor='middle')]
    else:
        start = 90 if kind=='random' else 56
        bright = [(start,start+8)]
        bg,fg = (DARK,LIGHT) if kind=='light' else (LIGHT,DARK)
        parts += [bracket(col(start),col(start+8),43,5),text(col(start+4),38,'條寬 18°',anchor='middle')]
    parts.append(box(x,y,w,h,bg))
    for lo,hi in bright:
        parts.append(box(col(lo),y,col(hi)-col(lo),h,fg))
    parts += [box(x,y,w,h,'none',RULE),path(f'M{centre} 73l-3.3 5.5h6.6Z','none',INK),
              text(x,89,'−135°',color=MUTED),text(centre,90,'0° 正前方',anchor='middle'),
              text(x+w,89,'+135°',anchor='end',color=MUTED)]
    if kind == 'grid':
        parts += [arrow(109,40,119,'#735497'),text(119,123,'左移',color='#735497'),
                  text(245,123,'右移',color=ORANGE),arrow(282,351,119,ORANGE),
                  text(centre,151,'每段只往一個方向移動，速率 6–36°/s',anchor='middle')]
    elif kind == 'light':
        # Illustrative vector, separate from all measured polar points.
        cx,cy,r = 72,135,25
        parts += [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{RULE}"/>',
                  line(cx,cy,cx,cy-r-4),path('M72 135L88 121',TEAL,width=2),
                  '<circle cx="88" cy="121" r="3" fill="#126f65"/>',
                  text(108,122,'行走向量示意',bold=True),text(108,143,'向量方向＝圓周平均角，長度＝R₁'),
                  text(108,161,'外圈 R₁ = 1。峰位另依停留秒數估計。',color=MUTED)]
    elif kind == 'dark':
        cx,cy=74,157
        parts += [wedge(cx,cy,48,30,'#91aa9e','#e3efe9'),wedge(cx,cy,45,10,TEAL,'#9ccbb9'),
                  path('M79 123H102L112 118',TEAL),text(120,122,'±10°　Bahl 的前方窗',color=TEAL),
                  path('M92 127L103 143H112',MUTED),text(120,148,'±30°　Groschner 的前方窗')]
    else:
        left,right=col(20),col(100)
        parts += [bracket(left,right,110,-6,TEAL),text(left,126,'−90°',anchor='middle'),
                  text(right,126,'+90°',anchor='middle'),text(centre,126,'每個 trial 只抽一次起點',anchor='middle',color=TEAL),
                  line(col(94),72,col(94),100,ORANGE),path(f'M{col(94)-3.3:g} 100h6.6l-3.3 5Z','none',ORANGE),
                  text(centre,151,'圖中暗條為 C04 trial 02 的起點（+78.3°）',anchor='middle')]
    return ''.join(parts)


def timing(kind):
    parts = [text(8,18,'刺激時序與分析窗',size=14,bold=True)]
    if kind == 'grid':
        parts += [text(387,18,'3 個 trial／隻',anchor='end',color=MUTED)]
        # Overview blocks encode sequence; the magnified 5+5 s pair below is linear in time.
        for x,w,t,fill,ink in [(10,52,'暗 3 s',DARK,'white'),(62,86,'靜止 15 s','#edf2ef',INK),
                               (148,164,'靜止＋移動 × 24',LIGHT,INK),(312,73,'暗 20 s',DARK,'white')]:
            parts += [box(x,32,w,22,fill,RULE),text(x+w/2,47,t,anchor='middle',size=11.5,color=ink)]
        parts += [text(11,76,'其中一組',bold=True),text(385,76,'0 秒為光柵起動',anchor='end',color=MUTED),
                  box(28,92,168,23,'#edf2ef',RULE),
                  box(196,92,168,23,LIGHT,RULE),text(96,108,'靜止 5 s',anchor='middle'),text(279,108,'移動 5 s',anchor='middle'),
                  text(28,131,'−5 s',anchor='middle'),text(196,131,'0',anchor='middle'),text(364,131,'5 s',anchor='middle'),
                  text(196,155,'分別計算這兩段的實測轉速',anchor='middle',color=TEAL)]
    else:
        parts += [text(387,18,'10 個 trial／隻',anchor='end',color=MUTED)]
        at = lambda t: 28+(3+t)*4.06
        parts += [text(8,44,'全暗 3 s',color=MUTED),line(34,47,at(-1.5),61),
                  path('M102 47A10 10 0 0 1 117 36M116 31L118 37L112 38',INK,width=1.5),
                  text(126,44,'果蠅右轉'),arrow(189,211,40,RULE),arrow(256,233,40,TEAL),
                  text(264,44,'條紋左移',color=TEAL),
                  box(at(-3),63,at(0)-at(-3),22,DARK,RULE),
                  box(at(0),63,at(60)-at(0),22,LIGHT,RULE),box(at(60),63,at(80)-at(60),22,DARK,RULE),
                  text(at(30),78,'閉迴路條紋呈現 60 s',anchor='middle'),
                  text(at(70),78,'全暗 20 s',anchor='middle',color='white')]
        for t in [0,20,40,60,80]:
            parts += [line(at(t),85,at(t),89),text(at(t),103,f'{t}',anchor='middle',color=MUTED)]
        if kind=='light':
            parts += [bracket(at(40)+1,at(60)-1,113,-4,TEAL),bracket(at(60)+1,at(80)-1,113,-4,ORANGE),
                      text(at(50),130,'ON 末 20 s',anchor='middle',color=TEAL),
                      text(at(70),130,'OFF 首 20 s',anchor='middle',color=ORANGE),
                      text(12,157,'等長窗比較 R₁；各窗前 10 秒選峰，後 10 秒看維持。')]
        else:
            parts += [bracket(at(0),at(20),113,-4,TEAL),text(at(10),130,'前 20 s 方位',anchor='middle',color=TEAL)]
            if kind=='random':
                parts += [bracket(at(40),at(60),113,-4,ORANGE),text(at(50),130,'末 20 s 偏角',anchor='middle',color=ORANGE)]
            parts += [bracket(at(0),at(60),140,-4),text(at(30),158,'全 60 s 實測與同起點打亂',anchor='middle')]
    return ''.join(parts)


@lru_cache(maxsize=1)
def definitions():
    symbols = []
    for kind in NAMES:
        for name,content in [('display',display(kind)),('timing',timing(kind))]:
            symbols.append(f'<symbol id="stim-{kind}-{name}" viewBox="{VIEW}">{content}</symbol>')
    return '<svg class="stimulus-defs" width="0" height="0" aria-hidden="true"><defs>'+''.join(symbols)+'</defs></svg>'


def stimulus_guide(kind):
    label = NAMES[kind]
    panes = []
    for name,title in [('display','刺激外觀與方位'),('timing','刺激時序與取樣窗')]:
        alt = f'{label}的{title}'
        panes.append(f'<svg viewBox="{VIEW}" role="img" aria-label="{alt}"><title>{alt}</title>'
                     f'<use href="#stim-{kind}-{name}"/></svg>')
    return f'<figure class="stimulus-guide" aria-label="{label}實驗示意">'+''.join(panes)+'</figure>'
