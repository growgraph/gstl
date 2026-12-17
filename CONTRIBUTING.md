# Contributing to GSTL

GSTL 1.0 is a draft. Reports of errors, ambiguities and gaps are the most useful
contribution now, from implementers above all.

## Issues

Open an issue with the template that fits:

- **Specification error or ambiguity:** a section that is wrong, contradicts
  another, or can be read two ways. Name the section (`§6.4`, Appendix F S5).
- **JSON Schema bug:** a manifest the schema accepts or refuses wrongly.
- **Conformance vector:** an expected outcome you believe is wrong, or a case
  no vector covers.
- **Change proposal:** a new feature or a change to the language. Discuss it in
  the issue before writing text: a proposal says what problem it solves, what
  changes in the canonical form and the content hashes, and how documents
  written today are affected.

## Pull requests

A pull request changes one thing and says which issue it settles.

- **Hand-written material** (`spec/gstl-1.0.md`, Appendices F to H, vector
  inputs): edit it directly.
- **Generated material** (Appendices A to E, `schema/`, vector outcomes): never
  edit it by hand. Open an issue instead; the fix lands in the generator's
  source and the material is regenerated (see the README).
- **Checks:** `uvx pre-commit run --all-files` passes. It checks that every §
  reference, appendix, vector `section` and relative link resolves.

## Licence and the CLA

Specification text is licensed under CC-BY-4.0, and the JSON Schema, the
conformance material and the tools under Apache-2.0 (see the README). Before
your first pull request is merged, you accept the
[Growgraph Contributor License Agreement](CLA.md) once, by commenting on the
pull request. If you write as part of your employment or for a client, they
must authorize it or sign the Corporate CLA.
