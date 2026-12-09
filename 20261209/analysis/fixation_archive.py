"""Extract ordered ON-phase fixation from historical upright single-dark-bar trials.

Run from any directory with `python -B fixation_archive.py`. The historical
session/identity audit comes from the previous report's pinned Git revision.
The early program did not log the bar's contrast or arena origin consistently.
The provenance for each assignment is retained in the session census.
"""
import argparse
import csv
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np

from bar_shuffle import shuffle_front
from combine import PREVIOUS, decode_csv, pinned_reader


REPORT = Path(__file__).resolve().parents[1]
WORKSPACE = REPORT.parent
SYS_CORE = WORKSPACE / 'AI Outputs' / 'code' / 'core'
sys.path.insert(0, str(SYS_CORE))
import traj


def session_metadata(record):
    alias = record['alias']
    pilot = alias.startswith('P')
    folder = WORKSPACE / record['relative']
    text = (folder / 'README.txt').read_text(encoding='utf-8-sig', errors='replace')
    formal_origin = bool(re.search(r'(?m)^\s*(?:-\s*)?in_x:', text))
    origin = traj.origin_deg(folder) if formal_origin else 0.0
    if not pilot and not formal_origin:
        raise ValueError(f'Missing formal origin for {alias}')
    random = record['matched_condition'] == 'dark_random'
    if random and 'RANDOM_INITIAL_BAR_ANGLE: True' not in text:
        raise ValueError(f'Missing randomized start evidence for {alias}')
    day = folder.parent / 'README.txt'
    if 'INVERT_BAR: True' in text:
        contrast = 'Session README explicitly identifies inverted contrast (dark bar).'
    elif pilot and day.exists() and 'dark bar' in day.read_text(encoding='utf-8-sig', errors='replace').lower():
        contrast = 'Same-date README directly identifies this test as dark bar.'
    elif pilot:
        contrast = 'Dark-bar archive folder, pinned historical session audit and handoff A16.1; session README omits polarity.'
    else:
        contrast = 'Pinned historical session audit and prior dark-bar session verification.'
    direction_eligible = int(alias not in {'D1', 'D2'})
    session = dict(session_id='old_'+alias, fly_id=record['sample'], sample=record['sample'],
                   test=folder.name.rsplit('_', 1)[-1], date=datetime.strptime(record['date'], '%Y%m%d').date().isoformat(),
                   condition='random_start' if random else 'fixed', cohort='pilot_120s' if pilot else 'old_60s',
                   nominal_s=120 if pilot else 60, n_planned=int(record['n_trials']),
                   direction_eligible=direction_eligible,
                   quality_note='' if direction_eligible else 'Known forward-to-yaw tracking coupling (decisions.json).')
    census = dict(**session, status='included' if direction_eligible else 'descriptive_only',
                  source=record['relative'], contrast_evidence=contrast,
                  origin_evidence='Session README in_x/in_y' if formal_origin else 'Handoff A16.1 default (60, 0); not saved by early program.',
                  start_evidence=('Session README and per-trial initial_bar_angle_deg.' if 'RANDOM_INITIAL_BAR_ANGLE' in text else
                                  'No random start in historical protocol; raw pre-stimulus initial heading checked for every trial.'),
                  fly_identity=record['identity_note'])
    return session, census, origin, folder


def analyze_trial(job):
    meta, origin, path, trial = job
    raw = traj.load(path)
    if 'initial_bar_angle_deg' in raw:
        initial = raw.initial_bar_angle_deg.dropna().unique()
        if len(initial) != 1:
            raise ValueError(f'{path}: missing or inconsistent initial angle')
        initial = float(initial[0])
    else:
        pre = raw.loc[raw.state == 0, 'z_az_deg'].dropna()
        if pre.empty:
            raise ValueError(f'{path}: cannot establish initial recorded heading')
        initial = float(traj.wrap(origin - pre.iloc[0]))
    if meta['condition'] == 'fixed' and abs(initial) > .01:
        raise ValueError(f'{path}: fixed start is {initial:g}°')
    q = traj.state(raw, 1, False, origin)
    w = q['dt']
    valid = w.sum()
    walk = w * q['walk']
    walked = walk.sum()
    a = np.abs(q['bar'])
    front = a < 30
    seed = int(meta['date'].replace('-', '')) * 10000 + int(meta['test']) * 100 + trial
    return dict(**meta, trial=trial, front_pct=100 * w[front].sum() / valid,
                valid_s=valid, walk_s=walked,
                walk_front_pct=100 * walk[front].sum() / walked if walked else None,
                start_angle_deg=initial, shuffle_front_pct=100 * shuffle_front(q, seed).mean(),
                walking_pct=100 * walked / valid, mean_abs_bearing_deg=np.average(a, weights=w),
                walk_abs_bearing_deg=np.average(a, weights=walk) if walked else None,
                first_valid_bearing_deg=q['bar'][0], R1=traj.R(q['bar'], w, 1),
                walking_R1=traj.R(q['bar'], walk, 1) if walked >= 5 else None)


def write_csv(name, rows):
    with (REPORT / 'data' / name).open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(float(v), 7) if isinstance(v, (float, np.floating)) else v for k, v in row.items()})


def excluded_sessions(read, archive, template):
    def entry(key, reason, source, **extra):
        row = dict.fromkeys(template, '')
        row.update(session_id=key, status='excluded', quality_note=reason, source=source, **extra)
        return row

    excluded = [entry('old_D5', 'Entire fly excluded by prior explicit decision; no raw test folder available.',
                      'AI Outputs/20261104_verified/audit/decisions.json', date='2026-11-02',
                      test='02', sample='D5', fly_id='D5', condition='fixed', nominal_s=60, n_planned=10)]
    for test, alias in [('01', 'D12'), ('02', 'D13')]:
        source = 'data/dark-one dimensional experiment/20261104/one_d_test_'+test
        excluded.append(entry('old_'+alias, '11/04 observations excluded in previous report (20261202/handoff.md).',
                              source, date='2026-11-04', test=test, sample=alias, fly_id=alias,
                              condition='random_start', nominal_s=60, n_planned=10,
                              contrast_evidence='INVERT_BAR: True in session README.',
                              start_evidence='RANDOM_INITIAL_BAR_ANGLE: True in session README.'))
    excluded.append(entry('unavailable_20260521_04', 'Day log links test 04 to test 03; no test 04 trial files found.',
                          'data/dark-one dimensional experiment/20260521/README.txt', date='2026-05-21',
                          test='04', fly_id='P4', sample='P4', contrast_evidence='Dark-bar day log.'))
    for name in ['bright_jump', 'bright_inverted', 'bright_double']:
        subset = [r for r in archive if r['condition'] == name]
        if subset:
            excluded.append(entry(name, f'Archived {name} sessions ('+', '.join(r['alias'] for r in subset)+'); verified bright-bar polarity.',
                                  f'{PREVIOUS}/holder_historical_bar_audit.csv'))
    early = decode_csv(read(f'{PREVIOUS}/holder_early_sessions.csv'))
    ordinary = [r for r in early if r['assay'] == 'one dimensional experiment']
    excluded.append(entry('other_early_one_d', f'{len(ordinary)} early ordinary one-dimensional tests; no additional single-dark-bar assignments substantiated from session/day records.',
                          f'{PREVIOUS}/holder_early_sessions.csv'))
    return excluded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior-repo', type=Path)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--census-only', action='store_true', help='Rebuild the provenance table without reprocessing tracking files.')
    args = parser.parse_args()
    read = pinned_reader(args.prior_repo)
    archive = decode_csv(read(f'{PREVIOUS}/holder_historical_bar_audit.csv'))
    selected = [r for r in archive if r['matched_condition'] in {'dark_fixed', 'dark_random'} or re.fullmatch(r'P[1-8]', r['alias'])]
    jobs, census = [], []
    for record in sorted(selected, key=lambda r: (r['date'], int(r['sid']))):
        meta, entry, origin, folder = session_metadata(record)
        census.append(entry)
        files = sorted(folder.glob(record['date']+'_trial_[0-9][0-9].csv'))
        trials = [int(p.stem.rsplit('_', 1)[1]) for p in files]
        if trials != list(range(1, meta['n_planned'] + 1)):
            raise ValueError(f'{folder}: incomplete or duplicated trial order')
        jobs.extend((meta, origin, p, i) for p, i in zip(files, trials))
    entries = census + excluded_sessions(read, archive, census[0])
    write_csv('fixation_archive_census.csv', entries)
    if args.census_only:
        return
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(analyze_trial, jobs))
    write_csv('fixation_archive_trials.csv', rows)
    print(f'{len(census)} historical dark-bar tests, {len(rows)} ordered trials.')


if __name__ == '__main__':
    main()
