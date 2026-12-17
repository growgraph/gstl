# /// script
# requires-python = "==3.12.*"
# ///
"""Run the conformance vectors with an implementation built from the specification alone.

Standard library only. Python 3.12 is pinned because its `unicodedata` is Unicode 15.0,
the version the function vectors were generated with (§11.2).

    uv run --script conformance/runner/run.py [conformance/vectors/*.json] [-v]
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import digests
import functions
from canonical import manifest_payload, of_type
from jcs import CANON, Refused, check, content_hash, render
from normal import normal_manifest, normal_operation

VECTORS = Path(__file__).resolve().parents[1] / "vectors"


def run_operation(v):
    check(v["input"])
    payload = of_type(normal_operation(v["input"]), "Operation")
    return {"canonical": render(payload), "hash": content_hash(payload)}


def run_manifest(v):
    check(v["input"])
    payload = manifest_payload(normal_manifest(v["input"]))
    return {"canonical": render(payload), "hash": content_hash(payload)}


SUBJECTS = {
    "operation": run_operation,
    "manifest": run_manifest,
    "function": functions.run_vector,
    "identity": digests.run_identity,
    "blank": digests.run_blank,
}
OUTCOMES = ("canonical", "hash", "result", "payload", "identity", "key")


def expected(v) -> dict:
    if v.get("refused") or v.get("fails"):
        return {"refused": True}
    return {k: v[k] for k in OUTCOMES if k in v}


def main(argv: list[str]) -> int:
    verbose = "-v" in argv
    files = [Path(a) for a in argv if a != "-v"] or sorted(VECTORS.glob("*.json"))
    failed = 0
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["canon"] != CANON:
            print(
                f"{path.name}: canonical version {data['canon']}, this runner is {CANON}"
            )
            failed += 1
            continue
        run = SUBJECTS[data["subject"]]
        passed = 0
        for v in data["vectors"]:
            want = expected(v)
            try:
                got = run(v)
            except Refused as exc:
                got = {"refused": True, "why": str(exc)}
            ok = all(got.get(k) == want[k] for k in want) and (
                "refused" in want or "refused" not in got
            )
            passed += ok
            if not ok:
                failed += 1
                if verbose:
                    print(f"  FAIL {v['id']} (§{v['section']})")
                    for k in sorted(set(want) | {"why"}):
                        if k in want or k in got:
                            print(f"    want {k}: {want.get(k)}")
                            print(f"    got  {k}: {got.get(k)}")
        print(f"{path.name}: {passed}/{len(data['vectors'])}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
