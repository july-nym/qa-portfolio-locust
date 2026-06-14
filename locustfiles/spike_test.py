"""
Spike test — sudden surge and recovery
====================================================================
Simulates a flash crowd: a calm baseline, an abrupt jump to heavy load,
then a drop back to baseline. It answers two questions a steady load test
can't: does the system survive a sudden surge, and does it *recover*
cleanly afterwards (no lingering errors or elevated latency)?

What it does (driven by ``SpikeShape``, so ``-u/-r`` are ignored):
  * 0–30s   baseline ~10 users
  * 30–90s  spike to ~150 users (fast spawn)
  * 90–120s back down to ~10 users, then stop
  * fast ``between(0.1, 0.5)`` think time to maximise pressure

Run (headless):
  locust -f locustfiles/spike_test.py --headless \\
    --html reports/spike.html --csv reports/spike

Interpreting it: look at the response-time chart in the HTML report. A
healthy system shows a latency bump during the spike that returns to
baseline quickly once load drops. A bump that stays high = poor recovery.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from locust import HttpUser, LoadTestShape, between  # noqa: E402

import utils.metrics  # noqa: E402,F401
from config.config import BASE_URL  # noqa: E402
from locustfiles.common.shapes import staged_tick  # noqa: E402
from locustfiles.common.tasksets import BrowsingJourney, CrudJourney  # noqa: E402

_BASELINE = int(os.getenv("SPIKE_BASELINE_USERS", "10"))
_PEAK = int(os.getenv("SPIKE_PEAK_USERS", "150"))


class SpikeShape(LoadTestShape):
    """Calm baseline -> sharp spike -> recovery -> stop.

    Stage boundaries are tunable via SPIKE_* env vars; see .env.example.
    """

    stages = [
        {"end": int(os.getenv("SPIKE_BASELINE_SECONDS", "30")), "users": _BASELINE, "spawn_rate": 10},
        {"end": int(os.getenv("SPIKE_PEAK_SECONDS", "90")), "users": _PEAK, "spawn_rate": _PEAK},
        {"end": int(os.getenv("SPIKE_RECOVERY_SECONDS", "120")), "users": _BASELINE, "spawn_rate": 50},
    ]

    def tick(self):
        return staged_tick(self.get_run_time(), self.stages)


class SpikeUser(HttpUser):
    """High-pressure user with minimal think time."""

    host = BASE_URL
    wait_time = between(0.1, 0.5)
    tasks = {BrowsingJourney: 3, CrudJourney: 1}
