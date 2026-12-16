# Appendix H — Changes from `graflo/canon@9` (informative)

GraFlo 1.x implements the pre-1.0 canonical version `graflo/canon@9`. This
specification differs from it as follows. Every content hash, every commit id
and every identity digest computed under `graflo/canon@9` changes.

| § | `graflo/canon@9` | This specification |
|---|---|---|
| 3.1, 6.4 | NaN and infinities rendered as `NaN`, `Infinity`; a value that is not JSON rendered as the string of Python's `str()`; an integer beyond ±(2^53 − 1) or an unpaired surrogate accepted | refused |
| 3.3, 5.4 | input rewrites not listed | the normal form, defined by Appendix F; core and authoring processors (§2.1) |
| 3.4 | one schema; no operations; object types named after implementation classes, two of them by module path | two schemas; operations under `$defs/Operation`; names of Appendix G |
| 5.6, 8.6 | a property fold keeps the property declared first | a fold is the property union |
| 6.2 | a `null` member removed whatever its default; `EdgeConfig.edges` kept when empty; a discriminator with a default removed | only members equal to their constant default are removed; discriminators are kept |
| 6.4 | Python's `json.dumps(sort_keys=True, separators=(",", ":"))`: non-ASCII escaped as `\uXXXX`, floats in Python's `repr` (`1.0`, `1e+16`), keys in code-point order | RFC 8785: UTF-8, ECMAScript numbers (`1`, `10000000000000000`), keys in UTF-16 code-unit order |
| 6.7 | `graflo/canon@9` | `gstl/canon@1` |
| 6.8 | raw source values, rendered by Python's `json.dumps(sort_keys=True, default=str)` with `", "` and `": "` separators; a digest property without a type accepted | values converted to their declared type, each rendered as text (date-times in UTC with `Z`), then RFC 8785; every digest property declares a scalar type |
| 6.10 | blank keys informative: Python's `json.dumps(sort_keys=True, separators=(",", ":"))` over every field of the document as cast, non-JSON values tagged `{"$graflo": <type>, "v": <text>}`, neighbours keyed `["n", 1]`, rule `graflo/blank@1`, the canonical version in the payload | specified: every property a blank key reads declares a type, values rendered as text, RFC 8785, rule `gstl/blank@1` |
| 6.9 | conversion by Python: a digit of any script, integer text read through a float, integers of any size, a number converted to `STRING` by Python's `str()` (`7.0`, `1e+16`) | digits `0` to `9`, integer text read exactly, `INT` and `UINT` of 64 bits, a number converted to `STRING` as RFC 8785 renders it |
| 7.2 | `{"ops", "parents"}` without the canonical version for commits with operations; `{"root", "scope"}` for naming roots; a derived root's base not covered | one payload `{"base", "ops", "parents", "scope", "tree"}` with the canonical version, for every commit |
| 8.1 | the minimal form of an operation, or its full form when the minimal one does not read back; an `accept` entry with only a kind written as that kind | the canonical form, `op` always kept; every `accept` entry an object (Appendix F, S10) |
| A | the defaults of manifest object types | the defaults of operation members as well, which their canonical form also leaves out |
| 9.1 | top-level steps hashed with `type`, nested steps without it; edge ends as `from`, `to`; descend sub-steps as `apply`; `create_edge` accepted | every step with `type`; `source`, `target`, `pipeline`; `create_edge` refused |
| 4, 8, D | a member naming a vertex or edge property spelled `field`/`fields` (indexes, weights, edge index and edge property entries, property targets, vertex filter leaves), `keep_fields`, `owner_field`; operation `ensure_extracted_fields`; refusal kinds `identity-field`, `field-type-conflict`, `field-units-conflict`, `field-type-declaration`, `reserved-field` | `property`/`properties`, `keep_properties`, `owner_property`; `ensure_extracted_properties`; `identity-property`, `property-type-conflict`, `property-units-conflict`, `property-type-declaration`, `reserved-property`. `field` names a key of a source record only, including a connector filter's operand |
| 11 | a transform's function named by `module` (a Python module) and `foo` (an attribute), imported | `function`: a built-in of §11 or `python:<module>.<name>`; `module` and `foo` refused |
| 11.2 | a built-in's non-string argument read by Python's `str()` in three built-ins and failing in the others | every built-in but `coalesce_fields` reads a number or a boolean as text; an array or an object fails the call |
