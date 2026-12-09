"""Haberkern Fig. 3 comparison: trial activity gate, single- and two-peak angle fits.

Use one tracked bearing per second for the goodness-of-fit calculation. Report
the time-weighted full-trial PVA independently. A fixed-seed parametric bootstrap
refits the model to quantised samples from that model. This is an explicitly local
sampling convention and assumes independent one-second samples under the model.
"""
import json
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.special import expit, i0e
from scipy.stats import beta, vonmises

import grid  # sets the same tracking-module search path as the weekly analysis
import traj
from bar import circular

REPORT = Path(__file__).resolve().parents[1]
EDGES = np.linspace(-np.pi, np.pi, 19)
CENTERS = (EDGES[:-1] + EDGES[1:]) / 2
N_BOOT = 399


def binned(x):
    return CENTERS[np.clip(np.searchsorted(EDGES,x,side="right")-1,0,17)]


def kappa(resultant):
    # Inverse A1 approximation for the continuous von Mises likelihood.
    r = np.clip(resultant, 0, .999999)
    return np.minimum(20, np.select([r<.53, r<.85],
        [2*r+r**3+5*r**5/6, -.4+1.39*r+.43/(1-r)],
        default=1/np.maximum(1e-10, r**3-4*r*r+3*r)))


def fit(x, modes):
    z = np.exp(1j*x)
    vector = z.mean(axis=1)
    if modes == 1:
        return np.angle(vector), None, kappa(abs(vector))
    # Multiple initial partitions protect the equal-weight mixture from a
    # spurious solution in which both peaks coincide.
    n = len(x)
    best = np.full(n,-np.inf)
    m1, m2, concentration = np.zeros(n), np.zeros(n), np.zeros(n)
    for alpha in np.arange(4)*np.pi/4:
        axis = np.angle(np.mean(z*z,axis=1))/2 + alpha
        a, b = axis, axis+np.pi
        k = np.full(n,2.)
        for _ in range(64):
            ca = np.cos(x-a[:,None])
            cb = np.cos(x-b[:,None])
            responsibility = expit(k[:,None]*(ca-cb))
            v1 = (responsibility*z).mean(axis=1)
            v2 = vector-v1
            k1 = kappa(abs(v1)+abs(v2))
            an,bn = np.angle(v1),np.angle(v2)
            change = max(np.max(abs(k1-k)),np.max(abs(np.exp(1j*an)-np.exp(1j*a))),
                         np.max(abs(np.exp(1j*bn)-np.exp(1j*b))))
            a,b,k=an,bn,k1
            if change < 1e-5:
                break
        likelihood=(np.logaddexp(k[:,None]*np.cos(x-a[:,None]), k[:,None]*np.cos(x-b[:,None]))
                    .mean(axis=1)-np.log(i0e(k))-k-np.log(2))
        take=likelihood>best
        best[take],m1[take],m2[take],concentration[take]=likelihood[take],a[take],b[take],k[take]
    return m1,m2,concentration


def distance(x, params):
    a,b,k=params
    def cdf(mu):
        origin=vonmises.cdf(-np.pi,k,loc=mu)
        return vonmises.cdf(EDGES[None,1:],k[:,None],loc=mu[:,None])-origin[:,None]
    model=cdf(a)
    if b is not None:
        model=(model+cdf(b))/2
    empirical=np.stack([(x<v).mean(axis=1) for v in EDGES[1:]],axis=1)
    return np.max(abs(model-empirical),axis=1)


def test_fit(x, modes, rng):
    p=fit(x[None,:],modes)
    d=distance(x[None,:],p)[0]
    a,b,k=[None if v is None else float(v[0]) for v in p]
    # Angles are generated on the circle and placed on the same 20-degree bins.
    size=(N_BOOT,len(x))
    mu = a if b is None else np.where(rng.random(size)<.5,a,b)
    simulated=binned(rng.vonmises(mu,k,size=size))
    ds=distance(simulated,fit(simulated,modes))
    hits=int(np.sum(ds>=d-1e-12))
    lo=float(beta.ppf(.025,hits,N_BOOT-hits+1)) if hits else 0.
    hi=float(beta.ppf(.975,hits+1,N_BOOT-hits)) if hits<N_BOOT else 1.
    return dict(mu=float(np.rad2deg(a)),mu2=None if b is None else float(np.rad2deg(b)),
                k=k,D=float(d),p=(1+hits)/(1+N_BOOT),borderline=bool(lo<=.1<=hi and k>.5))


def measure(fly):
    date=fly['date'].replace('-','')
    folder=REPORT.parent/'data/one dimensional experiment'/date/('one_d_test_'+fly['test'])
    rows=[]
    for path in sorted(folder.glob(date+'_trial_[0-9][0-9].csv')):
        trial=int(path.stem[-2:])
        rng=np.random.default_rng(np.random.SeedSequence([20190520,int(date),int(fly['test']),trial]))
        raw=traj.load(path)
        q=traj.state(raw,1,False,0.)
        move=float(np.average(q['speed']>2,weights=q['dt']))
        h=np.histogram(q['bar_raw'],np.rad2deg(EDGES),weights=q['dt'])[0]
        pva=circular(np.rad2deg(CENTERS),h)[0]
        row=dict(trial=trial,moving=move,pva=pva,category='activity')
        rows.append(row)
        if move<=.20:
            continue
        onset=raw.loc[raw.state.eq(1),'time_s'].iloc[0]
        mid=onset+np.arange(60)+.5
        j=np.searchsorted(q['t'],mid).clip(0,len(q['t'])-1)
        ok=(q['t'][j]>=mid)&(q['t'][j]-q['dt'][j]<=mid)
        x=binned(np.deg2rad(q['bar_raw'][j[ok]]))
        row['seconds']=len(x)
        if len(x)<30:
            row['category']='tracking'
            continue
        u=test_fit(x,1,rng)
        row['uni']=u
        if pva>.5:
            row['category']='unimodal_pva'
        elif u['k']>.5 and u['borderline']:
            row['category']='uncertain'
        elif u['k']>.5 and u['p']>.1:
            row['category']='unimodal_fit'
        else:
            b=test_fit(x,2,rng)
            row['bi']=b
            row['category']=('uncertain' if b['borderline'] else 'bimodal_fit'
                             if b['k']>.5 and b['p']>.1 else 'unclassified')
    print(f"{fly['sample']}: {len(rows)} trial classifications",flush=True)
    return fly['sample'],rows


def main(day=None):
    flies=json.loads((REPORT/'data/combined.json').read_text(encoding='utf8'))['flies']
    target=REPORT/'data/landmark_fits.json'
    results=json.loads(target.read_text(encoding='utf8')) if day else {}
    bars=[f for f in flies if f['condition']!='grid']
    with ProcessPoolExecutor(max_workers=3) as pool:
        results.update(pool.map(measure,[f for f in bars if not day or f['date']==day]))
    assert set(results)=={f['sample'] for f in bars}
    tmp=target.with_suffix('.writing')
    tmp.write_text(json.dumps(results,separators=(',',':'),allow_nan=False),encoding='utf8')
    tmp.replace(target)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--date')
    main(parser.parse_args().date)

