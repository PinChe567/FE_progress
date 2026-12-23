"""Extra rear-region measurements; keep the original frontal reference panels unchanged."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from dark_groups import MEMBERS
import hashlib,json
from report_paths import subject, COHORT
from quality import CACHE,traj
import numpy as np
from sector_stats import REAR

def measure(key):
    from weekly_inputs import notebook_one as nb
    folder=subject(key)
    paths=sorted(folder.glob('*_trial_??.csv'))
    assert len(paths)==10
    out=CACHE/(key+'_rear_windows.json')
    sha=hashlib.sha256(Path(__file__).read_bytes()+nb.BOOK.read_bytes()+str(REAR).encode())
    for p in paths:sha.update(p.read_bytes())
    if out.exists():
        old=json.loads(out.read_text('utf8'))
        if old['sha']==sha.hexdigest():return key,old
    result={'sha':sha.hexdigest(),'first':[]}
    for path in paths:
        raw=traj.load(path)
        q=traj.state(raw,1,False,0.)
        on=float(raw.loc[raw.state==1,'time_s'].iloc[0])
        t,angle=q['t'],q['bar_raw']
        w=traj.clip_weights(t,q['dt'],on,on+20)
        clock=on+(np.arange(400)+.5)/20
        right=np.searchsorted(t,clock).clip(1,len(t)-1)
        left=right-1
        valid=(t[left]<=clock)&(clock<=t[right])&(q['seg'][left]==q['seg'][right])
        a,b=left[valid],right[valid]
        delta=traj.wrap(angle[b]-angle[a])
        pos=traj.wrap(angle[a]+(clock[valid]-t[a])/(t[b]-t[a])*delta)
        assert len(pos)>0
        result['first'].append(dict(wide=float(100*np.average(abs(angle)>=REAR,weights=w)),
                           narrow=float(100*np.mean(abs(pos)>=170)),samples=len(pos),
                           front=float(100*np.average(abs(angle)<30,weights=w)),
                           front10=float(100*np.mean((pos>=-10)&(pos<10)))))
    for ph,number in [('on',1),('off',2)]:
        items,_=nb.definitions()['load_trials'](folder,number)
        assert len(items)==10
        result[ph]=[]
        for i,item in enumerate(items,1):
            assert int(item['trial'])==i
            q=item['data']
            keep=q.bar.abs()>=REAR
            vals=[]
            for mask in [keep,~keep]:
                v=q[mask]
                dist=v.forward*v.dt
                vals.append(nb.arr([100*v.dt.sum()/q.dt.sum(),dist.sum(),dist.clip(lower=0).sum(),-dist.clip(upper=0).sum()]))
            result[ph].append(dict(sector=vals,ref=nb.sector(q)))
    out.write_text(json.dumps(result,allow_nan=False),encoding='utf8')
    print(key,'rear windows verified',flush=True)
    return key,result

def load():
    names=[key for pair in MEMBERS.values() for key in pair['back']]
    with ProcessPoolExecutor(max_workers=5) as pool:
        return dict(pool.map(measure,names))

if __name__=='__main__':
    load()
