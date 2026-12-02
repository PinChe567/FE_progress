"""Count exact two-sided fly-label permutations without expanding every assignment."""
from math import comb, prod

import numpy as np


def _block_sums(values, maximum):
    """One array per number chosen; every distinct choice contributes one entry."""
    sums = [np.array([0.0])]
    for value in values:
        last = min(len(sums), maximum)
        if last == len(sums):
            sums.append(sums[-1] + value)
            last -= 1
        for count in range(last, 0, -1):
            sums[count] = np.concatenate((sums[count], sums[count - 1] + value))
    return sums


def _allocations(sizes, needed):
    """Allocate the chosen flies among disjoint blocks."""
    if len(sizes) == 1:
        if 0 <= needed <= sizes[0]:
            yield (needed,)
        return
    for count in range(max(0, needed - sum(sizes[1:])), min(sizes[0], needed) + 1):
        for tail in _allocations(sizes[1:], needed - count):
            yield (count,) + tail


def _sum_batches(parts, limit=262144):
    """Form Cartesian sums in batches of at most limit floats (~2 MiB)."""
    if not parts:
        yield np.array([0.0])
        return
    if prod(map(len, parts)) <= limit:
        sums = parts[0]
        for part in parts[1:]:
            sums = np.add.outer(sums, part).ravel()
        yield sums
        return
    first, *rest = parts
    for tail in _sum_batches(rest, limit):
        width = max(1, limit // len(tail))
        for start in range(0, len(first), width):
            yield np.add.outer(first[start:start + width], tail).ravel()


def _tail_count(parts, lower, upper):
    # Balance the number of combinations on both sides of a binary search.
    sides = [[], []]
    sizes = [1, 1]
    for part in sorted(parts, key=len, reverse=True):
        if len(part) == 1:
            lower -= part[0]
            upper -= part[0]
            continue
        side = 0 if sizes[0] <= sizes[1] else 1
        sides[side].append(part)
        sizes[side] *= len(part)
    smaller = 0 if sizes[0] <= sizes[1] else 1
    total = 0
    for batch in _sum_batches(sides[smaller]):
        ordered = np.sort(batch)
        for other in _sum_batches(sides[1 - smaller]):
            if len(ordered) == 1:
                values = other + ordered[0]
                total += int(np.count_nonzero((values <= lower) | (values >= upper)))
            else:
                below = np.searchsorted(ordered, lower - other, side="right")
                above = len(ordered) - np.searchsorted(ordered, upper - other, side="left")
                total += int(below.sum()) + int(above.sum())
    return total


def exact_group_test(new, old):
    """Return per-column p values and the total number of label assignments.

    The statistic, inclusive two-sided tails and tolerance match the previous
    exhaustive test. A label assignment selects a subset of the smaller group
    size. Its mean difference depends only on that subset's sum. Partitioning
    flies into blocks and counting pairs of sums counts the same assignments.
    """
    new, old = np.asarray(new, dtype=float), np.asarray(old, dtype=float)
    if new.ndim != 2 or old.ndim != 2 or new.shape[1] != old.shape[1]:
        raise ValueError("Expected two fly-by-measurement arrays with matching columns")
    n, m = len(new), len(old)
    if min(n, m) == 0 or not np.isfinite(new).all() or not np.isfinite(old).all():
        raise ValueError("Both groups must contain finite measurements")
    sample = min(n, m)
    total = comb(n + m, sample)
    data = np.concatenate((new, old))
    observed = np.abs(new.mean(axis=0) - old.mean(axis=0))
    thresholds = observed - np.maximum(1.0, observed) * 1e-12
    # For a subset sum x, the absolute difference is
    # |x / sample - (grand_sum - x) / (n+m-sample)|.
    centers = data.sum(axis=0) * (sample / (n + m))
    radii = thresholds * (n * m / (n + m))
    blocks = np.array_split(data, (len(data) + 11) // 12)
    sizes = [len(block) for block in blocks]
    probabilities = np.ones(data.shape[1], dtype=float)
    for j in range(data.shape[1]):
        if thresholds[j] <= 0:
            continue
        by_count = [_block_sums(block[:, j], sample) for block in blocks]
        lower, upper = centers[j] - radii[j], centers[j] + radii[j]
        count = 0
        for counts in _allocations(sizes, sample):
            parts = [sums[k] for sums, k in zip(by_count, counts) if k]
            count += _tail_count(parts, lower, upper)
        probabilities[j] = count / total
    return probabilities, total
