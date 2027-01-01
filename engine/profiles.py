"""Pure routing data. Runs always go through `entry` (apple-cider); the *_command
fields describe the specialist's work and ENGINE never executes them."""
U = "UNRESOLVED"
RUN, NS = "apple-cider-run", "apple-cider-northstar"

def _p(key, pid, repo, status, lic, entry, entrypoint, wo, scope, dry, ex, safety, note, invariant_notes=None):
    return {"key": key, "id": pid, "repo": repo, "repo_status": status, "license": lic,
            "entry": entry, "entrypoint": entrypoint, "work_order_type": wo,
            "scope_allow_list": scope, "dry_run_command": dry, "execute_command": ex,
            "safety_class": safety, "safety_note": note,
            "review_roles_required": ["review_falsifier", "review_attack_validator"],
            "cider_config": "config/plumb.json", "executables": ["python3"],
            "invariant_notes": invariant_notes or ["Review roles verify; ENGINE never does.", "Evidence handoff is not wired yet."]}

PROFILES = [
    _p("maggots", "maggots_v3_local_job", "ljrseals-dev/maggots-v3", "PINNED", "MIT", RUN, "maggots",
       "local_job_run", ["maggots", "tests", "examples"], "maggots jobs list", "maggots jobs submit {job} {payload}",
       "container_required", "Use a disposable container/VM."),
    _p("paperweight", "paperweight_speech_to_form", "ljrseals-dev/Paperweight", U, "MIT", RUN, "paperweight",
       "speech_to_form_draft", ["examples"], U, U,
       "container_required", "Drafting aid only; never submits. Use a container/VM."),
    _p("northstar", "northstar_host_build", "ljrseals-dev/Northstar", "PINNED", "MIT", NS, NS,
       "host_build_run", ["."], NS + " --workspace ../Northstar", NS + " --workspace ../Northstar --execute",
       "container_required", "Not OS isolation; use a disposable container/VM."),
    _p("lesson", "studio_starter_text_course", "ljrseals-dev/Studio_Starter", U, "MIT", RUN, "python3 lesson_gateway.py",
       "text_lesson_gateway_verification", ["lesson_gateway.py", "lesson_index.html", "test_lesson_gateway.py", "STUDIO_GATEWAY.md", "evidence_bridge.py", "cli.py"],
       "python3 -m pytest -q", "python3 lesson_gateway.py", "local_process",
       "Loopback-only gateway. Targets Interax Work API 905e1b61b9755439c98855ca504acc2728f3ee9a; optional local evidence uses Apple Cider 5a613ad596a0fb662323187a93a638e64ca7d3ab.",
       ["Review roles verify; ENGINE never does.", "Evidence is recorded in the pinned local Apple Cider EvidenceStore; no VERIFIED transition is performed."]),
    _p("studio", "studio_starter_interax_gateway", "ljrseals-dev/Studio_Starter", "PINNED", "MIT", RUN, "python3 gateway.py",
       "text_lesson_gateway_verification", ["gateway.py", "index.html", "test_gateway.py", "licenses", "NOTICE"],
       "python3 test_gateway.py", "python3 gateway.py", "local_process",
       "Loopback only. Third-party notices in licenses. Voice not included: eot smartturn, barge_in lexicon.",
       ["Review roles verify; ENGINE never does.", "PINNED names the repo, not a commit."]),
    _p("engine", "studio_starter_engine_facade", "ljrseals-dev/Studio_Starter", "PINNED", "MIT", RUN, "python3 cli.py",
       "engine_facade_run", ["cli.py", "engine", "config", "tests"],
       "python3 -m unittest discover -s tests -t .", 'python3 cli.py run {profile} {goal} --workspace {workspace} --execute',
       "container_required", "Not OS isolation; use a disposable container/VM.",
       ["Unfinished ENGINE: status and review exit with GAP.", "Evidence handoff is optional, local and never verifies.",
        "No work orders are created.", "Runner does not enforce scope.", "apple-cider adapters are not wired directly."]),
    _p("coding", "coding_agent_team", "ljrseals-dev/Coding-agent", U, U, "apple-cider-agents", "apple-cider-agents",
       "coding_agent_team_run", ["."], U, U, "container_required", "Never auto-applies patches. Use a container/VM."),
]

def load(name):
    for p in PROFILES:
        if name in (p["key"], p["id"]):
            if p["entry"] == "apple-cider-agents":
                raise ValueError("coding profile is UNRESOLVED: apple-cider-agents flags not confirmed")
            return p
    raise ValueError(f"unknown profile {name!r}")
