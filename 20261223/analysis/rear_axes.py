"""Rotate the signed bearing axis of a rendered plate, preserving physical coordinates in tooltips.
Scalar angle distances, polar charts, speeds, time, and statistical inputs stay unchanged.
"""
import re

SVG=re.compile(r'<svg\b[^>]*>.*?</svg>',re.S)
TICK=re.compile(r'(<text x="([\d.]+)" y="([\d.]+)"[^>]*>)([−-]?[\d]+)(°?)(</text>)')

def move_x(raw):
    return format(44+((float(raw)-44+144)%288),'.7f').rstrip('0').rstrip('.')

def line(match):
    segments=re.findall(r'([ML])([\d.]+),([-\d.]+)',match[1])
    if not segments or 'H' in match[1] or 'V' in match[1]:return match[0]
    if not all(44<=float(x)<=332 for _,x,_ in segments):return match[0]
    # Paths are sampled at 5 or 20 degree bin centres. Join the original
    # last and first bins only if both have finite measurements.
    points=sorted((float(move_x(x)),y) for _,x,y in segments)
    step=4 if any(float(x)==46 for _,x,_ in segments) or len(segments)>18 else 16
    out=[]
    for j,(x,y) in enumerate(points):
        cmd='M' if not j or x-points[j-1][0]>step+0.1 else 'L'
        out.append(f'{cmd}{x:g},{y}')
    return '<path d="'+''.join(out)+'"'

def rotate(svg,uid):
    is_heat='class="matrix-plot"' in svg
    left=55 if is_heat else 44
    ticks=[t for t in TICK.finditer(svg) if float(t[2])==left and t[4] in ('−180','-180')]
    if not ticks:return svg
    y=ticks[0][3]
    group=[t for t in TICK.finditer(svg) if t[3]==y and float(t[2])>=left]
    assert [int(t[4].replace('−','-')) for t in group]==[-180,-90,0,90,180],(uid,group)
    for item,v in zip(group,('0','90','180','−90','0')):
        svg=svg.replace(item[0],item[1]+v+item[5]+item[6],1)
    if is_heat:
        # The renderer exports a rectangular grid of equal bearing bins.
        # Slide the two halves on the SVG canvas, with the same colour scale.
        def matrix(m):
            tag=m[0]
            x,y,w,h=[float(re.search(r'\b'+k+'="([\d.]+)"',tag)[1]) for k in ['x','y','width','height']]
            assert x==55 and w==278
            box=f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"/>'
            return ('<defs><clipPath id="'+uid+'">'+box+'</clipPath></defs><g clip-path="url(#'+uid+')">'+
                    ''.join(f'<g transform="translate({shift:g} 0)">{tag}</g>' for shift in (-w/2,w/2))+'</g>')
        svg,n=re.subn(r'<image\b[^>]+></image>',matrix,svg)
        assert n==1
    else:
        svg=re.sub(r'<path d="([^"]+)"',line,svg)
        svg=re.sub(r'(<circle cx=")([\d.]+)"',lambda m:m[1]+move_x(m[2])+'"',svg)
        svg=re.sub(r'(<text x=")([\d.]+)("[^>]*font-size="8"[^>]*>[^<>]+</text>)',lambda m:m[1]+move_x(m[2])+m[3],svg)
    return svg.replace(' role=', ' data-bearing-center="180" role=',1)

def recenter(html,uid):
    count=iter(range(1000))
    return SVG.sub(lambda m:rotate(m[0],uid+'-'+str(next(count))),html)
