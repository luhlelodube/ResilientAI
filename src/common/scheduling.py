"""Pure scheduling policy functions, independent of network transport."""
import math


def choose(eligible, policy, cursor):
    ordered = sorted(eligible, key=lambda w: w['worker_id'])
    if not ordered:
        raise ValueError('no eligible worker')
    if policy == 'round_robin':
        return ordered[cursor % len(ordered)]
    if policy == 'adaptive':
        return min(ordered, key=lambda w: ((w['outstanding'] + 1) * w['service_ms'], w['worker_id']))
    raise ValueError('unknown scheduling policy')


def update_service(previous, sample, alpha=0.25):
    if not math.isfinite(sample) or sample <= 0:
        return previous
    return (1-alpha)*previous + alpha*sample
