# Ideation about the LLM extraction workflow

Early notes on splitting extraction into an entity-identification pass and a table-parsing
pass. They predate the current record: several class names here (`StatisticalModel`,
`Predictor`, `Condition`) no longer exist. Kept as the record of where the design started.

| LLM entity identification | Emit |
|---|---|
| `Group` | `local_id`, `name` |
| `Task` | `local_id`, `name` |
| `Acquisition` | `local_id`, `name` |
| `Preprocessing` | `local_id`, `name` |
| `StatisticalModel` | `local_id`, `name` |
| `Assessment` | `local_id`, `name` |
| `Region` | `local_id`, `name` |
| `Predictor` | `local_id`, `name` |
| `Condition` | `local_id`, `name` |


independent parsing of tables.

| LLM table parsing | Emit |
|---|---|
| `Analysis` | the coordinates and name of the analysis |


## Notes

Tasks can have multiple acquisitions, from either
simultaneous recordings (EEG+fMRI) for a particular task,
or from multiple sites/or the scanner changing during data collection. I am not representing the difference on purpose.
