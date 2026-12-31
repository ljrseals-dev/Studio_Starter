import asyncio
import json

import httpx
import pytest

from lesson_gateway import Settings, create_app


def make_transport(handler):
    return httpx.MockTransport(handler)


async def request(app, method, path, **kwargs):
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)


def configured(transport, **overrides):
    values = dict(
        interax_url="http://interax.test",
        interax_token="test-token",
        api_contract="delegations-v1",
        timeout_s=0.15,
        poll_interval_s=0.001,
    )
    values.update(overrides)
    return create_app(Settings(**values), transport=transport)


@pytest.mark.asyncio
async def test_contract_disabled_fails_closed():
    app = create_app(Settings(api_contract="unverified"))
    response = await request(app, "POST", "/api/lesson", json={"goal": "teach fractions"})
    assert response.status_code == 503
    assert "unverified" in response.json()["detail"]


@pytest.mark.asyncio
async def test_successful_lesson_and_both_page_shapes():
    calls = []
    def handler(req):
        calls.append(req)
        if req.url.path == "/v1/sessions":
            return httpx.Response(200, json={"session_id": "s-1"})
        if req.url.path == "/v1/sessions/s-1/delegations":
            return httpx.Response(200, json={"delegation_id": "d-1"})
        if req.url.path.endswith("/d-1"):
            return httpx.Response(200, json={"status": "completed", "result": {
                "output": {"pages": [{"html": "<h1>One</h1>"}, {"html": "<p>Two</p>"}]}
            }})
        return httpx.Response(404)
    app = configured(make_transport(handler))
    response = await request(app, "POST", "/api/lesson", json={"goal": "teach fractions"})
    assert response.status_code == 200
    assert response.json()["session_id"] == "s-1"
    assert response.json()["delegation_id"] == "d-1"
    assert len(response.json()["pages"]) == 2
    assert len(calls) == 3
    assert all(c.headers.get("authorization") == "Bearer test-token" for c in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["failed", "cancelled"])
async def test_terminal_non_success_is_502(status):
    def handler(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(200, json={"id": "s1"})
        if req.url.path.endswith("/delegations"):
            return httpx.Response(200, json={"id": "d1"})
        return httpx.Response(200, json={"status": status})
    response = await request(configured(make_transport(handler)), "POST", "/api/lesson", json={"goal":"x"})
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_timeout():
    def handler(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(200, json={"id": "s1"})
        if req.url.path.endswith("/delegations"):
            return httpx.Response(200, json={"id": "d1"})
        return httpx.Response(200, json={"status": "running"})
    response = await request(
        configured(make_transport(handler), timeout_s=0.001, poll_interval_s=0.01),
        "POST", "/api/lesson", json={"goal":"x"}
    )
    assert response.status_code == 504


@pytest.mark.asyncio
async def test_missing_ids_and_invalid_upstream_json():
    def no_session(req):
        return httpx.Response(200, json={})
    response = await request(configured(make_transport(no_session)), "POST", "/api/lesson", json={"goal":"x"})
    assert response.status_code == 502

    def no_delegation(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(200, json={"id": "s1"})
        return httpx.Response(200, json={})
    response = await request(configured(make_transport(no_delegation)), "POST", "/api/lesson", json={"goal":"x"})
    assert response.status_code == 502

    def bad_json(req):
        return httpx.Response(200, content=b"not-json")
    response = await request(configured(make_transport(bad_json)), "POST", "/api/lesson", json={"goal":"x"})
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_upstream_http_error_and_health_down():
    def handler(req):
        return httpx.Response(503, json={"error":"unavailable"})
    app = configured(make_transport(handler))
    response = await request(app, "POST", "/api/lesson", json={"goal":"x"})
    assert response.status_code == 502
    health = await request(app, "GET", "/api/health")
    assert health.status_code == 503


@pytest.mark.asyncio
async def test_bad_request_and_health_contract_unknown():
    app = configured(make_transport(lambda req: httpx.Response(200, json={})))
    response = await request(app, "POST", "/api/lesson", content=b"{", headers={"content-type":"application/json"})
    assert response.status_code == 400
    response = await request(app, "POST", "/api/lesson", json={})
    assert response.status_code == 400
    unknown = create_app(Settings(api_contract="unverified"))
    response = await request(unknown, "GET", "/api/health")
    assert response.status_code == 503


@pytest.mark.asyncio
async def test_top_level_pages_shape():
    def handler(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(200, json={"id": "s2"})
        if req.url.path.endswith("/delegations"):
            return httpx.Response(200, json={"id": "d2"})
        return httpx.Response(200, json={"status": "completed", "pages": [{"html": "<p>Direct</p>"}]})
    response = await request(configured(make_transport(handler)), "POST", "/api/lesson", json={"goal":"x"})
    assert response.status_code == 200
    assert response.json()["pages"] == [{"html": "<p>Direct</p>"}]


@pytest.mark.asyncio
async def test_health_ok():
    def handler(req):
        assert req.url.path == "/health"
        return httpx.Response(200, json={"ok": True})
    app = configured(make_transport(handler))
    response = await request(app, "GET", "/api/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "interax_status": 200}
