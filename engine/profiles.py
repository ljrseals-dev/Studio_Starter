import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / "config" / "engine.json"

def load(name):
    profiles = json.loads(CONFIG.read_text())
    if name not in profiles:
        raise ValueError(f"unknown profile {name!r}; choose from {sorted(profiles)}")
    p = profiles[name]
    if any(c in s for s in p["scope"] for c in "*?["):
        raise ValueError("wildcard scope is not allowed")
    return p
