"""Single-target deviation plot and within-group repeatability checks."""
from itertools import combinations
from statistics import mean
import numpy as np
from trial_stability import label,stroke
from dark_fixation import COL,signed,ZONE,angle_tick,rotate_hist
from sector_stats import holm

def exact(x,y):
    # The held-out response of early-positive flies vs all remaining flies.
    take=x>0
    if take.all() or not take.any():return None,None
    def gap(mask):return float(y[mask].mean()-y[~mask].mean())
    obs=gap(take)
    vals=[gap(np.isin(np.arange(len(take)),a)) for a in combinations(range(len(take)),int(take.sum()))]
    return obs,mean(int(abs(v)>=abs(obs)-1e-10) for v in vals)

def chart(name,ids,values,m,limit):
    x=lambda i:43+(i+.5)*375/len(ids)
    y=lambda v:104-v*76/limit
    color=COL[name]
    out=[f'<svg class="df-plot" viewBox="0 0 430 218" role="img" aria-label="{ZONE[name]} 實測減打亂，單位百分點">',
         label(3,13,'百分點','start',size=12),label(419,13,'平均 '+signed(m),'end',color,14,650)]
    for z in (-limit,-limit/2,0,limit/2,limit):
        out += [label(35,y(z)+4,str(int(z)).replace('-','−'),'end',size=12),
                stroke(41,y(z),419,y(z),'#8c938b' if z==0 else '#dde5e3',1.25 if z==0 else .8,
                       'stroke-dasharray="4 3"' if z==0 else '')]
    out.append(stroke(41,y(m),419,y(m),color,2.2))
    for i,(k,v) in enumerate(zip(ids,values)):
        u=x(i)
        out.extend([label(u,201,k,size=12,weight=550),f'<g><title>{k}　{signed(v)} 百分點</title>',
                    stroke(u,y(0),u,y(v),color,1.6,'opacity=".46"'),
                    f'<circle cx="{u}" cy="{y(v)}" r="5.3" fill="{color}" stroke="white" stroke-width="1.3"/></g>'])
    return ''.join(out)+'</svg>'

def checks(summary):
    valid=[]
    for g in summary.values():
        x=np.array([r['train'] for r in g['rows'].values()])
        y=np.array([r['test'] for r in g['rows'].values()])
        g['gap'],g['rep']=exact(x,y)
        if g['rep'] is not None:valid.append(g)
    if valid:
        for g,v in zip(valid,holm([g['rep'] for g in valid])):g['rep_adj']=v

def profile(g):
    name=g['zone']
    ids=[i for i,r in g['rows'].items() if r['train']>0]
    if not ids:return '<p>本組前五次均未高於打亂對照。</p>'
    group=np.mean([t['hist'] for k in ids for t in g['trials'][k][5:]],axis=0)
    group=rotate_hist(group,name)
    ymax=20
    assert max(group)<=ymax
    chunks=[]
    color=COL[name]
    peak=int(np.argmax(group))
    chunks.append(f'<h6>前五次高於對照者的後五次分布 · N = {len(ids)}　峰值 {angle_tick(peak*10-180,name)} ({group[peak]:.2f}%)</h6>')
    chunks.append('<svg class="df-plot" viewBox="0 0 486 197" role="group" aria-label="前五次高於對照者的後五次角度分布">')
    def x(v):return 34+(v+180)*428/360
    def y(v):return 163-140*v/ymax
    for l,r,c in ([(-30,30,'#e0f1ea')] if name=='front' else [(-45,45,'#faece3')]):
        chunks.append(f'<rect x="{x(l)}" y="23" width="{x(r)-x(l)}" height="140" fill="{c}"/>')
    chunks.append(label(2,13,'佔時 (%)','start'))
    for v in np.linspace(0,ymax,6):
        chunks.extend([stroke(x(-180),y(v),x(180),y(v)),label(26,y(v)+4,f'{v:g}','end')])
    for v in range(-180,181,45):
        chunks.append(label(x(v),183,angle_tick(v,name)))
    pts=[(x(v),y(w)) for v,w in zip(range(-180,181,10),np.r_[group,group[0]])]
    chunks.append('<polyline fill="none" stroke="'+color+'" stroke-width="2.5" stroke-linejoin="round" points="'+' '.join(f'{u:.2f},{v:.2f}' for u,v in pts)+'"/>')
    for i,(u,v) in enumerate(pts):
        r=4.6 if i%36==peak else 2.6
        chunks.append(f'<circle cx="{u}" cy="{v}" r="{r}" fill="{color}" stroke="white" stroke-width=".8"><title>{angle_tick(i*10-180,name)}　{group[i%36]:.2f}%</title></circle>')
    chunks.append('</svg>')
    return ''.join(chunks)
