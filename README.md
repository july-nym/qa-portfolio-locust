# Locust Load-Testing Portfolio

A complete, runnable load-testing project built with [Locust](https://locust.io/).
It demonstrates the four canonical performance scenarios — **smoke**, **load**,
**stress** and **spike** — against a real target, with response-time
assertions, error-rate tracking, tag-based test selection, custom load
shapes and a GitHub Actions pipeline.

**Target:** [`https://httpbin.org`](https://httpbin.org) by default, or a
bundled [FastAPI](app/main.py) dummy app for fully offline / deterministic
runs (this is what CI uses).

---

## Table of contents

- [What's inside](#whats-inside)
- [Project structure](#project-structure)
- [Setup](#setup)
- [The scenarios](#the-scenarios)
- [Running tests (CLI)](#running-tests-cli)
- [Running tests (Web UI)](#running-tests-web-ui)
- [Selecting tests with tags](#selecting-tests-with-tags)
- [Response assertions & pass/fail gates](#response-assertions--passfail-gates)
- [Interpreting the results](#interpreting-the-results)
- [Configuration](#configuration)
- [GitHub Actions](#github-actions)

---

## What's inside

| Feature | Where |
| --- | --- |
| Smoke / Load / Stress / Spike scenarios | [`locustfiles/`](locustfiles/) |
| Custom `TaskSet` classes per user journey | [`locustfiles/common/tasksets.py`](locustfiles/common/tasksets.py) |
| GET / POST / PUT / DELETE coverage | [`tasksets.py`](locustfiles/common/tasksets.py) |
| Custom wait-time strategies | [`utils/wait_strategies.py`](utils/wait_strategies.py) |
| Response-time assertions | [`utils/assertions.py`](utils/assertions.py) |
| Error-rate tracking + pass/fail gates | [`utils/metrics.py`](utils/metrics.py) |
| Custom `LoadTestShape` curves | [`locustfiles/common/shapes.py`](locustfiles/common/shapes.py) |
| Tag-based selective execution | tags on every task in `tasksets.py` |
| Environment configuration | [`config/config.py`](config/config.py) |
| Bundled FastAPI target | [`app/main.py`](app/main.py) |
| CI pipeline | [`.github/workflows/load-test.yml`](.github/workflows/load-test.yml) |

---

## Project structure

```
qa-portfolio-locust/
├── locustfiles/
│   ├── smoke_test.py          # 1–5 users, critical-path sanity
│   ├── load_test.py           # 50–100 users, steady "busy day"
│   ├── stress_test.py         # step-ramp to the breaking point
│   ├── spike_test.py          # sudden surge + recovery
│   └── common/
│       ├── tasksets.py        # user journeys (GET/POST/PUT/DELETE) + tags
│       ├── shapes.py          # reusable load-curve tick helpers
│       └── bootstrap.py       # notes on the sys.path setup
├── config/
│   └── config.py              # targets, SLA thresholds, pass/fail gates
├── utils/
│   ├── assertions.py          # status + response-time assertions
│   ├── metrics.py             # error-rate gates / end-of-run summary
│   └── wait_strategies.py     # custom think-time models
├── app/
│   └── main.py                # FastAPI dummy target (httpbin subset)
├── reports/                   # generated HTML/CSV output (git-ignored)
├── .github/workflows/load-test.yml
├── .env.example
└── pyproject.toml
```

---

## Setup

Requires Python 3.11+.

```bash
# 1. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install. Add the [app] extra only if you want the bundled FastAPI target.
pip install -e ".[app,dev]"

# 3. (optional) copy the env template and tweak
cp .env.example .env
```

By default everything targets `https://httpbin.org` — no extra setup needed.
To run fully offline, start the bundled app in one terminal:

```bash
uvicorn app.main:app --port 8000
```

…and prefix your Locust commands with `ENV=local`.

---

## The scenarios

Each scenario answers a different question. They share the same user
journeys (TaskSets) but differ in user count, think time and load shape.

### Smoke test — *"Does the critical path work at all?"*
[`locustfiles/smoke_test.py`](locustfiles/smoke_test.py) — **1–5 users**,
constant gentle think time. The fast pre-flight check; run it before any
bigger test and on every push in CI. If it's red, larger runs are pointless.

### Load test — *"Does it meet SLAs on a normal busy day?"*
[`locustfiles/load_test.py`](locustfiles/load_test.py) — **50–100 users** at
a flat plateau with realistic `between(1, 3)` think time. Two weighted user
types (read-heavy `ReaderUser` 4× and write-heavy `WriterUser` 1×) mimic a
production traffic mix. This is your regression baseline release-over-release.

### Stress test — *"Where's the breaking point?"*
[`locustfiles/stress_test.py`](locustfiles/stress_test.py) — a custom
`LoadTestShape` adds users in steps (default +20 every 30s up to 200) until
the SLAs break. The goal isn't to pass — it's to *find the ceiling*. Watch
the step where failures and p95 spike.

### Spike test — *"Can it survive a flash crowd and recover?"*
[`locustfiles/spike_test.py`](locustfiles/spike_test.py) — a calm baseline
(~10 users), an abrupt jump to ~150, then back down. A steady test can't
reveal whether the system *recovers* cleanly after a surge; this one does.

---

## Running tests (CLI)

All commands assume the venv is active. Drop the `ENV=local` prefix to hit
the public httpbin.org instead.

```bash
# Smoke — critical path only, with an HTML report
ENV=local locust -f locustfiles/smoke_test.py --headless \
  -u 5 -r 1 --run-time 1m --tags smoke \
  --html reports/smoke.html --csv reports/smoke

# Load — 100 users for 5 minutes
ENV=local locust -f locustfiles/load_test.py --headless \
  -u 100 -r 10 --run-time 5m \
  --html reports/load.html --csv reports/load

# Stress — the shape controls users; just let it run to completion
ENV=local locust -f locustfiles/stress_test.py --headless \
  --html reports/stress.html --csv reports/stress

# Spike — the shape controls the surge; runs ~2 min then stops
ENV=local locust -f locustfiles/spike_test.py --headless \
  --html reports/spike.html --csv reports/spike
```

> **Note on shapes:** the stress and spike files define a `LoadTestShape`,
> which *overrides* `-u` / `-r` / `--run-time`. They stop themselves when
> the curve completes. Tune them with the `STRESS_*` / `SPIKE_*` env vars
> (see [`.env.example`](.env.example)).

Useful flags:

| Flag | Meaning |
| --- | --- |
| `--headless` | no web UI; required in CI |
| `-u N` | peak number of users |
| `-r N` | spawn rate (users/sec) |
| `--run-time 5m` | stop after a duration (ignored when a shape is active) |
| `--tags / --exclude-tags` | run a subset of tasks (see below) |
| `--html / --csv` | write reports |

---

## Running tests (Web UI)

```bash
ENV=local locust -f locustfiles/load_test.py
```

Then open **http://localhost:8089** and you'll get the interactive UI:

1. Enter **Number of users** and **Spawn rate**, then **Start**.
2. Watch live **Statistics**, **Charts** (RPS, response times, users),
   and **Failures** tabs update in real time.
3. **Download Data** gives you the same CSV/HTML reports as the CLI.

The web UI is best for *exploration* (manually dialing load up and down);
the headless CLI is best for *repeatable* runs and CI.

---

## Selecting tests with tags

Every task is tagged, so you can slice the suite without editing code:

| Tag | Selects |
| --- | --- |
| `smoke` | the minimal must-pass critical path |
| `get` | read-only traffic |
| `write` | POST / PUT / DELETE |
| `post`, `put`, `delete` | a single verb |
| `query` | GET with query parameters |
| `slow` | deliberately slow endpoints (`/delay/*`) |
| `errors` | negative tests asserting expected 4xx/5xx |
| `bulk` | larger payload POSTs |

```bash
# Only read traffic
locust -f locustfiles/load_test.py --headless -u 50 -r 10 --tags get

# Everything except the deliberately slow endpoints
locust -f locustfiles/stress_test.py --headless --exclude-tags slow

# Just the write path
locust -f locustfiles/load_test.py --headless -u 50 -r 10 --tags write
```

---

## Response assertions & pass/fail gates

This project treats "slow" as "failed", so performance regressions show up
as failures rather than hiding in the averages.

**Per-request assertions** ([`utils/assertions.py`](utils/assertions.py)) run
inside each task. A request is a **success** only when:
1. its status code is the expected one (a `/status/503` task expects `503`), and
2. its response time is within the per-endpoint SLA from
   [`config/config.py`](config/config.py).

**Global pass/fail gates** ([`utils/metrics.py`](utils/metrics.py)) run when
the test ends. They print a summary and set the process exit code:

```
======================================================================
PASS/FAIL GATES
======================================================================
  total requests : 75
  failures       : 0
  error rate     : 0.00%  (limit 1.00%)
  p95            : 6ms  (limit 800ms)
  ...
  RESULT: PASS
======================================================================
```

A breach sets a **non-zero exit code**, which is what makes
`locust --headless` usable as a CI gate (the job goes red automatically).
The gates default to ≤1% error rate and ≤2500ms p95, both overridable via
`MAX_ERROR_RATE` / `MAX_P95_MS`.

---

## Interpreting the results

Open the generated `reports/<scenario>.html` in a browser. Key things to read:

- **Request statistics table** — per-endpoint median / 95%ile / 99%ile and
  failure counts. The percentiles matter far more than the average; a good
  average can hide a terrible p99.
- **Response Times chart** — watch the line over time. For a **load** test it
  should stay flat. For a **spike** test, expect a bump during the surge that
  *returns to baseline* afterwards — a bump that stays high means poor recovery.
- **Number of Users chart** — confirms the shape ran as intended (the
  staircase for stress, the spike for spike).
- **Failures / Exceptions tabs** — failures include assertion failures
  ("too slow" / "unexpected status"), not just network errors.

CSV files (`*_stats.csv`, `*_stats_history.csv`, `*_failures.csv`) hold the
same data for diffing runs or plotting trends over time.

Rules of thumb:

| Scenario | "Good" looks like |
| --- | --- |
| Smoke | 0 failures, exit code 0 |
| Load | error rate under limit, flat p95 within SLA |
| Stress | identify the user count where p95/errors break — that's your ceiling |
| Spike | survives the surge, latency recovers quickly after it ends |

---

## Configuration

Everything is env-overridable (via the shell or a `.env` file) — see
[`.env.example`](.env.example) and [`config/config.py`](config/config.py).

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENV` | `httpbin` | named target (`httpbin` or `local`) |
| `BASE_URL` | — | overrides `ENV` entirely |
| `MAX_ERROR_RATE` | `0.01` | global error-rate gate (fraction) |
| `MAX_P95_MS` | `2500` | global p95 latency gate (ms) |
| `DEFAULT_THRESHOLD_MS` | `2000` | fallback per-request SLA |
| `STRESS_MAX_USERS` etc. | see file | stress ramp shape |
| `SPIKE_PEAK_USERS` etc. | see file | spike curve shape |

Per-endpoint SLAs live in `RESPONSE_TIME_THRESHOLDS_MS` in
[`config/config.py`](config/config.py).

---

## GitHub Actions

[`.github/workflows/load-test.yml`](.github/workflows/load-test.yml) runs on
every push/PR (and on-demand via *workflow_dispatch*). It:

1. Spins up the bundled FastAPI target (deterministic, no external
   dependency or rate limits).
2. Runs the **smoke** test as a fast gate on every change.
3. Runs the **load** test once smoke passes, with a tightened p95 gate
   appropriate for the local app.
4. Uploads the HTML/CSV reports as build artifacts.

Because the pass/fail gates set the exit code, a performance regression
fails the build automatically — no manual report-reading required.

---

## Why a bundled FastAPI app?

httpbin.org is great for demos but it rate-limits and adds network variance
that would make CI flaky and slow. The [`app/main.py`](app/main.py) target
mirrors the httpbin endpoints this suite uses (`/get`, `/post`, `/put`,
`/delete`, `/json`, `/uuid`, `/delay/{n}`, `/status/{code}`) so the exact
same scenarios run identically online or offline — just flip `ENV`.
```
