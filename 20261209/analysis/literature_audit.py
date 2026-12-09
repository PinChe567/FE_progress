"""Recompute paper-comparable behavioral readouts from the formal fly roster.

Only small fly and trial summaries are written. Published individual comparisons
use the existing fixed-revision tables. Frame-based measurements use the original
recordings and the same tracking, sign, gap and display conventions as the report.
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta

import grid
import traj
from bar import circular
from bar_shuffle import shuffle_front
from cohort_bars import archived_trials, eligible, new_trials
from cohort_grid import source_files
from combine import PREVIOUS, decode_csv, multiple_testing, pinned_reader, read_new


REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / 'data'


def read_json(name):
    return json.loads((DATA / name).read_text(encoding='utf-8-sig'))


def average(values):
    values = [x for x in values if x is not None]
    return float(np.mean(values)) if values else None


def sign_sums(values):
    sums = np.zeros(1)
    for v in values:
        sums = np.concatenate((sums + v, sums - v))
    return sums


def sign_flip_p(differences):
    """Exact upper-tail probability, including ties. At most 36 sign pairs here."""
    d = np.asarray(differences, dtype=float)
    if d.size == 0:
        return None
    left, right = np.array_split(d, 2)
    a = sign_sums(left)
    b = np.sort(sign_sums(right))
    tol = 1e-12 * max(1., np.abs(d).sum())
    exceed = (len(b) - np.searchsorted(b, d.sum() - a - tol)).sum(dtype=np.int64)
    return float(exceed / (len(a) * len(b)))


def grating_measure(fly):
    pairs, trials, first_last = [], [], []
    published = {(int(r['trial']),int(r['epoch'])):r for r in fly['epochs']}
    assert len(published)==fly['n_trials']*24
    for i, (raw_path, schedule_path) in enumerate(source_files(fly), 1):
        q = traj.state(traj.load(raw_path), 1, False, 0)
        t, dt, yaw = q['t'], q['dt'], grid.omega(q)
        schedule = pd.read_csv(schedule_path).query("kind == 'motion'")
        conditions, forward_changes, early_1hz, late_1hz = {}, [], [], []
        for row in schedule.itertuples():
            start, sign = row.t_start_trial_s, int(row.direction)
            assert row.duration_s == 5 and sign in (-1, 1)
            def wmean(values, a, b):
                return grid.weighted(values, dt, grid.interval(t, start+a, start+b))
            src = published[i, int(row.trial_idx)+1]
            np.testing.assert_allclose([start,sign*row.speed_deg_s,wmean(yaw,0,5)],
                                       [float(src[k]) for k in ('start_s','grating_deg_s','fly_deg_s')],atol=.005)
            response = float(src['fly_deg_s'])
            key = (int(row.block_rep), float(row.speed_deg_s))
            bucket = conditions.setdefault(key, {})
            if sign in bucket:
                raise ValueError(f'Duplicate randomized condition: {raw_path}, {key}')
            bucket[sign] = response
            forward_changes.append(wmean(q['vf'], -5, 0) - wmean(q['vf'], 0, 5))
            if np.isclose(row.tf_hz, 1):
                early_1hz.append(sign * wmean(yaw, 0, .5))
                late_1hz.append(sign * wmean(yaw, 1, 5))
        assert len(conditions) == 12 and all(set(x) == {-1, 1} for x in conditions.values())
        contrasts = [(x[1] - x[-1]) / 2 for x in conditions.values()]
        pairs.extend(contrasts)
        trials.append(dict(trial=i, effect=average(contrasts), slowing=average(forward_changes),
                           early=average(early_1hz), late=average(late_1hz)))
        first_last.append((len(early_1hz), len(late_1hz)))
    assert all(n == (4, 4) for n in first_last)
    effect = average(pairs)
    np.testing.assert_allclose(effect, average(np.sign(float(r['grating_deg_s'])) * float(r['fly_deg_s']) for r in published.values()), atol=1e-5)
    return dict(effect=effect, raw_p=sign_flip_p(pairs), effective_trials=len(trials), pairs=len(pairs),
                consistent_trials=sum(t['effect'] > 0 for t in trials), trials=trials,
                slowing=average(t['slowing'] for t in trials), early=average(t['early'] for t in trials),
                late=average(t['late'] for t in trials))


def axial_summary(seconds):
    """Six opposite-bin pairs, from panel 12 of one_dimension.ipynb."""
    if sum(seconds) == 0:
        return None, None
    weights = np.square((seconds[:6]+seconds[6:])/sum(seconds))
    v = np.dot(weights, np.exp(2j*np.deg2rad([0,30,60,90,-60,-30])))
    fa = float((np.angle(v,deg=True)/2+90)%180-90) if abs(v)>1e-10*weights.sum() else None
    return fa, float(2*abs(v)/(weights.sum()+abs(v)))


def steering(q):
    """Change in bearing towards the front over the next 250 ms while walking."""
    t, a = q['t'], q['bar_raw']
    idx = np.minimum(np.searchsorted(t, t+.25),len(t)-1)
    span = t[idx]-t
    ok = q['walk'] & (np.abs(a)>=10) & (np.abs(a)<=90) & (q['seg']==q['seg'][idx]) & (span>=.25-1e-8) & (span<=.30)
    w = q['dt'][ok]
    if w.sum() < 1:
        return None
    delta = (a[idx[ok]]-a[ok]+180)%360-180
    return float(np.average(-np.sign(a[ok])*delta/span[ok],weights=w))


def time_quantile(x, weights, q):
    order = np.argsort(x)
    cumulative = weights[order].cumsum()
    return float(x[order[np.searchsorted(cumulative, q*cumulative[-1])]])


def speed_strata(pieces):
    """Collie Fig. 5B–D analogue within a fly, with an endogenous bar position."""
    velocity, angle, yaw, dt = np.concatenate(pieces, axis=1)
    if not len(dt):
        return None
    lower, upper = [time_quantile(velocity,dt,q) for q in (1/3,2/3)]
    if lower >= upper:
        return None
    result = {}
    for key, mask in [('slow',velocity<=lower),('fast',velocity>=upper)]:
        seconds = float(dt[mask].sum())
        front = mask & (np.abs(angle)<60)
        inertia = np.sum(dt[front]*angle[front]**2)
        slope = float(np.sum(dt[front]*angle[front]*yaw[front])/inertia) if dt[front].sum()>=5 and inertia>0 else None
        result[key] = dict(seconds=seconds, threshold=lower if key=='slow' else upper,
                           median_error=time_quantile(np.abs(angle[mask]),dt[mask],.5) if seconds>=5 else None,
                           slope=slope)
    return result


def bar_measure(fly):
    day = fly['date'].replace('-', '')
    folder = REPORT.parent/'data/one dimensional experiment'/day/('one_d_test_'+fly['test'])
    origin = traj.origin_deg(folder)
    assert origin == 0
    trials, densities = [], []
    axial_all, axial_walk = np.zeros(12), np.zeros(12)
    speed_pieces = []
    for path in sorted(folder.glob(day+'_trial_[0-9][0-9].csv')):
        raw = traj.load(path)
        q = traj.state(raw, 1, False, origin)
        t, dt, angle = q['t'], q['dt'], q['bar_raw']
        onset = float(raw.loc[raw.state.eq(1), 'time_s'].iloc[0])
        def window(a, b):
            return traj.clip_weights(t, dt, onset+a, onset+b)
        w20 = window(0, 20)
        first, last = window(0, 30), window(30, 60)
        if min(w20.sum(),first.sum(),last.sum()) <= 0:
            raise ValueError(f'Entire angle window missing: {path}')
        def front(w, width):
            return float(100*w[np.abs(angle) < width].sum()/w.sum())
        density, _ = np.histogram(angle, np.arange(-180, 181, 10), weights=w20)
        densities.append(100 * density / density.sum())
        # Fig. 1 of Green et al. and local bout-restricted version use distinct masks.
        green_w = dt * (q['vf'] >= .5)
        green_r, green_angle = circular(q['bar'], green_w)
        local_r, local_angle = circular(q['bar'], dt*q['walk'])
        walk_s = float(dt[q['walk']].sum())
        # Haberkern et al. Fig. 3 uses 20-degree bins; this is the sufficient
        # PVA branch on moving frames, without assigning the model-fit branches.
        moving = dt * (q['speed'] > 2)
        move_pct = float(100*moving.sum()/dt.sum())
        bins = np.arange(-180, 181, 20)
        hist = np.histogram(angle, bins=bins, weights=moving)[0]
        pva, _ = circular((bins[:-1]+bins[1:])/2, hist)
        hist_all = np.histogram(angle,bins=bins,weights=dt)[0]
        pva_all, _ = circular((bins[:-1]+bins[1:])/2, hist_all)
        angles12 = np.floor(((q['bar'] % 360 + 15) % 360)/30).astype(int)
        axial_all += np.bincount(angles12,weights=dt,minlength=12)
        axial_walk += np.bincount(angles12,weights=dt*q['walk'],minlength=12)
        if fly['condition'] in ('dark','random'):
            active = q['vf']>1
            speed_pieces.append(np.array([q['vf'][active],angle[active],grid.omega(q)[active],dt[active]]))
        n = int(path.stem[-2:])
        trials.append(dict(trial=n, walk_s=walk_s, green_r=green_r, green_angle=green_angle,
                           walk_r=local_r if walk_s>=5 else None,
                           walk_angle=local_angle if walk_s>=5 else None,
                           all_r=circular(q['bar'],dt)[0], front10=front(w20,10), front30=front(w20,30),
                           track20=float(w20.sum()), track_first=float(first.sum()), track_last=float(last.sum()),
                           first30=front(first,30), last30=front(last,30),
                           mean_forward20=float(np.average(q['vf'],weights=w20)),
                           steer=steering(q), move_pct=move_pct, pva=pva, pva_all=pva_all, hab_eligible=move_pct>20,
                           hab_pva=bool(move_pct>20 and pva is not None and pva>.5)))
    if len(trials) != fly['n_trials']:
        raise ValueError(f'Raw trial count mismatch for {fly["sample"]}')
    well20 = [r for r in trials if r['track20']>=18]
    return dict(trials=trials, front10=average(r['front10'] for r in trials),
                front30=average(r['front30'] for r in trials),
                density=np.mean(densities,axis=0).tolist(), n_well20=len(well20),
                well_front10=average(r['front10'] for r in well20),well_front30=average(r['front30'] for r in well20),
                first30=average(r['first30'] for r in trials), last30=average(r['last30'] for r in trials),
                green_r=average(r['green_r'] for r in trials), n_green=sum(r['green_r'] is not None for r in trials),
                hab_n=sum(r['hab_eligible'] for r in trials), hab_positive=sum(r['hab_pva'] for r in trials),
                n_fast=sum(r['mean_forward20']>=4 for r in trials),
                hab_all_positive=sum(r['hab_eligible'] and r['pva_all']>.5 for r in trials),
                steer=average(r['steer'] for r in trials), steer_n=sum(r['steer'] is not None for r in trials),
                axial_all=axial_summary(axial_all), axial_walk=axial_summary(axial_walk),
                speed_strata=speed_strata(speed_pieces) if speed_pieces else None)


def frames(fly):
    return grating_measure(fly) if fly['condition']=='grid' else bar_measure(fly)


def precise_front(fly):
    """Estimate the upper tail of the same per-fly null used for the archived plots."""
    draws = 99999
    day = fly['date'].replace('-', '')
    test = fly['test']
    folder = REPORT.parent/'data/one dimensional experiment'/day/('one_d_test_'+test)
    paths = sorted(folder.glob(day+'_trial_[0-9][0-9].csv'))
    assert len(paths) == fly['n_trials']
    summed, measured = np.zeros(draws), []
    for path in paths:
        q = traj.state(traj.load(path), 1, False, 0.)
        trial = int(path.stem[-2:])
        rng = np.random.default_rng(np.random.SeedSequence([20261209, int(day), int(test), trial]))
        measured.append(100*np.average(np.abs(q['bar'])<30,weights=q['dt']))
        for start in range(0,draws,5000):
            batch = min(5000,draws-start)
            summed[start:start+batch] += shuffle_front(q,rng,batch,vectorized=True)
    observed = np.mean(measured)
    np.testing.assert_allclose(observed, fly['front'], atol=.00005)
    null = 100*summed/len(paths)
    hits = int(np.count_nonzero(null>=observed))
    p = (1+hits)/(draws+1)
    lo = float(beta.ppf(.025,hits,draws-hits+1)) if hits else 0.
    hi = float(beta.ppf(.975,hits+1,draws-hits)) if hits<draws else 1.
    print(f"{fly['sample']} {hits}/{draws} nulls at or above observation, p={p:.6f}",flush=True)
    return dict(draws=draws, hits=hits, raw_p=p, mc_ci=[lo,hi], null_mean=float(np.mean(null)))


def build(day=None):
    roster = read_json('combined.json')['flies']
    epochs = decode_csv(pinned_reader()(PREVIOUS+'/grating_epochs.csv')) + read_new('grating_epochs.csv')
    for fly in roster:
        if fly['condition']=='grid':
            fly['epochs'] = [r for r in epochs if r['sample']==fly['sample']]
    b = read_json('fig1_behavior.json')
    existing = {f['sample']:f for group in ('grating','light','dark') for f in b[group]['flies']}
    archived = archived_trials(None)
    archived.update(new_trials())
    front_trials = pd.read_csv(DATA/'fixation_recent_trials.csv')
    cached = {f['sample']:f for f in read_json('literature_audit.json')['flies']} if day else {}
    refresh = [f for f in roster if not day or f['date']==day]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for fly, values in zip(refresh, pool.map(frames, refresh)):
            sample = fly['sample']
            ref = existing[sample]
            kind = fly['condition']
            row = {k:fly[k] for k in ('sample','test','date','condition','n_trials','activity_pass','median_walking_pct')}
            row.update(values)
            if kind == 'grid':
                row.update(oi=ref['oi'], aligned_raw=average(ref['aligned_raw']))
                for t, src in zip(row['trials'], ref['trials']):
                    assert t['trial'] == src['trial']
                    t['oi'] = src['oi']
            else:
                np.testing.assert_allclose(row['front10'], ref['front10']['first20']['mean_trial_pct'], atol=.00001)
                row.update(walk_r=ref['full_on_trial_walk_r'], all_r=ref['full_on_trial_r'],
                           pooled_walk_r=ref['full_on_pooled_walk_r'], pooled_all_r=ref['full_on_pooled_r'])
                if kind=='light':
                    delta = {}
                    for t in archived[sample, fly['test']]:
                        if eligible(t,'win','on','walk'):
                            delta[int(t['trial'])] = float(t['win']['on']['Rwalk'] - t['win']['off']['Rwalk'])
                    for t in row['trials']:
                        t['delta_r'] = delta.get(t['trial'])
                    effect = average(delta.values())
                    np.testing.assert_allclose(effect, fly['paired_walking_delta'], atol=.00002)
                    row.update(effect=effect, raw_p=sign_flip_p(list(delta.values())), effective_trials=len(delta),
                               consistent_trials=sum(d>0 for d in delta.values()), on=ref['on_r'], off=ref['off_r'])
                else:
                    block = front_trials[front_trials['sample'].eq(sample)].set_index('trial')
                    assert len(block) == len(row['trials'])
                    for t in row['trials']:
                        z = block.loc[t['trial']]
                        t['excess'] = float(z.front_pct - z.shuffle_front_pct)
                    row.update(effect=fly['front_excess_pp'], raw_p=fly['front_raw_p'], effective_trials=len(block),
                               consistent_trials=sum(t['excess']>0 for t in row['trials']),
                               front=ref['front_pct'], shuffle=ref['shuffle_front_pct'], bh12=ref['bh'],
                               start=ref.get('start_abs_deg'), late_angle=ref.get('late_abs_deg'))
                    np.testing.assert_allclose(average(t['excess'] for t in row['trials']),row['effect'],atol=.001)
            cached[sample]=row
    rows=[cached[f['sample']] for f in roster]
    for row,fly in zip(rows,roster):
        assert all(row[k]==fly[k] for k in ('date','test','condition','n_trials'))
        if fly['condition'] in ('dark','random'):
            row['bh12']=fly['front_bh_p']
    finish(rows,day)


def finish(rows,day=None):
    dark = [f for f in rows if f['condition'] in ('dark','random') and (not day or f['date']==day or 'front_precision' not in f)]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for f, result in zip(dark, pool.map(precise_front,dark)):
            f.setdefault('original_front_p',f['raw_p'])
            f['front_precision'] = result
            f['raw_p'] = result['raw_p']
    write_summary(rows)


def refresh_grating():
    rows = read_json('literature_audit.json')['flies']
    epochs = decode_csv(pinned_reader()(PREVIOUS+'/grating_epochs.csv')) + read_new('grating_epochs.csv')
    for fly in rows:
        if fly['condition'] != 'grid':
            continue
        source = [r for r in epochs if r['sample'] == fly['sample']]
        result = grating_measure(dict(fly, epochs=source))
        indices = {t['trial']: t['oi'] for t in fly['trials']}
        for t in result['trials']:
            t['oi'] = indices[t['trial']]
        np.testing.assert_allclose(result['effect'], fly['aligned_raw'], atol=1e-5)
        fly.update(result)
    write_summary(rows)


def write_summary(rows):
    pvalues = [f['raw_p'] if f['raw_p'] is not None else 1.0 for f in rows]
    original = [f.get('original_front_p',p) for f,p in zip(rows,pvalues)]
    for f,p in zip(rows,multiple_testing(original,'holm')):
        f['original_holm20']=p if f['raw_p'] is not None else None
    for f, corrected in zip(rows, multiple_testing(pvalues,'holm')):
        f['holm_n']=len(rows)
        f['holm20'] = corrected if f['raw_p'] is not None else None
        f['supported'] = f['effect'] is not None and f['effect']>0 and f['holm20'] is not None and f['holm20']<.05
    groups = group_results(rows)
    target = DATA/'literature_audit.json'
    packed = json.dumps(dict(flies=rows, groups=groups), ensure_ascii=False,
                        separators=(',',':'), allow_nan=False)
    temporary = target.with_suffix('.writing')
    temporary.write_text(packed,encoding='utf8')
    temporary.replace(target)
    for f in rows:
        print(f['sample'], f['condition'], round(f['effect'],4), f['raw_p'], f['holm20'], flush=True)


def group_results(rows):
    groups = {}
    for kind in ('grid','light','dark','random'):
        subset = [f for f in rows if f['condition']==kind]
        n = sum(f['effect'] is not None for f in subset)
        k = sum(f['effect'] is not None and f['effect']>0 for f in subset)
        lo = float(beta.ppf(.025,k,n-k+1)) if k else 0.
        hi = float(beta.ppf(.975,k+1,n-k)) if k<n else 1.
        effects = [f['effect'] for f in subset if f['effect'] is not None]
        groups[kind] = dict(n=n, positive=k, ci95=[lo,hi], strict=sum(f['supported'] for f in subset),
                            mean=average(effects), raw_p=sign_flip_p(effects))
    for grp, padj in zip(groups.values(),multiple_testing([g['raw_p'] for g in groups.values()],'holm')):
        grp['holm4']=padj
    return groups


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grid-only',action='store_true',help='Refresh measured grating yaw and the joint Holm adjustment.')
    parser.add_argument('--refine-front-only',action='store_true',help='Reuse other saved trial measures and rerun all seven dark-bar nulls.')
    parser.add_argument('--date',help='Recompute raw measures for this ISO date and adjust across the complete cohort.')
    args=parser.parse_args()
    if args.grid_only:
        refresh_grating()
    elif args.refine_front_only:
        finish(read_json('literature_audit.json')['flies'])
    else:
        build(args.date)
