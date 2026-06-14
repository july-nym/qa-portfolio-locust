"""
Load test — 50 to 100 users
====================================================================
The "normal busy day" test. It holds a steady, realistic concurrency to
verify the system meets its SLAs under expected peak traffic. This is the
run you compare release-over-release to catch performance regressions.

What it does:
  * 50–100 concurrent users at a flat plateau
  * realistic ``between(1, 3)`` think time (mix of two user types)
  * read-heavy traffic mix, matching typical production ratios

Run (headless):
  locust -f locustfiles/load_test.py --headless -u 100 -r 10 --run-time 5m \\
    --html reports/load.html --csv reports/load

Run (web UI):
  locust -f locustfiles/load_test.py
  # target 100 users, spawn rate 10
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from locust import HttpUser, between  # noqa: E402

import utils.metrics  # noqa: E402,F401
from config.config import BASE_URL  # noqa: E402
from locustfiles.common.tasksets import BrowsingJourney, CrudJourney  # noqa: E402


class ReaderUser(HttpUser):
    """Majority user type — mostly browses, occasionally writes."""

    host = BASE_URL
    weight = 4
    wait_time = between(1, 3)
    tasks = {BrowsingJourney: 4, CrudJourney: 1}


class WriterUser(HttpUser):
    """Minority power user — write-heavy CRUD activity."""

    host = BASE_URL
    weight = 1
    wait_time = between(1, 3)
    tasks = {CrudJourney: 3, BrowsingJourney: 1}
