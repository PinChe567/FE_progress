"""Prepare the measured curves shown at the start of report sections 1 and 2.

Grating curves reuse published quarter-second bins. Only new bar windows and
5-degree histograms need the raw frame data. All rendering works from file://.
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import grid
import traj
import light_preference
from cohort_bars import archived_trials, new_trials, eligible
from cohort_grid import published_inputs, read_asset
from literature_audit import read_json

REPORT = Path(__file__).resolve().parents[1]
ASSETS = REPORT/'assets'
DURATIONS = (5, 10, 20, 40, 60)
SPEEDS = (6, 12, 18, 24, 30, 36)


def compact(a, digits=5):
    return np.asarray(a).round(digits).tolist()


def sliding_vectors(q, onset, seconds):
    """Integrate the exact tracked fraction of each second before rolling sums."""
    angle = np.exp(1j*np.radians(q['bar']))
    walk = q['vf'] >= .5
    weights = np.array([traj.clip_weights(q['t'], q['dt'], onset+i,onset+i+1) for i in range(seconds)])
    result = {}
    for label, mask in [('all',np.ones(len(walk),bool)),('walk',walk)]:
        w = weights[:,mask]
        cumulative_s = np.r_[0,w.sum(axis=1).cumsum()]
        cumulative_z = np.r_[0j,(w @ angle[mask]).cumsum()]
        windows = []
        for duration in DURATIONS:
            if duration > seconds:
                windows.append(None)
                continue
            tracked = cumulative_s[duration:] - cumulative_s[:-duration]
            z = cumulative_z[duration:] - cumulative_z[:-duration]
            good = tracked > 1e-8
            if not good.any():
                windows.append(None)
                continue
            r = abs(z[good])/tracked[good]
            windows.append(dict(r=round(float(np.mean(r)),6),n=int(good.sum())))
        result[label]=windows
    return result


def bahl_positions(q,onset):
    """Interpolate the virtual bar on a 20 Hz clock, strictly within tracked segments."""
    t,angle=q['t'],q['bar_raw']
    clock=onset+(np.arange(400)+.5)/20
    right=np.searchsorted(t,clock).clip(1,len(t)-1)
    left=right-1
    valid=(t[left]<=clock)&(clock<=t[right])&(q['seg'][left]==q['seg'][right])
    a,b=left[valid],right[valid]
    change=(angle[b]-angle[a]+180)%360-180
    interpolated=(angle[a]+(clock[valid]-t[a])/(t[b]-t[a])*change+180)%360-180
    counts=np.histogram(interpolated,np.arange(-180,181,5))[0]
    if not counts.sum():
        return None,0,None
    return compact(100*counts/counts.sum()),int(counts.sum()),100*counts[34:38].sum()/counts.sum()


def bar_readouts(job):
    fly, archived, frontal = job
    day=fly['date'].replace('-','')
    folder=REPORT.parent/'data/one dimensional experiment'/day/('one_d_test_'+fly['test'])
    assert traj.origin_deg(folder)==0
    trials=[]
    totals=np.zeros(4)  # tracked time, planar distance, signed forward distance, signed turn
    for path in sorted(folder.glob(day+'_trial_[0-9][0-9].csv')):
        number=int(path.stem[-2:])
        base=next(t for t in fly['trials'] if t['trial']==number)
        prior=next(t for t in archived if t['trial']==number)
        raw=traj.load(path)
        q=traj.state(raw,1,False,0.)
        start=float(raw.loc[raw.state.eq(1),'time_s'].iloc[0])
        row={'trial':number}
        if fly['condition']=='light':
            off=float(raw.loc[raw.state.eq(2),'time_s'].iloc[0])
            row.update(angle=base['green_angle'], r=base['green_r'], allR=base['all_r'],
                       walkS=round(base['walk_s'],2),delta=base['delta_r'])
            row['on']=sliding_vectors(q,start,60)
            off_state=traj.state(raw,2,False,0.)
            row['off']=sliding_vectors(off_state,off,20)
            row['preference']=light_preference.analyze(raw,q,off_state,start,off)
            for key in ('all','walk'):
                pair=eligible(prior,'win','on',key)
                field='R' if key=='all' else 'Rwalk'
                row['pair_'+key]=[prior['win'][s][field] for s in ('on','off')] if pair else None
            if row['on']['walk'][-1] and base['green_r'] is not None:
                np.testing.assert_allclose(row['on']['walk'][-1]['r'],base['green_r'],atol=.003)
        else:
            for state in (0,1,2):
                phase=q if state==1 else traj.state(raw,state,False,0.)
                weights=phase['dt']
                totals += [weights.sum(),weights @ phase['speed'],weights @ phase['vf'],weights @ grid.omega(phase)]
            w=traj.clip_weights(q['t'],q['dt'],start,start+20)
            assert w.sum()>=18 and np.isclose(w.sum(),base['track20'],atol=.0001)
            hist,_=np.histogram(q['bar_raw'],np.arange(-180,181,5),weights=w)
            hist=100*hist/hist.sum()
            entry=frontal[number]
            pair=(prior['win']['on']['valid'] is not None and prior['win']['on']['valid']>=18
                  and prior['win']['on']['absAngle'] is not None and prior['init'] is not None)
            bahl,points,front10=bahl_positions(q,start)
            row.update(density=compact(hist),bahl=bahl,points20hz=points,bahl10=front10,
                       fast=bool(base['mean_forward20']>=4),
                       speed=round(base['mean_forward20'],4),small=base['front10'],wide=base['front30'],
                       obs=entry['front_pct'],null=entry['shuffle_front_pct'],
                       start=abs(prior['init']) if pair else None, late=prior['win']['on']['absAngle'] if pair else None)
        trials.append(row)
    assert len(trials)==fly['n_trials']
    if fly['condition'] in ('random','dark'):
        # Merging adjacent 5-degree bins must recover last week's 10-degree plot.
        bins=np.array([t['density'] for t in trials]).mean(axis=0)
        np.testing.assert_allclose(bins.reshape(36,2).sum(axis=1),fly['density'],atol=.00002)
        assert sum(t['fast'] for t in trials)==fly['n_fast']
        if fly['condition']=='random':
            np.testing.assert_allclose([np.mean([v[key] for v in trials if v[key] is not None]) for key in ('start','late')],
                                       [fly['start'],fly['late_angle']],atol=.0001)
    quality=None
    if totals[0]>0:
        speed,forward,yaw=totals[1:]/totals[0]
        quality=dict(seconds=round(totals[0],3),speed=round(speed,5),forward=round(forward,5),
                     yaw=round(yaw,5),passed=bool(speed>=1 and abs(yaw)<=10),
                     forwardPass=bool(forward>=1 and abs(yaw)<=10))
    return fly['sample'],trials,quality


def grid_readouts(flies):
    old,traces=published_inputs(None)
    new=read_asset(ASSETS/'grid-data.js','window.FEGridData=')['sessions']
    records={}
    for fly in flies:
        key=fly['sample']
        if key in new:
            epochs=new[key]['epochs']
        else:
            original=old[old['sample'].eq(key)].to_dict('records')
            epochs=[dict(row,trace=traces[key,int(row['trial']),int(row['epoch'])]) for row in original]
        runs=[]
        for t in fly['trials']:
            chosen=[e for e in epochs if int(e['trial'])==t['trial']]
            assert len(chosen)==24
            tune=[np.mean([np.sign(e['grating_deg_s'])*e['fly_deg_s'] for e in chosen
                           if abs(e['grating_deg_s'])==v]) for v in SPEEDS]
            traces_1hz=[]
            for e in chosen:
                if abs(e['grating_deg_s'])==36:
                    a=e['trace'][-24:]
                    assert len(a)==24
                    traces_1hz.append(dict(epoch=int(e['epoch']),sign=int(np.sign(e['grating_deg_s'])),y=a))
            assert sorted(r['sign'] for r in traces_1hz)==[-1,-1,1,1]
            runs.append(dict(trial=t['trial'],tune=compact(tune,4),events=traces_1hz,
                             early=t['early'],late=t['late'],oi=t['oi']))
        np.testing.assert_allclose(np.mean([r['tune'] for r in runs]),fly['aligned_raw'],atol=.0001)
        records[key]=runs
    return records


def main(grid_only=False, light_only=False):
    flies=read_json('literature_audit.json')['flies']
    if grid_only:
        current=read_asset(ASSETS/'assay-readouts.js','window.FEAssayReadouts=')
        current['flies'].update(grid_readouts([f for f in flies if f['condition']=='grid']))
        write(current)
        return
    archived=archived_trials(None)
    archived.update(new_trials())
    df=pd.read_csv(REPORT/'data/fixation_recent_trials.csv')
    front={k:part.set_index('trial')[['front_pct','shuffle_front_pct']].to_dict('index') for k,part in df.groupby('sample')}
    if light_only:
        saved=read_asset(ASSETS/'assay-readouts.js','window.FEAssayReadouts=')
        jobs=[(f,archived[f['sample'],f['test']],{}) for f in flies if f['condition']=='light']
        with ProcessPoolExecutor(max_workers=3) as pool:
            for key,runs,_ in pool.map(bar_readouts,jobs):
                saved['flies'][key]=runs
        write(saved)
        return
    grid_flies=[f for f in flies if f['condition']=='grid']
    curves=grid_readouts(grid_flies)
    jobs=[(f,archived[f['sample'],f['test']],front.get(f['sample'],{})) for f in flies if f['condition']!='grid']
    quality={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for key,runs,qc in pool.map(bar_readouts,jobs):
            curves[key]=runs
            if qc is not None:
                quality[key]=qc
    assert set(curves)=={f['sample'] for f in flies}
    result=dict(seconds=DURATIONS,speeds=SPEEDS,flies=curves,bahlQuality=quality)
    write(result)


def write(result):
    curves=result['flies']
    target=ASSETS/'assay-readouts.js'
    pending=target.with_suffix('.writing')
    pending.write_text('window.FEAssayReadouts='+json.dumps(result,separators=(',',':'),allow_nan=False)+';\n',encoding='utf8')
    pending.replace(target)
    print(f'{len(curves)} flies, {sum(map(len,curves.values()))} trials, {target.stat().st_size:,} bytes',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grid-only',action='store_true')
    parser.add_argument('--light-only',action='store_true')
    args=parser.parse_args()
    main(args.grid_only,args.light_only)

