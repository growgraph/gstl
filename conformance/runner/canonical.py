"""Canonical form (§6.2, §6.3) of a value in normal form, typed by the normal-form schema."""

import json
from pathlib import Path

from jcs import Refused, render

ROOT = Path(__file__).resolve().parents[2]


def _load(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


SCHEMA = _load("schema/gstl-1.0-normal.json")
DEFS = SCHEMA["$defs"]
DEFAULTS = _load("spec/appendix/A-defaults.json")["defaults"]
_B = _load("spec/appendix/B-list-order.json")
LIST_ORDER: dict[str, str] = _B["list_order"]
MAPPINGS = set(_B["classified_mappings"])


def _discriminators() -> dict[str, str]:
    """Object type → its discriminator member, from every `discriminator` of the schema."""
    found: dict[str, str] = {}

    def walk(node):
        if isinstance(node, dict):
            d = node.get("discriminator")
            if d:
                for ref in d["mapping"].values():
                    found[ref.split("/")[-1]] = d["propertyName"]
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(SCHEMA)
    return found


DISCRIMINATOR = _discriminators()


def ref_name(node: dict) -> str | None:
    return node["$ref"].split("/")[-1] if "$ref" in node else None


def _json_type_ok(alt: dict, value) -> bool:
    t = alt.get("type")
    if t is None:
        return True
    types = t if isinstance(t, list) else [t]
    for t in types:
        if t == "null" and value is None:
            return True
        if t == "object" and isinstance(value, dict):
            return True
        if t == "array" and isinstance(value, list):
            return True
        if t == "string" and isinstance(value, str):
            return True
        if t == "boolean" and isinstance(value, bool):
            return True
        if t == "integer" and isinstance(value, int) and not isinstance(value, bool):
            return True
        if (
            t == "number"
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
        ):
            return True
    return False


def resolve(node: dict, value) -> tuple[str | None, dict]:
    """The object type of `value` under schema `node`, and the node that describes it."""
    name = ref_name(node)
    if name:
        d = DEFS[name]
        if "properties" in d:
            return name, d
        return resolve(d, value) if ("anyOf" in d or "oneOf" in d) else (None, d)
    disc = node.get("discriminator")
    if disc and isinstance(value, dict):
        tag = value.get(disc["propertyName"])
        if tag not in disc["mapping"]:
            raise Refused(f"unknown {disc['propertyName']}: {tag!r}")
        name = disc["mapping"][tag].split("/")[-1]
        return name, DEFS[name]
    for key in ("anyOf", "oneOf"):
        if key not in node:
            continue
        objects = []
        for alt in node[key]:
            alt_name = ref_name(alt)
            if alt_name:
                d = DEFS[alt_name]
                if "properties" not in d:
                    if "anyOf" in d or "oneOf" in d:
                        sub = resolve(d, value)
                        if sub[0]:
                            objects.append(sub)
                    elif _json_type_ok(d, value):
                        return None, d
                    continue
                if isinstance(value, dict):
                    props = set(d["properties"])
                    open_ = d.get("additionalProperties") is True
                    if (open_ or set(value) <= props) and all(
                        r in value for r in d.get("required", [])
                    ):
                        objects.append((alt_name, d))
            elif _json_type_ok(alt, value):
                if isinstance(value, dict) and "properties" in alt:
                    return None, alt
                if not isinstance(value, dict) or alt.get("type") == "object":
                    return None, alt
        if objects:
            return objects[0]
        if isinstance(value, dict):
            raise Refused(f"no object type accepts members {sorted(value)}")
    return None, node


def canon(
    value,
    node: dict,
    owner: str | None = None,
    member: str | None = None,
    classify: bool = False,
):
    """Minimal form with list order applied, innermost first."""
    if isinstance(value, dict):
        tname, d = resolve(node, value)
        if tname and "properties" in d:
            defaults = DEFAULTS.get(tname, {})
            out = {}
            for k, v in value.items():
                if k not in d["properties"]:
                    if d.get("additionalProperties") is True:
                        out[k] = v  # a declared free-form member: kept as it is
                        continue
                    raise Refused(f"{tname} has no member {k!r}")
                cv = canon(v, d["properties"][k], tname, k, True)
                dflt = defaults.get(k, "required")
                keep = dflt in ("required", "computed") or DISCRIMINATOR.get(tname) == k
                if not keep and render(cv) == render(dflt):
                    continue
                out[k] = cv
            return out
        # A mapping (typed values) or a free-form object.
        extra = d.get("additionalProperties") if isinstance(d, dict) else None
        if isinstance(extra, dict) and extra:
            passes = classify and f"{owner}.{member}" in MAPPINGS
            return {k: canon(v, extra, owner, member, passes) for k, v in value.items()}
        return value  # free-form: kept as it is
    if isinstance(value, list):
        _, d = resolve(node, value)
        items = d.get("items", {}) if isinstance(d, dict) else {}
        if not items:
            return value  # free-form array
        elems = [canon(v, items, owner, member, False) for v in value]
        if classify and LIST_ORDER.get(f"{owner}.{member}") == "sorted":
            elems.sort(key=lambda e: render(e).encode("utf-8"))
        return elems
    return value


def of_type(value, type_name: str):
    """Canonical form of `value` as an instance of `$defs/<type_name>`."""
    return canon(value, {"$ref": f"#/$defs/{type_name}"})


def manifest_payload(doc: dict) -> dict:
    """The hashed object of §6.6, from a manifest in normal form."""
    top = SCHEMA["properties"]
    schema = doc.get("schema")
    if schema is not None:
        _, sd = resolve(top["schema"], schema)
        p = sd["properties"]
        s_payload = {
            "core_schema": canon(schema["core_schema"], p["core_schema"]),
            "db_profile": canon(schema.get("db_profile", {}), p["db_profile"]),
        }
    else:
        s_payload = None

    def block(name):
        return None if doc.get(name) is None else canon(doc[name], top[name])

    return {
        "schema": s_payload,
        "ingestion_model": block("ingestion_model"),
        "bindings": block("bindings"),
    }
