"""FastAPI lesson gateway for the pinned Studio_Starter Work HTTP API.

The legacy authenticated gateway.py remains untouched except for its exact
SECURE_COOKIE flag semantics. This service is isolated on port 9001 by default.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

LOG = logging.getLogger("studio.lesson_gateway")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,95}$")


@dataclass(frozen=True)
class Settings:
    studio_starter_url: str = "http://127.0.0.1:8765"
    studio_starter_token: str = ""
    application: str = ""
    timeout_s: float = 120.0
    poll_interval_s: float = 1.0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            studio_starter_url=os.getenv("INTERAX_WORK_URL", "http://127.0.0.1:8765").rstrip("/"),
            studio_starter_token=os.getenv("INTERAX_TOKEN", ""),
            application=os.getenv("INTERAX_APPLICATION", ""),
            timeout_s=float(os.getenv("DELEGATION_TIMEOUT_S", "120")),
            poll_interval_s=float(os.getenv("POLL_INTERVAL_S", "1")),
        )


class LessonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    goal: str = Field(min_length=1, max_length=20_000)


def _valid_id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not ID_RE.fullmatch(value):
        raise HTTPException(502, f"Studio_Starter returned an invalid {label}")
    return value


def _status_section(markdown: str, name: str) -> Any:
    pattern = (
        rf"<!-- interax:{re.escape(name)}:begin -->.*?"
        rf"```json\s*(.*?)\s*```"
    )
    match = re.search(pattern, markdown, re.DOTALL)
    if match is None:
        raise HTTPException(502, f"Studio_Starter STATUS is missing the {name} section")
    try:
        return json.loads(match.group(1))
    except ValueError as exc:
        raise HTTPException(502, f"Studio_Starter STATUS has invalid {name} JSON") from exc


def _request_state(markdown: str, request_id: str) -> str | None:
    records = _status_section(markdown, "requests")
    if not isinstance(records, list):
        raise HTTPException(502, "Studio_Starter STATUS requests section is not a list")
    record = next(
        (entry for entry in records if isinstance(entry, dict) and entry.get("request_id") == request_id),
        None,
    )
    if record is None:
        return None
    state = record.get("state")
    return state if isinstance(state, str) else None


def _active_pages(markdown: str) -> list[dict[str, Any]]:
    board = _status_section(markdown, "renderboard")
    if not isinstance(board, dict) or not isinstance(board.get("pages", []), list):
        raise HTTPException(502, "Studio_Starter STATUS renderboard section is invalid")
    pages = [
        page for page in board.get("pages", [])
        if isinstance(page, dict) and page.get("status", "active") == "active"
    ]
    return sorted(pages, key=lambda page: (page.get("index", 0), page.get("pageid", 0)))


def _safe_page_path(value: Any) -> str:
    if not isinstance(value, str) or not value.startswith("renderboard/pages/"):
        raise HTTPException(502, "Studio_Starter returned an invalid Renderboard page path")
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts) or "\\" in value or ":" in value:
        raise HTTPException(502, "Studio_Starter returned an invalid Renderboard page path")
    return value


def create_app(settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    cfg = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        headers = {"Accept": "application/json, text/markdown"}
        if cfg.studio_starter_token:
            headers["Authorization"] = f"Bearer {cfg.studio_starter_token}"
        app.state.client = httpx.AsyncClient(
            base_url=cfg.studio_starter_url,
            headers=headers,
            timeout=httpx.Timeout(30.0, connect=10.0),
            transport=transport,
        )
        try:
            yield
        finally:
            await app.state.client.aclose()

    app = FastAPI(title="Studio Starter Lesson Gateway", docs_url=None, redoc_url=None, lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError):
        return JSONResponse({"detail": "invalid request or JSON"}, status_code=400)

    def client(request: Request) -> httpx.AsyncClient:
        return request.app.state.client

    @app.get("/", response_class=HTMLResponse)
    async def index() -> HTMLResponse:
        path = Path(__file__).with_name("lesson_index.html")
        return HTMLResponse(path.read_text(encoding="utf-8"))

    @app.get("/api/health")
    async def health(request: Request) -> JSONResponse:
        try:
            response = await client(request).get("/health")
            return JSONResponse(
                {"ok": response.is_success, "studio_starter_status": response.status_code},
                status_code=200 if response.is_success else 503,
            )
        except httpx.HTTPError as exc:
            LOG.warning("Studio_Starter health check failed: %s", type(exc).__name__)
            return JSONResponse({"ok": False, "error": "Studio_Starter unavailable"}, status_code=503)

    async def json_response(response: httpx.Response) -> dict[str, Any]:
        response.raise_for_status()
        try:
            value = response.json()
        except ValueError as exc:
            raise HTTPException(502, "Studio_Starter returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise HTTPException(502, "Studio_Starter returned an invalid response")
        return value

    async def status_text(http: httpx.AsyncClient, session_id: str) -> str:
        response = await http.get(
            f"/v1/sessions/{quote(session_id, safe='')}/STATUS.md",
            headers={"Accept": "text/markdown"},
        )
        response.raise_for_status()
        return response.text

    async def collect_pages(http: httpx.AsyncClient, session_id: str, markdown: str) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        for page in _active_pages(markdown):
            html = page.get("html")
            if not isinstance(html, str):
                relative = _safe_page_path(page.get("html_path"))
                response = await http.get(
                    f"/v1/sessions/{quote(session_id, safe='')}/files/{quote(relative, safe='/')}"
                )
                response.raise_for_status()
                html = response.text
            output.append({
                "pageid": page.get("pageid"),
                "title": page.get("title", ""),
                "html": html,
            })
        return output

    @app.post("/api/lesson")
    async def lesson(body: LessonRequest, request: Request) -> dict[str, Any]:
        http = client(request)
        goal = body.goal.strip()
        if not goal:
            raise HTTPException(400, "goal is required")
        try:
            create_body = {"application": cfg.application} if cfg.application else {}
            session_payload = await json_response(
                await http.post("/v1/sessions", json=create_body)
            )
            session_id = _valid_id(session_payload.get("sessionId"), "session id")
            delegation_payload = await json_response(
                await http.post(
                    f"/v1/sessions/{quote(session_id, safe='')}/delegations",
                    json={"goal": goal},
                )
            )
            delegation_id = _valid_id(delegation_payload.get("delegationId"), "delegation id")

            deadline = time.monotonic() + max(0.1, cfg.timeout_s)
            final_status: str | None = None
            final_markdown = ""
            while time.monotonic() < deadline:
                final_markdown = await status_text(http, session_id)
                final_status = _request_state(final_markdown, delegation_id)
                if final_status in {"completed", "failed", "cancelled", "superseded"}:
                    break
                await asyncio.sleep(max(0.01, cfg.poll_interval_s))
            else:
                raise HTTPException(504, "delegation timed out")

            LOG.info(
                "lesson delegation session=%s delegation=%s status=%s",
                session_id, delegation_id, final_status,
            )
            if final_status != "completed":
                raise HTTPException(502, f"delegation ended with status {final_status!r}")
            pages = await collect_pages(http, session_id, final_markdown)
        except HTTPException:
            raise
        except httpx.TimeoutException as exc:
            raise HTTPException(504, "Studio_Starter request timed out") from exc
        except httpx.HTTPStatusError as exc:
            LOG.warning("Studio_Starter HTTP failure: %s", exc.response.status_code)
            raise HTTPException(502, "Studio_Starter Work request failed") from exc
        except httpx.HTTPError as exc:
            LOG.warning("Studio_Starter transport failure: %s", type(exc).__name__)
            raise HTTPException(503, "Studio_Starter unavailable") from exc

        return {"session_id": session_id, "delegation_id": delegation_id, "pages": pages}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("STUDIO_LESSON_PORT", "9001")))
