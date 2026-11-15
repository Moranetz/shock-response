# Results

Scored predictions, calibration curves, and the misses.

Misses are reported with the post-mortem and the model change they caused. A miss with no
downstream change is a miss that taught nothing, and that is recorded too.

## Record format

`results/<shock id>.yml`

```yaml
prediction: <prediction id>
observed: 2001-11-16T00:00:00Z
ties:
  - { tie: [<entity id>, <entity id>], outcome: transfers, source: "<where this was observed>" }
```

`python -m shock_response score predictions/<file> results/<file>` prints the Brier score
and log score for each tie, then the mean Brier and the pooled log score. A tie with a
forecast and no recorded outcome is listed as unscored. An outcome dated before the window
closes is rejected.

## Status

Empty, because `predictions/` is empty. This file exists so the absence is visible rather
than inferred. The scorer has been run on invented fixtures in `tests/fixtures/` only.
Calibration curves are not implemented.
