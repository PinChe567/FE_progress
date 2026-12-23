"""Uncensored per-frame inputs for the comparison heatmaps. Temporary cache only."""
from report_paths import bar_folder
from weekly_inputs import CACHE,TESTS,ROOT,bar_angle,notebook_one as nb,traj,pack
from quality import roster
from concurrent.futures import ProcessPoolExecutor
from light_preference import relative,peak_bearing,angle_bin
from tempfile import TemporaryDirectory
import numpy as np
import json
import pandas as pd

def raw_frames(meta):
    name,day,test,kind=meta
    dest=CACHE/(name+'_scales.npz')
    if dest.exists():return
    folder=bar_folder(day,test)
    paths=sorted(folder.glob(day+'_trial_??.csv'))
    assert len(paths)==10
    store={}
    if kind!='light':
        for num,ph in enumerate(('on','off'),1):
            items,_=nb.definitions()['load_trials'](folder,num)
            assert len(items)==10
            data=pd.concat([row['data'] for row in items],ignore_index=True)
            store['book_'+ph]=data[['dt',*nb.AXES,*nb.METRICS]].to_numpy().T
    if name in TESTS:
        with TemporaryDirectory(dir=CACHE) as tmp:
            for num,ph in enumerate(('on','off'),1):
                legacy=bar_angle.legacy(folder,num,[p.stem[-2:] for p in paths],tmp)
                store['bin10_'+ph]=legacy[['delta_time_s','azimuth_deg',*bar_angle.METRICS]].to_numpy().T
    phases={'on':[],'off':[]}
    for p in paths:
        raw=traj.load(p)
        off=float(raw.time_s[raw.state==2].iloc[0])
        for num,ph in enumerate(('on','off'),1):
            q=traj.state(raw,num,False,traj.origin_deg(folder))
            start=off-20 if num==1 else off
            dw=traj.clip_weights(q['t'],q['dt'],start,start+20)
            if kind=='light':
                take=dw>0
                peak=peak_bearing(q['bar'],dw)
                bins=angle_bin(relative(q['bar'],peak))
                phases[ph].append(np.array([dw[take]/dw.sum(),bins[take],q['speed'][take],np.full(take.sum(),peak)]))
            else:
                phases[ph].append(np.array([q['dt'],dw,traj.wrap(q['bar']),traj.wrap(q['hs']),q['speed']]))
    for ph,rows in phases.items():
        store['raw_'+ph]=np.concatenate(rows,axis=1)
    tmp=dest.with_suffix('.writing.npz')
    np.savez(tmp,**store)
    tmp.replace(dest)
    print('Frame scales',name,flush=True)

def prepare(members):
    CACHE.mkdir(exist_ok=True)
    jobs=[row for row in roster() if row[0] in members and row[-1]!='grid']
    todo=[r for r in jobs if not (CACHE/(r[0]+'_scales.npz')).exists()]
    if todo:
        with ProcessPoolExecutor(max_workers=4) as pool:
            list(pool.map(raw_frames,todo))

if __name__=='__main__':
    prepare({r[0] for r in roster() if r[0] not in ('B02','D01')})


def axis(values,steps):
    # Never discard the tail. If 99% would occupy <1/8 of the plot,
    # space bins uniformly in log(1 + speed / scale) and label original units.
    lo=0
    data=np.concatenate([v[np.isfinite(v)] for v in values])
    assert data.min()>=0
    hi=float(data.max())
    assert hi>0
    q=float(np.quantile(data,.99))
    scale=q/10 if 0<q<hi/8 else 0.
    def at(frac):
        return scale*np.expm1(np.log1p(hi/scale)*frac) if scale else hi*frac
    edges=at(np.linspace(0,1,steps+1))
    edges[0]=0.;edges[-1]=hi
    ticks=[[float(i),format(at(i),'.4g').replace('e+0','e')] for i in np.linspace(0,1,5)]
    return edges,dict(upper=hi,scale=scale,ticks=ticks,p99=q)

def mass(x,v,w,xe,ye):
    valid=np.isfinite(x)&np.isfinite(v)&(w>0)
    z=np.histogram2d(x[valid],v[valid],bins=(xe,ye),weights=w[valid])[0]
    assert np.isclose(z.sum(),w[valid].sum()),(z.sum(),w[valid].sum(),np.nanmax(v),ye[-1])
    return z.ravel()
def compact(z):
    return np.round(z,9).tolist()

def generate(names):
    rows={}
    for name in names:
        with np.load(CACHE/(name+'_scales.npz')) as data:
            rows[name]={k:data[k] for k in data.files}
    def paired(key):
        return [d[key+'_'+ph] for ph in ['on','off'] for d in rows.values()]
    output={}
    groups={}
    def add(key,values,mode='full'):
        groups[key]=np.asarray(values)
        output[key]=[compact(x.mean(axis=0)) for x in groups[key]]
    dark='book_on' in rows[names[0]]
    if not dark:
        # Each trial was normalised to one before concatenation.
        frames=paired('raw')
        edges,output['lightAxis']=axis([f[2] for f in frames],40)
        hist=[]; slow=[]
        for ph in ['on','off','transfer']:
            sums=[];fraction=[]
            for d in rows.values():
                w,x,v,p=d['raw_'+('off' if ph=='transfer' else ph)]
                if ph=='transfer':
                    peaks=d['raw_on'][3]
                    # A trial boundary can have the same peak on both sides.
                    trial=np.rint(np.cumsum(w)-.5*w-.5).astype(int).clip(0,9)
                    stamps=np.searchsorted(np.cumsum(d['raw_on'][0]),np.arange(10)+.5)
                    x=(x+(p-peaks[stamps[trial]])/10)%36
                assert np.isclose(w.sum(),10)
                sums.append(mass(x,v,w,np.arange(37)-.5,edges)*10)
                fraction.append(10*w[v<1].sum())
            hist.append(sums);slow.append(fraction)
        add('light',hist)
        output['slow']=np.mean(slow,axis=1).tolist()
        groups['slow']=np.array(slow)
        return output,groups
    phases=('on','off')
    daily=len(names)==1
    split={}
    if daily:
        states=json.loads((CACHE/(names[0]+'_states.json')).read_text('utf8'))
        for ph in phases:
            times=[s['valid_s'] for r in states for s in r['states'] if s['window']=='full' and s['state']==ph]
            for key in ['book_'+ph,'raw_'+ph]:
                f=rows[names[0]][key]
                ends=np.cumsum(times)
                ix=np.searchsorted(f[0].cumsum(),ends[:-1]-1e-7)+1
                split[key]=np.split(f,ix,axis=1)
                np.testing.assert_allclose([z[0].sum() for z in split[key]],times,atol=1e-7)
    # Notebook panel: common bin edges across all flies, coordinates, and phases.
    for j,metric in enumerate(nb.METRICS):
        ye,output[metric+'Axis']=axis([f[4+j] for f in paired('book')],40)
        for i,coord in enumerate(nb.AXES):
            times=[];pct=[]
            for ph in phases:
                counts=[]
                for d in rows.values():
                    f=d['book_'+ph]
                    w=f[0]*(f[4]>.5) if i==2 else f[0]
                    counts.append(mass(f[1+i],f[4+j],w,nb.EDGES,ye))
                z=np.array(counts)
                times.append(z)
                pct.append(100*z/z.sum(axis=1,keepdims=True))
            add(coord+'_'+metric,pct)
            if daily:
                per=[]
                for ph in phases:
                    per.append([])
                    for f in split['book_'+ph]:
                        w=f[0]*(f[4]>.5) if i==2 else f[0]
                        z=mass(f[1+i],f[4+j],w,nb.EDGES,ye)
                        per[-1].append(z/z.sum() if z.sum()>0 else np.full_like(z,np.nan))
                groups[coord+'_'+metric]=np.array(per)
            if i==j==0:add('seconds',times)
    # The legacy heading notebook uses a different smoothing step.
    if len(names)==1:
        for j,metric in enumerate(bar_angle.METRICS):
            frames=paired('bin10')
            edges,output['bin'+str(j)+'Axis']=axis([f[2+j] for f in frames],50)
            add('bin'+str(j),[[100*mass(f[1],f[2+j],f[0],np.linspace(-180,180,73),edges)/f[0].sum()] for f in frames])
    xe=np.linspace(-180,180,37)
    frames=paired('raw')
    ye,output['speed2Axis']=axis([f[4][f[0]>0] for f in frames],40)
    for win,coord in [(0,2),(0,3),(1,2),(1,3)]:
        counts=np.array([[mass(f[coord],f[4],f[win],xe,ye) for f in (d['raw_'+ph] for d in rows.values())] for ph in phases])
        if len(names)==1:add('raw'+str(win)+str(coord),counts)
        if coord==2:
            pct=100*counts/counts.sum(axis=2,keepdims=True)
            if win==0:add('bearing',pct)
            groups['angles'+str(win)]=pct.reshape(2,len(names),36,40).sum(axis=3)
        if daily:
            pairs=[]
            for ph in phases:
                per=np.array([mass(f[coord],f[4],f[win],xe,ye) for f in split['raw_'+ph]])
                pairs.append(per/per.sum(axis=1,keepdims=True))
            groups['trial'+str(win)+str(coord)]=np.array(pairs)
            if win==0 and coord==2:groups['bearing']=np.array(pairs)
    return output,groups

