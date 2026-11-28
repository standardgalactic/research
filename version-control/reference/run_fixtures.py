"""Run every fixture. A second implementation can reuse the same JSON files."""
import json
import pathlib
import sys

import authority as A
import resolver as V

KINDS = {
    "resolve": lambda d: V.resolve(d["world"], d["reference"], d["target"]),
    "interval": lambda d: V.resolve_interval(d["world"], d["reference"], d["target"]),
    "eligibility": lambda d: V.eligibility(d["result"], d["tests"], d["status"]),
    "migrate": lambda d: V.may_apply(d["basis"], d["attributes"]),
    "permitted": lambda d: [A.permitted(d["grants"], d["restrictions"], e) for e in d["events"]],
    "remote": lambda d: A.remote_command(d["controller"], d["grants"], d["restrictions"], d["event"]),
    "trace": lambda d: list(A.check_trace(d["grants"], d["restrictions"], d["plan"],
                                          d["log"], d["bound"])),
    "update": lambda d: A.permit_update(d["grant"], d["revisions"], "r1", "r2"),
    "head": lambda d: A.classify_head(d["revisions"], d["current"], d["new"]),
    "quorum": lambda d: A.latest_head(d["n"], d["w"], d["answers"]),
    "substitute": lambda d: A.substitution(d["current"], d["other"], d["accepted"]),
}


def agrees(expect, actual, kind):
    # interval fixtures state only the fields the draft determines
    if kind == "interval":
        return all(actual.get(k) == v for k, v in expect.items())
    return actual == expect


def main(directory):
    files = sorted(pathlib.Path(directory).glob("*.json"))
    failed = 0
    for path in files:
        f = json.loads(path.read_text())
        actual = KINDS[f["kind"]](f["input"])
        if not agrees(f["expect"], actual, f["kind"]):
            failed += 1
            print("FAIL", path.name)
            print("  expected", json.dumps(f["expect"], sort_keys=True))
            print("  actual  ", json.dumps(actual, sort_keys=True))
    print("%d of %d fixtures agree" % (len(files) - failed, len(files)))
    return 1 if failed or not files else 0


if __name__ == "__main__":
    here = pathlib.Path(__file__).parent / "fixtures"
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else here))
