"""Matched frontal / rear single-bar analyses on the raw CSVs.

Same valid ON samples and start-preserving two-second shuffle as bar_shuffle.
Compute both intervals on each random trajectory. Report percentage points.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import json
import os
for variable in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[variable]='1'
from quality import traj, CACHE
from report_paths import COHORT, subject
import numpy as np

TARGETS=('front','back')
FRONT=30.
REAR=135.
DRAWS=99999
KEYS=sorted(k for k,m in COHORT.items() if m['condition'] in ('dark','random'))

def masks(theta):
    a=np.abs(np.asarray(theta,dtype=float))
    if not np.isfinite(a).all() or np.any(a>180):raise ValueError("Expected a wrapped virtual bearing")
    return a<FRONT, a>=REAR

def occupancy(q,w):
    assert w.sum()>0
    return np.array([100*np.average(m,weights=w) for m in masks(q['bar'])])

def shuffle(q,seed,draws=1000,vectorized=False):
    """Two sectors sharing exactly the same random orders, signs and durations."""
    t,angle,dt=[q[k] for k in ('t','bar','dt')]
    assert np.all(np.diff(t)>0) and (dt>0).all() and np.isfinite([t,angle,dt]).all()
    changes=np.r_[0.,(np.diff(angle)+180.)%360.-180.]
    starts=np.r_[0,np.flatnonzero(np.diff(np.floor((t-t[0])/2.)))+1]
    ends=np.r_[starts[1:],len(t)]
    count=len(starts)
    rng=np.random.default_rng(seed)
    if vectorized:
        order=rng.permuted(np.broadcast_to(np.arange(count),(draws,count)),axis=1)
        signs=2*rng.integers(0,2,size=(draws,count),dtype=np.int8)-1
    else:
        order=np.empty((draws,count),dtype=int)
        signs=np.empty_like(order)
        for i in range(draws):
            order[i]=rng.permutation(count)
            signs[i]=rng.choice([-1,1],size=count)
    turns=np.add.reduceat(changes,starts)[order]*signs
    centers=-signs*(angle[0]+np.cumsum(turns,axis=1)-turns)
    inverse=np.argsort(order,axis=1)
    result=np.zeros((2,draws))
    idx=np.arange(draws)
    for b,(a,z) in enumerate(zip(starts,ends)):
        local=np.cumsum(changes[a:z])%360.
        sort=np.argsort(local)
        angles=np.r_[local[sort],local[sort]+360.]
        cumulative=np.r_[0.,np.cumsum(np.tile(dt[a:z][sort],2))]
        center=centers[idx,inverse[:,b]]
        # Front is open at both boundaries. The rear arc is closed at ±135°.
        # A 180° rotation is its own inverse for either sign of the increments.
        for j,(offset,radius,ls,rs) in enumerate(((0.,FRONT,'right','left'),(180.,180.-REAR,'left','right'))):
            left=(center+offset-radius)%360.
            lo=np.searchsorted(angles,left,side=ls)
            hi=np.searchsorted(angles,left+2*radius,side=rs)
            result[j]+=cumulative[hi]-cumulative[lo]
    return result/dt.sum()

def compute(key):
    m=COHORT[key]
    day,test=int(m['date']),int(m['test'])
    files=sorted(subject(key).glob(str(day)+'_trial_??.csv'))
    assert len(files)==10 and traj.origin_deg(subject(key))==0.
    cache=CACHE/(key+'_two_sectors.json')
    signature=hashlib.sha256(Path(__file__).read_bytes())
    for path in files:
        signature.update(path.read_bytes())
    if cache.is_file():
        saved=json.loads(cache.read_text('utf8'))
        if saved['signature']==signature.hexdigest():return saved
    trials=[]
    sums=np.zeros((2,DRAWS))
    for i,path in enumerate(files,1):
        assert int(path.stem[-2:])==i
        raw=traj.load(path)
        q=traj.state(raw,1,False,0.)
        end=float(raw.loc[raw.state==2,'time_s'].iloc[0])
        initial=float(raw.initial_bar_angle_deg.iloc[0])
        assert np.allclose(raw.initial_bar_angle_deg,initial)
        weights=q['dt']
        # Keep the entire state-1 record as in the original fixation analysis.
        observed=occupancy(q,weights)
        seed=day*10000+test*100+i
        control=100*shuffle(q,seed).mean(axis=1)
        tail=traj.clip_weights(q['t'],weights,end-20,end)
        late=occupancy(q,tail)
        # Separate sensitivity check preserving the start of the last 20 s.
        sub={k:q[k][tail>0] for k in ('t','bar')}
        sub['dt']=tail[tail>0]
        late_null=100*shuffle(sub,np.random.SeedSequence([seed,20])).mean(axis=1)
        walk=weights*q['walk']
        walking=occupancy(q,walk) if walk.sum()>0 else [None,None]
        hist=np.bincount(np.floor(((q['bar']+185)%360)/10).astype(int),weights=weights,minlength=36)*100/weights.sum()
        row=dict(trial=i,start=(initial+180)%360-180,valid_s=weights.sum(),walk_s=walk.sum(),hist=hist.tolist())
        for j,name in enumerate(TARGETS):
            row[name]=dict(obs=observed[j],null=control[j],excess=observed[j]-control[j],
                           tail=late[j],tail_null=late_null[j],tail_excess=late[j]-late_null[j],walk=walking[j])
        trials.append(row)
        rng=np.random.default_rng(np.random.SeedSequence([20261209,day,test,i]))
        for first in range(0,DRAWS,5000):
            n=min(5000,DRAWS-first)
            sums[:,first:first+n]+=shuffle(q,rng,n,True)
    means=np.array([[r[name]['obs'] for r in trials] for name in TARGETS]).mean(axis=1)
    null=100*sums/len(files)
    hits=(null>=means[:,None]).sum(axis=1)
    result=dict(sample=key,signature=signature.hexdigest(),trials=trials,draws=DRAWS,
                hits=hits.tolist(),p=((1+hits)/(DRAWS+1)).tolist())
    tmp=cache.with_suffix('.new')
    tmp.write_text(json.dumps(result,allow_nan=False,separators=(',',':')),encoding='utf8')
    tmp.replace(cache)
    print('Sectors',key,'observed',means.round(3),'null',null.mean(axis=1).round(3),'p',result['p'],flush=True)
    return result

def holm(values):
    v=np.asarray(values)
    order=np.argsort(v)
    adj=np.empty(len(v))
    adj[order]=np.minimum(1,np.maximum.accumulate(v[order]*np.arange(len(v),0,-1)))
    return adj

def load():
    CACHE.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=5) as pool:
        result=dict(zip(KEYS,pool.map(compute,KEYS)))
    # Exploratory paired panel, includes QC exclusions to avoid selecting tests.
    adjusted=holm([p for r in result.values() for p in r['p']]).reshape(-1,2)
    for rec,adj in zip(result.values(),adjusted):
        rec['adj']=adj.tolist()
    return result

if __name__=='__main__':
    load()
