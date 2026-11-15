# Shock registry

A shock is a dated perturbation to a system containing ties. It is the unit of analysis
here, because a tie's existence is uninformative and its response to a perturbation is not.

Every entry carries a date, the affected node or nodes, the class, the source the date
came from, and the set of ties eligible for treatment and control. Control ties are
matched on pre-shock trajectory rather than on attributes.

## Classes

| Class | Example | Mechanisms it separates |
| --- | --- | --- |
| Endpoint removal | Departure, death, retirement | obligation vs affiliation, obligation vs common cause |
| Role transfer | Promotion with named successor | obligation vs affiliation, obligation vs common cause |
| Resource termination | Contract end, budget cut | exchange vs dependence |
| Substitution | New supplier, new entrant | dependence vs exchange |
| Public status change | Indictment, award, ranking shift | status affiliation vs affiliation, on the public-private gap. Task 1 does not score that gap |
| Disintermediation | A gains direct access to C | instrumental access vs affiliation |
| One-sided perturbation | Anything touching a single endpoint | common cause vs any mechanism that predicts movement. Today that is obligation |

The last row is the one that runs on every shock. A tie that does not move under a
perturbation to one of its endpoints is scored toward common cause, and most apparent
relationships in an observational corpus should end up there.

The third column is computed. `python -m shock_response claims` checks each row against
[mechanisms/matrix.toml](../mechanisms/matrix.toml) and fails if a row names a pair the
library does not separate. Affiliation also predicts no movement under a departure or a
role change, so the last row does not yet separate affiliation from the null. That gap
is listed in [notes/](../notes/).

## Schema

`shocks/<system>/<YYYY-MM-DD>-<slug>.yml`

```yaml
id: enron-2001-08-14-ceo-resignation
system: enron
date: 2001-08-14
class: endpoint-removal
nodes: [<resolved entity ids>]
source: { type: public-filing, ref: "", retrieved: "" }
availability_date: 2001-08-14   # when this became knowable, not when it was documented
eligible_ties: { treatment: [], control: [] }
notes: ""
```

`availability_date` is the field cutoffs filter on. It is distinct from the event date and
from the document date, and getting it wrong is how future information leaks backwards.

`python -m shock_response validate` checks every file under this directory against the
schema: the path and id carry the system and date, the class is one of the seven above,
the source has a reference and a retrieval date, and no tie sits in both arms. The
example above has empty fields and fails as written.

## Status

Schema fixed. No entries committed yet. The Enron registry is built by hand before any
modelling code is written.
