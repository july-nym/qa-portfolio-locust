"""
FastAPI dummy target
====================================================================
A tiny, dependency-free stand-in for httpbin.org so the load suite can
run fully offline and deterministically — which is exactly what CI needs
(httpbin.org rate-limits and adds network variance that would make a
build flaky). The routes mirror the subset of httpbin used by the
TaskSets.

Run it:
  uvicorn app.main:app --host 0.0.0.0 --port 8000

Then point the suite at it:
  ENV=local locust -f locustfiles/smoke_test.py --headless -u 5 -r 1 --run-time 30s
"""

import asyncio
import uuid as uuidlib

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

app = FastAPI(title="Locust portfolio dummy target")


def _echo(request: Request, body=None) -> dict:
    return {
        "args": dict(request.query_params),
        "headers": dict(request.headers),
        "url": str(request.url),
        "json": body,
    }


@app.get("/get")
async def get_endpoint(request: Request):
    return _echo(request)


@app.post("/post")
async def post_endpoint(request: Request):
    body = await _safe_json(request)
    return _echo(request, body)


@app.put("/put")
async def put_endpoint(request: Request):
    body = await _safe_json(request)
    return _echo(request, body)


@app.delete("/delete")
async def delete_endpoint(request: Request):
    return _echo(request)


@app.get("/json")
async def json_endpoint():
    return {
        "slideshow": {
            "title": "Sample Slide Show",
            "slides": [{"title": "Intro"}, {"title": "Details"}],
        }
    }


@app.get("/uuid")
async def uuid_endpoint():
    return {"uuid": str(uuidlib.uuid4())}


@app.get("/delay/{seconds}")
async def delay_endpoint(seconds: float, request: Request):
    await asyncio.sleep(min(seconds, 10))  # cap to keep CI sane
    return _echo(request)


@app.get("/status/{code}")
async def status_endpoint(code: int):
    return Response(status_code=code)


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok"})


async def _safe_json(request: Request):
    try:
        return await request.json()
    except Exception:
        return None
