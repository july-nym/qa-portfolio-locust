"""
Stress test — ramp to the breaking point
====================================================================
Pushes load well beyond normal peak in stair-steps until the system
breaks its SLAs. The goal is not to "pass" but to *find the ceiling*:
the user count / RPS at which error rate or p95 latency cross the gates
in config. The custom ``StepRampShape`` drives the curve, so ``-u/-r``
are ignored here.

What it does:
  * +20 users every 30s up to 200 (tune via env vars below)
  * aggressive ``between(0.5, 2)`` think time
  * full read + write + edge-case traffic

Tune the ramp without editing code:
  STRESS_MAX_USERS, STRESS_STEP_USERS, STRESS_STEP_SECONDS,
  STRESS_SPAWN_RATE, STRESS_HOLD_SECONDS

Run (headless — let the shape run to completion):
  locust -f locustfiles/stress_test.py --headless \\
    --html reports/stress.html --csv reports/stress

Tip: watch the live "Failures" and p95 columns; the step where they
spike is your breaking point.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from locust import HttpUser, LoadTestShape, between  # noqa: E402

import utils.metrics  # noqa: E402,F401
from config.config import BASE_URL  # noqa: E402
from locustfiles.common.shapes import step_ramp_tick  # noqa: E402
from locustfiles.common.tasksets import BrowsingJourney, CrudJourney, EdgeCaseJourney  # noqa: E402


class StressShape(LoadTestShape):
    """Step ramp toward the breaking point, tunable from the environment."""

    step_users = int(os.getenv("STRESS_STEP_USERS", "20"))
    step_seconds = int(os.getenv("STRESS_STEP_SECONDS", "30"))
    max_users = int(os.getenv("STRESS_MAX_USERS", "200"))
    spawn_rate = int(os.getenv("STRESS_SPAWN_RATE", "20"))
    hold_seconds = int(os.getenv("STRESS_HOLD_SECONDS", "60"))

    def tick(self):
        return step_ramp_tick(
            self.get_run_time(),
            step_users=self.step_users,
            step_seconds=self.step_seconds,
            max_users=self.max_users,
            spawn_rate=self.spawn_rate,
            hold_seconds=self.hold_seconds,
        )


class StressUser(HttpUser):
    """Aggressive user driving all journeys with short think time."""

    host = BASE_URL
    wait_time = between(0.5, 2)
    tasks = {BrowsingJourney: 3, CrudJourney: 2, EdgeCaseJourney: 1}
