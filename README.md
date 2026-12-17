# GSTL — Graph Schema & Transformation Language <img src="assets/logo.svg" alt="GSTL logo" height="32" width="32"/>

[![pre-commit](https://img.shields.io/github/actions/workflow/status/growgraph/gstl/pre-commit.yml?branch=main&label=pre-commit)](https://github.com/growgraph/gstl/actions/workflows/pre-commit.yml)
[![Spec](https://img.shields.io/badge/spec-1.0--draft-224777)](spec/gstl-1.0.md)
[![JSON Schema](https://img.shields.io/badge/JSON_Schema-2020--12-224777)](schema/gstl-1.0.json)
[![Spec license](https://img.shields.io/badge/spec_license-CC--BY--4.0-224777)](LICENSE-SPEC)
[![Code license](https://img.shields.io/badge/code_license-Apache--2.0-224777)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25306481.svg)](https://doi.org/10.5281/zenodo.25306481)
[![Reference implementation](https://img.shields.io/badge/reference_implementation-GraFlo_%E2%89%A5_2.0-224777)](https://pypi.org/project/graflo/)

GSTL is an open language for declaring, building and evolving property graphs.
A GSTL manifest declares a graph's vertex and edge types, how records from
files, databases and APIs become vertices and edges, and the typed operations
that change the manifest over time. GraFlo is its reference implementation.

**Status:** 1.0-draft. The normative core covers the document model, the
language version, the schema elements the canonical form needs, the normal
form, closure, the canonical form, content hashes and identity digests,
commits, operation documents, the structural operations on vertex and edge
types, and pipeline steps in normal form. Everything else is marked "to come
in 1.0". The draft defines the canonical version `gstl/canon@1`, which GraFlo
implements from 2.0.0; the generated material below (the appendices, the
JSON Schema and the expected outcomes of the conformance vectors) comes from
GraFlo 2.0.0.

## Contents

| Path | What | Licence |
|---|---|---|
| [`spec/gstl-1.0.md`](spec/gstl-1.0.md) | The specification text | CC-BY-4.0 |
| [`spec/appendix/`](spec/appendix/) | Tables: defaults, list order, operations, refusal kinds and name references (generated); normal-form rules and schema names (by hand); changes from GraFlo's pre-1.0 form | CC-BY-4.0 |
| [`schema/`](schema/) | JSON Schemas (2020-12) of a manifest, in authoring form (`gstl-1.0.json`) and normal form (`gstl-1.0-normal.json`), with the operations as `$defs/Operation` | Apache-2.0 |
| [`conformance/`](conformance/) | Conformance vectors for operations, manifests, the built-in functions, identity digests and blank keys, and a standard-library runner built from this specification | Apache-2.0 |
| [`tools/`](tools/) | The appendix and vector generators, the cross-reference check, and the builder of the schema site | Apache-2.0 |
| [`assets/`](assets/) | The GSTL mark, favicons and social preview | Not licensed |

The schemas' identifiers are `https://w3id.org/gstl/1.0/schema.json` and
`https://w3id.org/gstl/1.0/schema-normal.json`. w3id.org redirects them to this
repository's GitHub Pages, which a tag publishes (`tools/build_site.py`): each
tag under its own name, never changed afterwards, and `1.0/` as the newest tag of
the 1.0 line.

## Regenerating the generated material

Appendices A to E are generated from the reference implementation and never
edited by hand; Appendices F to H are written by hand. A conformance vector's
input is written by hand; its expected outcome is generated. Generate from a
GraFlo checkout, 2.0.0 or later:

```bash
uv run --project <graflo checkout> python tools/gen_appendices.py --out spec/appendix
uv run --project <graflo checkout> graflo json-schema -o schema/gstl-1.0.json
uv run --project <graflo checkout> graflo json-schema --normal -o schema/gstl-1.0-normal.json
uv run --project <graflo checkout> python tools/gen_vectors.py conformance/vectors/*.json
```

A rerun against the same GraFlo version writes identical bytes. GraFlo's test
suite compares Appendices A and B with its copy of `A-defaults.json` and
`B-list-order.json`, checks the schema's names against its copy of
`G-schema-names.json`, and reproduces every vector of its copies of the vector
files; copy them there unchanged after regenerating.

## Checks

```bash
uvx pre-commit install          # once per clone
uvx pre-commit run --all-files
```

The hooks run ruff on the Python, check that every JSON file parses, and check
with `tools/check_refs.py` that every § reference, appendix, vector `section`
and relative link resolves. No hook rewrites a generated file or reformats
JSON.

## Contributing

Reports of errors and ambiguities are welcome as issues; see
[`CONTRIBUTING.md`](CONTRIBUTING.md). A pull request is merged once its author
has accepted the [Growgraph CLA](CLA.md).

## How to cite

Cite the archived specification, [doi:10.5281/zenodo.25306481](https://doi.org/10.5281/zenodo.25306481)
(every version; each version has its own DOI on that page). [`CITATION.cff`](CITATION.cff)
holds the metadata. A citation for the accompanying preprint will be added here
once it is public.

## Licence

The specification text (`spec/`) is licensed under CC-BY-4.0
([`LICENSE-SPEC`](LICENSE-SPEC)). The JSON Schema, the tools and the
conformance material are licensed under Apache-2.0 ([`LICENSE`](LICENSE)).

The marks in `assets/` are not covered by either licence. The name GSTL may be
used to describe an implementation of this specification.
