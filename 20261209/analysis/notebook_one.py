"""Calculate the weekly one-dimensional notebook panels directly from tracked frames."""
import ast
import hashlib
import json
import re
import warnings
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.nonparametric.smoothers_lowess import lowess

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT.parent / 'data/one dimensional experiment/one_dimension.ipynb'
ASSET = ROOT / 'assets/notebook-one-data.js'
METRICS = ('speed','angular_speed','speed_ratio')
AXES = ('heading','bar','body_motion_angle')
LIMITS = (20.,600.,2.)
KEYS = ('R1','R2','R1_walking','activity_fraction','mean_speed','mean_angular_speed','mean_deg','mean_walking_deg','walking_s','valid_s')
EDGES = np.arange(-180,181,20)
GROUPS = {'light','dark','random'}


@lru_cache(maxsize=1)
def definitions():
    """Use the named notebook's defaults and definitions without running Colab or its export cells."""
    cells = json.loads(BOOK.read_text(encoding='utf-8-sig'))['cells']
    code = next(''.join(c['source']) for c in cells if c['cell_type']=='code' and "start_panel('06_heatmap')" in ''.join(c['source']))
    tree = ast.parse(code)
    names = {'metadata','wrap','circ','smooth','load_trials','metrics','safe_ratio'}
    nodes = [n for n in tree.body if (isinstance(n,ast.FunctionDef) and n.name in names) or
             (isinstance(n,ast.Assign) and all(isinstance(t,ast.Name) for t in n.targets)
              and getattr(n,'lineno',999)<46)]
    namespace = dict(np=np,pd=pd,re=re,warnings=warnings,hashlib=hashlib,lowess=lowess)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(BOOK),'exec'),namespace)
    return namespace


def arr(values, digits=5):
    if isinstance(values,(np.ndarray,list,tuple)):
        return [arr(x,digits) for x in values]
    return round(float(values),digits) if np.isfinite(values) else None


def sparse(x):
    # Flat angle-major cells, in seconds. Missing observations are kept separate from zero bin mass.
    z=x.ravel()
    ids=np.flatnonzero(z>0)
    return [v for i in ids for v in (int(i),round(float(z[i]),7))]


def sector(q):
    mask=q.bar.abs()<=30
    result=[]
    for take in [mask,~mask]:
        g=q[take]
        step=g.forward*g.dt
        result.append(arr([100*g.dt.sum()/q.dt.sum(),step.sum(),step.clip(lower=0).sum(),-step.clip(upper=0).sum()]))
    return result


def axis_profile(raw):
    centers=np.array([0.,30,60,90,-60,-30])
    p=raw[:6]+raw[6:]; w=p*p
    z=(w*np.exp(2j*np.deg2rad(centers))).sum()
    high=(w.sum()+abs(z))/2;low=max(0,(w.sum()-abs(z))/2)
    fa=(np.angle(z,deg=True)/2+90)%180-90 if abs(z)>max(1e-12,1e-10*w.sum()) else np.nan
    return arr([fa,1-low/high if high else np.nan])


def fly_book(f):
    fn=definitions()
    day=f['date'].replace('-','')
    path=BOOK.parent/day/('one_d_test_'+f['test'])
    metrics=fn['metrics']
    def values(item,frame):
        v=metrics(dict(item,data=frame))
        return arr([v[k] for k in KEYS])
    states={}
    data={}
    for phase,state in [('on',1),('off',2)]:
        items,audit=fn['load_trials'](path,state)
        if len(items)!=f['n_trials']: raise ValueError(f'{f["sample"]}, {phase}: {audit.to_dict("records")}')
        data[phase]={int(t['trial']):t for t in items}
        rows=[]
        profiles=[]
        for item in items:
            q=item['data']
            bins=60 if state==1 else 20
            idx=np.floor(q.elapsed.to_numpy()).astype(int)
            within=(idx>=0)&(idx<bins)
            seconds=np.bincount(idx[within],weights=q.dt[within],minlength=bins)
            rates=[]
            for column in ('speed','speed_smooth','angular_speed','angular_speed_smooth'):
                acc=np.bincount(idx[within],weights=(q.dt*q[column])[within],minlength=bins)
                rates.append(np.divide(acc,seconds,out=np.full(bins,np.nan),where=seconds>0))
            profiles.append(rates)
            prof=np.bincount((((q.bar%360+15)%360)//30).astype(int),weights=q.dt,minlength=12)/q.dt.sum()
            windows=[values(item,sub) if len(sub) else None for sub in [q[(q.elapsed>=i)&(q.elapsed<i+10)] for i in range(0,60 if state==1 else 20,10)]]
            half=[values(item,g) if len(g) else None for g in [q[q.elapsed<30],q[(q.elapsed>=30)&(q.elapsed<60)]]]
            split=[values(item,g) if len(g) else None for g in [q[q.elapsed<fn['SPLIT_TIME_S']],q[q.elapsed>=fn['SPLIT_TIME_S']]]]
            curve={}
            for name in AXES:
                use=q.speed>.5 if name=='body_motion_angle' else np.ones(len(q),bool)
                idx=np.clip(np.searchsorted(EDGES,q.loc[use,name],side='right')-1,0,len(EDGES)-2)
                dt=q.dt[use]
                sec=np.bincount(idx,weights=dt,minlength=18)
                dist=np.bincount(idx,weights=dt*q.speed[use],minlength=18)
                curve[name]=[arr(np.divide(dist,sec,out=np.full(18,np.nan),where=sec>=fn['MIN_BIN_SECONDS'])),arr(sec)]
            rec=dict(trial=int(item['trial']),metrics=values(item,q),sector=sector(q),ten=windows,half=half,split=split,curve=curve,
                     directed=arr(100*prof,5),axis=axis_profile(prof))
            if f['date']>='2026-12-02':
                # Display-only decimation, preserving invalid gaps and angle seams.
                trace=[]
                for _,seg in q.groupby('segment',sort=False):
                    at=seg.iloc[np.unique(np.r_[0,np.flatnonzero(np.diff(np.floor(seg.elapsed.to_numpy()*4)))+1,len(seg)-1])]
                    if trace:trace.append(None)
                    trace.extend(arr(at[['elapsed','speed','speed_smooth','angular_speed','angular_speed_smooth','heading_unwrapped','heading_unwrapped_smooth','bar',
                                         'x_path','y_path','x_path_smooth','y_path_smooth']].to_numpy(),3))
                rec['trace']=trace
            rows.append(rec)
        full=pd.concat([t['data'].assign(report_trial=t['trial']) for t in items],ignore_index=True)
        heat={}
        for name in AXES:
            for metric,limit in zip(METRICS,LIMITS):
                valid=np.isfinite(full[name])&np.isfinite(full[metric])
                if name=='body_motion_angle': valid&=full.speed>.5
                q=full.loc[valid]
                upper=max(float(q[metric].max()),1e-6) if len(q) else 1.
                native=np.histogram2d(q[name],q[metric],bins=[EDGES,np.linspace(0,upper,41)],weights=q.dt)[0]
                common=np.histogram2d(q[name],q[metric],bins=[EDGES,np.r_[np.linspace(0,limit,40),np.inf]],weights=q.dt)[0]
                assert np.isclose(common.sum(),q.dt.sum()) and np.isclose(native.sum(),q.dt.sum())
                # Native per-test scale and its three coordinate options only needed for chapter 1.
                item=dict(sec=round(float(q.dt.sum()),6),common=sparse(common))
                if f['date']>='2026-12-02':
                    each={}
                    for tid,part in q.groupby('report_trial'):
                        grid=np.histogram2d(part[name],part[metric],bins=[EDGES,np.linspace(0,upper,41)],weights=part.dt)[0]
                        each[str(int(tid))]=dict(sec=round(float(part.dt.sum()),6),native=sparse(grid))
                    item.update(upper=upper,native=sparse(native),trial=each)
                heat[name+'_'+metric]=item
        seconds=np.array([t['metrics'][-1] for t in rows])
        prob=np.average(np.array([t['directed'] for t in rows]),axis=0,weights=seconds)/100
        rng=np.random.default_rng(fn['SEED'])
        ci={}
        for k in [4,5]:
            ci[str(k)]=[]
            for window in [0,1]:
                v=[row['split'][window][k] for row in rows if row['split'][window] is not None and row['split'][window][k] is not None]
                ci[str(k)].append(arr(np.quantile(rng.choice(v,(fn['BOOTSTRAP'],len(v)),replace=True).mean(axis=1),[.025,.975])) if len(v)>=2 else None)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',RuntimeWarning)
            profiles=arr(np.nanmean(np.array(profiles),axis=0))
        states[phase]=dict(trials=rows,heat=heat,axis=axis_profile(prob),directed=arr(100*prob),motion=profiles,intervals=ci)
    ratios=[]
    for tid,item in data['on'].items():
        other=data['off'][tid]
        end=min(item['data'].elapsed.max(),other['data'].elapsed.max())
        pair=[]
        for t in [item,other]:
            q=t['data'].copy()
            q['dt']=np.maximum(0,np.minimum(q.elapsed,end)-(q.elapsed-q.dt))
            q=q[q.dt>0]
            pair.append(values(t,q) if len(q) else [None]*len(KEYS))
        ratios.append(dict(trial=tid,end=round(float(end),5),on=pair[0],off=pair[1]))
    print(f'{f["sample"]}  {len(ratios)} paired trials',flush=True)
    return f['sample'],dict(states=states,matched=ratios)


def main():
    cohort=json.loads((ROOT/'data/combined.json').read_text('utf8'))['flies']
    flies=[f for f in cohort if f['condition'] in GROUPS]
    with ProcessPoolExecutor(max_workers=3) as pool:
        records=dict(pool.map(fly_book,flies))
    result=dict(metrics=KEYS,limits=LIMITS,notebook_sha256=hashlib.sha256(BOOK.read_bytes()).hexdigest(),flies=records)
    pending=ASSET.with_suffix('.writing')
    pending.write_text('window.FENotebookOne='+json.dumps(result,allow_nan=False,separators=(',',':'))+';\n',encoding='utf8')
    pending.replace(ASSET)


if __name__=='__main__':
    main()
