"""Facade only. Invariants (see README): conductor does no research; only review
roles may VERIFY; both falsification paths PASS; evidence append-only SHA-256;
explicit scope; zero telemetry."""
import os, subprocess, sys
from pathlib import Path
from . import profiles

WARNING = "WARNING: apple-cider's runner policy is NOT an OS sandbox. Use a disposable container/VM."

def plan(profile, goal, workspace, execute=False):
    p = profiles.load(profile)
    ws = str(Path(workspace).resolve())
    if p["entry"] == "apple-cider-northstar":
        return [p["entry"], "--workspace", ws] + (["--execute"] if execute else [])
    if not goal.strip() or goal.startswith("-"):
        raise ValueError("goal must be non-empty text")
    config = str(Path(os.environ.get("APPLE_CIDER_HOME", ".")) / p["cider_config"])
    cmd = [p["entry"], goal, "--config", config, "--workspace", ws]
    if execute:
        cmd.append("--allow-exec")
        for exe in p["executables"]:
            cmd += ["--allow-executable", exe]
    return cmd

def run(profile, goal, workspace, execute=False, runner=subprocess.run):
    """Without execute nothing is launched: apple-cider-run calls a model even with exec off."""
    cmd = plan(profile, goal, workspace, execute)
    if not execute:
        return cmd
    print(WARNING, file=sys.stderr)
    return runner(cmd, check=False).returncode
