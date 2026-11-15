# Predictions

Append-only. Nothing here is edited after commit.

Each record carries the shock, the availability cutoff as a timestamp and a commit hash,
the candidate mechanisms with prior weights, the predicted outcome per tie, a probability,
the observation window, and the scoring rule.

**Immutability.** Each prediction file's commit hash is published to something outside
this repository before the window opens. The credibility of everything downstream rests on
nobody being able to claim the record was edited, so the external anchor is not optional.

## Record format

`predictions/<shock id>.yml`

```yaml
id: <shock id>-p1
shock: <shock id>
cutoff: { timestamp: 2001-08-14T00:00:00Z, commit: <hash of the frozen corpus> }
anchor: { url: "https://...", published: 2001-08-14T06:00:00Z }
window: { opens: 2001-08-15T00:00:00Z, closes: 2001-11-15T00:00:00Z }
mechanisms: { obligation: 0.5, affiliation: 0.3, common-cause: 0.2 }
scoring: "brier-per-tie, log-pooled"
ties:
  - tie: [<entity id>, <entity id>]
    probabilities: { persists: 0.5, dissolves: 0.1, transfers: 0.4, channel-shift: 0.0 }
```

The dates above are placeholders that show the shape. `python -m shock_response validate`
rejects a record when the cutoff or the anchor is later than the window opening, when a
probability row does not sum to one over the four Task 1 outcomes, when the scoring rule
is anything other than the one in [benchmarks/](../benchmarks/), or when the forecast ties
differ from the eligible ties in the shock entry.

The validator checks that an anchor URL and timestamp are present. It cannot check that
the URL shows the commit hash, and that is still done by a person.

## Status

Empty. The first entries are live predictions on active open-source projects, registered
before their outcomes exist. Until this directory has entries, the rest of this repository
is a design document.
