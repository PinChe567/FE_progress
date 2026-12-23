"""2026-12-17 open-loop sweeps and gratings. Keep their cohorts separate."""
from weekly_inputs import WORK, REPORT, CACHE, PRIOR, grid, lit, traj, session_speed, fig1_motor, pack
from quality import roster, classify, examine
import numpy as np
from pathlib import Path
from statistics import mean
import json,re
import cohort_grid, fig1_behavior, notebook_grid
import grid_response as gr
import grid_calibration as gc
from report_paths import COHORT,subject,Notebook,LegacyReport
cohort_grid.REPORT=fig1_behavior.REPORT=LegacyReport()

def catalog():
    for key,r in sorted(COHORT.items()):
        if r['date']<'20261217' or r['condition'] not in ('grid','sweep'): continue
        path=subject(key)
        meta=(path/'README.txt').read_text('utf-8-sig')
        assert int(re.search(r'Sample ID / number: (\d+)',meta)[1])==int(key[1:])
        yield key,r['condition'],path

def speed_session(f,folder,rows):
    session=session_speed.session((f['sample'],folder,rows))[1]
    valid,walk,turn=map(sum,zip(*(r['times'] for r in session['trials'])))
    speed=dict(sample=f['sample'],test=f['test'],condition=f['condition'],date=f['date'],operator=None,trials=3,
               valid_s=valid,walk_s=walk,turn_s=turn,speeds=session['pooled'])
    speed['pass']=f['activity_pass']
    return session,speed

def analyze(key,kind,path):
    print('Loading',key,flush=True)
    f,df,trials,_,obj=grid.read_session(path,key[0])
    assert f['sample']==key and len(df)==72
    f.update(activity_pass=f['median_walking_pct']>=30,condition=kind,raw_same_pct=f['same_direction_pct'],
             adjusted_same_pct=f['baseline_adjusted_same_direction_pct'],aligned_raw_deg_s=float(np.mean(np.sign(df.grating_deg_s)*df.fly_deg_s)))
    cohort=cohort_grid.current_test(f,df,obj)
    cohort['date']=f['date']
    files=sorted(path.glob('*_trial_??.csv'))
    for j,file in enumerate(files,1):
        r=gr.extract(file)
        if kind=='sweep':
            import pandas as pd
            plan=pd.read_csv(file.with_name(file.stem+'_schedule.csv'))
            motion=plan[plan.kind=='motion']
            np.testing.assert_allclose(motion.bar_start_angle_deg,-2.5*motion.speed_deg_s*motion.direction)
            np.testing.assert_allclose(plan.bar_start_angle_deg.iloc[1::2],motion.bar_start_angle_deg)
        np.savez(CACHE/f'{key}-{j}.npz',**r)
    rec=examine((key,COHORT[key]['date'],f['test'],kind))
    qc=classify(rec[1],f['median_walking_pct'])
    out=dict(fly=f,cohort=cohort,grid=obj,qc=qc)
    if kind=='grid':
        mov=fig1_behavior.moving_frames(f,obj['epochs'])
        figure={k:f[k] for k in ('sample','test','date','operator','activity_pass','condition','n_trials','n_epochs','raw_same_pct','aligned_raw_deg_s')}
        figure.update(mov,raw_r=cohort['raw']['r'])
        f.update(lit.grating_measure(dict(f,epochs=obj['epochs'])),oi=mov['oi'],aligned_raw=mean(mov['aligned_raw']))
        points=[]
        for t,index in zip(f['trials'],mov['trials'],strict=True):
            assert t['trial']==index['trial']
            t['oi']=index['oi']
            chosen=[e for e in obj['epochs'] if e['trial']==t['trial']]
            tune=[round(np.mean([np.sign(e['grating_deg_s'])*e['fly_deg_s'] for e in chosen if abs(e['grating_deg_s'])==v]),4) for v in cohort_grid.SPEEDS]
            events=[dict(epoch=e['epoch'],sign=int(np.sign(e['grating_deg_s'])),y=e['trace'][-24:]) for e in chosen if abs(e['grating_deg_s'])==36]
            points.append(dict(trial=t['trial'],tune=tune,events=events,early=t['early'],late=t['late'],oi=t['oi']))
        motor=[fig1_motor.trial_analysis((key,n,file,258))[1] for n,file in enumerate(files,1)]
        primary=fig1_motor.fly_summary(motor,'dark20')
        motion=dict(sample=key,date=f['date'],test=f['test'],condition=kind,primary=primary,all_trials=primary,
                    late_half=fig1_motor.fly_summary(motor,'late10'),trials=motor)
        session,speed=speed_session(f,path,trials.to_dict('records'))
        out.update(figure=figure,points=points,motion=motion,session=session,speed=speed)
    print(key,kind,'QC',qc,flush=True)
    (CACHE/f'{key}_session.json').write_text(pack(out),encoding='utf-8')
    return out

def sessions():
    CACHE.mkdir(exist_ok=True)
    out={}
    for k,kind,path in catalog():
        dest=CACHE/f'{k}_session.json'
        out[k]=json.loads(dest.read_text('utf8')) if dest.is_file() else analyze(k,kind,path)
    return out

def notebook():
    dst=CACHE/'notebook-grid-data.js'
    if not dst.exists():
        book=CACHE/'notebook'
        (book/'data').mkdir(parents=True,exist_ok=True)
        flies=[dict(sample=k,date=day,test=test,condition=kind,n_trials=3) for k,day,test,kind in roster() if kind=='grid']
        (book/'data'/'combined.json').write_text(pack(dict(flies=flies)),encoding='utf8')
        notebook_grid.BOOK=Notebook(WORK/'data'/'light grid'/'light grid.ipynb')
        notebook_grid.ROOT=book
        notebook_grid.ASSET=dst
        notebook_grid.main()
    return json.loads(dst.read_text('utf8').split('=',1)[1].strip().rstrip(';'))

if __name__=='__main__':
    sessions()
    notebook()
