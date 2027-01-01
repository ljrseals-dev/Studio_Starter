# Studio Starter — Studio_Starter Work lesson gateway

The lesson gateway is an additive FastAPI service. It preserves the existing
authenticated SQLite-backed `gateway.py`, login/registration flow, board route,
and ENGINE facade. The legacy app continues to use port 9000; this service uses
port 9001 by default.

## Verified upstream contract

The adapter targets Studio_Starter Work commit
`905e1b61b9755439c98855ca504acc2728f3ee9a`.

Verified source files at that commit:

- `src/interax_work/harness/http.py`: create session, submit delegation,
  read STATUS, and read registered files routes.
- `src/interax_work/harness/__main__.py`: Work HTTP service defaults to
  `127.0.0.1:8765`.
- `src/interax_work/status.py` and `src/interax_work/plans.py`: STATUS
  sections and request-state vocabulary.

The gateway follows the actual API:

1. `POST /v1/sessions` with `{}` or `{"application":"..."}`; the response
   contains `sessionId`.
2. `POST /v1/sessions/{sessionId}/delegations` with `{"goal":"..."}`; the
   response contains `delegationId` (HTTP 202).
3. Poll `GET /v1/sessions/{sessionId}/STATUS.md`. Match
   `requests[].request_id` to `delegationId`; terminal request states are
   `completed`, `failed`, `cancelled`, and `superseded`.
4. Read active `renderboard.pages[]` from the STATUS projection. It normally
   includes each page's HTML. If HTML is absent, retrieve its validated
   `renderboard/pages/...` path through the registered `/files/` endpoint.

The Work service exposes `GET /health`. Its default port is 8765. The gateway
uses the bearer token from `INTERAX_TOKEN` when provided.

## Run

Check out the pinned Studio_Starter commit above and start its Work service:

```bash
git checkout 905e1b61b9755439c98855ca504acc2728f3ee9a
export INTERAX_TOKEN=YOUR_TOKEN
python -m interax_work.harness
```

In a second terminal, from Studio_Starter:

```bash
export INTERAX_WORK_URL=http://127.0.0.1:8765
export INTERAX_TOKEN=YOUR_TOKEN
# Optional: choose a registered Studio_Starter application.
# export INTERAX_APPLICATION=default
python -m pip install -r requirements-studio.txt
python3 lesson_gateway.py
```

Open <http://127.0.0.1:9001>. Override the port with
`STUDIO_LESSON_PORT`. The legacy authenticated app remains on port 9000.

## Tests

```bash
python -m pytest -q
python -m compileall -q gateway.py lesson_gateway.py cli.py engine test_gateway.py tests
```

Gateway tests use an in-process HTTPX mock transport. The evidence bridge
also has a CI integration test that checks out Apple Cider at the pinned
commit and writes to a temporary local SQLite database. No live Studio_Starter
server, model provider, or network access is required by the test suite.

## Security and limits

- The service binds to loopback only.
- Page HTML is rendered in iframes with `sandbox="allow-scripts"`; the parent
  does not grant `allow-same-origin`.
- Page paths are restricted to normalized `renderboard/pages/` paths before
  any file request.
- Prompts and page HTML are not written to application logs.
- No external CDN, direct model SDK, billing, voice UI, rate limiter, or TLS
  termination is added.
- `SECURE_COOKIE=1` affects only cookies issued by the legacy gateway; it
  does not enable HTTPS.
- The optional ENGINE evidence command uses Apple Cider's local
  `evidence.store.EvidenceStore` API at commit
  `5a613ad596a0fb662323187a93a638e64ca7d3ab`. This is a local SQLite store,
  not an HTTP endpoint. The bridge requires a clean checkout at that exact
  commit, snapshots each artifact into an immutable SHA-256 blob directory,
  and records the blob reference. It does not attach a review result or mark
  any work order VERIFIED.
- Configure the optional evidence bridge with absolute paths:

```bash
export APPLE_CIDER_ROOT=/absolute/path/to/apple-cider
export APPLE_CIDER_EVIDENCE_DB=/absolute/path/to/evidence.sqlite3
export APPLE_CIDER_EVIDENCE_BLOB_DIR=/absolute/path/to/evidence-blobs
python3 cli.py evidence WO-123 --workspace . --artifact build.log --artifact test-report.txt
```

- Missing artifacts, unsafe paths, a dirty/unpinned Apple Cider evidence
  module, or failed hash verification stop the operation. The bridge does not
  silently skip files. `status` and `review` CLI commands remain unavailable.
- Interax's MIT license is retained at `licenses/INTERAX-LICENSE`; provenance
  is recorded in `licenses/SOURCES.md` and refreshed from the pinned commit
  with `bash scripts/fetch_licenses.sh`. No OpenAI Agents SDK or VoiceMem
  code is bundled by this gateway.
- Voice remains separate. If separately configured in Studio_Starter, the requested
  turn settings are:

```toml
[turn]
eot = "smartturn"
barge_in = "lexicon"
```

VoxTurn is not enabled by this integration.
