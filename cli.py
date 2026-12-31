import argparse, json, shlex, sys
from engine import facade, evidence_bridge


def main(argv=None):
    ap = argparse.ArgumentParser(prog="engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("profile")
    r.add_argument("goal")
    r.add_argument("--workspace", required=True)
    r.add_argument("--execute", action="store_true")

    e = sub.add_parser("evidence")
    e.add_argument("work_order")
    e.add_argument("--workspace", required=True)
    e.add_argument("--artifact", action="append", required=True)
    e.add_argument("--apple-cider-root")
    e.add_argument("--db")
    e.add_argument("--blob-dir")

    for name in ("status", "review"):
        sub.add_parser(name).add_argument("work_order")

    a = ap.parse_args(argv)
    try:
        if a.cmd == "evidence":
            result = evidence_bridge.submit_artifact_hashes_to_apple_cider(
                a.work_order,
                a.artifact,
                a.workspace,
                apple_cider_root=a.apple_cider_root,
                db_path=a.db,
                blob_dir=a.blob_dir,
            )
            print(json.dumps(result, indent=2))
            return 0
        if a.cmd != "run":
            evidence_bridge.unavailable(a.cmd)
        out = facade.run(a.profile, a.goal, a.workspace, a.execute)
    except (ValueError, FileNotFoundError, evidence_bridge.GapError) as exc:
        print(exc, file=sys.stderr)
        return 2
    if a.execute:
        return out
    print("DRY RUN:", shlex.join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
