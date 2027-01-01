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
        studio_starter_url="http://interax.test",
        studio_starter_token="test-token",
        timeout_s=0.15,
        poll_interval_s=0.001,
    )
    values.update(overrides)
    return create_app(Settings(**values), transport=transport)


def status_md(request_state="completed", request_id="d1", html="<h1>Lesson</h1>"):
    requests = [{"request_id": request_id, "state": request_state}]
    renderboard = {"enabled": True, "mode": "single", "pages": [{
        "pageid": 0, "index": 0, "status": "active", "title": "Lesson",
        "html_path": "renderboard/pages/page-0.html", "html": html,
    }]}
    return (
        "<!-- interax:requests:begin -->\n## requests\n```json\n"
        + json.dumps(requests)
        + "\n```\n<!-- interax:requests:end -->\n"
        + "<!-- interax:renderboard:begin -->\n## renderboard\n```json\n"
        + json.dumps(renderboard)
        + "\n```\n<!-- interax:renderboard:end -->\n"
    )


@pytest.mark.asyncio
async def test_health_ok():
    app = configured(make_transport(lambda req: httpx.Response(200, json={"status": "ready"})))
    response = await request(app, "GET", "/api/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "studio_starter_status": 200}


@pytest.mark.asyncio
async def test_health_down():
    app = configured(make_transport(lambda req: httpx.Response(503, json={"error": "down"})))
    response = await request(app, "GET", "/api/health")
    assert response.status_code == 503


@pytest.mark.asyncio
async def test_successful_work_api_flow_and_auth_header():
    calls = []
    status_calls = 0

    def handler(req):
        nonlocal status_calls
        calls.append(req)
        if req.url.path == "/v1/sessions":
            assert req.method == "POST"
            assert req.read() == b"{}"
            return httpx.Response(201, json={"sessionId": "s1"})
        if req.url.path == "/v1/sessions/s1/delegations":
            assert req.method == "POST"
            assert req.read() == b'{"goal":"Teach fractions"}'
            return httpx.Response(202, json={"delegationId": "d1"})
        if req.url.path == "/v1/sessions/s1/STATUS.md":
            status_calls += 1
            state = "processing" if status_calls == 1 else "completed"
            return httpx.Response(200, text=status_md(state))
        return httpx.Response(404)

    app = configured(make_transport(handler))
    response = await request(app, "POST", "/api/lesson", json={"goal": " Teach fractions "})
    assert response.status_code == 200
    assert response.json() == {
        "session_id": "s1", "delegation_id": "d1",
        "pages": [{"pageid": 0, "title": "Lesson", "html": "<h1>Lesson</h1>"}],
    }
    assert status_calls == 2
    assert all(call.headers.get("authorization") == "Bearer test-token" for call in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["failed", "cancelled", "superseded"])
async def test_non_success_terminal_states_are_502(state):
    def handler(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(201, json={"sessionId": "s1"})
        if req.url.path.endswith("/delegations"):
            return httpx.Response(202, json={"delegationId": "d1"})
        return httpx.Response(200, text=status_md(state))
    response = await request(configured(make_transport(handler)), "POST", "/api/lesson", json={"goal": "x"})
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_timeout():
    def handler(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(201, json={"sessionId": "s1"})
        if req.url.path.endswith("/delegations"):
            return httpx.Response(202, json={"delegationId": "d1"})
        return httpx.Response(200, text=status_md("processing"))
    response = await request(
        configured(make_transport(handler), timeout_s=0.001, poll_interval_s=0.01),
        "POST", "/api/lesson", json={"goal": "x"}
    )
    assert response.status_code == 504


@pytest.mark.asyncio
async def test_missing_session_and_delegation_ids():
    def no_session_id(req):
        return httpx.Response(201, json={})
    response = await request(configured(make_transport(no_session_id)), "POST", "/api/lesson", json={"goal": "x"})
    assert response.status_code == 502

    def no_delegation_id(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(201, json={"sessionId": "s1"})
        return httpx.Response(202, json={})
    response = await request(configured(make_transport(no_delegation_id)), "POST", "/api/lesson", json={"goal": "x"})
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_invalid_status_document():
    def handler(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(201, json={"sessionId": "s1"})
        if req.url.path.endswith("/delegations"):
            return httpx.Response(202, json={"delegationId": "d1"})
        return httpx.Response(200, text="not a valid STATUS document")
    response = await request(configured(make_transport(handler)), "POST", "/api/lesson", json={"goal": "x"})
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_renderboard_file_fallback():
    def handler(req):
        if req.url.path == "/v1/sessions":
            return httpx.Response(201, json={"sessionId": "s1"})
        if req.url.path.endswith("/delegations"):
            return httpx.Response(202, json={"delegationId": "d1"})
        if req.url.path.endswith("/STATUS.md"):
            return httpx.Response(200, text=status_md(html=None))
        if req.url.path == "/v1/sessions/s1/files/renderboard/pages/page-0.html":
            return httpx.Response(200, text="<h1>Fetched</h1>")
        return httpx.Response(404)
    response = await request(configured(make_transport(handler)), "POST", "/api/lesson", json={"goal": "x"})
    assert response.status_code == 200
    assert response.json()["pages"][0]["html"] == "<h1>Fetched</h1>"


@pytest.mark.asyncio
async def test_upstream_http_error_maps_to_502():
    app = configured(make_transport(lambda req: httpx.Response(503, json={"error": "unavailable"})))
    response = await request(app, "POST", "/api/lesson", json={"goal": "x"})
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_bad_request():
    app = configured(make_transport(lambda req: httpx.Response(200, json={})))
    response = await request(app, "POST", "/api/lesson", content=b"{", headers={"content-type": "application/json"})
    assert response.status_code == 400
    response = await request(app, "POST", "/api/lesson", json={})
    assert response.status_code == 400
