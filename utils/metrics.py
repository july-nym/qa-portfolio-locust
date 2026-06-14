"""
Error-rate tracking & pass/fail gates
====================================================================
Importing this module registers Locust event listeners that:

  * print a compact, human-readable summary when the run ends, and
  * fail the process (non-zero exit code) when the run breaches the
    global error-rate or p95 latency gates defined in config.

The non-zero exit code is what lets ``locust --headless`` act as a CI
gate: GitHub Actions marks the job red automatically.

Each locustfile does ``import utils.metrics  # noqa`` to wire this up.
"""

from locust import events

from config.config import MAX_ERROR_RATE, MAX_P95_MS


@events.quitting.add_listener
def _enforce_gates(environment, **_kwargs):
    """Evaluate global SLAs and set the process exit code accordingly."""
    stats = environment.stats.total
    fail_ratio = stats.fail_ratio
    p95 = stats.get_response_time_percentile(0.95)

    failures = []
    if fail_ratio > MAX_ERROR_RATE:
        failures.append(f"error rate {fail_ratio:.2%} > {MAX_ERROR_RATE:.2%} limit")
    if p95 > MAX_P95_MS:
        failures.append(f"p95 {p95:.0f}ms > {MAX_P95_MS:.0f}ms limit")

    print("\n" + "=" * 70)
    print("PASS/FAIL GATES")
    print("=" * 70)
    print(f"  total requests : {stats.num_requests}")
    print(f"  failures       : {stats.num_failures}")
    print(f"  error rate     : {fail_ratio:.2%}  (limit {MAX_ERROR_RATE:.2%})")
    print(f"  p95            : {p95:.0f}ms  (limit {MAX_P95_MS:.0f}ms)")
    print(f"  median         : {stats.median_response_time:.0f}ms")
    print(f"  rps            : {stats.total_rps:.1f}")

    if failures:
        print("\n  RESULT: FAIL")
        for f in failures:
            print(f"    - {f}")
        environment.process_exit_code = 1
    else:
        print("\n  RESULT: PASS")
        environment.process_exit_code = 0
    print("=" * 70 + "\n")
