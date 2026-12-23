"""Separate bar-return events from no-command decisions in State 1."""
from pathlib import Path
from report_paths import subject,COHORT
import hashlib, json, zipfile, io
import pandas as pd
import numpy as np

DIR=Path(__file__).resolve().parent
WORK=DIR.parents[1]
PANEL=DIR/'_final'/'timing.json'
# The acquisition README records the software used at capture. The local
# development checkout can change without changing any of these recordings.
ACQUISITION_SHA='c24663a15222fbba172fd1f1393971756455e7b2112a11e5c872d9ae15ab7d18'
def sha():
    digest=hashlib.sha256()
    for name in ('client_sti_arduino_wall.py','execution.py','numba_kernels.py','parameter.py','serrver_closed_loop.py','shared_state.py'):
        digest.update(name.encode('ascii')+b'\0'+hashlib.sha256((WORK/'code'/'one-d code final v2'/name).read_bytes()).digest())
    return digest.hexdigest()

def history():
    bench=json.loads((DIR/'historical_timing.json').read_text('utf8'))['bench']
    return np.asarray(bench)[:,[0,5]].tolist()

def trial(p):
    fields=['frame_idx','client_frame_idx','client_frame_match','T1_Grab_Done_s','T2_Vision_Done_s','T3_Server_Done_s',
            'T4_Client_Start_s','T5_Serial_TX_s','T6_Bar_ACK_s','t_bar_ack_s','delta_cam_to_bar_ack_s','t_trig_s',
            't_vision_s','t_server_logic_s','t_client_logic_s','t_bar_tx_s','t_ipc_s']
    df=pd.read_csv(p,usecols=fields)
    assert df.frame_idx.is_unique and df.frame_idx.is_monotonic_increasing
    linked=(df.client_frame_match==1)&(df.frame_idx==df.client_frame_idx)
    timed=df[fields[3:9]].values*1000.
    ordered=np.isfinite(timed).all(axis=1)&(np.diff(timed,axis=1)>=0).all(axis=1)
    ok=linked & ordered & (df.t_bar_ack_s>0) & (df.t_bar_tx_s>0) & (df.delta_cam_to_bar_ack_s>0)
    ix=np.flatnonzero(ok)
    assert len(ix)>=2,p
    delay=df.delta_cam_to_bar_ack_s.values[ix]*1000
    np.testing.assert_allclose(delay,timed[ix,-1]-timed[ix,0],atol=1e-6)
    # The first confirmed transmission initializes the dark bar. Keep it separate.
    steady=ix[1:]
    stages=np.column_stack([df.t_vision_s,df.t_server_logic_s+df.t_ipc_s+df.t_client_logic_s,df.t_bar_tx_s,df.t_bar_ack_s])[steady]*1000
    np.testing.assert_allclose(stages.sum(axis=1),delay[1:],atol=.00001)
    return dict(trial=int(p.name.split('_')[2]),n=len(df),matched=int(linked.sum()),
        unchanged=int((linked&(df.t_bar_ack_s==0)).sum()),ack=int(len(ix)),start=float(delay[0]),
        firstIndex=int(ix[0]),stages=np.median(stages,axis=0).tolist(),q=np.quantile(delay[1:],[.5,.9,.95,.99]).tolist(),
        top=float(max(delay[1:])),N=int(len(steady)),cdf=np.quantile(delay[1:],np.arange(0,101)*.01).tolist())

def get_timing():
    recent={key:r for key,r in COHORT.items() if r['date']>='20261215' and r['condition'] in ('light','dark','random')}
    capture={k:ACQUISITION_SHA for k in recent}
    if 'L06' in capture:capture['L06']='a54f34d88449c8325e585378723a3b321f0fa3bb2ba6369d3ade83230293379b'
    if PANEL.is_file():
        cached=json.loads(PANEL.read_text(encoding='utf8'))
        if cached['sha']==ACQUISITION_SHA and cached.get('local_sha')==sha() and set(cached['sessions'])==set(recent) and cached.get('acquisition_by_id')==capture:return cached
    s=ACQUISITION_SHA
    docs={}
    for key,meta in sorted(recent.items()):
            date=meta['date']
            from report_paths import archive
            saved=archive(key)
            if saved:
                docs[key]=saved['timing']
                continue
            folder=subject(key)
            meta=(folder/'README.txt').read_text(encoding='utf-8-sig')
            assert 'source SHA-256: '+capture[key] in meta and 'Refresh columns (configured / effective): 0 / 0' in meta,key
            files=sorted(folder.glob(date+'_trial_??_time.csv'))
            rows=[trial(p) for p in files]
            assert [r['trial'] for r in rows]==list(range(1,11))
            docs[key]=rows
            print(folder.name,date,'ack',sum(t['ack'] for t in rows),'median',np.median([t['q'][0] for t in rows]),flush=True)
    ans=dict(sha=s,acquisition_by_id=capture,local_sha=sha(),sessions=docs,bench=history())
    PANEL.parent.mkdir(exist_ok=True)
    tmp=PANEL.with_suffix('.tmp')
    tmp.write_text(json.dumps(ans,allow_nan=False),encoding='utf8')
    tmp.replace(PANEL)
    return ans
if __name__=='__main__':get_timing()

