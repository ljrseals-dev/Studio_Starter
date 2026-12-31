"""Isolated FastAPI lesson gateway.

The delegations-v1 route contract is an operator opt-in, not a claim that every
Interax release implements it. Keep the existing authenticated gateway.py intact.
"""
from __future__ import annotations

import asyncio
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
ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,200}$")


@dataclass(frozen=True)
class Settings:
    interax_url: str = "http://127.0.0.1:8765"
    interax_token: str = ""
    api_contract: str = "unverified"
    timeout_s: float = 120.0
    poll_interval_s: float = 1.0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            interax_url=os.getenv("INTERAX_WORK_URL", "http://127.0.0.1:8765").rstrip("/"),
            interax_token=os.getenv("INTERAX_TOKEN", ""),
            api_contract=os.getenv("INTERAX_API_CONTRACT", "unverified"),
            timeout_s=float(os.getenv("DELEGATION_TIMEOUT_S", "120")),
            poll_interval_s=float(os.getenv("POLL_INTERVAL_S", "1")),
        )


class LessonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: str = Field(min_length=1, max_length=20_000)


def _valid_id(value: Any, label: str) -> str:
    if not isinstance(value, (str, int)) or not ID_RE.fullmatch(str(value)):
        raise HTTPException(502, f"Interax returned an invalid {label}")
    return str(value)


def _extract_pages(payload: dict[str, Any]) -> list[Any]:
    result = payload.get("result", payload)
    if not isinstance(result, dict):
        raise HTTPException(502, "Interax returned an invalid result object")
    pages = result.get("pages")
    if isinstance(pages, list):
        return pages
    output = result.get("output")
    if isinstance(output, dict) and isinstance(output.get("pages"), list):
        return output["pages"]
    return []


def create_app(settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    cfg = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        headers = {"Accept": "application/json"}
        if cfg.interax_token:
            headers["Authorization"] = f"Bearer {cfg.interax_token}"
        app.state.client = httpx.AsyncClient(
            base_url=cfg.interax_url,
            headers=headers,
            timeout=httpx.Timeout(30.0, connect=10.0),
            transport=transport,
        )
        try:
            yield
        finally:
            await app.state.client.aclose()

    app = FastAPI(title="Studio Starter Lesson Gateway", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.settings = cfg

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError):
        return JSONResponse({"detail": "invalid request or JSON"}, status_code=400)

    def client(request: Request) -> httpx.AsyncClient:
        return request.app.state.client

    def require_contract() -> None:
        if cfg.api_contract != "delegations-v1":
            raise HTTPException(
                503,
                "Interax API contract is unverified; set INTERAX_API_CONTRACT=delegations-v1 only after checking the pinned Work server",
            )

    @app.get("/", response_class=HTMLResponse)
    async def index() -> HTMLResponse:
        path = Path(__file__).with_name("lesson_index.html")
        return HTMLResponse(path.read_text(encoding="utf-8"))

    @app.get("/api/health")
    async def health(request: Request) -> JSONResponse:
        if cfg.api_contract != "delegations-v1":
            return JSONResponse({"ok": False, "interax_contract": "unverified"}, status_code=503)
        try:
            response = await client(request).get("/health")
            return JSONResponse(
                {"ok": response.is_success, "interax_status": response.status_code},
                status_code=200 if response.is_success else 503,
            )
        except httpx.HTTPError as exc:
            LOG.warning("Interax health check failed: %s", type(exc).__name__)
            return JSONResponse({"ok": False, "error": "Interax unavailable"}, status_code=503)

    async def json_response(response: httpx.Response) -> dict[str, Any]:
        response.raise_for_status()
        try:
            value = response.json()
        except ValueError as exc:
            raise HTTPException(502, "Interax returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise HTTPException(502, "Interax returned an invalid response")
        return value

    @app.post("/api/lesson")
    async def lesson(body: LessonRequest, request: Request) -> dict[str, Any]:
        require_contract()
        http = client(request)
        goal = body.goal.strip()
        if not goal:
            raise HTTPException(400, "goal is required")
        try:
            session_payload = await json_response(
                await http.post("/v1/sessions", json={"goal": goal})
            )
            session_id = _valid_id(
                session_payload.get("id") or session_payload.get("session_id"), "session id"
            )
            delegation_payload = await json_response(
                await http.post(
                    f"/v1/sessions/{quote(session_id, safe='')}/delegations",
                    json={"goal": goal},
                )
            )
            delegation_id = _valid_id(
                delegation_payload.get("id") or delegation_payload.get("delegation_id"),
                "delegation id",
            )
            deadline = time.monotonic() + max(0.1, cfg.timeout_s)
            result: dict[str, Any] | None = None
            while time.monotonic() < deadline:
                result = await json_response(
                    await http.get(
                        f"/v1/sessions/{quote(session_id, safe='')}/delegations/"
                        f"{quote(delegation_id, safe='')}"
                    )
                )
                status = result.get("status")
                if status in {"completed", "failed", "cancelled"}:
                    break
                await asyncio.sleep(max(0.01, cfg.poll_interval_s))
            else:
                raise HTTPException(504, "delegation timed out")
        except HTTPException:
            raise
        except httpx.TimeoutException as exc:
            raise HTTPException(504, "Interax request timed out") from exc
        except httpx.HTTPStatusError as exc:
            LOG.warning("Interax HTTP failure: %s", exc.response.status_code)
            raise HTTPException(502, "Interax Work request failed") from exc
        except httpx.HTTPError as exc:
            LOG.warning("Interax transport failure: %s", type(exc).__name__)
            raise HTTPException(503, "Interax unavailable") from exc

        status = result.get("status") if result else None
        LOG.info("lesson delegation session=%s delegation=%s status=%s", session_id, delegation_id, status)
        if status != "completed":
            raise HTTPException(502, f"delegation ended with status {status!r}")
        return {
            "session_id": session_id,
            "delegation_id": delegation_id,
            "pages": _extract_pages(result or {}),
        }

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("STUDIO_LESSON_PORT", "9001")))
