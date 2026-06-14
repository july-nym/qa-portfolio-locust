"""
Load-shape tick helpers
====================================================================
A Locust ``LoadTestShape`` programmatically drives user count and spawn
rate over time (overriding ``-u/-r`` on the CLI). Its ``tick()`` is
called ~once per second and returns ``(user_count, spawn_rate)`` — or
``None`` to stop the run.

IMPORTANT: Locust auto-discovers *every* ``LoadTestShape`` subclass in a
locustfile's module namespace. If a scenario file imported a ready-made
shape *class*, Locust would see two shapes and pick the wrong one. So
this module exposes plain **functions** instead; each scenario file
defines its own single ``LoadTestShape`` subclass and delegates to these.
"""


def step_ramp_tick(run_time, *, step_users, step_seconds, max_users, spawn_rate, hold_seconds):
    """Stair-step ramp toward a breaking point, then stop.

    Adds ``step_users`` every ``step_seconds`` until ``max_users``, holds
    there for ``hold_seconds``, then returns ``None`` to end the run.
    Without an explicit stop a shape runs forever (``--run-time`` is
    ignored while a shape is active).

    Returns ``(users, spawn_rate)`` or ``None``.
    """
    current_step = run_time // step_seconds
    users = int((current_step + 1) * step_users)
    if users >= max_users:
        steps_to_max = max_users / step_users
        time_at_max = run_time - (steps_to_max - 1) * step_seconds
        if time_at_max >= hold_seconds:
            return None
        return max_users, spawn_rate
    return users, spawn_rate


def staged_tick(run_time, stages):
    """Walk through ordered ``stages`` and stop after the last one.

    Each stage is ``{"end": <seconds>, "users": int, "spawn_rate": int}``.
    Returns the active stage's ``(users, spawn_rate)`` or ``None`` once the
    final stage's ``end`` is passed. Used for the spike curve.
    """
    for stage in stages:
        if run_time < stage["end"]:
            return stage["users"], stage["spawn_rate"]
    return None
