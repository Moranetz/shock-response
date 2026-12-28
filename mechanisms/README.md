# Mechanisms

One file per mechanism. Each carries a definition, the prediction it makes when the
tie is perturbed, the shock types under which it is identifiable, its evidence grade,
and what would falsify it.

A mechanism with no discriminating prediction is not in this library. "Status signalling"
is a label. "Under a public status loss by the higher-status party, the lower-status
party's public citation rate of the tie falls faster than their private contact rate"
is a mechanism.

[matrix.toml](matrix.toml) holds the same predictions as data: one cell per mechanism
and shock class, each quoting the sentence it was read from. A test fails if a quoted
sentence is edited without the cell. `python -m shock_response matrix` prints it.

Grades: **VERIFIED** (replicated, effect survives adversarial review) · **LIKELY**
(consistent evidence, thin replication) · **UNSURE** (plausible, untested) ·
**QUARANTINED** (tested and did not survive). They are my reading of the literature.
The studies behind each one aren't listed yet, so check before relying on a grade.
