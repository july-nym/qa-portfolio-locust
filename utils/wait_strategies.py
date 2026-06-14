"""
Custom wait-time strategies
====================================================================
Locust ships with ``between``, ``constant``, ``constant_pacing`` and
``constant_throughput``. Real users rarely click on a uniform interval,
so this module adds a couple of more realistic "think time" models that
the scenarios can opt into.

Usage in a User class:

    from utils.wait_strategies import poisson_wait
    class MyUser(HttpUser):
        wait_time = poisson_wait(mean=2.0)
"""

import random


def poisson_wait(mean=2.0):
    """Exponentially-distributed think time with the given mean (seconds).

    Models memoryless user behaviour — most waits are short with an
    occasional long pause, which matches real browsing far better than a
    uniform ``between(a, b)``.
    """

    def _wait(_user):
        return random.expovariate(1.0 / mean)

    return _wait


def ramped_wait(start=3.0, end=0.5, over_seconds=120):
    """Think time that shrinks over the run — users get more aggressive.

    Starts at ``start`` seconds and linearly tightens to ``end`` over the
    first ``over_seconds`` of each user's lifetime. Useful for stress runs
    where you want load to intensify beyond the raw user-count ramp.
    """

    def _wait(user):
        elapsed = user.environment.runner.time() if user.environment.runner else 0
        frac = min(elapsed / over_seconds, 1.0)
        return start + (end - start) * frac

    return _wait
