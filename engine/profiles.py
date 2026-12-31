"""Pure routing data. Runs always go through `entry` (apple-cider); the *_command
fields describe the specialist's work and ENGINE never executes them."""
U = "UNRESOLVED"
RUN, NS = "apple-cider-run", "apple-cider-northstar"

def _p(key, pid, repo, status, lic, entry, entrypoint, wo, scope, dry, ex, safety, note):
    return {"key": key, "id": pid, "repo": repo, "repo_status": status, "license": lic,
            "entry": entry, "entrypoint": entrypoint, "work_order_type": wo,
            "scope_allow_list": scope, "dry_run_command": dry, "execute_command": ex,
            "safety_class": safety, "safety_note": note,
            "review_roles_required": ["review_falsifier", "review_attack_validator"],
            "cider_config": "config/plumb.json", "executables": ["python3"],
            "invariant_notes": ["Review roles verify; ENGINE never does.", "Evidence handoff is not wired yet."]}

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
    _p("studio", "studio_starter_text_course", U, U, "MIT", RUN, "python3 gateway.py",
       "text_course_app_verification", ["gateway.py", "index.html", "test_gateway.py"],
       "python3 test_gateway.py", "python3 gateway.py", "container_required",
       "Remote not pinned. Use a container/VM."),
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
