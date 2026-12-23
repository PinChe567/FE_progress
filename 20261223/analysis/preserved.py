"""Read the preserved FE frame arrays, and check trial boundaries against two independent summaries."""
from pathlib import Path
import numpy as np
import json

def frames(folder, key):
    meta=json.loads((folder/'analysis_records.json').read_text('utf-8'))
    assert key==meta['sample']
    with np.load(folder/(key+'_scales.npz'),allow_pickle=False) as z:
        for ph in ('on','off'):
            values=z['raw_'+ph]
            dt=values[0]
            assert np.all(dt>0) and np.isfinite(values).all()
            full=[r['full_'+ph] for r in meta['all_trials']]
            target=np.cumsum([r['valid'] for r in full])
            ts=np.cumsum(dt)
            ends=np.searchsorted(ts,target-1e-7)+1
            assert len(ends)==10 and ends[-1]==len(ts)
            np.testing.assert_allclose(ts[ends-1],target,rtol=0,atol=1e-7)
            for i,(record,v) in enumerate(zip(full,np.split(values,ends[:-1],axis=1)),1):
                w,matched,theta,heading,speed=v
                Z=np.average(np.exp(1j*np.deg2rad(theta)),weights=w)
                assert abs(abs(Z)-record['R'])<1e-7
                assert abs((np.angle(Z,deg=True)-record['angle']+180)%360-180)<1e-6
                assert abs(w.sum()-record['valid'])<1e-7
                assert abs(matched.sum()-meta['all_trials'][i-1]['win_'+ph]['valid'])<1e-7
                summary=meta['trials'][i-1]
                assert int(summary['trial'])==i and summary['sample']==key
                if ph=='on':
                    assert abs(100*np.average(abs(theta)<30,weights=w)-float(summary['front_pct']))<2e-6
                    assert abs(w.sum()-float(summary['valid_s']))<2e-6
                yield ph,i,v,summary

def distribution(theta,w):
    bins=np.floor(((theta+185)%360)/10).astype(int)
    mass=np.bincount(bins,weights=w,minlength=36)*100/w.sum()
    assert len(mass)==36 and abs(mass.sum()-100)<1e-6
    return mass.tolist()

def bar_records(folder,key):
    from sector_stats import masks
    rows=[]
    for ph,i,v,summary in frames(folder,key):
        if ph!='on': continue
        w,matched,theta,heading,speed=v
        def pct(mask):return float(100*np.average(mask,weights=w))
        front,back=masks(theta)
        rows.append(dict(trial=i,start=float(summary['start_angle_deg']),
                    all=dict(hist=distribution(theta,w),valid=float(w.sum()),front=pct(front),back=pct(back),
                             tail=tuple(float(100*np.average(m,weights=matched)) for m in (front,back)))))
    return rows
