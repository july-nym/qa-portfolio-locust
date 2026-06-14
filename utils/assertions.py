"""
Response assertions
====================================================================
Helpers used inside ``catch_response=True`` blocks to decide whether a
request counts as a success or a failure in Locust's statistics.

Two things make a request "good":
  1. The status code is in the expected set.
  2. The response time is at or under the per-endpoint SLA.

A slow-but-200 response is still a *failure* from a user's point of view,
so we mark it as one. This is how response-time assertions feed straight
into the error-rate and pass/fail gates.
"""

from config.config import threshold_for


def assert_response(response, name, expected_status=(200, 201, 204), max_ms=None):
    """Mark a caught response as success/failure based on status + latency.

    Args:
        response: the response object from a ``catch_response=True`` request.
        name: the request label (also used to look up the SLA threshold).
        expected_status: status codes that count as functionally correct.
        max_ms: override the response-time ceiling; defaults to the
                per-endpoint value from config.
    """
    ceiling = max_ms if max_ms is not None else threshold_for(name)
    elapsed_ms = response.elapsed.total_seconds() * 1000 if response.elapsed else 0

    if response.status_code not in expected_status:
        response.failure(f"unexpected status {response.status_code} (expected {expected_status})")
    elif elapsed_ms > ceiling:
        response.failure(f"too slow: {elapsed_ms:.0f}ms > {ceiling}ms SLA")
    else:
        response.success()


def assert_json_contains(response, name, key, max_ms=None):
    """Like ``assert_response`` but also requires ``key`` in the JSON body."""
    ceiling = max_ms if max_ms is not None else threshold_for(name)
    elapsed_ms = response.elapsed.total_seconds() * 1000 if response.elapsed else 0

    if response.status_code != 200:
        response.failure(f"unexpected status {response.status_code}")
        return
    if elapsed_ms > ceiling:
        response.failure(f"too slow: {elapsed_ms:.0f}ms > {ceiling}ms SLA")
        return
    try:
        body = response.json()
    except ValueError:
        response.failure("response body was not valid JSON")
        return
    if key not in body:
        response.failure(f"expected key '{key}' missing from JSON body")
    else:
        response.success()
