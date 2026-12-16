"""Independent canonical form from the spec text, appendices and JSON Schema.

Standard library only. Reads a manifest on stdin and prints its schema hash
and its manifest hash.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repository root


def _load(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


S = _load("schema/gstl-1.0.json")
DEF = _load("spec/appendix/A-defaults.json")["defaults"]
LO = _load("spec/appendix/B-list-order.json")
ORDER = LO["list_order"]
MAPS = set(LO["classified_mappings"])
CANON = "graflo/canon@9"


def render(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def deref(node):
    while "$ref" in node:
        node = S["$defs"][node["$ref"].split("/")[-1]]
    return node


def typename(node):
    return node["$ref"].split("/")[-1] if "$ref" in node else None


def pick(node, value):
    """Object-type name for value under schema node, or None."""
    if "$ref" in node:
        d = S["$defs"][typename(node)]
        if "properties" in d and isinstance(value, dict):
            return typename(node), d
        return pick(d, value) if "anyOf" in d or "oneOf" in d else (None, d)
    for k in ("anyOf", "oneOf"):
        if k in node:
            cands = []
            for alt in node[k]:
                if "$ref" in alt:
                    d = S["$defs"][typename(alt)]
                    if (
                        isinstance(value, dict)
                        and "properties" in d
                        and set(value) <= set(d["properties"])
                        and all(r in value for r in d.get("required", []))
                    ):
                        cands.append((typename(alt), d))
                elif (alt.get("type") == "array" and isinstance(value, list)) or (
                    alt.get("type") == "object" and isinstance(value, dict)
                ):
                    return None, alt
            if cands:
                return cands[0]
    return None, node


def canon(value, node, owner=None, member=None, classify=False):
    if isinstance(value, dict):
        tname, d = pick(node, value)
        if tname and "properties" in d:
            out = {}
            for k, v in value.items():
                if v is None:
                    continue
                cv = canon(v, d["properties"][k], tname, k, True)
                dflt = DEF.get(tname, {}).get(k, "required")
                if (
                    (tname, k) != ("EdgeConfig", "edges")
                    and dflt not in ("required", "computed")
                    and render(cv) == render(dflt)
                ):
                    continue
                out[k] = cv
            return out
        # free-form or mapping
        inner = classify and f"{owner}.{member}" in MAPS
        ap = d.get("additionalProperties", {}) if isinstance(d, dict) else {}
        return {
            k: canon(v, ap if isinstance(ap, dict) else {}, owner, member, inner)
            for k, v in value.items()
        }
    if isinstance(value, list):
        _, d = pick(node, value)
        items = d.get("items", {}) if isinstance(d, dict) else {}
        elems = [canon(v, items, owner, member, False) for v in value]
        if classify and ORDER.get(f"{owner}.{member}") == "sorted":
            elems.sort(key=render)
        return elems
    return value


def h(payload):
    return hashlib.sha256(
        render({"canon": CANON, "payload": payload}).encode()
    ).hexdigest()


def hashes(doc):
    sch = doc["schema"]
    root = S["properties"]["schema"]
    _, sd = pick(root, sch)
    core = canon(sch["core_schema"], sd["properties"]["core_schema"])
    prof = canon(sch.get("db_profile", {}), sd["properties"]["db_profile"])
    return h(core), h({"core_schema": core, "db_profile": prof})


if __name__ == "__main__":
    doc = json.load(sys.stdin)
    print(*hashes(doc))
