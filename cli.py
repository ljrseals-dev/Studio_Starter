import argparse, shlex, sys
from engine import facade, evidence_bridge

def main(argv=None):
    ap = argparse.ArgumentParser(prog="engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("profile"); r.add_argument("goal")
    r.add_argument("--workspace", required=True); r.add_argument("--execute", action="store_true")
    for name in ("status", "evidence", "review"):
        sub.add_parser(name).add_argument("work_order")
    a = ap.parse_args(argv)
    try:
        if a.cmd != "run":
            evidence_bridge.unavailable(a.cmd)
        out = facade.run(a.profile, a.goal, a.workspace, a.execute)
    except (ValueError, FileNotFoundError, evidence_bridge.GapError) as e:
        print(e, file=sys.stderr)
        return 2
    if a.execute:
        return out
    print("DRY RUN:", shlex.join(out))
    return 0

if __name__ == "__main__":
    sys.exit(main())
