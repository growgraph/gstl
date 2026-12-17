"""Identity digests (§6.8) and blank keys (§6.10)."""

from jcs import Refused, render, sha256
from values import convert, text

SCALAR = {
    "INT",
    "UINT",
    "FLOAT",
    "DOUBLE",
    "BOOL",
    "STRING",
    "DATE",
    "DATETIME",
    "UUID",
}


def _props(vertex: dict) -> dict[str, dict]:
    out = {}
    for p in vertex.get("properties", []):
        p = {"name": p} if isinstance(p, str) else p
        out[p["name"]] = p
    return out


def _typed(props: dict, name: str) -> dict:
    p = props.get(name)
    if p is None or p.get("type") not in SCALAR:
        raise Refused(f"the digest reads {name!r}, which has no scalar type")
    return p


def _text_of(p: dict, record: dict) -> str | None:
    unit = (p.get("semantics") or {}).get("unit")
    value = convert(record.get(p["name"]), p["type"], unit)
    return None if value is None else text(value, p["type"])


def identity(vertex: dict, record: dict) -> tuple[dict | None, str | None]:
    props = _props(vertex)
    flat = vertex.get("hash_identity_properties") or []
    funnel = vertex.get("identity_funnel")
    if flat:
        typed = [_typed(props, n) for n in flat]  # refused at load, before any record
        payload = {p["name"]: _text_of(p, record) for p in typed}
        normalizers = {
            p["name"]: p["derived"]["normalizer"]
            for p in typed
            if isinstance(p.get("derived"), dict) and p["derived"].get("normalizer")
        }
        if normalizers:
            payload["normalizers"] = normalizers
        if all(payload[p["name"]] is None for p in typed):
            return None, None
        return payload, sha256(payload)
    if funnel:
        branches = funnel["branches"]
        for b in branches:
            for n in b["properties"]:
                _typed(props, n)
        for b in branches:
            values = {n: _text_of(props[n], record) for n in b["properties"]}
            required = b.get("when_all_present") or b["properties"]
            if any(values.get(n) is None for n in required):
                continue
            payload = dict(values)
            if funnel.get("include_branch_id", True):
                payload["_branch"] = b["id"]
            return payload, sha256(payload)
        return None, None
    raise Refused("the vertex type is not in hash mode")


def run_identity(v):
    payload, digest = identity(v["input"]["vertex"], v["input"]["record"])
    out = {"identity": digest}
    if payload is not None:
        out["payload"] = render(payload)
    return out


def _blank_typed(vertex: dict) -> list[dict]:
    """The properties §5.2 requires to be typed in blank mode."""
    identity_names = set(vertex.get("identity") or ["id"])
    out = []
    for p in _props(vertex).values():
        if p["name"] in identity_names or p.get("reserved") or p.get("derived"):
            continue
        if not p.get("type"):
            raise Refused(f"blank mode needs a type on {p['name']!r}")
        out.append(p)
    return out


def blank_key(
    vertex: dict, document: dict, path: list, neighbours: list
) -> tuple[dict, str]:
    properties = {}
    for p in _blank_typed(vertex):
        raw = document.get(p["name"])
        if p["type"] == "LIST":
            items = raw if isinstance(raw, list) else ([] if raw is None else None)
            if items is None:
                raise Refused(f"{p['name']!r} is a LIST")
            texts = []
            for item in items:
                val = convert(item, p["item_type"])
                if val is not None:
                    texts.append(text(val, p["item_type"]))
            if texts:
                properties[p["name"]] = texts
            continue
        t = _text_of(p, document)
        if t is not None:
            properties[p["name"]] = t
    seen = {render(n): n for n in neighbours}
    ordered = [seen[k] for k in sorted(seen, key=lambda k: k.encode("utf-8"))]
    payload = {
        "rule": "gstl/blank@1",
        "type": vertex["name"],
        "properties": properties,
        "path": path,
        "neighbours": ordered,
    }
    return payload, sha256(payload)


def run_blank(v):
    i = v["input"]
    payload, key = blank_key(i["vertex"], i["document"], i["path"], i["neighbours"])
    return {"payload": render(payload), "key": key}
