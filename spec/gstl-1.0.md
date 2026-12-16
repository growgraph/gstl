# GSTL 1.0 — Graph Schema & Transformation Language

**Status:** 1.0-draft. This draft is normative for the document model (§3),
the language version (§4), the schema elements the canonical form needs (§5),
the normal form (§5.4), closure (§5.5), property union (§5.6), the canonical
form, content hashes and identity digests (§6), commits (§7), operation
documents (§8.1), the structural operations (§8.6) and pipeline steps in normal
form (§9.1). Sections marked *to come in 1.0* are not yet specified. Points not
yet complete are marked **Open issue** and collected in §14.

**Reference implementation:** GraFlo. This draft defines the canonical version
`gstl/canon@1` (§6.7), which GraFlo implements from 2.0.0; GraFlo 1.x
implements the pre-1.0 canonical version `graflo/canon@9`, and Appendix H lists
how the two differ. The JSON Schemas in `schema/`, Appendices A to E and the
vectors in `conformance/vectors/` are generated from GraFlo 2.0.0.

## 1. Introduction

GSTL describes a property graph in one document, the **manifest**: its vertex
and edge types, how records become vertices and edges, and where the records
come from. It also defines **operations** that change a manifest, a **canonical
form** and **content hash** that identify a manifest by what it says, and
**commits** that record a change as operations between two hashes.

The key words MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT,
RECOMMENDED, MAY and OPTIONAL are to be interpreted as described in BCP 14
(RFC 2119, RFC 8174) when, and only when, they appear in all capitals.

Terms:

- **document**: a JSON value (RFC 8259).
- **member**: a name–value pair of a JSON object.
- **object type**: a kind of JSON object the manifest contains, named as in the
  JSON Schema's `$defs` and in the appendices (`Vertex`, `Edge`, `Property`).
- **discriminator**: the member whose value selects which object type of a
  union an object is (`op` of an operation, `type` of a pipeline step).
- **constant default**: the value Appendix A gives a member. A member marked
  `required` or `computed` there has no constant default.
- **normal form**: a manifest with every rule of Appendix F applied (§5.4).
- **authoring form**: any spelling of a manifest that Appendix F brings to
  normal form.
- **processor**: software that reads, validates, canonicalizes, hashes or
  changes manifests.
- **engine**: software that loads records into a graph database according to a
  manifest.

## 2. Conformance

### 2.1 Conformance classes

- A **conforming document** is a manifest that satisfies §3 to §5, including
  closure (§5.5).
- A **core processor** reads documents in normal form. It MUST refuse a
  document that does not validate against the normal-form schema (§3.4),
  compute the canonical form, hashes and ids of §6 and §7 exactly, and, where
  it applies operations, implement §7 and §8 exactly.
- An **authoring processor** is a core processor that also reads documents in
  authoring form and brings them to normal form by Appendix F before anything
  else.
- A processor that emits a manifest or an operation MUST emit it in normal
  form.
- **Engine** conformance (loading records into a database) is informative in
  this draft, except for the closure requirements on engines in §5.5, the
  identity digests of §6.8 and the blank keys of §6.10.

### 2.2 Profiles

This draft defines one profile, `core`: everything normative above. Other
profiles are *to come in 1.0* (§12).

## 3. Document model

### 3.1 Interchange form

The normative interchange form of a manifest is JSON (RFC 8259), encoded as
UTF-8.

A manifest MAY be written in YAML. A YAML manifest MUST be JSON-compatible: it
MUST use only mappings with string keys, sequences, strings, numbers, `true`,
`false` and `null`, and every scalar whose type a YAML 1.1 reader and a YAML 1.2
reader would resolve differently (such as `yes`, `no`, `on`, `off`, `y`, `n`,
or a date) MUST be quoted. The reference implementation reads YAML 1.1, where
`yes`, `on` and `no` are booleans.

Every document MUST be an I-JSON message (RFC 7493), the domain of the
canonical rendering (§6.4):

- no number is NaN, Infinity or -Infinity;
- every number is representable as an IEEE 754 binary64 value, and one that
  the canonical rendering writes as an integer, without an exponent, lies
  within ±(2^53 − 1), so `9007199254740992` and `1e20` are refused and `1e21`
  is not;
- every string is valid Unicode, with no unpaired surrogate.

A processor MUST refuse a document that breaks one of these rules.

### 3.2 The manifest

A manifest is a JSON object with these members, each OPTIONAL:

| Member | Value | Normative in this draft |
|---|---|---|
| `schema` | a `Schema` (§5) | yes |
| `ingestion_model` | an `IngestionModel` | pipeline steps only (§9.1) |
| `bindings` | a `Bindings` object | shape only (§10) |
| `metadata` | a `ManifestMetadata` (§4) | yes |

A manifest MUST carry at least one of `schema`, `ingestion_model` and
`bindings`. A manifest MUST NOT carry any other member; the same holds for every
object type of the JSON Schema (§3.4), except where the JSON Schema declares a
free-form object.

### 3.3 Normal form and authoring forms

The **normal form** is the form the normal-form schema (§3.4) describes and the
canonical form (§6) is computed from. A manifest reaches it by the rules of
Appendix F, of two classes:

- **sugar** rewrites one spelling into another (`graph_schema` into `schema`, a
  string into `{"name": <string>}` where a `Property` is expected, the pipeline
  step spellings of §9.1);
- **derivation** fills a member from other members (an empty `identity` from
  the properties of its vertex type).

A document in authoring form is any document that the rules of Appendix F bring
to a normal form. A rule changes nothing in a document already in normal form.

### 3.4 JSON Schemas

Two JSON Schemas (draft 2020-12) describe a manifest:

| File | `$id` | Describes |
|---|---|---|
| `schema/gstl-1.0.json` | `https://ontology.growgraph.dev/gstl/1.0/schema.json` | authoring form |
| `schema/gstl-1.0-normal.json` | `https://ontology.growgraph.dev/gstl/1.0/schema-normal.json` | normal form |

A conforming document MUST validate against the authoring-form schema, and its
normal form against the normal-form schema. The authoring-form schema admits
every spelling a sugar rule of Appendix F accepts; the normal-form schema admits
none of them, requires `type` on every step and refuses an `ingestion_model`
whose members are all at their defaults. Both schemas carry the operations of
§8 as `$defs/Operation`, a union discriminated by `op`, and the same `$defs`.

The `$defs` names are language-level names, given by the rules of Appendix G
and listed there: an object type is named after the member that holds it, a
schema defines one object type per concept, no `$defs` entry is an alias of
another, and every union has a name (`Step`, `Operation`, `Connector`).
`appendix/G-schema-names.json` lists every name by kind. This text and the
generated appendices use those names.

The JSON Schemas check shape only. The rules that relate one part of a manifest
to another (closure, §5.5; uniqueness and endpoint rules, §5.2 and §5.3) are
stated in prose and checked by conformance vectors.

## 4. Language version

`metadata.gstl` states the version of GSTL a manifest is written in, as
`MAJOR.MINOR`: a string matching `^\d+\.\d+$`. For this specification it is
`"1.0"`.

- An absent `metadata.gstl` means the version is unstated. A processor MUST
  accept a manifest with no stated version.
- A processor MUST refuse a manifest whose major version it does not implement,
  and SHOULD name the major versions it does implement. A processor that
  implements a major version MUST accept any minor version of it.
- A processor that writes a manifest SHOULD state the version it writes.
- `metadata` as a whole, `metadata.gstl` included, is outside every content
  hash (§6.6).

`ManifestMetadata` also carries `name`, `description` and `provenance`; their
meaning is informative in this draft.

## 5. Schema

### 5.1 The schema object

`Schema` has three members:

| Member | Value |
|---|---|
| `metadata` | REQUIRED. A `GraphMetadata`; its `name` is REQUIRED. Outside every content hash. |
| `core_schema` | REQUIRED. A `CoreSchema`: `vertex_config` (with `vertices`) and `edge_config` (with `edges`, `inverses`, `symmetric`). |
| `db_profile` | A `DatabaseProfile`. Its shape is normative; what each member means for a given database is informative. |

### 5.2 Vertex types

`vertex_config.vertices` is an array of `Vertex` objects.

- `name` is REQUIRED and MUST be unique among the vertex types.
- `properties` is an array of `Property` objects. A property's `name` is
  REQUIRED and MUST be unique within its vertex type. `type`, when present, is
  one of the values of the `PropertyType` enumeration of the JSON Schema; absent
  means untyped.
- `identity` is the array of property names that identify a vertex. Its order is
  significant: it is the order of a composite key.
- The **identity mode** of a vertex type is, in order of precedence: `blank`
  when `blank` is true; `assigned` when `assigned` is true; `hash` when
  `hash_identity_properties` is non-empty or `identity_funnel` is present;
  otherwise `natural`.
- In `hash` mode, every property named in `hash_identity_properties` or in a
  funnel branch's `properties` MUST have a `type` (§6.8).
- In `blank` mode, every property other than the identity properties (`id`
  when `identity` is empty), the `reserved` ones and the `derived` ones MUST
  have a `type` (§6.10).
- `secondary_identities` lists further keys by which a vertex can be found.

The meaning of the identity modes for loading records is informative (§2.1),
except for the digests of §6.8 and the blank keys of §6.10.

### 5.3 Edge types

`edge_config.edges` is an array of `Edge` objects.

- `source` and `target` are REQUIRED and MUST name declared vertex types.
- `relation` is OPTIONAL. An edge type is identified by its **edge id**, the
  triple (`source`, `target`, `relation`), where an absent `relation` is a value
  of its own. Edge ids MUST be unique. One relation name MAY appear on several
  edge types with different endpoints.
- `directed` defaults to true.
- `properties` is an array of `Property` objects, unique by name within the edge
  type.
- `identities` lists alternative keys of an edge. Each key is an array of
  tokens; a token is `source`, `target`, `relation` or the name of a property of
  the edge type.
- `inverses` and `symmetric` declare inverse relations; their meaning is
  informative in this draft.

### 5.4 Normal form

A processor brings a manifest to normal form (§3.3) before it validates,
canonicalizes or changes it. Appendix F numbers every rule. The rules are
applied in the order Appendix F lists them, each to the whole document.

Derived values are part of the normal form, and so of every content hash. A
derivation can read what the canonical form does not keep: the identity a
vertex type derives from its properties follows their declaration order, while
the canonical form sorts the properties (Appendix B). Keeping the derived value
keeps two models with different keys from hashing alike.

A spelling that no rule of Appendix F accepts is invalid. Appendix F also lists
the spellings a processor refuses with a pointer to the normal spelling.

### 5.5 Closure

A manifest refers to vertex types, relations and properties by name. Closure
says when those references must resolve.

1. A **conforming manifest** validates under strict references: every vertex
   type, relation and property that a vertex step, router, edge step,
   `relation_map` entry or transform names is declared in `schema`.
   - An edge type without a relation between two vertex types declares every
     relation between them.
   - A relation named in a `relation_map` counts as declared if some declared
     edge type carries it between some pair of the step's possible endpoint
     types.
2. **Relations read from the data are not references.** This covers a
   `relation_field`, and a `relation_map` entry met with an endpoint pair that
   only the data reveals. An engine MUST skip an edge the schema does not
   declare, and SHOULD report it.
3. A processor MAY accept non-conforming (*loose*) manifests, and MAY offer
   discovery modes (`dynamic_edges`), but MUST report such a manifest as
   non-conforming.
4. An engine running strict MUST refuse a non-conforming manifest **before any
   side effect on the target**: clearing data, defining or dropping schema, or
   writing.
5. `schema` is the one normative member name for the schema block (§3.3).

### 5.6 Property union

Two `Property` objects *a* and *b* with the same `name` combine into one, their
**union**, or the union is refused. Union is commutative: the union of *a* and
*b* equals the union of *b* and *a*.

1. **`type` and `item_type`** are taken as a pair. Equal pairs carry. When one
   side has no `type`, the other side's pair carries. Two different typed pairs
   are refused; a union never widens a type.
2. **`reserved`, `merge` and `set_by`** MUST be equal on both sides, or the union
   is refused.
3. **`match` and `derived`** carry from the side that has one. Two different
   values are refused.
4. **`description`**: when only one side has one, or both are equal, it
   carries as written. Otherwise each is split into parts at every blank line
   (`"\n\n"`), and the union's description is the non-empty parts of both,
   each once, in code-point order, joined by `"\n\n"`. It is absent when
   neither side has one.
5. **`semantics`**: when one side has none, the other's carries. Otherwise `iri`
   and `label` carry when equal and are dropped when they differ; `exact_match`,
   `synonyms`, `close_match` and `broader` are the union of both sides' values;
   `unit` carries from the side that has one, and two different units are
   refused.
6. **Every other member** MUST be equal on both sides, or the union is refused.

A union refused for two units is a `property-units-conflict`, any other refused
union a `property-type-conflict` (Appendix D). An operation that folds properties
reports a refused union as `definition-conflict` (§8.6).

## 6. Canonical form and content hashes

### 6.1 Overview

Two manifests that say the same thing have the same content hash. The hash is
taken over the **canonical form** of a value in normal form (§5.4): its minimal
form (§6.2) with the order-insignificant arrays sorted (§6.3), rendered by the
JSON Canonicalization Scheme (§6.4) and digested with SHA-256 together with the
canonical version (§6.5, §6.7).

### 6.2 Minimal form

The minimal form of an object of an object type is the object with every member
removed whose value, in minimal form, equals the member's constant default
(Appendix A; `A-defaults.json` in machine-readable form). Equality is equality
of JSON values: `1` and `1.0` are equal, and members compare regardless of their
order.

- `null` is a value like any other. A member whose value is `null` is removed
  only when its constant default is `null`.
- A member marked `required` or `computed` in Appendix A is never removed.
- A discriminator is never removed, even when it equals a constant default.

Inside a free-form object (an object whose members the JSON Schema does not
enumerate, such as transform parameters), members are kept as they are.

Minimal form applies recursively, innermost objects first.

### 6.3 List order

Appendix B classifies every array-valued member of every object type as
`sorted` or `preserved`.

- The elements of a `sorted` member are ordered by their canonical rendering
  (§6.4), compared as byte strings of its UTF-8 encoding (which is the order of
  Unicode code points). Elements are canonicalized before they are sorted.
- A `preserved` member keeps its order.
- An array nested inside an array element is classified by its own member, never
  by the enclosing one: the outer array of `Edge.identities` is sorted, and each
  key inside it keeps its order.
- An object-valued member listed at the end of Appendix B passes its
  classification to the arrays among its values.

An array inside a free-form object keeps its order.

### 6.4 Canonical rendering

The canonical rendering of a JSON value is its serialization by the JSON
Canonicalization Scheme (JCS, RFC 8785), encoded as UTF-8. In particular:

- object members are ordered by their names compared as arrays of UTF-16 code
  units;
- there is no whitespace outside strings;
- strings are written as UTF-8, escaping only `"`, `\` and the control
  characters U+0000 to U+001F;
- numbers are written as ECMAScript writes an IEEE 754 binary64 value:
  `1.0` is `1`, `1e16` is `10000000000000000`, `1e-7` is `1e-7`.

The value MUST satisfy §3.1; a processor that meets a value outside it (NaN, an
infinity, an unrepresentable integer, a value that is not JSON) MUST refuse,
never render it.

### 6.5 Content hash

The content hash of a value *P* is the lowercase hexadecimal SHA-256 digest of
the canonical rendering of the object

```json
{"canon": "<canonical version>", "payload": P}
```

where *P* is already in canonical form. The canonical version is part of the
hashed bytes, so a change to the rules of this section yields different hashes
rather than reinterpreting old ones.

### 6.6 Hashes of a manifest

Let *C(x)* be the canonical form of an object *x* (§6.2, §6.3).

- **Schema payload** *S*: the object `{"core_schema": C(core_schema),
  "db_profile": C(db_profile)}`. `Schema.metadata` is not part of it. A
  `db_profile` equal to its default is `{}`, not absent.
- **Manifest hash:** the content hash of
  `{"schema": S, "ingestion_model": C(ingestion_model), "bindings": C(bindings)}`,
  where a block the manifest does not carry is `null`. `metadata` is not part of
  it.
- **Schema hash:** the content hash of *S*.
- **Graph hash:** the content hash of *C(core_schema)*.

The manifest hash covers the schema payload itself, not the schema hash: the
hashes do not compose as a Merkle tree.

The manifest hash is the identity of a manifest. Commits (§7) record it as a
**tree**.

### 6.7 Canonical version

The canonical version of this specification is the string `gstl/canon@1`. A
processor MUST use it literally in §6.5 and §7.2.

The canonical version changes only with this specification: when the rules of
§6 change, a constant default in Appendix A changes, a classification in
Appendix B changes, or a derivation rule of Appendix F changes. A change of the
canonical version is a change of the major version of this specification (§13).

### 6.8 Identity digests

A vertex type in `hash` identity mode keys each vertex by a digest of some of
its property values.

**Typed values.** Every property the digest reads (each of
`hash_identity_properties` and each branch's `properties`) MUST declare a
scalar `type` (§5.2); a manifest where one has no `type`, or has type `LIST`,
is refused at load. Each value the digest reads is first converted to that
type by §6.9, so the text `"7"` and the number `7` of an `INT` property give
one digest. A record whose value cannot be converted is refused. Every
converted value is rendered as a JSON string, its text:

| `type` | Text |
|---|---|
| `INT`, `UINT` | decimal digits, with a leading `-` when negative and no leading zeros |
| `FLOAT`, `DOUBLE` | the number as RFC 8785 renders it (`7.0` is `"7"`) |
| `BOOL` | `true` or `false` |
| `STRING` | the converted text; no Unicode normalization |
| `DATE` | the value at its own precision: `YYYY`, `YYYY-MM` or `YYYY-MM-DD` |
| `DATETIME` | the RFC 3339 form `YYYY-MM-DDTHH:MM:SS`, then `.` and the fractional seconds, truncated to microseconds, without trailing zeros when they are not zero, then `Z`. A value with a time zone is first converted to UTC; a value without one is read as UTC |
| `UUID` | lowercase hexadecimal in the 8-4-4-4-12 grouping |

A missing value, `null` and `""` are all `null`, and are not converted; a
value that converts to no value (text of white space only) is `null` too.

**Payload.** The payload is an object:

- **Flat** (`hash_identity_properties`): one member per listed property, its
  value the text or `null`. When some listed properties are derived by a
  normalizer, the payload also has a member `normalizers`: an object mapping
  each such property to the name of its normalizer. A record whose listed
  values are all `null` gets no digest.
- **Funnel** (`identity_funnel`): the branches are tried in order. All
  `properties` of the branch tried are converted, and the branch applies when
  none of its required ones (`when_all_present`, or else `properties`) is
  `null`. The first that applies supplies the payload: one member per property
  of the branch, and, when `include_branch_id` is true (its default), a member
  `_branch` whose value is the branch `id`. Later branches are not read. When
  no branch applies, the record has no identity.

**Digest.** The digest is the lowercase hexadecimal SHA-256 of the canonical
rendering (§6.4) of the payload. It carries no canonical version: a different
digest is a different identity mode, never a new rendering of this one.

The digest inputs are a set: `hash_identity_properties`, a branch's
`properties` and its `when_all_present` are unordered, and Appendix B lists
them as sorted. The order of the funnel's `branches` is significant: it is
precedence.

### 6.9 Conversion to typed values

A value of a record is converted to the `type` of the property that receives it
as follows. White space and stripping are as §11.2 defines them; a **digit** is
`0` to `9`.

**Numbers in a record.** A JSON number written without a fraction or an
exponent is the integer it denotes, whatever its size; an engine that cannot
hold it exactly refuses the record. Any other JSON number is the IEEE 754
binary64 value nearest to it.

**No value.** `null`, a string that is empty once stripped, and an empty array
convert to no value under every type.

**Number text.** A string is **number text** when, once stripped, it is an
optional `+` or `-`, then either digits optionally followed by `.` and further
digits or `.` followed by digits, then optionally `e` or `E`, an optional sign
and digits. Its value is the decimal number it denotes.

| `type` | Converts | Refused |
|---|---|---|
| `INT`, `UINT` | a number whose value is an integer; number text whose value is an integer, taken exactly (`"7.0"` is 7, `"1e3"` is 1000) | a boolean; any other string; an integer outside −2^63 to 2^63 − 1 for `INT`, or outside 0 to 2^64 − 1 for `UINT` |
| `FLOAT`, `DOUBLE` | a number; number text, rounded to the nearest binary64 value, ties to even | a boolean; any other string; a value beyond the binary64 range |
| `BOOL` | a boolean; the numbers 0 (`false`) and 1 (`true`) written without a fraction or an exponent; a string that, stripped and with ASCII letters in lower case, is `true`, `yes` or `1`, or `false`, `no` or `0` | anything else |
| `STRING` | a string, stripped; an integer, as its decimal digits with a leading `-` when negative; any other number, as RFC 8785 renders it (`7.0` is `"7"`, `1e21` is `"1e+21"`) | a boolean |
| `DATE` | a string that, stripped, is `YYYY`, `YYYY-MM` or `YYYY-MM-DD` in digits, naming a year from 0001 to 9999 and, where given, a month and a day of the proleptic Gregorian calendar | anything else, a time of day included |
| `DATETIME` | a string that, stripped, with a space as its eleventh character read as `T` and a final `z` read as `Z`, is `YYYY-MM-DD` in digits, optionally followed by `T`, `HH:MM`, optionally `:SS` and optionally `.` and one or more digits, then optionally `Z`, or `+` or `-` followed by `HH:MM` or `HHMM`; naming a valid date, an hour 00 to 23, minutes and seconds 00 to 59, and an offset below 24 hours. A date alone is midnight | anything else |
| `UUID` | a string that, stripped, is 32 hexadecimal digits of either case grouped 8-4-4-4-12 by `-`; it converts to lower case | anything else |

An array or an object converts to no scalar type.

**Units.** For an `INT`, `UINT`, `FLOAT` or `DOUBLE` property, a string that,
once stripped, is not number text but is number text, optional white space and
a **unit token** converts as follows. A unit token starts with a character of
Unicode general category L, Nl or No, or one of `%`, `°`, `‰`, `$`, `€`, `£`
and `¥`, and runs to the end of the string without white space. When the token
equals the property's `semantics.unit`, compared character by character, the
string converts as its number text alone; otherwise it is refused, also when no
unit is declared.

### 6.10 Blank keys

A vertex type in `blank` mode has no key of its own: each vertex is keyed by
the record it is cast from, so casting the same record again gives the same
key. A vertex whose identity property already holds a value keeps it.

**Inputs.** The key of a blank vertex is computed from:

- its vertex type;
- its document: the values it holds for the properties §5.2 requires to be
  typed;
- its **path**: the place in the record it is cast from, an array of member
  names and zero-based positions from the record's root;
- its **neighbours**: one entry for each vertex of another type that is not
  blank which the same record casts with every identity property holding a
  value, as an array of the vertex type and the array of its identity values
  in `identity` order. A typed identity value is its text (§6.8); an untyped
  one is its JSON value, and a record holding an untyped identity value that
  is not a JSON string or number is refused. Repeated entries are kept once,
  and the entries are sorted by the UTF-8 bytes of their canonical rendering
  (§6.4).

Which vertices a record casts, and at which path, follows from the ingestion
model and is informative (§2.1).

**Payload.** The payload is an object with the members:

- `rule`: the string `gstl/blank@1`;
- `type`: the name of the vertex type;
- `properties`: an object with one member per property of the document that
  holds a value, its text (§6.8). A `LIST` value is the array of the texts of
  its items, converted to `item_type`; a list without items holds no value. A
  property that holds no value has no member, so declaring a new property
  does not move existing keys;
- `path`: the path;
- `neighbours`: the array of neighbours.

A value that cannot be converted to its type refuses the record (§6.9).

**Key.** The key is the lowercase hexadecimal SHA-256 of the canonical
rendering (§6.4) of the payload.

## 7. Commits

### 7.1 The commit object

A commit records one change to a manifest.

| Member | Value |
|---|---|
| `id` | The commit id (§7.2). |
| `parents` | Parent commit ids, in order. Empty for a root; one for an ordinary change; two or more for a merge. The first parent is the one the operations apply to. |
| `ops` | The operations (§8), in order, as a change from the first parent's tree. |
| `tree_before` | The manifest hash of the first parent's manifest, or, on a derived root, of the manifest its operations apply to; absent on a naming root. |
| `tree` | The manifest hash of the manifest the commit produces. |
| `scope` | OPTIONAL, on roots only: a string naming the lineage the root starts, which separates two lineages whose first commits are otherwise identical. |
| `kind` | One of `root`, `edit`, `merge`, `merge3`, `revert`, `lift`. |
| `reversible` | Whether every operation in `ops` has an inverse (§8.5). |
| `recipe` | On `merge`, `merge3` and `lift` commits: the declaration that produced the commit, with its content hash (informative in this draft). |
| `label`, `created_at`, `notes` | Labels; outside the commit id. |

A commit MUST satisfy:

- a commit with parents has at least one operation and no `scope`;
- a commit without operations (a **naming root**) has no `tree_before`; it
  asserts that `tree` exists;
- a commit without parents but with operations (a **derived root**) carries the
  `tree_before` its operations apply to;
- a `lift` commit has exactly one parent;
- a `recipe` appears only on the kinds above, and its kind matches the commit's
  kind.

### 7.2 Commit id

Every commit's id is given by one formula. The **commit payload** is the object

```json
{"base": "<tree_before>", "ops": [O1, O2, ...], "parents": ["<id>", ...],
 "scope": "<scope>", "tree": "<tree>"}
```

where each *Oi* is the operation payload of §8.1, and where `base` is left out
when the commit has no `tree_before`, `ops` and `parents` when they are empty,
and `scope` when the commit has none. A naming root's payload is therefore
`{"tree": …}` or `{"scope": …, "tree": …}`, and an edit's is
`{"base": …, "ops": […], "parents": […], "tree": …}`.

The commit id is the first 12 hexadecimal digits of the content hash (§6.5) of
the commit payload. The order of `parents` is part of the id: a merge
materialized against A then B is not the merge materialized against B then A.

### 7.3 Replay

A history is verified by replay. For each commit with parents, a processor
applies `ops` in order to the manifest whose hash is the first parent's `tree`.
The hash of that manifest MUST equal `tree_before`, and the hash of the result
MUST equal `tree`; otherwise the history is refused.

A commit whose operations leave the manifest unchanged MUST NOT be recorded.

Merge commits are materialized: their `ops` are the change from the first
parent to the merged result. How a merge is computed, and its recipe, are
informative in this draft.

## 8. Operations

### 8.1 Operation documents

An operation is a JSON object whose discriminator `op` names its kind. Appendix
C lists every kind; `$defs/Operation` of the JSON Schemas (§3.4) gives the shape
of each, and Appendix A the constant defaults of its members.

The **operation payload** recorded in a commit is the canonical form of the
operation, computed as for a manifest: the minimal form of §6.2 (with `op`
always kept) and the list order of §6.3.

A processor MUST refuse an operation document with a member its kind does not
declare.

### 8.2 Applying operations

Operations apply to a manifest in order. When any operation of a sequence is
refused, the sequence is refused and the manifest is unchanged. An operation
document that violates its own shape (a required member missing, a rename onto
itself) is invalid and is never applied.

### 8.3 Refusals

A refusal carries a **kind** from Appendix D and the **subjects** it is about:
the names of vertex types, relations, edge ids, properties or resources.
Conformance vectors compare refusals by kind. Every refusal an operation of
§8.6 can raise is listed with it.

### 8.4 Name references and renames

Appendix E lists every place a manifest holds the name of a vertex type, a
relation, a resource, a property or a secondary identity. A rename of vertex
types, relations or resources maps every place of its kind, in every block of
the manifest, in one step. A type marked *rerouted* in Appendix E (a vertex
router) is first rerouted against the schema's vertex types, then renamed.
Effects on `ingestion_model` and `bindings` are informative in this draft.

### 8.5 Inverses

An operation's inverse is computed from the manifest **before** the operation.
An inverse is exact or absent: it is offered only when applying the operation
and then the inverse restores the manifest hash of the state before. Appendix C
gives, per kind, whether an inverse exists, and why not when it does not.

### 8.6 Structural operations

The operations of this section are normative for their effect on
`schema.core_schema`. Their effect on `db_profile`, `ingestion_model` and
`bindings` (pruning, rewriting references) is informative in this draft.

Every operation below is refused with `missing-block` when the manifest has no
`schema`.

#### `add_vertices`

- **Payload:** `vertices`: a non-empty array of `Vertex` objects with distinct
  names.
- **Refusals:** `already-exists` if a name is already declared.
- **Effect:** the vertex types are added.
- **Inverse:** `remove_vertices` of the added names.

#### `remove_vertices`

- **Payload:** `names`: a non-empty array of vertex type names.
- **Refusals:** `unknown-vertex` if a name is not declared.
- **Effect:** the vertex types are removed, and with them every edge type whose
  `source` or `target` is one of them. A surviving vertex type whose
  `subclass_of` named a removed type names that type's parents instead; the
  `subproperty_of` of surviving edge types is spliced the same way.
- **Inverse:** `add_vertices` of the removed definitions, offered only when
  nothing cascaded with them (§8.5).

#### `rename_vertices`

- **Payload:** `renames`: a non-empty object `{old: new}`. It MUST be injective
  and MUST NOT rename a name onto itself.
- **Refusals:** `unknown-vertex` if an old name is not declared;
  `name-collision` if a new name is a declared type the map does not rename.
- **Effect:** every vertex-type place of Appendix E is mapped.
- **Inverse:** the reversed map.

#### `add_vertex_properties`

- **Payload:** `additions`: a non-empty object `{vertex: [Property, ...]}`.
- **Refusals:** `unknown-vertex`; `definition-conflict` if an entry redeclares an
  existing property with a different definition (an identical one is a no-op);
  `not-applicable` if the database profile's target cannot store the property's
  type.
- **Effect:** the properties are added to the vertex types.
- **Inverse:** `remove_vertex_properties` of the names it introduced.

#### `remove_vertex_properties`

- **Payload:** `removals`: a non-empty object `{vertex: [name, ...]}`.
- **Refusals:** `unknown-vertex`; `unknown-property` if a name is not a property
  of that vertex type; `identity-property` if a name is used by any identity of the
  vertex type: `identity`, `hash_identity_properties`, a funnel branch, or a
  secondary identity.
- **Effect:** the properties are removed.
- **Inverse:** `add_vertex_properties` of the removed definitions, offered only
  when re-adding them restores the manifest hash (§8.5).

#### `rename_vertex_properties`

- **Payload:** `renames`: a non-empty object `{vertex: {old: new}}`; no entry may
  rename a name onto itself unless another entry renames onto that same name.
- **Refusals:** `unknown-vertex`; `unknown-property`; `name-collision` if a new
  name is a property the map leaves unrenamed; `definition-conflict` if a fold
  is refused.
- **Effect:** in each named vertex type, `properties`, `identity`,
  `hash_identity_properties`, the funnel branches' `properties` and
  `when_all_present`, the secondary identities and the property names in
  `filters` follow the map. A map that renames two or more properties onto one
  name **folds** them: the resulting property is their union (§5.6). In an
  array whose order is significant (`identity`), the folded name takes the
  position of the first of its old names, and later ones are removed.
- **Inverse:** the reversed map, when the map folds nothing.

#### `add_edges`

- **Payload:** `edges`: a non-empty array of `Edge` objects.
- **Refusals:** `already-exists` if an edge id is already declared;
  `unknown-vertex` if an endpoint is not declared.
- **Effect:** the edge types are added.
- **Inverse:** `remove_edges` of the added edge ids.

#### `remove_edges`

- **Payload:** `relations`: an array of relation names, and `edges`: an array of
  edge selectors `{source, target, relation}` (an absent `relation` selects the
  edge type without one). At least one is non-empty; selectors are distinct.
- **Refusals:** `unknown-relation` if no edge type carries a named relation;
  `unknown-edge` if a selector matches no edge type.
- **Effect:** the selected edge types, and every edge type carrying a named
  relation, are removed; `subproperty_of` is spliced as for `remove_vertices`.
- **Inverse:** `add_edges` of the removed definitions, offered only when nothing
  else cascaded with them (§8.5).

#### `rename_relations`

- **Payload:** `renames`: a non-empty object `{old: new}`, injective, with no
  rename onto itself.
- **Refusals:** `unknown-relation`; `name-collision` if a renamed edge id would
  equal an edge id that the map leaves alone. A relation name reused on a
  different endpoint pair is not a collision.
- **Effect:** every relation place of Appendix E is mapped.
- **Inverse:** the reversed map.

#### `add_edge_properties`, `remove_edge_properties`, `rename_edge_properties`

- **Payload:** a map keyed by relation (`additions`, `removals` or `renames`),
  which applies to every edge type carrying the relation, and `per_edge`: an
  array of entries that select one edge type by `{source, target, relation}`.
- **Refusals:** `unknown-relation`; `unknown-edge`; for removals and renames,
  `unknown-property` if no selected edge type has the property; for additions,
  `definition-conflict` and `not-applicable` as for `add_vertex_properties`;
  for removals, `identity-property` if the property is a token of the edge type's
  `identities`; for renames, `name-collision` and `definition-conflict` as for
  `rename_vertex_properties`.
- **Effect:** the properties of the selected edge types are added, removed or
  renamed; a rename also maps the property tokens of `identities`, and folds as
  `rename_vertex_properties` does.
- **Inverse:** as for the vertex counterparts.

#### `set_edge_directed`

- **Payload:** `edges`: a non-empty array of distinct edge selectors;
  `directed`: a boolean.
- **Refusals:** `unknown-edge`.
- **Effect:** `directed` of each selected edge type is set.
- **Inverse:** `set_edge_directed` with the previous value, when every selected
  edge type had the same previous value.

### 8.7 Other operations

Every other kind in Appendix C is part of the vocabulary with the shape
`$defs/Operation` gives and the inverse class Appendix C gives. Its semantics
are informative in 1.0-draft.

## 9. Ingestion model

The behaviour of resources, pipeline steps, transforms and routers is *to come
in 1.0*. This draft fixes the normal form of pipeline steps, which the
canonical form of an `ingestion_model` needs.

### 9.1 Pipeline steps in normal form

A resource's `pipeline` is an array of steps. In normal form, every step, at
every depth, is an object whose discriminator `type` is one of `vertex`,
`edge`, `transform`, `descend` and `vertex_router`, with the members of that
step kind beside it:

```json
{"type": "vertex", "vertex": "person"}
{"type": "edge", "source": "person", "target": "company", "relation": "works_at"}
{"type": "descend", "key": "items", "pipeline": [{"type": "vertex", "vertex": "item"}]}
```

- An edge step names its ends `source` and `target`.
- A `descend` step holds its sub-steps in `pipeline`, each a step in normal
  form.
- A `vertex_router` step carries `role`; when the step does not state one,
  `role` is derived from `type_field` (Appendix F, rule D4).

Appendix F, rules S4 to S6, brings every authoring spelling of a step to this
form. A step written `{"create_edge": …}` is not GSTL and MUST be refused.

## 10. Bindings

To come in 1.0.

## 11. Built-in functions

### 11.1 Function references

A `Transform`, a `TransformCall` and a `DerivationSpec` name the function they
run in one member, `function`:

- a **built-in**: one of the names of §11.3, whose algorithm this section
  defines;
- a **Python reference**: `python:` followed by a module path and an attribute
  name, joined by `.` (`python:my_package.transforms.parse_date`). Only an
  implementation that can import that module can run it.

A processor MUST refuse a `function` that is neither, and a Python reference
that names a built-in (`python:graflo.util.transform.normalized_key` is written
`normalized_key`). A processor that cannot run Python references MUST refuse a
document that holds one; a later profile (§12) marks such documents
non-portable. `DerivationSpec.function` defaults to `normalized_key`.

### 11.2 Calling a function

A function takes positional arguments and named parameters: the transform's
input values, in order, and its `params`. A `coalesce_fields` call takes the
whole record instead (`strategy: all`).

Each argument of a built-in other than `coalesce_fields` is read as text: a
string as it is, `null` as `null`, `true` and `false` as the strings `"true"`
and `"false"`, and a number as the text `STRING` converts it to (§6.9); an array
or an object fails the call. A call whose parameters the function does not
take, or that fails, fails the transform.

- **White space** is every character of Unicode general category Zs, and
  U+0009 to U+000D, U+001C to U+001F, U+0085, U+2028 and U+2029.
- **Stripping** a string removes white space from both ends; stripping it of a
  set of characters removes characters of that set from both ends.
- **Casefolding** is Unicode full case folding (status C and F of
  `CaseFolding.txt`).
- **Lower case** is the Unicode default lower-case mapping.
- An **ASCII upper-case letter** is `A` to `Z`, an **ASCII lower-case letter**
  `a` to `z`, a **digit** `0` to `9`.

The conformance vectors of `conformance/vectors/functions.json` were generated
with Unicode 15.0.

### 11.3 The built-ins

**`normalized_key(value; strip_prefix = null, casefold = true, strip_chars = null)`**
If `value` is `null`, the result is `null`. Otherwise `value` is stripped (of
`strip_chars` when it is not `null`), then loses `strip_prefix` from its start
when it starts with it and `strip_prefix` is not empty, then is casefolded when
`casefold` is true. The result is that string, or `null` when it is empty.

**`gated_normalized_key(gate, value; prefix = "", strip_prefix = null, casefold = true, strip_chars = null)`**
`null` when `gate` or `value` is `null` or when `gate` does not start with
`prefix`; otherwise `normalized_key(value; strip_prefix, casefold, strip_chars)`.
An empty `prefix` admits every gate.

**`affix_gated_key(value; prefix = "", suffix = "", casefold = true, strip_chars = null)`**
If `value` is `null`, the result is `null`. Otherwise `value` is stripped (of
`strip_chars` when it is not `null`). The result is `null` when the stripped
string does not start with `prefix`, does not end with `suffix`, or is shorter
than `prefix` and `suffix` together. Otherwise both are removed, the rest is
casefolded when `casefold` is true, and the result is that string, or `null`
when it is empty. The affixes are compared before casefolding.

**`tagged_key(value; tag, sep = ":")`**
If `value` is `null`, the result is `null`. Otherwise `value` is stripped; the
result is `null` when that is empty, the stripped string when `tag` is `null`
or empty, and otherwise `tag`, `sep` and the stripped string, concatenated.

**`normalize_label(value)`**
If `value` is `null`, the result is `null`. Otherwise `value` is brought to
Unicode normalization form NFKC and casefolded; every character that is `_`,
or that is neither white space nor of general category L or N, becomes a
space; the runs of white space split the string into words, which are joined
by single spaces (U+0020). The result is that string, or `null` when it holds
no word.

**`coalesce_fields(record; fields)`**
The first value among the members `fields` names on `record`, in that order,
that is present, not `null`, and not a string made of white space only; `null`
when there is none.

**`split_keep_part(s; sep = "/", keep = -1)`**
`s` is split at every occurrence of `sep` into parts. When `keep` is an
integer, the result is the part at that index; a negative index counts from
the end, `-1` being the last part. When `keep` is an array of integers, the
result is the parts at those indexes, in the order of `keep`, joined by `sep`.
An index out of range fails the call.

**`remove_prefix(s; prefix)`**, **`remove_suffix(s; suffix)`**
`s` without `prefix` at its start (or `suffix` at its end) when it has it;
otherwise `s`.

**`camel_to_snake(s)`**
The empty string is returned as it is. Otherwise, scanning from the start:
first, before every ASCII upper-case letter that is followed by one or more
ASCII lower-case letters and preceded by any character other than a line feed,
an underscore is inserted, matches not overlapping (the regular expression
`(.)([A-Z][a-z]+)` replaced by `$1_$2`); then an underscore is inserted between
every ASCII lower-case letter or digit and a following ASCII upper-case letter
(`([a-z0-9])([A-Z])` replaced by `$1_$2`); then the string is put in lower case.
`HTTPServerError` gives `http_server_error`.

**`snake_to_camel(s; upper_first = false)`**
The empty string is returned as it is. The leading and the trailing runs of
underscores are kept as they are. The underscores split the rest into its
non-empty parts; when there are none, the result is `s`. When there are
several, every part that has a cased character and no lower-case one is put
in lower case. Every part after the first has its first character put in
upper case. The first part has its first character put in upper case when
`upper_first` is true. Otherwise its leading run of ASCII upper-case letters is
put in lower case, except the run's last letter when all of these hold: the
run is longer than one letter, a lower-case letter follows it, and that letter
is not an `s` followed by no ASCII lower-case letter (`HTTPServer` gives
`httpServer`, `IDs` gives `ids`). The result is the leading underscores,
the parts concatenated, and the trailing underscores. `USER_ID` gives `userId`;
`customerID` stays `customerID`.

## 12. Profiles

To come in 1.0.

## 13. Versioning

This specification follows semantic versioning.

- A change that makes a conforming document non-conforming, or that changes a
  hash or id of §6 or §7, is a major version.
- A change of the canonical version (§6.7) is always a major version.
- A change of the identity digests of §6.8 or the blank keys of §6.10 is a
  major version.
- In Appendix F, a new sugar rule is a minor version; a removed sugar rule and
  any change to a derivation rule are major versions.
- In Appendix G, a new name is a minor version; a renamed or removed name is a
  major version.
- `metadata.gstl` states `MAJOR.MINOR` (§4).
- The JSON Schemas' `$id` names the `MAJOR.MINOR` they describe.

## 14. Open issues

1. *Closed.* Every rewrite the reference implementation performs on input is
   a rule of Appendix F, and every other spelling it once read is refused.
2. *Closed.* The names of Appendix G are final; both schemas and Appendices A
   to E use them.
3. *Closed.* The JSON Schemas in `schema/` and Appendices A to E are generated
   from a GraFlo development version that implements `gstl/canon@1`.
4. *Closed.* Conversion to typed values is normative (§6.9).
5. *Closed.* A transform names its function by a built-in or a Python
   reference (§11.1).
6. *Closed.* A built-in reads each argument as text (§11.2).

## Appendices

Appendices A to E are generated from the reference implementation by
`tools/gen_appendices.py`. Once published they belong to this specification:
the reference implementation is tested against Appendices A and B, and a
difference is a defect in one or the other, settled by a change of this
specification. Appendices F and G are written by hand. Appendix H is
informative.

- [Appendix A — Defaults](appendix/A-defaults.md) ([JSON](appendix/A-defaults.json))
- [Appendix B — List order](appendix/B-list-order.md) ([JSON](appendix/B-list-order.json))
- [Appendix C — Operations](appendix/C-operations.md)
- [Appendix D — Refusal kinds](appendix/D-refusal-kinds.md)
- [Appendix E — Name references](appendix/E-name-references.md)
- [Appendix F — Normal-form rules](appendix/F-normal-form.md)
- [Appendix G — Schema names](appendix/G-schema-names.md)
- [Appendix H — Changes from `graflo/canon@9`](appendix/H-changes.md) (informative)

## References

- RFC 2119 and RFC 8174, *Key words for use in RFCs to Indicate Requirement Levels*.
- RFC 8259, *The JavaScript Object Notation (JSON) Data Interchange Format*.
- RFC 7493, *The I-JSON Message Format*.
- RFC 8785, *JSON Canonicalization Scheme (JCS)*.
- RFC 3339, *Date and Time on the Internet: Timestamps*.
- FIPS 180-4, *Secure Hash Standard* (SHA-256).
- JSON Schema, draft 2020-12.
- YAML 1.1 and YAML 1.2.
