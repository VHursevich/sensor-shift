"""Estimate false signals and right-censored detection delays."""

from random import Random
from statistics import median
from cusum import alarms


def sweep(repetitions, shift, limits=(3, 5, 8), seed=71, quiet=100, window=50):
    if repetitions < 1 or shift == 0:
        raise ValueError("need a nonzero shift and at least one trial")
    for limit in limits:
        delays = []
        early = 0
        rng = Random(seed)
        for _ in range(repetitions):
            values = [
                rng.gauss(0, 1) + (shift if i >= quiet else 0)
                for i in range(quiet + window)
            ]
            signals = list(alarms(values, center=0, slack=0.5, limit=limit))
            early += int(any(t < quiet for t, d in signals))
            hits = [
                t - quiet + 1
                for t, d in signals
                if t >= quiet and d == ("high" if shift > 0 else "low")
            ]
            if hits:
                delays.append(hits[0])
        yield dict(
            limit=limit,
            trials=repetitions,
            early=early,
            detected=len(delays),
            missed=repetitions - len(delays),
            median_delay=median(delays) if delays else None,
        )
