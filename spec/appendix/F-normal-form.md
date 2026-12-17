# Appendix F — Normal-form rules

Written by hand. The reference implementation registers every rewrite it performs on load under a rule of this appendix, and a test refuses an unregistered one. A spelling that no rule here accepts is invalid; the list of spellings refused with a pointer to their normal spelling follows the rules.

The rules that bring a manifest to normal form (§3.3, §5.4), in the order they
apply. Each rule applies to the whole document. A rule changes nothing in a
document already in normal form.

- **Sugar** rules (S) rewrite one spelling into another. An authoring processor
  applies them; a core processor never meets their input.
- **Derivation** rules (D) fill a member from other members. Their results are
  part of the normal form and of every content hash.

## Sugar

| Rule | Where | Written | Normal form |
|---|---|---|---|
| S1 | the manifest | member `graph_schema` | member `schema` |
| S2 | `Schema` | member `graph` | member `core_schema` |
| S3 | every array of `Property` objects, including the entries of `add_vertex_properties` and `add_edge_properties` | a string *n* | `{"name": n}` |
| S4 | every pipeline step, at every depth | a step without `type` | the same step with `type`, by the table below |
| S5 | edge steps and the entries of their `links`; `descend` steps | `from`, `to`; `apply` | `source`, `target`; `pipeline` |
| S6 | `descend` `pipeline` | a single step | an array of that one step |
| S7 | `KeySelection.names` | a string *n* | `[n]` |
| S8 | `rename_vertices` | member `vertices` | member `renames` |
| S9 | `rename_relations` | member `relations` | member `renames` |
| S10 | every `accept` array of an operation | a string *k* | `{"kind": k}` |
| S11 | `input` and `output` of a transform and of a transform step's `call`, and each entry of their `input_groups` and `output_groups`; `FilterExpression.value` | a string *v*; for `value`, any *v* that is not an array, `null` included | `[v]` |
| S12 | `Bindings.connectors` | a connector with `base` *t* | the members of the template *t* of `connector_templates` other than `name` and `conn_proxy`, overridden member by member by the connector's own (`params`, `row_annotations` and `headers` merged one level deep), without `base`; when *t* has a `conn_proxy` and no `connector_connection` entry names the connector, the entry `{"connector": <name>, "conn_proxy": <t's conn_proxy>}` is appended |
| S13 | every `FilterExpression`: vertex `filters`, table connector `filters`, `deps` | an array `[cmp_operator, value, property?, unary_op?]`; an array `[logical operator, deps]`; an object with one member `AND`, `OR`, `NOT` or `IF_THEN` (any case) whose value is the array of operands; an object without `kind` | the leaf or composite expression it spells, with `kind` |
| S14 | the manifest | an `ingestion_model` with no resources, no transforms and every other member at its default | no `ingestion_model` |

### S4: the type of a pipeline step

A step that has no `type` gets one from the first row whose condition it meets.
Where the row names a wrapping member, that member's object value is merged
into the step and the wrapping member is removed.

| Order | Condition | `type` | Wrapping member |
|---|---|---|---|
| 1 | has `vertex` | `vertex` | — |
| 2 | has `edge` | `edge` | `edge` |
| 3 | has (`source` or `from`) and (`target` or `to`) | `edge` | — |
| 4 | has `links`, `source_role` or `target_role` | `edge` | — |
| 5 | has `descend` | `descend` | `descend` |
| 6 | has `vertex_router` | `vertex_router` | `vertex_router` |
| 7 | has `type_field` | `vertex_router` | — |
| 8 | has `transform` | `transform` | `transform` (its value MUST be an object) |
| 9 | has `apply` or `pipeline` | `descend` | — |
| 10 | has `rename` or `call` | `transform` | — |

A step that meets no row is invalid. A step with the member `create_edge` is
invalid (§9.1).

### Refused spellings

A processor refuses these spellings, which no rule accepts, and names the
normal spelling in its message.

| Where | Refused | Written |
|---|---|---|
| a resource | member `apply` | member `pipeline` |
| edge steps and `links` entries | `source_type_field`, `target_type_field` | `source_role`, `target_role` |
| `vertex` and `vertex_router` steps | member `from_doc` | member `from` |
| a transform guard (`when`) | member `values` | member `in` |
| `rename_resources` | member `resources` | member `renames` |
| `replace_identity` | member `vertices` | member `replacements` |
| `EdgePropertyDefaults` | member `properties` | member `values` |
| `TableConnector` | `table`, `schema` | `table_name`, `schema_name` |
| an `extra_weights` entry | an edge object, or one without `edge` | `{"edge": {...}, "vertex_weights": [...]}` |
| `secondary_identities` entries | an array or a string | `{"properties": [...]}` |
| `Edge.identities` | an array of strings | an array of keys, `[[...]]` |
| `keys` of a transform | a string or an array | `{"mode": "include", "names": [...]}` |
| a member whose default is an empty array | `null` | `[]`, or the member left out |
| a `FilterExpression` leaf | member `operator` | member `cmp_operator` |
| Kafka connector topics | a name with surrounding white space, or empty | the bare name |
| property types | any case other than upper case | upper case (`INT`) |

## Derivation

| Rule | Where | Derivation |
|---|---|---|
| D1 | `Vertex` in `natural` identity mode | When `identity` is empty and `vertex_config.identity_from_all_properties` is true (its default), `identity` becomes the names of all the vertex type's properties, in declaration order. |
| D2 | every inverse table: `EdgeConfig`, `declare_edge_inverses`, `CanonicalMap` | `inverses` and `symmetric` define a map from relation to inverse relation, which MUST be a function: a relation paired with itself, a relation with two inverses, and a relation both paired and symmetric are refused. In normal form each pair appears once with its two names in code-point order (in `EdgeConfig`, an array of `{"relation": …, "inverse": …}` objects whose `relation` is the lesser name; in an object `{relation: inverse}`, keyed by the lesser name), each symmetric name appears once, and the arrays are in code-point order. |
| D3 | `Edge.identities` | A key that appears more than once is kept once; a name repeated within a key is kept once, at its first position; an empty key is removed. |
| D4 | `vertex_router` step | When `role` is absent, it becomes the value of `type_field`. |
| D5 | `FilterExpression` leaf | When `cmp_operator` is `IS_NULL` or `IS_NOT_NULL`, `value` becomes `[]`. |
| D6 | `DatabaseProfile.native_inverses` | Each name appears once, in code-point order. |
| D7 | `DatabaseProfile.edge_specs` | Entries with the same `source`, `target`, `relation` and `purpose` become one entry at the first one's position; their `relation_name`, `property_names` and `indexes` are merged. |
| D8 | `DatabaseProfile` | For each secondary identity of a vertex type, a lookup index `{"properties": its properties, "unique": false}` is added to `vertex_indexes` unless present. An empty `vertex_indexes` entry is removed. A `vertex_property_names` or edge-spec `property_names` entry that names an undeclared vertex type, edge or property, or maps a name to itself, is removed. |
| D9 | `Vertex.properties`, `Edge.properties` | Properties with one name become their union (§5.6) at the first one's position; a refused union refuses the document. |
| D10 | `Edge` | Each name of `identities` other than `source` and `target` that `properties` does not name is appended to `properties` as `{"name": n}`. |
| D11 | the manifest | For each property a `vertex_weights` entry of an edge step, or an `extra_weights` entry of a resource, writes from a vertex, `{"name": "<vertex>@<property>"}` is appended to the `properties` of the schema edge it targets, unless present. |
| D12 | `PropertyParts.split` | A separator that appears more than once is kept once, at its first position. |
| D13 | `Transform` | When `output` is empty and `input` is not, `output` becomes `input`. When `dress` is given, `output` becomes `[dress.key, dress.value]`. |
| D14 | `SecondaryIdentity.properties` | A name that appears more than once is kept once, at its first position. |
| D15 | `Vertex` | Each name of `identity` and the secondary identities that `properties` does not name is appended to `properties` as `{"name": n}`. A name repeated in `identity` or `hash_identity_properties` is kept once. A secondary identity without `name` becomes `secondary_<i>`, *i* its zero-based position. |
| D16 | `Vertex` with generated identity | When `identity` is empty and the vertex type is `blank`, `assigned`, or has `hash_identity_properties` or an `identity_funnel`, `identity` becomes `["id"]` and the property `id` is added if absent, typed `UUID` when `assigned`. |
| D17 | `vertex_router` step | Each name of `vertex_types` appears once, in code-point order. |

D9 applies before D1 and D15, which read the merged properties: `[b, a, b]` with no `identity` yields `identity` `["b", "a"]`. The other derivations do not depend on their order.
