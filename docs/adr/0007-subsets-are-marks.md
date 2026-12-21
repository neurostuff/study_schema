# 0007. No `mvp` subset; the provenance subsets are marks only

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

The `mvp` subset marked, field by field, what the first production release would extract
and store: 660 marks across the record. No generator read them and no consumer filtered on
them; pondie, ns-pond, neurostore and ns-validate extract and store the whole record. A
generator deriving a narrowed schema from them would have been a third schema to keep in
step (0002), and the marks themselves had drifted: `subsets.yaml` said identifiers are never
marked, yet fourteen `local_id`s were.

## Decision

The `mvp` subset and every `in_subset: [mvp]` mark are removed. The two remaining subsets,
`deterministic` and `model_extracted`, say how a field is filled. They are marks on
attributes, and no generator derives a narrowed schema from them.

## Consequences

- The full schema is the only schema, and there is no release slice to maintain.
- Field metadata has two axes: how a field is filled (the subsets) and how urgently a human
  reviews it (the priorities file).
- A consumer that later needs a slice states it in its own repository, or proposes a new
  subset here with a reader for it.
