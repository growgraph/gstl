"""Check of the seed's content hash and ids against known digests (stdlib only)."""

import hashlib
import json


def r(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def sha(v):
    return hashlib.sha256(r(v).encode()).hexdigest()


print(
    sha({"canon": "graflo/canon@3", "payload": {"b": [1, "é"], "a": None}})
    == "8beaee9397badc3e31e198eb78acf82f2f272009deecfdf242a6502795760760"
)
print(
    sha(
        {
            "ops": [{"op": "add_vertex_properties", "additions": {"a": ["y"]}}],
            "parents": ["p1"],
        }
    )[:12]
    == "1e4b4950be6e"
)
print(
    sha({"root": "abc", "scope": "scope-1"})[:12] == "21e26bfaaade",
    sha({"root": "abc", "scope": None})[:12] == "b4a4cf23ae96",
)
