"""The activity screen applies once per fly. Keep pauses in the primary measure."""
from report_paths import bar_folder
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
import json

from weekly_inputs import ROOT, CACHE, pack, traj, bar, landmark_fits as lm, lit, fixation_learning
from quality import roster
from light_preference import peak_bearing, relative
import numpy as np


def stability(q, start, length):
    """Use tracked time throughout, including pauses in either half."""
    half = length / 2
    a, b = [traj.clip_weights(q['t'], q['dt'], t, t+half) for t in (start, start+half)]
    if min(a.sum(), b.sum()) <= 0:
        raise ValueError('Missing tracked half-window')
    x, y = (peak_bearing(q['bar'], w) for w in (a, b))
    score = np.average(np.cos(np.deg2rad(relative(q['bar'], x))), weights=b)
    return dict(score=float(score), drift=abs(relative(y, x)), first=x, last=y)


def shape(q, start, day, test, trial):
    """Same bins, seed and fit as landmark_fits.measure, with no trial speed screen."""
    h = np.histogram(q['bar_raw'], np.rad2deg(lm.EDGES), weights=q['dt'])[0]
    pva = bar.circular(np.rad2deg(lm.CENTERS), h)[0]
    if pva > .5:
        return 'unimodal_pva'
    mid = start+np.arange(60)+.5
    j = np.searchsorted(q['t'], mid).clip(0, len(q['t'])-1)
    ok = (q['t'][j]>=mid) & (q['t'][j]-q['dt'][j]<=mid)
    x = lm.binned(np.deg2rad(q['bar_raw'][j[ok]]))
    if len(x) < 30:
        raise ValueError('Too few tracked samples for landmark fit')
    rng = np.random.default_rng(np.random.SeedSequence([20190520,int(day),int(test),trial]))
    u = lm.test_fit(x, 1, rng)
    if u['k']>.5:
        if u['borderline']: return 'uncertain'
        if u['p']>.1: return 'unimodal_fit'
    b = lm.test_fit(x, 2, rng)
    return ('uncertain' if b['borderline'] else 'bimodal_fit'
            if b['k']>.5 and b['p']>.1 else 'unclassified')


def measure(meta):
    name, day, test, kind = meta
    from report_paths import archive
    saved=archive(name)
    if saved:return name,saved['all_trials']
    folder = bar_folder(day,test)
    assert traj.origin_deg(folder) == 0
    out = []
    for i, path in enumerate(sorted(folder.glob(day+'_trial_??.csv')),1):
        assert int(path.stem[-2:]) == i
        raw = traj.load(path)
        on, off = (traj.state(raw, s, False, 0.) for s in (1,2))
        start, end = (float(raw.loc[raw.state==s,'time_s'].iloc[0]) for s in (1,2))
        row = dict(trial=i, category=shape(on,start,day,test,i))
        for key, q, edge in [('on',on,end-20), ('off',off,end)]:
            for label, w in [('full',q['dt']),('win',traj.clip_weights(q['t'],q['dt'],edge,edge+20))]:
                assert w.sum()>0
                walk = w*q['walk']
                r, a = bar.circular(q['bar'], w)
                rw, aw = bar.circular(q['bar'], walk)
                row[label+'_'+key] = dict(valid=float(w.sum()),walkS=float(walk.sum()),
                                            R=r,angle=a,Rwalk=rw,prefWalk=aw)
        if kind=='light':
            row.update(cvFull=stability(on,start,60),cvOn=stability(on,end-20,20),cvOff=stability(off,end,20))
        else:
            walk = on['dt']*on['walk']
            row['walkFront'] = (float(100*walk[np.abs(on['bar'])<30].sum()/walk.sum())
                                if walk.sum()>0 else None)
        out.append(row)
    assert len(out)==10
    return name,out


def measures():
    path = CACHE/'all_trials.json'
    if path.exists():
        old=json.loads(path.read_text('utf8'))
        if set(old)=={m[0] for m in roster() if m[3]!='grid'}:return old
    path.parent.mkdir(exist_ok=True)
    sessions = [r for r in roster() if r[3]!='grid']
    sessions.sort(key=lambda m:m[3]!='light')
    data = {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name, rows in pool.map(measure,sessions):
            data[name] = rows
            print('All trials',name,len(rows),flush=True)
    path.write_text(pack(data),encoding='utf8')
    return data


def concentration(rows, moving):
    r, angle, duration = (('Rwalk','prefWalk','walkS') if moving else ('R','angle','valid'))
    # A zero walking duration has no circular direction. Never encode it as R = 0.
    used = [t for t in rows if t[duration] > 0]
    if not used:
        return dict(n=0, mean=None, equal=None, pooled=None, angle=None)
    z = np.array([t[r]*np.exp(1j*np.deg2rad(t[angle] or 0)) for t in used])
    weighted = np.average(z, weights=[t[duration] for t in used])
    return dict(n=len(used), mean=mean(t[r] for t in used), equal=float(abs(z.mean())),
                pooled=float(abs(weighted)), angle=float(np.angle(weighted,deg=True)))


def update_inputs(flies, js, fits, plate):
    records = measures()
    bars = {r['sample']:r for r in js['cohort-bars-data']}
    learning = {r['sample']:r for r in js['fixation-learning-data']['sessions']}
    bright = {r['sample']:r for r in plate['light']['flies']}
    for f in flies:
        if f['condition']=='grid':
            continue
        k = f['sample']
        rows = records[k]
        assert len(rows)==len(f['trials'])==f['n_trials']
        for t, fit in zip(rows, fits[k], strict=True):
            assert t['trial']==fit['trial']
            if fit['category']!='activity':
                assert fit['category']==t['category'], (k,t['trial'],fit['category'],t['category'])
            fit['category'] = t['category']
        for phase, values in bars[k]['phases'].items():
            for mode in ('all','walk'):
                fresh = concentration([r[phase] for r in rows],mode=='walk')
                if mode=='all':
                    # Check the legacy paired-window result using its original 18 s mask.
                    # Weekly all-trial panels below retain each valid interval of the ten trials.
                    legacy=[r for r in rows if not phase.startswith('win_') or min(r[u]['valid'] for u in ('win_on','win_off'))>=18]
                    assert len(legacy)==values[mode]['n'],(k,phase)
                    np.testing.assert_allclose(concentration([r[phase] for r in legacy],False)['mean'], values[mode]['mean'],atol=2e-5)
                values[mode] = fresh
        if f['condition']!='light':
            session = learning[k]
            for t, s in zip(rows,session['trials'],strict=True):
                assert t['trial']==s['trial']
                s['walk'] = t['walkFront']
            session['estimates']['walk'] = fixation_learning.estimate(session['trials'],'walk')
            continue
        points = js['assay-readouts']['flies'][k]
        for r,t,p in zip(rows, f['trials'],points,strict=True):
            assert t['trial']==p['trial']==r['trial']
            pref = p['preference']
            for field in ('cvFull','cvOn','cvOff'):
                pref[field] = r[field]
            for field,phase in [('full','full_on'),('on','win_on'),('off','win_off')]:
                pref[field].update(r=r[phase]['R'],rw=r[phase]['Rwalk'])
            pair = [r['win_'+s]['R'] for s in ('on','off')]
            walk = [r['win_'+s]['Rwalk'] for s in ('on','off')]
            np.testing.assert_allclose(pair,p['pair_all'],atol=2e-5,err_msg=f'{k} trial {r["trial"]}')
            if p['pair_walk'] is not None:
                np.testing.assert_allclose(walk,p['pair_walk'],atol=2e-5)
            delta = pair[0]-pair[1]
            p.update(pair_all=pair,pair_walk=walk if None not in walk else None,delta=delta)
            t.update(delta_r=delta, on_r=pair[0], off_r=pair[1],
                     walk_on=walk[0], walk_off=walk[1],
                     walk_delta=walk[0]-walk[1] if None not in walk else None,
                     bearing_all=r['full_on']['angle'], full_r=r['full_on']['R'])
        differences = [t['delta_r'] for t in f['trials']]
        on,off = [mean(t[s+'_r'] for t in f['trials']) for s in ('on','off')]
        # The historical paired_on/off fields were averaged over walking-eligible
        # trials. The per-trial full-time values were checked directly above.
        f.update(on=on,off=off,paired_on=on,paired_off=off,paired_delta=on-off,
                 effect=mean(differences), raw_p=lit.sign_flip_p(differences),
                 effective_trials=len(differences),consistent_trials=sum(v>0 for v in differences))
        walked = [t for t in f['trials'] if t['walk_delta'] is not None]
        won,woff = [mean(t['walk_'+s] for t in walked) if walked else None for s in ('on','off')]
        f.update(n_walking_pairs=len(walked), paired_walking_on=won, paired_walking_off=woff,
                 paired_walking_delta=won-woff if walked else None)
        bright[k].update(all_on_r=on,all_off_r=off,on_r=won,off_r=woff,n_pairs=len(walked),
                         delta_on_minus_off=f['effect'])


def light_summary(audit):
    group = [f for f in audit['flies'] if f['condition']=='light' and audit['qc'][f['sample']]['keep']]
    trials = [t for f in group for t in f['trials']]
    walk = [t for t in trials if t['walk_delta'] is not None]
    return dict(n=len(group), total=len(trials), positive=sum(t['delta_r']>0 for t in trials),
                on=mean(f['on'] for f in group),off=mean(f['off'] for f in group),
                walk_n=len(walk),walk_positive=sum(t['walk_delta']>0 for t in walk),
                won=mean(f['paired_walking_on'] for f in group if f['n_walking_pairs']),
                woff=mean(f['paired_walking_off'] for f in group if f['n_walking_pairs']))


if __name__=='__main__':
    measures()
