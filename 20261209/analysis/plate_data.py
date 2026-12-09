"""Quantitative panels of Figure 1. Axis positions are millimetres at print size."""
import csv
import json
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm


INK = '#262c2b'
TEAL = '#126e69'
GREY = '#859590'
RUST = '#ab4c2f'
INDIVIDUAL = '#b7c8c2'


def oi_colormap():
    cmap=LinearSegmentedColormap.from_list('turn',['#245797','#fff6db','#ad301e'])
    cmap.set_bad('#d9dee0')
    return cmap


def oi_heatmap_flies(rows):
    return [row for row in rows if row['sample'] != 'B07']


def oi_scale(rows):
    values=[t['oi'] for row in rows for t in row['trials'] if t['oi'] is not None and np.isfinite(t['oi'])]
    if not values:
        return Normalize(), []
    lo,hi=min(values),max(values)
    if lo==hi:
        return Normalize(lo,hi), [lo]
    if lo<0<hi:
        return TwoSlopeNorm(vcenter=0,vmin=lo,vmax=hi), [lo,0,hi]
    return Normalize(lo,hi), [lo,lo+(hi-lo)/2,hi]


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def plot_axis(fig, rect, x, y, w, h, heading, ylabel=''):
    ax = fig.add_axes(rect(x,y,w,h))
    ax.set_title(heading,fontsize=5.9,pad=3.5,loc='left',color=INK)
    ax.spines[['top','right']].set_visible(False)
    ax.tick_params(labelsize=5.6,pad=1.6,length=1.9,width=.45)
    ax.set_ylabel(ylabel,fontsize=5.6,labelpad=1.3)
    return ax


def yzero(ax):
    ax.axhline(0,color='#8e9893',lw=.5,ls=(0,(2,2)),zorder=0)


def pairs(ax, flyrows, first, second, labels, offset=0):
    for row in flyrows:
        y=[row[first],row[second]]
        if any(v is None for v in y):
            continue
        c=TEAL if row['activity_pass'] else GREY
        ax.plot([offset,offset+1],y,color=c,alpha=.65,lw=.65,zorder=2)
        ax.scatter([offset,offset+1],y,facecolors=c if row['activity_pass'] else 'white',
                   edgecolors=c,s=10,linewidths=.65,zorder=3)
    ax.set_xlim(offset-.30,offset+1.30)
    ax.set_xticks([offset,offset+1],labels)


def density(ax, rows):
    x = np.arange(-175,180,10)
    ax.axvspan(-30,30,color='#d7e9e3',lw=0,zorder=0)
    yy = np.array([r['density'] for r in rows])
    for y in yy:
        ax.plot(x,y,color=INDIVIDUAL,lw=.68)
    ax.plot(x,yy.mean(axis=0),color=TEAL,lw=1.2)
    ax.axhline(100/36,color=GREY,lw=.55,ls=':')
    ax.set(xlim=(-180,180),ylim=(0,None))
    ax.set_xticks([-180,0,180],['−180','0','180'])
    ax.set_xlabel('Bar bearing (°)',fontsize=5.6,labelpad=1.5)


def light_peak_rows(data_dir, flies):
    asset=Path(data_dir).parent/'assets/assay-readouts.js'
    records=json.loads(asset.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))['flies']
    result=[]
    for f in flies:
        trials=[t['preference'] for t in records[f['sample']]]
        paired=[t for t in trials if t['transfer'] is not None]
        held=[t for t in trials if t['cvOn'] is not None and t['cvOff'] is not None]
        def average(trials,key,metric):
            return float(np.mean([t[key][metric] for t in trials])) if trials else None
        result.append(dict(sample=f['sample'],activity_pass=f['activity_pass'],n=len(trials),paired=len(paired),
                           n_cv=len(held),on=average(held,'cvOn','score'),off=average(held,'cvOff','score'),
                           on_near=average(paired,'on','near'),off_near=average(paired,'off','near'),
                           transferred=average(paired,'transfer','near'),drift=average(paired,'transfer','drift')))
    return result


def draw_behavior(fig,rect,data_dir):
    data_dir=Path(data_dir)
    b=read(data_dir/'fig1_behavior.json')
    m=read(data_dir/'fig1_motor.json')
    audit=read(data_dir/'literature_audit.json')['flies']
    groups={k:[r for r in audit if r['condition']==k] for k in ('grid','light','dark','random')}
    asset=data_dir.parent/'assets/cohort-grid-data.js'
    signal=json.loads(asset.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
    with (data_dir/'fig1_inverted.csv').open(encoding='utf-8-sig',newline='') as file:
        posture=[r for r in csv.DictReader(file) if r['matched_27']=='1']

    # c. Actual individual medians and independently counted motor events.
    ax=plot_axis(fig,rect,10,82,15,23,'Walk bouts','Longest bout (s)')
    bout=[x['primary']['longest_walk_s'] for x in m['flies'] if x['primary']['longest_walk_s'] is not None]
    rng=np.random.default_rng(47)
    ax.scatter(rng.uniform(-.19,.19,len(bout)),bout,facecolor='#a1bab0',edgecolor=TEAL,lw=.35,s=7)
    ax.hlines(np.median(bout),-.28,.28,color=INK,lw=1.4)
    ax.set(xlim=(-.4,.4),ylim=(0,None))
    ax.set_xticks([0],[f'n = {len(bout)}'])
    ax=plot_axis(fig,rect,37,82,16,23,'Both turns','Flies')
    total=m['summary']['primary']['n_flies']
    counts=m['summary']['primary']['any_bidirectional_by_excursion_deg']
    ax.bar([0,1],[counts['10'],counts['20']],width=.57,color=['#a1bab0',TEAL])
    ax.set(ylim=(0,total+3),yticks=[0,10,20])
    ax.set_xticks([0,1],['10°','20°'])
    for i,k in enumerate(('10','20')):
        ax.text(i,counts[k]+.38,str(counts[k]),ha='center',fontsize=5.6)

    # d. Alignment to stimulus onset; raw temporal-frequency tuning; trial-level OI.
    ax=plot_axis(fig,rect,66,82,33,23,'Onset-aligned yaw','Yaw (°/s)')
    curves=np.array([r['trace'] for r in signal])
    t=-5+(np.arange(curves.shape[1])+.5)*.25
    ax.axvspan(0,5,color='#dfebe6',lw=0)
    for trace in curves: ax.plot(t,trace,color=INDIVIDUAL,lw=.45)
    ax.plot(t,curves.mean(axis=0),color=TEAL,lw=1.05)
    yzero(ax)
    ax.set(xlim=(-5,5),xticks=[-5,0,5],xlabel='Motion onset (s)')
    ax.xaxis.label.set_size(5.6); ax.xaxis.labelpad=1.3
    ax=plot_axis(fig,rect,112,82,33,23,'Frequency tuning','Yaw (°/s)')
    hz=np.array(b['grating']['speed_deg_s'])/36.
    curves=np.array([r['aligned_raw'] for r in b['grating']['flies']])
    for curve in curves: ax.plot(hz,curve,color=INDIVIDUAL,lw=.55)
    ax.errorbar(hz,curves.mean(axis=0),yerr=curves.std(axis=0,ddof=1)/np.sqrt(len(curves)),
                color=TEAL,lw=1,marker='o',ms=2.5,capsize=1.25)
    yzero(ax);ax.set_xticks([hz[0],hz[2],hz[-1]],['0.17','0.5','1'])
    ax.set_xlabel('Temporal frequency (Hz)',fontsize=5.6,labelpad=1.3)
    rows=oi_heatmap_flies(groups['grid'])
    ax=plot_axis(fig,rect,156.5,82,14,23,f'Trial OI · n = {len(rows)}')
    oi=np.asarray([[t['oi'] for t in r['trials']] for r in rows],dtype=float)
    cmap=oi_colormap()
    norm,ticks=oi_scale(rows)
    im=ax.imshow(oi,cmap=cmap,norm=norm,aspect='auto',interpolation='nearest')
    ax.set(yticks=np.arange(len(rows)),yticklabels=[r['sample'] for r in rows],xticks=[0,1,2],xticklabels=['1','2','3'])
    ax.tick_params(labelsize=5.0,length=0,pad=1.3)
    ax.set_xlabel('Trial',fontsize=5.6,labelpad=1.4)
    key_ax=fig.add_axes(rect(173.1,82,1.4,23))
    if len(ticks)>1:
        cb=fig.colorbar(im,cax=key_ax)
        cb.set_ticks(ticks,labels=[f'{v:.3f}'.replace('-','−') for v in ticks])
        cb.ax.tick_params(labelsize=4.5,length=1.2,pad=.7)
    else:
        key_ax.set_facecolor(cmap(norm(ticks[0])) if ticks else '#d9dee0')
        key_ax.set_xticks([])
        key_ax.set_yticks([.5],labels=[f'{ticks[0]:.3f}' if ticks else 'n/a'])
        key_ax.yaxis.tick_right()
        key_ax.tick_params(labelsize=4.5,length=0,pad=.7)
    ax.text(.5,-.27,'B07 omitted',transform=ax.transAxes,ha='center',va='top',fontsize=4.7,color=INK)

    # e. Each polar point is an observed 60-s trial. Other e panels summarize flies.
    ax=fig.add_axes(rect(7,127,22,22),projection='polar')
    ax.set_theta_zero_location('N');ax.set_theta_direction(-1)
    ax.set_thetagrids([0,90,180,270],['0°','90°','180°','−90°'])
    ax.set_yticks([.5,1]);ax.set_yticklabels(['',''])
    ax.tick_params(labelsize=4.7,pad=-2.0);ax.grid(color='#c9d3cf',lw=.4)
    ax.set_ylim(0,1.04)
    colors=['#235c83','#bd6136','#478671','#8c6192','#845d31','#aa4260']
    for i,f in enumerate(groups['light']):
        c=colors[i%len(colors)]
        ts=[t for t in f['trials'] if t['green_angle'] is not None]
        ax.scatter(np.radians([t['green_angle'] for t in ts]),[t['green_r'] for t in ts],
                   s=7,facecolors=c if f['activity_pass'] else 'white',edgecolors=c,lw=.5,alpha=.87,zorder=3)
        key=fig.add_axes(rect(2.0+(i%6)*6.05,153.9+(i//6)*3.6,6.8,3.6))
        key.set(xlim=(0,6.8),ylim=(0,3.6));key.axis('off')
        key.plot(.8,1.85,marker='o',ms=2.8,mfc=c if f['activity_pass'] else 'white',mec=c,mew=.65)
        key.text(1.85,1.85,f['sample'],color=INK,fontsize=4.8,ha='left',va='center')
    ax.set_title('Trial bearings · 60 s',fontsize=5.9,y=1.10,pad=1.2)
    kept=[f for f in light_peak_rows(data_dir,groups['light']) if f['n_cv']]
    ax=plot_axis(fig,rect,41,126.5,20,23,f'Peak stability · n = {len(kept)}','Held-out cosine')
    pairs(ax,kept,'on','off',['On','Off'])
    yzero(ax)
    ax.set(ylim=(-1.03,1.03),yticks=[-1,0,1])
    ax=plot_axis(fig,rect,74,126.5,32,23,'20-s paired windows','Heading R₁')
    bright=b['light']['flies']
    pairs(ax,bright,'all_on_r','all_off_r',['On','Off'])
    pairs(ax,bright,'on_r','off_r',['On','Off'],offset=2.6)
    ax.set(ylim=(0,1.03),yticks=[0,.5,1],xlim=(-.4,4),xticks=[0,1,2.6,3.6],xticklabels=['On','Off','On','Off'])
    for x,title in [(.5,'All'),(3.1,'Walk')]:
        ax.text(x,-.31,title,ha='center',fontsize=5.5,transform=ax.get_xaxis_transform())

    # f and g. Angular distributions, start-conditioned null and angular error.
    for kind,y in [('dark',126.5),('random',170.5)]:
        rows=groups[kind]
        if kind=='dark': x1,w1,x2,w2=123,25,160,18
        else: x1,w1,x2,w2=10,33,56,21
        ax=plot_axis(fig,rect,x1,y,w1,23,'First 20 s','Time / 10° (%)')
        density(ax,rows)
        ax=plot_axis(fig,rect,x2,y,w2,23,'Full 60 s','At front (%)')
        pairs(ax,rows,'shuffle','front',['Null','Obs.'])
        ax.set_ylim(0,100 if kind=='dark' else 40)
    ax=plot_axis(fig,rect,90,170.5,17,23,'Convergence','|Bearing| (°)')
    pairs(ax,groups['random'],'start','late_angle',['Start','Late'])
    ax.set_ylim(0,120);ax.set_yticks([0,60,120])

    # h. Historical animals, never paired between postures.
    ax=plot_axis(fig,rect,123,170.5,22,23,'27° dual bars','Walking time (%)')
    for i,post in enumerate(('upright','inverted')):
        rows=[r for r in posture if r['posture']==post]
        offsets=np.linspace(-.08,.08,len(rows))
        c=INK if i==0 else RUST
        ax.scatter(i+offsets,[float(r['median_walking_pct']) for r in rows],s=13,c=c,marker='^' if i else 'o')
    ax.set(xlim=(-.35,1.35),ylim=(0,103),yticks=[0,50,100],xticks=[0,1],xticklabels=['Up','Inv.'])
    ax=plot_axis(fig,rect,160,170.5,18,23,'Axis strength','Axial R₂')
    for r in posture:
        inv=r['posture']=='inverted'; c=RUST if inv else INK
        x=np.array([0,1])+(.045 if inv else -.045)
        y=[float(r['mean_R2_all']),float(r['mean_R2_walking'])]
        ax.plot(x,y,c=c,lw=.65)
        ax.scatter(x,y,c=c,s=10,marker='^' if inv else 'o')
    ax.set(xlim=(-.28,1.28),ylim=(0,1.03),yticks=[0,.5,1],xticks=[0,1],xticklabels=['All','Walk'])

