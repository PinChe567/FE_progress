"""Measure walking continuity and turn availability during the common 20-s dark phase.

Panel C uses the first three trials of each fly; additional trial and late-window
estimates check sensitivity. All estimates retain the same fly identifiers.
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

import numpy as np
import pandas as pd

from grid import omega, state
from traj import bouts, clip_weights


REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / 'data'
SPEED_THRESHOLDS = (10, 20, 40)
MIN_TURN_S = 0.1
TRACKED_FRACTION = 0.9


def bout_sums(mask, values, segments):
    if not mask.any():
        return np.array([], dtype=float)
    # Split not only at tracking gaps, but at any intervening non-walking frame.
    ii = np.flatnonzero(mask)
    first = np.r_[0, np.flatnonzero((np.diff(ii) != 1) | (np.diff(segments[ii]) != 0)) + 1]
    return np.add.reduceat(values[ii], first)


def measure(q, yaw, start, length):
    dt = clip_weights(q['t'], q['dt'], start, start + length)
    valid = float(dt.sum())
    out = dict(valid_s=valid, eligible=valid>=TRACKED_FRACTION*length)
    if not out['eligible']:
        return out
    walk = bouts((dt>0) & (q['vf']>0.5), dt, q['seg'], 0.2)
    walk_s = float(dt[walk].sum())
    durations = bout_sums(walk, dt, q['seg'])
    if not np.isclose(durations.sum(), walk_s):
        raise ValueError('Inconsistent duration of walking bouts')
    turns, max_excursion = {}, {}
    for threshold in SPEED_THRESHOLDS:
        signs = {}
        for label, sign in (('negative', -1), ('positive', 1)):
            turning = bouts((dt>0) & (sign*yaw>threshold), dt, q['seg'], MIN_TURN_S)
            signs[label] = float(dt[turning].sum())
            if threshold==20:
                angles = bout_sums(turning, sign*yaw*dt, q['seg'])
                max_excursion[label] = float(angles.max()) if len(angles) else 0.
        turns[str(threshold)] = signs
    out.update(walk_s=walk_s, walk_pct=100*walk_s/valid,
               walk_speed_mm_s=float(np.average(q['vf'][walk], weights=dt[walk])) if walk_s else None,
               longest_walk_s=float(durations.max()) if len(durations) else 0.,
               turns=turns, max_turn_excursion_deg=max_excursion)
    return out


def trial_analysis(job):
    sample, trial, path, dark_start = job
    fields = ['time_s','delta_time_s','z_az_deg','x_mm','y_mm','state']
    raw = pd.read_csv(path, usecols=fields)
    before = raw.loc[raw.state==0,'z_az_deg'].dropna()
    heading_locked = bool(len(before) and before.nunique()==1)
    dark = raw.loc[raw.state==2]
    if len(dark)<2 or abs(dark.time_s.min()-dark_start)>1 or abs(dark.time_s.max()-dark_start-20)>1:
        raise ValueError(f'{path}: end-dark recording and schedule differ')
    q = state(raw, 2, False, 0)
    yaw = omega(q)
    return (sample, dict(trial=trial, initial_heading_fixed=heading_locked,
                         dark20=measure(q,yaw,dark_start,20), late10=measure(q,yaw,dark_start+10,10)))


def fly_summary(records, window):
    use = [r[window] for r in records if r[window]['eligible']]
    if not use:
        return None
    counts = {}
    for threshold in SPEED_THRESHOLDS:
        turns = [r['turns'][str(threshold)] for r in use]
        counts[str(threshold)] = sum(t['positive']>0 and t['negative']>0 for t in turns)
    excursion = {str(angle):sum(min(r['max_turn_excursion_deg'].values())>=angle for r in use)
                 for angle in (10,20)}
    rates = {}
    for direction in ('positive','negative'):
        rates[direction+'_turn_s'] = mean(r['turns']['20'][direction] for r in use)
        rates[direction+'_turn_pct'] = mean(100*r['turns']['20'][direction]/r['valid_s'] for r in use)
    speeds = [r['walk_speed_mm_s'] for r in use if r['walk_speed_mm_s'] is not None]
    return dict(n_trials=len(use), valid_s=sum(r['valid_s'] for r in use),
                walk_pct=mean(r['walk_pct'] for r in use),
                walk_speed_mm_s=mean(speeds) if speeds else None, n_speed_trials=len(speeds),
                longest_walk_s=median(r['longest_walk_s'] for r in use),
                bidirectional_n=counts['20'], both_directions_by_threshold=counts,
                both_directions_by_excursion_deg=excursion, **rates)


def group_summary(flies, scope):
    use = [f[scope] for f in flies if f[scope] is not None]
    out = dict(n_flies=len(use), n_trials=sum(r['n_trials'] for r in use),
               any_bidirectional_n=sum(r['bidirectional_n']>0 for r in use),
               all_bidirectional_n=sum(r['bidirectional_n']==r['n_trials'] for r in use),
               n_bidirectional_trials=sum(r['bidirectional_n'] for r in use),
               any_bidirectional_by_threshold={str(k):sum(r['both_directions_by_threshold'][str(k)]>0 for r in use)
                                               for k in SPEED_THRESHOLDS},
               any_bidirectional_by_excursion_deg={str(k):sum(r['both_directions_by_excursion_deg'][str(k)]>0 for r in use)
                                                   for k in (10,20)},
               n_trials_bidirectional_by_excursion_deg={str(k):sum(r['both_directions_by_excursion_deg'][str(k)] for r in use)
                                                        for k in (10,20)},
               n_median_longest_at_least_1s=sum(r['longest_walk_s']>=1 for r in use),
               n_median_longest_at_least_2s=sum(r['longest_walk_s']>=2 for r in use))
    for field in ('longest_walk_s','walk_pct','walk_speed_mm_s','positive_turn_pct','negative_turn_pct'):
        vals = [r[field] for r in use if r[field] is not None]
        if vals:
            lo,q1,mid,q3,hi = map(float,np.percentile(vals,[0,25,50,75,100]))
            out[field] = dict(n=len(vals),median=mid,q1=q1,q3=q3,min=lo,max=hi,mean=mean(vals))
    return out


def build(flies, refresh_date=None):
    destination = DATA/'fig1_motor.json'
    kept = {}
    if refresh_date:
        cache = json.loads(destination.read_text(encoding='utf8'))
        kept = {r['sample']: r for r in cache['flies'] if r['date'] != refresh_date}
        if refresh_date not in {fly['date'] for fly in flies}:
            raise ValueError(f'No formal recordings on {refresh_date}')
    jobs = []
    for fly in flies:
        if refresh_date and fly['date'] != refresh_date:
            previous = kept.get(fly['sample'], {})
            if (previous.get('date'), previous.get('test'), previous.get('condition'),
                len(previous.get('trials', []))) != (fly['date'], fly['test'], fly['condition'], fly['n_trials']):
                raise ValueError(f"Missing matching cached dark windows for {fly['sample']}; rebuild without --date")
            continue
        day = fly['date'].replace('-','')
        if fly['condition']=='grid':
            directory, prefix, end_dark = 'light grid', 'light_grid_optomotor_test_', 258
        else:
            directory, prefix, end_dark = 'one dimensional experiment', 'one_d_test_', 63
        folder = REPORT.parent/'data'/directory/day/(prefix+fly['test'])
        meta = (folder/'README.txt').read_text(encoding='utf-8-sig')
        if f'0 init dark=3, 1 experiment={end_dark-3}, 2 end dark=20' not in meta:
            raise ValueError(f'Unexpected stimulus timing in {folder}')
        paths = sorted(folder.glob(day+'_trial_[0-9][0-9].csv'))
        trial_ids = [int(p.stem[-2:]) for p in paths]
        if trial_ids!=list(range(1,fly['n_trials']+1)):
            raise ValueError(f'Incomplete or duplicate trial files in {folder}')
        jobs.extend((fly['sample'],i,p,end_dark) for i,p in zip(trial_ids,paths))
    by_fly = {f['sample']:[] for f in flies}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for sample, trial in pool.map(trial_analysis,jobs):
            by_fly[sample].append(trial)
    output = []
    for fly in flies:
        if fly['sample'] in kept:
            output.append(kept[fly['sample']])
            continue
        records = by_fly[fly['sample']]
        first_three = records[:3]
        output.append(dict(sample=fly['sample'],date=fly['date'],test=fly['test'],condition=fly['condition'],
                           primary=fly_summary(first_three,'dark20'),all_trials=fly_summary(records,'dark20'),
                           late_half=fly_summary(first_three,'late10'),trials=records))
    result = dict(turn_thresholds_deg_s=SPEED_THRESHOLDS, min_turn_s=MIN_TURN_S,
                  min_walk_mm_s=0.5,min_walk_s=0.2,tracked_fraction=TRACKED_FRACTION,
                  flies=output,summary={name:group_summary(output,name) for name in ('primary','all_trials','late_half')})
    destination.write_text(json.dumps(result,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', help='Refresh YYYY-MM-DD and reuse the saved dark windows for other dates.')
    build(json.loads((DATA/'combined.json').read_text(encoding='utf8'))['flies'], parser.parse_args().date)
