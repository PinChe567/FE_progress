"""Start-preserving 2-s block shuffle of bar-bearing increments during stimulus ON."""
import numpy as np


def shuffle_front(q, seed, draws=1000, *, vectorized=False):
    """Return one time-weighted frontal occupancy fraction per shuffled trial.

    Each block carries its original frame durations and internal order. Its
    increments are multiplied by one random sign after shuffling block order.
    The interval for frontal occupancy is open at both -30 and +30 degrees.
    """
    t, angle, dt = [np.asarray(q[k], dtype=float) for k in ("t", "bar", "dt")]
    if (not len(t) or t.shape != angle.shape or t.shape != dt.shape or
            not np.isfinite([t, angle, dt]).all() or (dt <= 0).any() or
            (np.diff(t) <= 0).any() or draws < 1):
        raise ValueError("The shuffle requires positive tracked durations and ordered finite bearings.")
    changes = np.r_[0.0, (np.diff(angle) + 180.0) % 360.0 - 180.0]
    block_ids = np.floor((t - t[0]) / 2.0)
    starts = np.r_[0, np.flatnonzero(np.diff(block_ids)) + 1]
    ends = np.r_[starts[1:], len(t)]
    count = len(starts)

    rng = np.random.default_rng(seed)
    if vectorized:
        order = rng.permuted(np.broadcast_to(np.arange(count), (draws, count)), axis=1)
        signs = 2*rng.integers(0, 2, size=(draws, count), dtype=np.int8)-1
    else:
        order = np.empty((draws, count), dtype=int)
        signs = np.empty_like(order)
        for i in range(draws):
            order[i] = rng.permutation(count)
            signs[i] = rng.choice([-1, 1], size=count)
    turns = np.add.reduceat(changes, starts)[order] * signs
    anchors = angle[0] + np.cumsum(turns, axis=1) - turns
    # For a block starting at A with sign S, the 60-degree frontal interval
    # is centered on -S*A in the block's original local coordinates.
    centers = -signs * anchors
    inverse_order = np.argsort(order, axis=1)
    frontal_time = np.zeros(draws)
    for b, (start, end) in enumerate(zip(starts, ends)):
        local = np.cumsum(changes[start:end]) % 360.0
        sort = np.argsort(local)
        angles = np.r_[local[sort], local[sort] + 360.0]
        weights = dt[start:end][sort]
        cumulative = np.r_[0.0, np.cumsum(np.tile(weights, 2))]
        left = (centers[np.arange(draws), inverse_order[:, b]] - 30.0) % 360.0
        lo = np.searchsorted(angles, left, side="right")
        hi = np.searchsorted(angles, left + 60.0, side="left")
        frontal_time += cumulative[hi] - cumulative[lo]
    return frontal_time / dt.sum()
