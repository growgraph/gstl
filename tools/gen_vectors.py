"""Fill in the expected outcomes of the GSTL conformance vectors.

Run from a GraFlo checkout or environment:

    uv run python <gstl>/tools/gen_vectors.py <gstl>/conformance/vectors/*.json

Each vector's ``input`` is written by hand or drawn once; this tool rewrites
``canonical`` and ``hash`` from the reference implementation. The file's
``subject`` says what an input is: an ``operation``, whose expected outcome is
the canonical rendering (§6.4) of its operation payload (§8.1), or a
``manifest``, whose expected outcome is the canonical rendering of the payload
its manifest hash digests (§6.6). ``hash`` is the content hash (§6.5) of that
payload; a document that does not load is ``refused``. A ``function`` vector calls a built-in (§11) with its ``args`` and
``params``; its expected outcome is the ``result``, or ``fails`` when the call
fails. An ``identity`` vector keys a ``record`` under a ``vertex`` type (§6.8);
its expected outcome is the digest ``payload`` in canonical rendering and the
``identity`` it gives, ``identity: null`` when the record has none, ``fails``
when the record is refused, or ``refused`` when the vertex type does not load.
A ``blank`` vector keys a ``document`` of a blank ``vertex`` at a ``path``, with
``neighbours`` (§6.10); its expected outcome is the key ``payload`` in canonical
rendering and the ``key``, ``fails`` or ``refused``.
A rerun against the same GraFlo version writes identical bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
from typing import Any

from graflo.architecture.contract.ingestion.functions import BUILTINS
from graflo.architecture.contract.manifest import GraphManifest
from graflo.architecture.evolution.canonicalize import (
    CANON_VERSION,
    canonical_bytes,
    canonical_op_payload,
)
from graflo.architecture.evolution.hashing import manifest_hash_payload, stable_hash
from graflo.architecture.evolution.ops import ManifestOp
from graflo.architecture.schema.coerce import CoercionError
from graflo.architecture.schema.identity_blank import blank_payload
from graflo.architecture.schema.identity_digest import digest_payload
from graflo.architecture.schema.vertex import Vertex
from pydantic import TypeAdapter, ValidationError

_OPERATION: TypeAdapter[Any] = TypeAdapter(ManifestOp)


def _payload(subject: str, document: Any) -> Any:
    if subject == "operation":
        return canonical_op_payload(_OPERATION.validate_python(document))
    if subject == "manifest":
        return manifest_hash_payload(GraphManifest.model_validate(document))
    raise SystemExit(f"unknown subject {subject!r}")


def _call(document: dict[str, Any]) -> dict[str, Any]:
    function = BUILTINS[document["function"]]
    try:
        result = function(*document.get("args", []), **document.get("params", {}))
    except Exception:  # noqa: BLE001 — any failure fails the call (§11.2)
        return {"fails": True}
    return {"result": result}


def _identity(document: dict[str, Any]) -> dict[str, Any]:
    try:
        vertex = Vertex.model_validate(document["vertex"])
    except ValidationError:  # the vertex type does not load (§5.2, §6.8)
        return {"refused": True}
    try:
        payload = digest_payload(document["record"], vertex)
    except CoercionError:  # the record is refused (§6.8)
        return {"fails": True}
    if payload is None:
        return {"identity": None}
    return {
        "payload": canonical_bytes(payload).decode("utf-8"),
        "identity": hashlib.sha256(canonical_bytes(payload)).hexdigest(),
    }


def _blank(document: dict[str, Any]) -> dict[str, Any]:
    try:
        vertex = Vertex.model_validate(document["vertex"])
    except ValidationError:  # the vertex type does not load (§5.2)
        return {"refused": True}
    try:
        payload = blank_payload(
            vertex,
            document["document"],
            path=document["path"],
            neighbours=document["neighbours"],
        )
    except CoercionError:  # the record is refused (§6.10)
        return {"fails": True}
    return {
        "payload": canonical_bytes(payload).decode("utf-8"),
        "key": hashlib.sha256(canonical_bytes(payload)).hexdigest(),
    }


def fill(subject: str, vector: dict[str, Any]) -> dict[str, Any]:
    outcomes = {"function": _call, "identity": _identity, "blank": _blank}
    if subject in outcomes:
        return {
            "id": vector["id"],
            "section": vector["section"],
            "input": vector["input"],
            **outcomes[subject](vector["input"]),
        }
    try:
        payload = _payload(subject, vector["input"])
    except ValidationError:  # the document does not load (§3)
        return {
            "id": vector["id"],
            "section": vector["section"],
            "input": vector["input"],
            "refused": True,
        }
    return {
        "id": vector["id"],
        "section": vector["section"],
        "input": vector["input"],
        "canonical": canonical_bytes(payload).decode("utf-8"),
        "hash": stable_hash(payload),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", type=Path, nargs="+")
    for path in parser.parse_args().paths:
        regenerate(path)


def regenerate(path: Path) -> None:
    existing = json.loads(path.read_text(encoding="utf-8"))
    subject, vectors = existing["subject"], existing["vectors"]
    ids = [vector["id"] for vector in vectors]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"{path}: vector ids repeat")
    document = {
        "canon": CANON_VERSION,
        "generated_by": f"GraFlo {importlib.metadata.version('graflo')}",
        "subject": subject,
        "vectors": [
            fill(subject, vector) for vector in sorted(vectors, key=lambda v: v["id"])
        ],
    }
    text = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")
    print(f"{path}: {len(vectors)} vectors")


if __name__ == "__main__":
    main()
