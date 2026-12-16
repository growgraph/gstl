# Appendix G — Schema names

Written by hand.

The `$defs` names of the JSON Schemas (§3.4). Both schemas, authoring form and
normal form, carry the same names. `G-schema-names.json` lists them by kind;
the reference implementation is tested against that list, so renaming a
definition is a change to this specification.

## Rules

1. An object type is named after the member that holds it: a singular noun in
   upper camel case (`resources` → `Resource`, `edge_config` → `EdgeConfig`).
2. When that noun alone is ambiguous, the owner's name is prefixed
   (`PaginationRequest`, `PropertySemantics`, `IdentityBranch`).
3. The enumeration of an owner's `type` member is `<Owner>Type`
   (`PropertyType`, `IndexType`, `EdgeType`). Any other enumeration is named
   after its member, like an object type.
4. An acronym is written as a word (`ApiConnector`, `SparqlConnector`).
5. One concept has one definition, and no definition is an alias of another.
6. A union has a name (`Step`, `Operation`, `Connector`). An authoring spelling
   of Appendix F has none: the authoring-form schema writes it inline.
7. Names match `^[A-Z][A-Za-z0-9]*$`.

## Renamed

| Generated name | Name | Rule |
|---|---|---|
| `ApiResponseStructure` | `PaginationResponse` | 1, 2 (`Pagination.response`) |
| `APIConnector` | `ApiConnector` | 4 |
| `BindingsRegistry` | `Bindings` | 1 (`bindings`) |
| `DBType` | `DatabaseFlavor` | 3, 4 (`db_flavor`) |
| `DescendActorConfig` | `DescendStep` | 1; a step in normal form (§9.1) |
| `DressConfig` | `Dress` | 1 |
| `EdgeActorConfig` | `EdgeStep` | 1; a step in normal form |
| `EdgeInferSpec` | `EdgePattern` | 1, 2: an edge selector whose omitted `relation` matches any relation, unlike `EdgeRef` |
| `EdgeSelector` (operations) | `EdgeRef` | 5: the same shape and meaning as `EdgeRef` |
| `EdgeLinkConfig` | `EdgeLink` | 1 (`links`) |
| `EdgePhysicalSpec` | `EdgeSpec` | 1 (`edge_specs`) |
| `EncodingType` | `Encoding` | 3 (`encoding`) |
| `KeySelectionConfig` (two definitions) | `KeySelection` | 1, 5 |
| `PaginationConfig` | `Pagination` | 1 |
| `PaginationRequestConfig` | `PaginationRequest` | 1, 2 (`Pagination.request`) |
| `ProtoTransform` | `Transform` | 1 (`transforms`) |
| `ResourceConfig` | `Resource` | 1 (`resources`) |
| `ResourceExtraWeightEntry` | `ExtraWeight` | 1 (`extra_weights`) |
| `TransformActorConfig` | `TransformStep` | 1; a step in normal form |
| `TransformCallConfig` | `TransformCall` | 1 (`call`) |
| `TransformGuardConfig` | `TransformGuard` | 1, 2 (`when`) |
| `VertexActorConfig` | `VertexStep` | 1; a step in normal form |
| `VertexRouterActorConfig` | `VertexRouterStep` | 1; a step in normal form |
| `WatermarkConfig` | `Watermark` | 1 |
| `Weight` | `VertexWeight` | 1, 2 (`vertex_weights`) |

## Removed

| Generated name | Why |
|---|---|
| `VertexStep` (an alias of `VertexActorConfig`) | rule 5; the name passes to the step in normal form |
| `EdgeStep`, `TransformStep`, `DescendStep`, `VertexRouterStep` (the spellings `{"edge": {…}}` and the like) | rule 6; written inline in the authoring-form schema, and the names pass to the steps in normal form |

## Added

| Name | What |
|---|---|
| `Step` | the union of the five steps, discriminated by `type` (§9.1) |
| `Operation` | the union of all operations, discriminated by `op` (§8.1) |
| `Connector` | the union of the connector kinds `Bindings.connectors` holds |
| one name per operation kind | the kind in upper camel case (`rename_vertex_properties` → `RenameVertexProperties`), listed under *Operations* |

## Kept

Every other generated name satisfies the rules and keeps its name:
`ColumnTimeFilter`, `ComparisonOperator`, `ConnectorConnectionBinding`,
`ConnectorTemplate`, `CoreSchema`, `DatabaseProfile`, `DefaultPropertyValues`,
`Edge`, `EdgeConfig`, `EdgeInverse`, `EdgePropertyDefaults`, `EdgeRef`,
`EdgeType`, `FileConnector`, `FilterExpression`, `GraphMetadata`,
`IdentityBranch`, `IdentityFunnel`, `Index`, `IndexType`, `IngestionModel`,
`JoinClause`, `KafkaConnector`, `LogicalOperator`, `ManifestMetadata`,
`NameCase`, `NamingConvention`, `ParentRequest`, `Property`, `PropertyDerived`,
`PropertyMatch`, `PropertyParts`, `PropertySemantics`, `PropertyType`,
`Provenance`, `PushConnector`, `ResourceConnectorBinding`, `ResourceSync`,
`Schema`, `SecondaryIdentity`, `Semantics`, `SparqlConnector`, `SuperClass`,
`SuperProperty`, `SyncEdge`, `SyncVertex`, `TableConnector`, `Vertex`,
`VertexConfig`.

`VertexConfig` and `EdgeConfig` keep the `Config` suffix: they are named after
the manifest members `vertex_config` and `edge_config` (rule 1).

## Operations

One definition per operation kind, the kind in upper camel case:
`AddEdgeIndexes`, `AddEdgeProperties`, `AddEdges`, `AddInverseEdges`, `AddResourceTransforms`, `AddResources`, `AddSecondaryIdentities`, `AddVertexIndexes`, `AddVertexProperties`, `AddVertices`, `Canonicalize`, `ChangePropertyTypes`, `DeclareEdgeInverses`, `EnsureExtractedProperties`, `MergeEdges`, `MergeManifests`, `MergeVertices`, `ProjectManifest`, `RemoveEdgeIndexes`, `RemoveEdgeProperties`, `RemoveEdges`, `RemoveResources`, `RemoveSecondaryIdentities`, `RemoveVertexIndexes`, `RemoveVertexProperties`, `RemoveVertices`, `RenameEdgeProperties`, `RenameRelations`, `RenameResources`, `RenameVertexProperties`, `RenameVertices`, `ReorderResources`, `ReplaceEdgeIdentities`, `ReplaceIdentity`, `ReplaceResources`, `RetargetEdges`, `RetractEdgeInverses`, `Sanitize`, `SetBindings`, `SetDbProfile`, `SetEdgeDescriptions`, `SetEdgeDirected`, `SetEdgeSemantics`, `SetEdgeSubpropertyOf`, `SetInverseEmission`, `SetNativeInverses`, `SetPropertyDescriptions`, `SetPropertySemantics`, `SetVertexDescriptions`, `SetVertexSemantics`, `SetVertexSubclassOf`.

The object types that only operations hold keep their generated names, which
satisfy the rules; an edge selector inside an operation is an `EdgeRef`:
`AcceptEntry`, `AssignedIdentityTarget`, `BlankIdentityTarget`, `CanonicalMap`, `DerivationSpec`, `EdgeDescriptionTarget`, `EdgeDirection`, `EdgeIdentitiesEntry`, `EdgeIndexEntry`, `EdgePropertyAdditions`, `EdgePropertyDescriptionTarget`, `EdgePropertyRemovals`, `EdgePropertyRenames`, `EdgePropertySemanticsTarget`, `EdgePropertyTypes`, `EdgeRetargetEntry`, `EdgeStepRef`, `EdgeSubpropertyTarget`, `ExtractedProperties`, `FunnelIdentityTarget`, `HashIdentityTarget`, `IdentityReplacement`, `MergePropertyTypes`, `MergeRenames`, `NaturalIdentityTarget`, `PropertyDescriptionTarget`, `PropertyEquivalence`, `PropertySemanticsTarget`, `PropertyTypeSpec`, `RelationEquivalence`, `SideRenames`, `VertexEquivalence`.
