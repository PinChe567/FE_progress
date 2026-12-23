"""Time-aligned virtual bar trajectories, independently for the existing dark-bar cohorts."""
from pathlib import Path
import hashlib,json,sys
from concurrent.futures import ProcessPoolExecutor
from quality import traj, CACHE
from report_paths import subject, COHORT
from dark_groups import MEMBERS
import numpy as np
from statistics import mean

HERE=Path(__file__).resolve().parent
FPS=20
SECONDS=60

def one_trial(path,back,random_start):
    raw=traj.load(path)
    on=raw.loc[raw.state==1]
    onset=float(on.time_s.iloc[0])
    end=float(raw.loc[raw.state==2,'time_s'].iloc[0])
    initial=float(raw.initial_bar_angle_deg.iloc[0])
    assert raw.state.iloc[0]==0 and np.allclose(raw.initial_bar_angle_deg,initial)
    assert abs(initial)<=90.001 if random_start else abs(initial)<.001
    # Align to the first state-1 record. The loop finishes at the programmed
    # end, even if the first screen refresh was delayed. Keep partial bins.
    assert 3-1e-5<=onset<end and end>62 and end<66,(path,onset,end)
    q=traj.state(raw,1,False,0.)
    # Match the main analysis (virtual bar = wrapped minus heading, not the fly's heading).
    t=q['t']-onset
    a=q['bar']
    seg=q['seg']
    actual=float(traj.wrap(-on.z_az_deg.iloc[0]))
    delta=float(traj.wrap(actual-initial))
    # 20 Hz is only for the display. Preserve discontinuities and do not join across a gap.
    clock=np.arange(1,SECONDS*FPS)/FPS
    b=np.searchsorted(t,clock).clip(1,len(t)-1)
    l=b-1
    good=(t[l]<=clock)&(clock<=t[b])&(seg[l]==seg[b])
    interp=traj.wrap(a[l]+(clock-t[l])/(t[b]-t[l])*traj.wrap(a[b]-a[l]))
    path_values=[round(actual,3)]+[round(float(v),2) if ok else None for v,ok in zip(interp,good)]
    breaks=(np.flatnonzero(np.diff(seg[b])!=0)+2).tolist()
    # Split intervals at whole seconds, weighting by actual valid duration.
    dist=180-np.abs(a) if back else np.abs(a)
    u=np.exp(1j*np.deg2rad(a))
    bins=[]
    for j in range(SECONDS):
        i=t.searchsorted(j,side='right')
        k=t.searchsorted(j+1+traj.MAX_GAP_S,side='right')
        w=traj.clip_weights(t[i:k],q['dt'][i:k],j,j+1)
        total=w.sum()
        if total<1e-10:
            bins.append(None)
            continue
        z=(w@u[i:k])/total
        bins.append([round(float(np.angle(z,deg=True)),6) if abs(z)>1e-9 else None,
                     round(float((w@dist[i:k])/total),6),round(float(total),6)])
    return dict(trial=int(path.stem[-2:]),initial=round(initial,5),start=round(actual,5),
                difference=round(delta,5),on=round(onset,5),duration=round(end-onset,5),
                track=path_values,breaks=breaks,seconds=bins)

def animal(job):
    key,kind,zone,cache=job
    f=subject(key)
    paths=sorted(f.glob('*_trial_??.csv'))
    assert len(paths)==10 and COHORT[key]['condition']==kind
    notes=(f/'README.txt').read_text('utf-8-sig',errors='replace')
    if kind=='random':
        assert 'RANDOM_INITIAL_BAR_ANGLE: True' in notes and 'INITIAL_BAR_ANGLE_RANGE_DEG: 90' in notes
    out=cache/(key+'_bar_paths.json')
    sig=hashlib.sha256(Path(__file__).read_bytes() + Path(traj.__file__).read_bytes() +
                       (HERE/'fast_local.py').read_bytes()+str((key,kind,zone)).encode())
    for p in paths:sig.update(p.read_bytes())
    if out.is_file():
        cached=json.loads(out.read_text('utf8'))
        if cached['hash']==sig.hexdigest():return key,cached
    trials=[one_trial(p,zone=='back',kind=='random') for p in paths]
    assert [v['trial'] for v in trials]==list(range(1,11))
    record=dict(hash=sig.hexdigest(),kind=kind,zone=zone,trials=trials)
    out.write_text(json.dumps(record,allow_nan=False,separators=(',',':')),encoding='utf8')
    print('Trajectories',key,'valid bins',sum(q is not None for v in trials for q in v['seconds']),flush=True)
    return key,record

def collect(cache=CACHE):
    cache.mkdir(exist_ok=True,parents=True)
    jobs=[(k,kind,z,cache) for kind,pair in MEMBERS.items() for z,ids in pair.items() for k in ids]
    with ProcessPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(animal,jobs))

if __name__=='__main__':
    collect(Path(sys.argv[1]) if len(sys.argv)>1 else CACHE)
