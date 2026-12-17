"""Normal form (§3.3, §5.4): the rules of Appendix F.

Sugar rules run first, as pre-order hooks keyed by the object type the normal-form schema
expects at a place; derivation rules then run innermost first; D8 and D11, which read across
blocks, run last on the whole manifest.
"""

import copy

from canonical import DEFS, SCHEMA, canon, ref_name, resolve
from jcs import Refused, render

LOGICAL = {"AND", "OR", "NOT", "IF_THEN"}


def _lenient(node: dict, value):
    """Object type of `value` under `node`, tolerating spellings a later rule removes."""
    try:
        return resolve(node, value)
    except Refused:
        pass
    alts = node.get("anyOf") or node.get("oneOf") or []
    name = ref_name(node)
    if name:
        d = DEFS[name]
        if "properties" in d:
            return name, d
        alts = d.get("anyOf") or d.get("oneOf") or []
    best, score = (None, node), -1
    for alt in alts:
        n = ref_name(alt)
        if n and "properties" in DEFS[n] and isinstance(value, dict):
            s = len(set(value) & set(DEFS[n]["properties"]))
            if s > score:
                best, score = (n, DEFS[n]), s
    return best


def visit(value, node: dict, pre: dict, post: dict):
    """Walk `value` as typed by `node`, applying hooks by type name (and `Type.member`)."""
    name = ref_name(node)
    if name in pre:
        value = pre[name](value)
    if isinstance(value, dict):
        tname, d = _lenient(node, value)
        if tname and tname != name and tname in pre:
            value = pre[tname](value)
            tname, d = _lenient(node, value)
        if tname and "properties" in d:
            for k in list(value):
                if k not in d["properties"]:
                    continue
                key = f"{tname}.{k}"
                if key in pre:
                    value[k] = pre[key](value[k])
                value[k] = visit(value[k], d["properties"][k], pre, post)
            if tname in post:
                value = post[tname](value)
        else:
            extra = d.get("additionalProperties") if isinstance(d, dict) else None
            if isinstance(extra, dict) and extra:
                for k in list(value):
                    value[k] = visit(value[k], extra, pre, post)
    elif isinstance(value, list):
        _, d = _lenient(node, value)
        items = d.get("items") if isinstance(d, dict) else None
        if items:
            value = [visit(v, items, pre, post) for v in value]
    return value


def _rename(obj: dict, old: str, new: str) -> dict:
    if old in obj:
        if new in obj:
            raise Refused(f"both {old!r} and {new!r}")
        obj[new] = obj.pop(old)
    return obj


# ---- sugar ---------------------------------------------------------------------------------

_STEP_ROWS = [
    (lambda s: "vertex" in s, "vertex", None),
    (lambda s: "edge" in s, "edge", "edge"),
    (
        lambda s: ("source" in s or "from" in s) and ("target" in s or "to" in s),
        "edge",
        None,
    ),
    (lambda s: "links" in s or "source_role" in s or "target_role" in s, "edge", None),
    (lambda s: "descend" in s, "descend", "descend"),
    (lambda s: "vertex_router" in s, "vertex_router", "vertex_router"),
    (lambda s: "type_field" in s, "vertex_router", None),
    (lambda s: "transform" in s, "transform", "transform"),
    (lambda s: "apply" in s or "pipeline" in s, "descend", None),
    (lambda s: "rename" in s or "call" in s, "transform", None),
]


def s4_step(step):
    if not isinstance(step, dict):
        raise Refused("a step is an object")
    if "create_edge" in step:
        raise Refused("create_edge is not GSTL (§9.1)")
    if "type" in step:
        return step
    for cond, kind, wrap in _STEP_ROWS:
        if cond(step):
            step = dict(step)
            if wrap:
                inner = step.pop(wrap)
                if not isinstance(inner, dict):
                    raise Refused(f"{wrap} must hold an object")
                step.update(inner)
            step["type"] = kind
            return step
    raise Refused(f"a step no row of S4 types: {sorted(step)}")


def s5_ends(obj):
    return _rename(_rename(obj, "from", "source"), "to", "target")


def s5_descend(obj):
    obj = _rename(obj, "apply", "pipeline")
    if isinstance(obj.get("pipeline"), dict):  # S6
        obj["pipeline"] = [obj["pipeline"]]
    return obj


def s13_filter(f):
    if isinstance(f, list):
        if (
            f
            and isinstance(f[0], str)
            and f[0].upper() in LOGICAL
            and len(f) == 2
            and isinstance(f[1], list)
        ):
            return {"kind": "composite", "operator": f[0].upper(), "deps": f[1]}
        out = {
            "kind": "leaf",
            "cmp_operator": f[0],
            "value": f[1] if len(f) > 1 else None,
        }
        if len(f) > 2:
            out["property"] = f[2]
        if len(f) > 3:
            out["unary_op"] = f[3]
        return out
    if isinstance(f, dict) and "kind" not in f:
        if len(f) == 1:
            ((k, v),) = f.items()
            if k.upper() in LOGICAL:
                return {"kind": "composite", "operator": k.upper(), "deps": v}
        f = dict(f)
        f["kind"] = "composite" if ("operator" in f or "deps" in f) else "leaf"
    return f


def s11_filter_value(f):
    if f.get("kind") == "leaf" and "value" in f and not isinstance(f["value"], list):
        f["value"] = [f["value"]]
    return f


def _listify(v):
    return [v] if isinstance(v, str) else v


def _listify_groups(v):
    return [_listify(x) for x in v] if isinstance(v, list) else v


def s12_bindings(b):
    templates = {t["name"]: t for t in b.get("connector_templates", [])}
    out = []
    for c in b.get("connectors", []):
        if "base" not in c:
            out.append(c)
            continue
        t = templates.get(c["base"])
        if t is None:
            raise Refused(f"no connector template {c['base']!r}")
        merged = {
            k: copy.deepcopy(v) for k, v in t.items() if k not in ("name", "conn_proxy")
        }
        for k, v in c.items():
            if k == "base":
                continue
            if k in ("params", "row_annotations", "headers") and isinstance(
                merged.get(k), dict
            ):
                merged[k] = {**merged[k], **v}
            else:
                merged[k] = v
        out.append(merged)
        named = any(
            e.get("connector") == c["name"] for e in b.get("connector_connection", [])
        )
        if t.get("conn_proxy") and not named:
            b.setdefault("connector_connection", []).append(
                {"connector": c["name"], "conn_proxy": t["conn_proxy"]}
            )
    if "connectors" in b:
        b["connectors"] = out
    return b


SUGAR = {
    "Schema": lambda s: _rename(s, "graph", "core_schema"),  # S2
    "Property": lambda p: {"name": p} if isinstance(p, str) else p,  # S3
    "Step": s4_step,  # S4
    "EdgeStep": s5_ends,  # S5
    "EdgeLink": s5_ends,  # S5
    "DescendStep": s5_descend,  # S5, S6
    "KeySelection.names": _listify,  # S7
    "RenameVertices": lambda o: _rename(o, "vertices", "renames"),  # S8
    "RenameRelations": lambda o: _rename(o, "relations", "renames"),  # S9
    "AcceptEntry": lambda e: {"kind": e} if isinstance(e, str) else e,  # S10
    "Transform.input": _listify,  # S11
    "Transform.output": _listify,
    "Transform.input_groups": _listify_groups,
    "Transform.output_groups": _listify_groups,
    "TransformCall.input": _listify,
    "TransformCall.output": _listify,
    "TransformCall.input_groups": _listify_groups,
    "TransformCall.output_groups": _listify_groups,
    "FilterExpression": lambda f: s11_filter_value(s13_filter(f)),  # S13, S11
    "Bindings": s12_bindings,  # S12
}


# ---- derivations ---------------------------------------------------------------------------


def _once(names: list) -> list:
    seen, out = set(), []
    for n in names:
        key = render(n)
        if key not in seen:
            seen.add(key)
            out.append(n)
    return out


def d2_inverses(obj, pairs_form: bool):
    """D2. `pairs_form`: EdgeConfig's array of `{relation, inverse}`; otherwise `{relation: inverse}`."""
    inv = obj.get("inverses")
    if inv is None:
        pairs = []
    elif pairs_form:
        pairs = [(e["relation"], e["inverse"]) for e in inv]
    else:
        pairs = list(inv.items())
    sym = list(obj.get("symmetric") or [])
    mapping: dict[str, str] = {}
    for a, b in pairs:
        if a == b:
            raise Refused(f"{a!r} paired with itself")
        for x, y in ((a, b), (b, a)):
            if mapping.get(x, y) != y:
                raise Refused(f"{x!r} has two inverses")
            mapping[x] = y
    for s in sym:
        if s in mapping:
            raise Refused(f"{s!r} is both paired and symmetric")
    norm = sorted(
        {tuple(sorted(p)) for p in mapping.items()},
        key=lambda p: (p[0].encode(), p[1].encode()),
    )
    if "inverses" in obj or norm:
        obj["inverses"] = (
            [{"relation": a, "inverse": b} for a, b in norm]
            if pairs_form
            else {a: b for a, b in norm}
        )
    if "symmetric" in obj:
        obj["symmetric"] = sorted(set(sym), key=lambda s: s.encode())
    return obj


def d3_identities(edge):
    if "identities" in edge:
        keys = [_once_first(k) for k in edge["identities"]]
        edge["identities"] = _once([k for k in keys if k])
    return edge


def _once_first(names: list) -> list:
    out = []
    for n in names:
        if n not in out:
            out.append(n)
    return out


def _union(a: dict, b: dict) -> dict:
    """Property union (§5.6)."""
    out = dict(a)
    ta, tb = (a.get("type"), a.get("item_type")), (b.get("type"), b.get("item_type"))
    if a.get("type") is None:
        out.pop("type", None), out.pop("item_type", None)
        if tb[0] is not None:
            out["type"] = tb[0]
            if tb[1] is not None:
                out["item_type"] = tb[1]
    elif b.get("type") is not None and ta != tb:
        raise Refused(f"property-type-conflict on {a['name']!r}")
    for k in ("reserved", "merge", "set_by"):
        if a.get(k) != b.get(k):
            raise Refused(f"property-type-conflict on {a['name']!r}: {k}")
    for k in ("match", "derived"):
        if a.get(k) is not None and b.get(k) is not None and a[k] != b[k]:
            raise Refused(f"property-type-conflict on {a['name']!r}: {k}")
        if a.get(k) is None and b.get(k) is not None:
            out[k] = b[k]
    da, db = a.get("description"), b.get("description")
    if da is None or db is None or da == db:
        if (da or db) is not None:
            out["description"] = da if da is not None else db
    else:
        parts = {p for d in (da, db) for p in d.split("\n\n") if p}
        out["description"] = "\n\n".join(sorted(parts))
    sa, sb = a.get("semantics"), b.get("semantics")
    if sa is None or sb is None:
        if (sa or sb) is not None:
            out["semantics"] = sa if sa is not None else sb
    else:
        sem = {}
        for k in ("iri", "label"):
            if sa.get(k) == sb.get(k) and sa.get(k) is not None:
                sem[k] = sa[k]
        for k in ("exact_match", "synonyms", "close_match", "broader"):
            vals = _once(list(sa.get(k) or []) + list(sb.get(k) or []))
            if vals:
                sem[k] = vals
        ua, ub = sa.get("unit"), sb.get("unit")
        if ua is not None and ub is not None and ua != ub:
            raise Refused(f"property-units-conflict on {a['name']!r}")
        if (ua or ub) is not None:
            sem["unit"] = ua if ua is not None else ub
        out["semantics"] = sem
    handled = {
        "name",
        "type",
        "item_type",
        "reserved",
        "merge",
        "set_by",
        "match",
        "derived",
        "description",
        "semantics",
    }
    for k in set(a) | set(b):
        if k not in handled and a.get(k) != b.get(k):
            raise Refused(f"property-type-conflict on {a['name']!r}: {k}")
    return out


def d9_properties(obj):
    if "properties" not in obj:
        return obj
    merged: dict[str, dict] = {}
    for p in obj["properties"]:
        merged[p["name"]] = _union(merged[p["name"]], p) if p["name"] in merged else p
    obj["properties"] = list(merged.values())
    return obj


def _append_names(obj, names):
    have = {p["name"] for p in obj.get("properties", [])}
    for n in names:
        if n not in have:
            obj.setdefault("properties", []).append({"name": n})
            have.add(n)


def edge_derivations(edge):
    edge = d9_properties(d3_identities(edge))
    names = [
        n
        for key in edge.get("identities", [])
        for n in key
        if n not in ("source", "target")
    ]
    _append_names(edge, names)  # D10
    return edge


def _mode(v) -> str:
    if v.get("blank"):
        return "blank"
    if v.get("assigned"):
        return "assigned"
    if v.get("hash_identity_properties") or v.get("identity_funnel"):
        return "hash"
    return "natural"


def vertex_derivations(v, from_all: bool):
    v = d9_properties(v)
    mode = _mode(v)
    if not v.get("identity"):
        if mode == "natural" and from_all:  # D1
            v["identity"] = [p["name"] for p in v.get("properties", [])]
        elif mode != "natural":  # D16
            v["identity"] = ["id"]
            if "id" not in {p["name"] for p in v.get("properties", [])}:
                p = {"name": "id"}
                if mode == "assigned":
                    p["type"] = "UUID"
                v.setdefault("properties", []).append(p)
    for k in ("identity", "hash_identity_properties"):  # D15
        if k in v:
            v[k] = _once_first(v[k])
    for i, s in enumerate(v.get("secondary_identities", [])):
        if "properties" in s:
            s["properties"] = _once_first(s["properties"])  # D14
        if not s.get("name"):
            s["name"] = f"secondary_{i}"
    names = list(v.get("identity", []))
    for s in v.get("secondary_identities", []):
        names += s.get("properties", [])
    _append_names(v, names)
    return v


def vertex_config(vc):
    from_all = vc.get("identity_from_all_properties", True)
    vc["vertices"] = [vertex_derivations(v, from_all) for v in vc.get("vertices", [])]
    return vc


def d4_d17_router(step):
    if step.get("role") is None and "type_field" in step:
        step["role"] = step["type_field"]
    if step.get("vertex_types") is not None:
        step["vertex_types"] = sorted(
            set(step["vertex_types"]), key=lambda s: s.encode()
        )
    return step


def d5_filter(f):
    if f.get("kind") == "leaf" and f.get("cmp_operator") in ("IS_NULL", "IS_NOT_NULL"):
        f["value"] = []
    return f


def d6_d7_profile(p):
    if "native_inverses" in p:
        p["native_inverses"] = sorted(
            set(p["native_inverses"]), key=lambda s: s.encode()
        )
    if "edge_specs" in p:
        out: list[dict] = []
        index: dict[tuple, dict] = {}
        for spec in p["edge_specs"]:
            key = (
                spec.get("source"),
                spec.get("target"),
                spec.get("relation"),
                spec.get("purpose"),
            )
            if key not in index:
                index[key] = spec
                out.append(spec)
                continue
            first = index[key]
            if spec.get("relation_name") is not None:
                first["relation_name"] = spec["relation_name"]
            if spec.get("property_names"):
                first["property_names"] = {
                    **first.get("property_names", {}),
                    **spec["property_names"],
                }
            if spec.get("indexes"):
                first["indexes"] = _once(first.get("indexes", []) + spec["indexes"])
        p["edge_specs"] = out
    return p


def d12_parts(pp):
    if isinstance(pp.get("split"), list):
        pp["split"] = _once_first(pp["split"])
    return pp


def d13_transform(t):
    if not t.get("output") and t.get("input"):
        t["output"] = list(t["input"])
    if t.get("dress"):
        t["output"] = [t["dress"]["key"], t["dress"]["value"]]
    return t


DERIVE = {
    "EdgeConfig": lambda o: d2_inverses(o, True),
    "DeclareEdgeInverses": lambda o: d2_inverses(o, False),
    "CanonicalMap": lambda o: d2_inverses(o, False),
    "Edge": edge_derivations,
    "VertexConfig": vertex_config,
    "VertexRouterStep": d4_d17_router,
    "FilterExpression": d5_filter,
    "DatabaseProfile": d6_d7_profile,
    "PropertyParts": d12_parts,
    "Transform": d13_transform,
}


# ---- cross-block derivations ---------------------------------------------------------------


def d8_profile(doc):
    schema = doc.get("schema")
    if not schema:
        return
    vertices = schema["core_schema"].get("vertex_config", {}).get("vertices", [])
    edges = schema["core_schema"].get("edge_config", {}).get("edges", [])
    profile = schema.setdefault("db_profile", {})
    indexes = profile.get("vertex_indexes", {})
    for v in vertices:
        for s in v.get("secondary_identities", []):
            entry = {"properties": list(s["properties"]), "unique": False}
            have = indexes.setdefault(v["name"], [])
            if not any(
                render(canon(i, {"$ref": "#/$defs/Index"}))
                == render(canon(entry, {"$ref": "#/$defs/Index"}))
                for i in have
            ):
                have.append(entry)
    indexes = {k: v for k, v in indexes.items() if v}
    if indexes or "vertex_indexes" in profile:
        profile["vertex_indexes"] = indexes
    vprops = {v["name"]: {p["name"] for p in v.get("properties", [])} for v in vertices}
    if "vertex_property_names" in profile:
        profile["vertex_property_names"] = {
            vt: {k: n for k, n in m.items() if k in vprops.get(vt, set()) and k != n}
            for vt, m in profile["vertex_property_names"].items()
            if vt in vprops
        }
    eprops = {
        (e["source"], e["target"], e.get("relation")): {
            p["name"] for p in e.get("properties", [])
        }
        for e in edges
    }
    for spec in profile.get("edge_specs", []):
        if "property_names" in spec:
            names = eprops.get(
                (spec["source"], spec["target"], spec.get("relation")), set()
            )
            spec["property_names"] = {
                k: n for k, n in spec["property_names"].items() if k in names and k != n
            }


def d11_weights(doc):
    schema, im = doc.get("schema"), doc.get("ingestion_model")
    if not schema or not im:
        return
    edges = schema["core_schema"].get("edge_config", {}).get("edges", [])

    def target(src, tgt, rel):
        for e in edges:
            if e["source"] == src and e["target"] == tgt and e.get("relation") == rel:
                return e
        return None

    def add(edge, vertex, props):
        if edge is not None:
            _append_names(edge, [f"{vertex}@{p}" for p in props])

    def steps(pipeline):
        for s in pipeline:
            if s.get("type") == "edge":
                e = target(s.get("source"), s.get("target"), s.get("relation"))
                for w in s.get("vertex_weights", []):
                    add(e, w["name"], w.get("properties", []))
            elif s.get("type") == "descend":
                steps(s.get("pipeline", []))

    for r in im.get("resources", []):
        steps(r.get("pipeline", []))
        for x in r.get("extra_weights", []):
            e = x["edge"]
            edge = target(e.get("source"), e.get("target"), e.get("relation"))
            for w in x.get("vertex_weights", []):
                add(edge, w["name"], w.get("properties", []))


def _empty_ingestion(im) -> bool:
    """S14: no resources, no transforms, every other member at its default."""
    return canon(im, SCHEMA["properties"]["ingestion_model"]) == {}


# ---- entry points --------------------------------------------------------------------------


def normal_manifest(doc: dict) -> dict:
    doc = _rename(copy.deepcopy(doc), "graph_schema", "schema")  # S1
    root = {"type": "object", "properties": SCHEMA["properties"]}
    for k in ("schema", "ingestion_model", "bindings", "metadata"):
        if k in doc:
            doc[k] = visit(doc[k], root["properties"][k], SUGAR, {})
    if doc.get("ingestion_model") is not None and _empty_ingestion(
        doc["ingestion_model"]
    ):
        del doc["ingestion_model"]  # S14
    for k in ("schema", "ingestion_model", "bindings"):
        if k in doc:
            doc[k] = visit(doc[k], root["properties"][k], {}, DERIVE)
    d8_profile(doc)
    d11_weights(doc)
    return doc


def normal_operation(op: dict) -> dict:
    node = {"$ref": "#/$defs/Operation"}
    op = visit(copy.deepcopy(op), node, SUGAR, {})
    return visit(op, node, {}, DERIVE)
