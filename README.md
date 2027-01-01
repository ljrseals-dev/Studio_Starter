# Studio_Starter
One program: accounts, AI lesson writing and a lesson board. Python 3, no packages.

    export XAI_API_KEY=your-key
    python3 studio.py        # http://127.0.0.1:9000
    python3 test_studio.py

Local use only: no billing, rate limits or HTTPS. The safety check does not verify facts.

---
The sections below describe the older, optional parts of this repository.

# ENGINE
A facade over apple-cider. Targets commit 5a613ad596a0fb662323187a93a638e64ca7d3ab
(taken from Northstar PR #12; check it is still current).

## Invariants
1. Conductor never performs research work and never receives full specialist reasoning traces.
2. Only `review_falsifier` / `review_attack_validator` may transition a work order to `VERIFIED`.
3. Both falsification paths must return `PASS` before verification is allowed.
4. Evidence is append-only and content-addressed (SHA-256).
5. Scope is an explicit allow-list; expansion requires a new declaration.
6. Zero telemetry.

**Not a sandbox:** use a disposable container/VM for any `--execute` run.

## Use
Install apple-cider, set APPLE_CIDER_HOME to its checkout, then:
`python3 cli.py run maggots "run the tests" --workspace ../maggots-v3 [--execute]`
Test: `python3 -m unittest discover -s tests -t .`

## Gaps (not implemented)
- status, evidence, review: exit with GAP. Evidence handoff is not wired.
- No work orders are created: `run` starts a single apple-cider-run session.
- Scope lists are declared but not enforced by the runner.
- apple-cider-agents, RunnerAdapter and CodingAgentAdapter are not wired directly.


## Studio lesson gateway (additive)

The existing authenticated ENGINE gateway remains available as `python3 gateway.py`.
A separate, isolated FastAPI lesson gateway is documented in
[`STUDIO_GATEWAY.md`](STUDIO_GATEWAY.md). It runs with
`python3 lesson_gateway.py` and uses its own `lesson_index.html` renderer.
The lesson gateway targets the verified Studio_Starter Work HTTP API at commit
`905e1b61b9755439c98855ca504acc2728f3ee9a`, polling the session STATUS
projection for delegation completion. See `STUDIO_GATEWAY.md` for the pinned
route contract and run instructions.


### Optional Apple Cider evidence handoff

The explicit `evidence` command snapshots selected workspace artifacts into a
content-addressed blob directory and records their SHA-256 hashes in the local
Apple Cider EvidenceStore. It requires a clean Apple Cider checkout at commit
`5a613ad596a0fb662323187a93a638e64ca7d3ab` and the environment variables
`APPLE_CIDER_ROOT`, `APPLE_CIDER_EVIDENCE_DB`, and
`APPLE_CIDER_EVIDENCE_BLOB_DIR`. See [STUDIO_GATEWAY.md](STUDIO_GATEWAY.md)
for the exact invocation and limitations. This records evidence identity; it
does not establish truth, attach review verdicts, or transition a work order
to `VERIFIED`.

## Run the text-lesson gateway (gateway.py)
1. In Studio_Starter: set INTERAX_TOKEN, run `python -m interax_work.harness` (port 8765).
2. Here: set the same INTERAX_TOKEN, run `python3 gateway.py`, open http://127.0.0.1:9000.

Test: `python3 test_gateway.py`. No billing, voice, rate limits or HTTPS.
