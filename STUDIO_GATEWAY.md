# Studio Starter — isolated Interax lesson gateway

This service is additive. It does not replace the existing authenticated
SQLite-backed `gateway.py`, its login/registration flow, or the existing
ENGINE facade.

## Contract status

The adapter implements the proposed `delegations-v1` contract:

- `POST /v1/sessions` with `{"goal":"..."}`
- `POST /v1/sessions/{session_id}/delegations` with `{"goal":"..."}`
- `GET /v1/sessions/{session_id}/delegations/{delegation_id}` until terminal state

**This contract is not confirmed by the pinned Interax Work implementation yet.**
The upstream README describes Work as A2A-backed, but the route and payload
shapes above need confirmation against the actual server source and pinned
commit before being enabled. The adapter therefore fails closed by default.

After independently confirming that exact API contract against the Interax
commit deployed in your environment, explicitly opt in:

```bash
export INTERAX_WORK_URL=http://127.0.0.1:8765
export INTERAX_TOKEN=YOUR_TOKEN
export INTERAX_API_CONTRACT=delegations-v1
python3 lesson_gateway.py
```

Open <http://127.0.0.1:9001>. The legacy authenticated gateway continues to use port 9000; override with `STUDIO_LESSON_PORT` if needed. Do not set the opt-in merely to suppress the
warning; it is an assertion by the operator that the deployed server matches
the tested contract.

## Tests

```bash
python -m pip install -r requirements-studio.txt
python -m pytest -q tests/test_lesson_gateway.py
python -m compileall -q lesson_gateway.py tests/test_lesson_gateway.py
```

Tests use an in-process HTTPX mock transport and do not require a live Interax
server, credentials, model provider, or network access.

## Security and limits

- The service binds to loopback only.
- Browser lesson pages are placed in iframes with `sandbox="allow-scripts"`
  and never receive `allow-same-origin`.
- No external CDN, direct model SDK, billing, voice UI, rate limiter, or TLS
  termination is added.
- `SECURE_COOKIE=1` applies only to cookies issued by the legacy gateway; it
  does not enable HTTPS.
- Request prompts and page HTML are not written to application logs.
- The service does not submit evidence to Apple Cider or mark work orders
  VERIFIED. The Apple Cider evidence endpoint/schema remains unconfirmed.
- Voice remains separate. If separately configured in Interax, the requested
  turn settings are:

```toml
[turn]
eot = "smartturn"
barge_in = "lexicon"
```

VoxTurn is not enabled by this integration.
