# Conformance vectors

A vector is an input document, an expected outcome, and the section of the
specification it checks. Inputs are written by hand; expected outcomes are
generated from the reference implementation by `tools/gen_vectors.py`.

| File | Input | Expected outcome |
|---|---|---|
| `vectors/ops.json` | an operation document (§8.1), at least one per kind of Appendix C | `canonical`: the canonical rendering (§6.4) of its operation payload; `hash`: the content hash (§6.5) of that payload |
| `vectors/manifests.json` | a manifest in authoring form, at least one per rule of Appendix F | `canonical`: the canonical rendering of the manifest's hash payload (§6.6), in normal form; `hash`: its content hash |
| `vectors/functions.json` | a call of a built-in (§11): `function`, `args`, `params` | `result`, or `fails` |
| `vectors/identities.json` | a vertex type and a record (§6.8, §6.9) | `payload`: the canonical rendering of the digest payload, and `identity`; `identity: null` when the record has none; `fails` when the record is refused |
| `vectors/blank-keys.json` | a vertex type, a document, a path and neighbours (§6.10) | `payload`: the canonical rendering of the key payload, and `key`; `fails` when the record is refused |

Each file names the canonical version its outcomes are for (`canon`) and its
subject (`operation`, `manifest`, `function`, `identity` or `blank`). An
operation, manifest or vertex type that does not load has the outcome
`refused`. The input of every operation and manifest vector that loads
validates against the JSON Schema, and the canonical form of an operation
vector validates against `$defs/Operation`.

To come: vectors for commits (§7.2), refusals (Appendix D) and the refused
spellings of Appendix F, and a runner that uses only a language's standard
library.

`seed/` holds a first, standard-library-only implementation of the pre-1.0
canonical form (`graflo/canon@9`, Appendix H) and its ids, built from the spec
text, the appendices and the JSON Schema. It is the starting point of the
runner, not a conformance suite yet, and has still to move to `gstl/canon@1`.
