"""Timing records for the historical control tests and for the full November–December roster."""
from pathlib import Path
import json, csv, hashlib
import numpy as np
import pandas as pd
from timing import WORK,get_timing,trial
CACHE=Path(__file__).resolve().parent/'_final'
PRIOR=WORK.parent/'cclo lab material sheet/FE_progress/20261209'
FILES=WORK/'AI Outputs/20261104_verified/tables'
DATA=WORK/'data'
SHORT={'M1','S2','S3','D1','D2','B2','B3','I1','D6','D7','D8','D9'}

def rows(f):
    with f.open('r',encoding='utf-8-sig') as h:return list(csv.DictReader(h))
def obj(f):
    return json.loads(f.read_text(encoding='utf-8-sig'))
def perc(v):
    v=np.asarray(v)
    v=v[np.isfinite(v)]
    return np.percentile(v,[50,90,95,99]).tolist()
def dump(f,x):
    CACHE.mkdir(exist_ok=True)
    f.write_text(json.dumps(x,allow_nan=False),encoding='utf-8')
    return x

def history():
    return obj(Path(__file__).with_name('historical_timing.json'))

def recent():
    from report_paths import subject,roster
    dst=CACHE/'assay_timing.json'
    if dst.exists() and set(obj(dst))=={m[0] for m in roster()}:return obj(dst)
    ans={}
    current=get_timing()['sessions']
    for key,day,number,kind in roster():
        from report_paths import archive
        saved=archive(key)
        if saved:
            ans[key]=saved['assay_timing']
            continue
        if key in current:
            results=current[key]
        else:
            results=[trial(p) for p in sorted(subject(key).glob('*_trial_??_time.csv'))]
        assert len(results)==(3 if kind=='grid' else 10)
        ans[key]=[[z['N'],z['q'][0],z['q'][2]] for z in results]
    assert sum(map(len,ans.values()))==sum(3 if m[3]=='grid' else 10 for m in roster())
    return dump(dst,ans)
if __name__=='__main__':
    history()
    recent()
