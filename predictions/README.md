# Predictions

Append-only. Nothing here is edited after commit.

Each record carries the shock, the availability cutoff as a timestamp and a commit hash,
the candidate mechanisms with prior weights, the predicted outcome per tie, a probability,
the observation window, and the scoring rule.

**Immutability.** Each prediction file's commit hash is published to something outside
this repository before the window opens. The credibility of everything downstream rests on
nobody being able to claim the record was edited, so the external anchor is not optional.

## Status

Empty. The first entries are live predictions on active open-source projects, registered
before their outcomes exist. Until this directory has entries, the rest of this repository
is a design document.
