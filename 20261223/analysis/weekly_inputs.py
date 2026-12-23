"""Apply the FE_progress 20261209 analyzers to the new day in the FE data workspace."""
import sys, json, os, hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, median

SOURCE=Path(__file__).resolve().parent
REPORT=SOURCE.parent
WORK=REPORT.parent
PRIOR=WORK.parent/'cclo lab material sheet/FE_progress/20261209'
CACHE=SOURCE/'_final'
ISO='2026-12-15'
DATES={'G':'20261215','H':'20261216','I':'20261217','J':'20261218'}
from report_paths import COHORT, subject, Notebook, LegacyReport
TESTS=['J01','J02','J04','I05','I06','I07','H01','H02','H03','H05','G01','G02','G03']
ROOT=WORK/'data/one dimensional experiment'
for variable in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[variable]='1'
sys.path[:0]=[str(WORK/'AI Outputs/code/core'),str(WORK/'AI Outputs/code/quality'),
              str(WORK/'AI Outputs/analysis_tools'),str(PRIOR/'analysis')]
import numpy as np
import traj, bar, grid, notebook_one, bar_angle, landmark_fits, literature_audit as lit
import bar_poster, fig1_motor, session_speed, cohort_bars, assay_readouts, fixation_learning
import fast_local
fast_local.install(traj)
for mod in (lit,landmark_fits,assay_readouts,fig1_motor):
    mod.REPORT=LegacyReport()
notebook_one.BOOK=Notebook(ROOT/'one_dimension.ipynb')
bar_angle.OLD_NOTEBOOK=WORK/'data/dark-one dimensional experiment/dark_one_dimention.ipynb'
bar_angle.FE=session_speed.FE=WORK
def code(date,meta,test):
    number=int(bar.info(meta,'Sample ID / number'))
    row=COHORT[next(k for k,v in DATES.items() if v==date)+f'{number:02d}']
    assert row['folder']=='one_d_test_'+str(test).zfill(2)
    test=f'{number:02d}'
    return next(k for k,v in DATES.items() if v==date)+test
bar_angle.sample_code=code

def config(sample):
    day=DATES[sample[0]]
    test=COHORT[sample]['test']
    folder=subject(sample)
    meta=(folder/'README.txt').read_text('utf-8-sig')
    assert bar.info(meta,'INVERT_BAR') in ('True','False') and bar.info(meta,'BAR_COUNT')=='1'
    assert '1 experiment=60, 2 end dark=20' in meta and traj.origin_deg(folder)==0
    kind='random' if bar.info(meta,'RANDOM_INITIAL_BAR_ANGLE')=='True' else 'dark'
    if bar.info(meta,'INVERT_BAR')=='False':kind='light'
    assert code(day,meta,test)==sample and '18 deg (8 columns)' in meta
    assert kind==COHORT[sample]['condition']
    fly=dict(sample=sample,test=test,date=day[:4]+'-'+day[4:6]+'-'+day[6:],condition=kind,operator=None,n_trials=10)
    paths=sorted(folder.glob(day+'_trial_??.csv'))
    assert [int(p.stem[-2:]) for p in paths]==list(range(1,11))
    return fly,folder,paths

def pack(data):
    return json.dumps(data,default=lambda v:v.item(),ensure_ascii=False,separators=(',',':'),allow_nan=False)

def cache(job):
    sample,key=job
    out=CACHE/(sample+'_'+key+'.json')
    if out.is_file():return
    f,folder,paths=config(sample)
    test=f['test']
    sample=f['sample']
    print('Starting',job,flush=True)
    if key=='book':
        data=notebook_one.fly_book(f)[1]
    elif key=='fits':
        data=landmark_fits.measure(f)[1]
    elif key=='angle':
        data=bar_angle.compute(folder)[1]
    elif key=='audit':
        data=lit.bar_measure(f)
    elif key=='states':
        data=[]
        for n,p in enumerate(paths,1):
            summary,states,_,null=bar.analyze_trial((WORK,sample,test,f['condition'],n,p))
            _,detail,bins,wins=bar_poster.analyze((WORK,p,sample,n))
            win={r['state']:r for r in states if r['window']=='win'}
            paired={}
            for phase,vals in wins.items():
                if win[phase]['walking_R1'] is None: vals[4]=None
                paired[phase]=bar_poster.rounded(vals)
            paired.update(track=all(wins[s][0]>=18 for s in wins),walk=bool(summary['walking_pair']))
            rec=dict(**detail,paired=paired,cells=[bar_poster.rounded(v) for v in bins])
            data.append(dict(trial=summary,states=states,null=100*null.mean(),poster=rec))
    elif key=='motion':
        records=[fig1_motor.trial_analysis((sample,n,p,63))[1] for n,p in enumerate(paths,1)]
        data=dict(sample=sample,date=f['date'],test=test,condition=f['condition'],
            primary=fig1_motor.fly_summary(records[:3],'dark20'),all_trials=fig1_motor.fly_summary(records,'dark20'),
            late_half=fig1_motor.fly_summary(records[:3],'late10'),trials=records)
    elif key=='extra':
        data=extend(sample)
    else:raise ValueError(key)
    tmp=out.with_suffix('.writing')
    tmp.write_text(pack(data),encoding='utf8')
    tmp.replace(out)
    print('Done',job,flush=True)
def load(test,name):
    return json.loads((CACHE/(test+'_'+name+'.json')).read_text('utf8'))

def compute_sample(job):
    sample,keys=job
    for key in keys:
        cache((sample,key))

def run(tests,keys):
    CACHE.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=min(6,len(tests))) as pool:
        tasks=[pool.submit(compute_sample,(test,keys)) for test in tests]
        for task in tasks:task.result()

def extend(sample):
    f,folder,paths=config(sample)
    test=f['test']
    records=load(sample,'states')
    flat=[r['trial'] for r in records]
    med=median(t['walking_pct'] for t in flat)
    f.update(load(sample,'audit'),median_walking_pct=med,activity_pass=med>=30,independent_id=sample)
    block={}
    trials=[]
    learning=[]
    for n,(rec,path,t) in enumerate(zip(records,paths,f['trials'],strict=True),1):
        summary=rec['trial']
        assert n==t['trial']==summary['trial']
        obs=summary['front_pct']
        block[n]=dict(front_pct=obs,shuffle_front_pct=rec['null'])
        tr=dict(trial=n,init=summary['start_angle_deg'],win={},full={},turning=dict(circling=rec['poster']['loop']))
        for r in rec['states']:
            tr[r['window']][r['state']]={k:r[v] for k,v in [('valid','valid_s'),('walkS','walking_s'),
                    ('R','R1'),('Rwalk','walking_R1'),('angle','bearing_deg'),('prefWalk','walking_bearing_deg'),
                    ('absAngle','mean_abs_bearing_deg')]}
        trials.append(tr)
        t['excess']=obs-rec['null']
        raw=traj.load(path)
        assert np.allclose(raw.initial_bar_angle_deg,tr['init'])
        q=traj.state(raw,1,False,0.)
        mask=q['walk']; dt=q['dt']; walk=dt[mask].sum()
        np.testing.assert_allclose([dt.sum(),walk],[summary['valid_s'],summary['walk_s']])
        assert dt.sum()>=54
        wf=100*dt[mask & (np.abs(q['bar'])<30)].sum()/walk if walk>=5 else None
        learning.append(dict(trial=n,x=(n-1)/9,front=obs,walk=wf,excess=t['excess'],track_ok=True,
                             valid_s=dt.sum(),walk_s=walk,walk_pct=summary['walking_pct'],start_abs=abs(tr['init'])))
    f.update(front=mean(t['front_pct'] for t in flat),shuffle=mean(r['null'] for r in records),
             effective_trials=10,consistent_trials=sum(t['excess']>0 for t in f['trials']))
    f.update(effect=f['front']-f['shuffle'],front_excess_pp=f['front']-f['shuffle'],
             front_pct=f['front'],shuffle_front_pct=f['shuffle'])
    f['front_precision']=lit.precise_front(f) if f['condition']!='light' else {'raw_p':None}
    f.update(raw_p=f['front_precision']['raw_p'],front_raw_p=f['front_precision']['raw_p'],front_bh_p=None)
    for mode,k in [('all',''),('walk','walking_')]:
        c=cohort_bars.concentration(trials,'full','on',mode)
        f['full_pooled_'+k+'r1']=c['pooled']
        f['full_trial_'+k+'r1']=c['mean']
        f['n_full_'+k+'trials']=c['n']
        f['walk_r' if k else 'all_r']=c['mean']
        f['pooled_walk_r' if k else 'pooled_all_r']=c['pooled']
    bars=cohort_bars.session_summary(f,trials)
    f.update(start=bars.get('randomStart',{}).get('startAbs'),late_angle=bars.get('randomStart',{}).get('lateAbs'))
    if f['condition']=='light':
        for t,row in zip(f['trials'],trials,strict=True):
            t['delta_r']=row['win']['on']['R']-row['win']['off']['R']
        f['n_walking_pairs']=sum(t['paired']['walk'] for t in [r['poster'] for r in records])
    _,points,quality=assay_readouts.bar_readouts((f,trials,block))
    session=session_speed.session((sample,folder,flat))[1]
    durations=[sum(vals) for vals in zip(*(t['times'] for t in session['trials']))]
    speed=dict(sample=sample,test=test,condition=f['condition'],date=f['date'],operator=None,trials=10,
               valid_s=durations[0],walk_s=durations[1],turn_s=durations[2],speeds=session['pooled'])
    speed['pass']=f['activity_pass']
    progress=None if f['condition']=='light' else dict(sample=sample,test=test,date=f['date'],fly=sample,operator='',trials=learning,
                  condition=fixation_learning.CONDITION_KEYS[f['condition']],
                  estimates={k:fixation_learning.estimate(learning,k) for k in ('front','walk','excess')})
    return dict(fly=f,bars=bars,points=points,quality=quality,session=session,speed=speed,progress=progress)

if __name__=='__main__':
    tests=sys.argv[1:] or TESTS
    run(tests,['states','audit','motion','book','angle','fits','extra'])

