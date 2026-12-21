# 0005. Facts a paper may not state are recommended, not required

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

Under the wrapper, a required slot could hold `not_reported`. With bare values (0002) a
required slot must hold a value, so a paper that never says whether its analysis was
prespecified could not be recorded faithfully. In pondie's 33 benchmark records these slots
were `not_reported` often: `Analysis.prespecification` in 83 of 199 analyses,
`Cell.direction` in 32 of 374 cells, `Region.definition_method` in 12 of 62 regions.

## Decision

Fourteen model-extracted slots that state a fact the paper may not give are `recommended`
instead of `required`: `Analysis.prespecification`, `Analysis.spatial_scope`,
`Cell.direction`, `Region.definition_method`, `Group.species`,
`ModelEstimation.model_family`, `Statistic.family`, `Measure.family`, `Measure.type`,
`Arm.arm_kind`, `Timepoint.relation_to_intervention`,
`ConnectivityDetails.connectivity_method`, `LatentDecompositionDetails.method` and
`LatentDecompositionDetails.second_block`. A record answers each one with a value or with a
`not_reported` evidence entry.

## Consequences

- The JSON Schema lists them per class as `x-recommended`, and
  `study_schema.jsonschema.unanswered(record)` returns the paths answered neither way. The
  JSON Schema itself cannot check this, since the answer may sit in the sidecar.
- `required` keeps its plain meaning: a value must be there.
- pondie's working schema still asks the model for each of them, as required.
