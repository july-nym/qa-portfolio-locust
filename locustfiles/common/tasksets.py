"""
User-journey TaskSets
====================================================================
Each TaskSet models one coherent user journey against the target API
(httpbin.org by default, or the bundled FastAPI app). Scenario files
(smoke / load / stress / spike) reuse these by composing them onto a
User class with different weights, wait times and load shapes.

Tags let you slice the suite from the CLI without editing code:

    --tags get            only read traffic
    --tags write          only POST/PUT/DELETE
    --tags smoke          the minimal critical-path subset
    --exclude-tags slow   skip deliberately slow endpoints

Request ``name=`` labels are kept stable and coarse (e.g. "GET /get")
so that statistics aggregate cleanly and match the SLA table in config.
"""

import json
import random

from locust import TaskSet, tag, task

from utils.assertions import assert_json_contains, assert_response

# Sample payloads reused across write operations.
_SAMPLE_USERS = [
    {"name": "Ada Lovelace", "role": "engineer"},
    {"name": "Alan Turing", "role": "researcher"},
    {"name": "Grace Hopper", "role": "admiral"},
]


class BrowsingJourney(TaskSet):
    """Read-heavy journey: a user browsing and reading data via GET."""

    @tag("get", "smoke")
    @task(3)
    def get_root(self):
        with self.client.get("/get", name="GET /get", catch_response=True) as r:
            assert_response(r, "GET /get")

    @tag("get")
    @task(2)
    def get_json(self):
        with self.client.get("/json", name="GET /json", catch_response=True) as r:
            assert_response(r, "GET /json")

    @tag("get")
    @task(1)
    def get_uuid(self):
        with self.client.get("/uuid", name="GET /uuid", catch_response=True) as r:
            assert_json_contains(r, "GET /uuid", key="uuid")

    @tag("get", "query")
    @task(1)
    def get_with_params(self):
        params = {"page": random.randint(1, 50), "limit": 20}
        with self.client.get("/get", params=params, name="GET /get?params", catch_response=True) as r:
            assert_response(r, "GET /get")


class CrudJourney(TaskSet):
    """Write journey exercising the full POST/PUT/DELETE lifecycle."""

    @tag("post", "write", "smoke")
    @task(3)
    def create(self):
        payload = random.choice(_SAMPLE_USERS)
        with self.client.post("/post", json=payload, name="POST /post", catch_response=True) as r:
            assert_response(r, "POST /post")

    @tag("put", "write")
    @task(2)
    def update(self):
        payload = {**random.choice(_SAMPLE_USERS), "updated": True}
        with self.client.put("/put", json=payload, name="PUT /put", catch_response=True) as r:
            assert_response(r, "PUT /put")

    @tag("delete", "write")
    @task(1)
    def delete(self):
        with self.client.delete("/delete", name="DELETE /delete", catch_response=True) as r:
            assert_response(r, "DELETE /delete")

    @tag("post", "write", "bulk")
    @task(1)
    def bulk_create(self):
        payload = {"items": [random.choice(_SAMPLE_USERS) for _ in range(10)]}
        with self.client.post(
            "/post",
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            name="POST /post (bulk)",
            catch_response=True,
        ) as r:
            assert_response(r, "POST /post")


class EdgeCaseJourney(TaskSet):
    """Resilience journey: slow endpoints and error statuses.

    Tagged ``slow`` so it can be excluded from latency-sensitive runs.
    These tasks assert on *expected* behaviour: a 503 is a correct
    response from this endpoint, so it is recorded as a success.
    """

    @tag("slow", "latency")
    @task(1)
    def slow_endpoint(self):
        # Deliberately ask for a 2s server delay; allow extra headroom.
        with self.client.get("/delay/2", name="GET /delay/2", catch_response=True) as r:
            assert_response(r, "GET /delay/2", max_ms=4000)

    @tag("errors", "negative")
    @task(1)
    def expected_server_error(self):
        with self.client.get("/status/503", name="GET /status/503", catch_response=True) as r:
            # 503 is the contractually-correct answer here.
            assert_response(r, "GET /status/503", expected_status=(503,))

    @tag("errors", "negative")
    @task(1)
    def expected_not_found(self):
        with self.client.get("/status/404", name="GET /status/404", catch_response=True) as r:
            assert_response(r, "GET /status/404", expected_status=(404,))
