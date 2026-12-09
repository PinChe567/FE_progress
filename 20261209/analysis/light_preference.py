"""Trial-local light-bar bearings, peak-aligned measured paths and time budgets."""
import numpy as np
import traj
from bar import circular


def angle_bin(angle):
    # Ten-degree circular bins centered on ..., -10, 0, 10, ... . ±180 is one bin.
    return np.floor(((angle + 185) % 360) / 10).astype(int)


def peak_bearing(angle, weights):
    use = weights > 0
    if not use.any():
        return None
    bins = angle_bin(angle[use])
    counts = np.bincount(bins, weights=weights[use], minlength=36)
    # Among equally occupied bins take the first visited in this window.
    winners = np.isclose(counts, counts.max(), atol=1e-10, rtol=0)
    return int(bins[np.flatnonzero(winners[bins])[0]] * 10 - 180)


def relative(angle, peak):
    return (angle - peak + 180) % 360 - 180


def split_stability(q, start, duration):
    halves = []
    for edge in (start, start+duration/2):
        w = traj.clip_weights(q['t'], q['dt'], edge, edge+duration/2)
        walk = w*q['walk']
        if w.sum() < .9*duration/2 or walk.sum() < .15*duration/2:
            return None
        halves.append((peak_bearing(q['bar'], walk), walk))
    (peak, _), (late, weights) = halves
    score = float(np.average(np.cos(np.radians(relative(q['bar'], peak))), weights=weights))
    return dict(score=round(score, 6), drift=abs(int(relative(late, peak))), first=peak, last=late)


def measured_steps(raw, q):
    idx = np.searchsorted(raw.time_s.to_numpy(), q['t'])
    theta = np.radians(raw.z_az_deg.to_numpy()[idx])
    dx, dy = raw.x_mm.to_numpy()[idx], raw.y_mm.to_numpy()[idx]
    return dx*np.cos(theta)-dy*np.sin(theta), dx*np.sin(theta)+dy*np.cos(theta)


def phase_record(q, steps, start, duration):
    t, dt, angle = q['t'], q['dt'], q['bar']
    weights = traj.clip_weights(t, dt, start, start+duration)
    if weights.sum() < .9*duration:
        return None
    peak = peak_bearing(angle, weights)
    walk = weights*q['walk']
    r, _ = circular(angle, weights)
    minimum_walk = 5 if duration == 60 else 3
    rw, _ = circular(angle, walk) if walk.sum() >= minimum_walk else (None,None)
    rel = relative(angle, peak)
    hist = np.bincount(angle_bin(rel), weights=weights, minlength=36)
    speeds = np.minimum(np.floor(q['speed']).astype(int), 15)
    cells = np.bincount(angle_bin(rel)*16+speeds, weights=weights, minlength=36*16)
    speed_heat = [[int(i),round(float(100*cells[i]/weights.sum()),6)] for i in np.flatnonzero(cells)]
    one_second, vectors = [], []
    unit = np.exp(1j*np.deg2rad(rel))
    for s in range(duration):
        w = traj.clip_weights(t, dt, start+s, start+s+1)
        if w.sum() < .9:
            one_second.append(None)
            vectors.append(None)
            continue
        z = np.dot(w, unit) / w.sum()
        vectors.append([round(float(z.real),6),round(float(z.imag),6)])
        bins = np.bincount(angle_bin(rel), weights=w, minlength=36)
        one_second.append([[int(i), round(float(100*bins[i]/w.sum()),5)] for i in np.flatnonzero(bins)])
    # Forward in the world is (-sin heading, cos heading); bar bearing = -heading.
    # A CCW rotation by the chosen bar bearing makes that forward direction +Y.
    p = np.radians(peak)
    wx, wy = steps
    dx, dy = wx*np.cos(p)-wy*np.sin(p), wx*np.sin(p)+wy*np.cos(p)
    xy = [[0.,0.]]
    pos = np.zeros(2)
    for s in range(2*duration):
        w = traj.clip_weights(t, dt, start+s/2, start+(s+1)/2)
        seen = w > 0
        fraction = w[seen]/dt[seen]
        pos += [np.dot(dx[seen], fraction), np.dot(dy[seen], fraction)]
        contiguous = seen.any() and np.all(q['seg'][seen] == q['seg'][seen][0])
        xy.append(pos.round(4).tolist() if contiguous and w.sum() >= .45 else None)
    return dict(peak=peak, r=round(r,6), rw=None if rw is None else round(rw,6),
                track=round(float(weights.sum()),4), walk=round(float(walk.sum()),4),
                near=round(float(100*weights[np.abs(rel)<=30].sum()/weights.sum()),5),
                hist=(100*hist/hist.sum()).round(5).tolist(), time=one_second, xy=xy, speedHeat=speed_heat, vectors=vectors)


def analyze(raw, on, off, start, offset):
    on_steps, off_steps = measured_steps(raw,on), measured_steps(raw,off)
    # The final ON window ends at the actual OFF command from the recording.
    full = phase_record(on,on_steps,start,60)
    last = phase_record(on,on_steps,offset-20,20)
    dark = phase_record(off,off_steps,offset,20)
    transfer = None
    if last and dark:
        w = traj.clip_weights(off['t'],off['dt'],offset,offset+20)
        error = relative(off['bar'], last['peak'])
        transfer = dict(drift=abs(int(relative(dark['peak'],last['peak']))),
                        near=round(float(100*w[np.abs(error)<=30].sum()/w.sum()),5))
    return dict(full=full,on=last,off=dark,transfer=transfer,
                cvFull=split_stability(on,start,60),cvOn=split_stability(on,offset-20,20),
                cvOff=split_stability(off,offset,20))
