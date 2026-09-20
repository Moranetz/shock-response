# Shock registry

A shock is a dated perturbation to a system containing ties. It is the unit of analysis
here, because a tie's existence is uninformative and its response to a perturbation is not.

Every entry carries a date, the affected node or nodes, the class, the source the date
came from, and the set of ties eligible for treatment and control. Control ties are
matched on pre-shock trajectory rather than on attributes.

## Classes

| Class | Example | Mechanisms it separates |
| --- | --- | --- |
| Endpoint removal | Departure, death, retirement | obligation vs affiliation vs exchange |
| Role transfer | Promotion with named successor | obligation vs everything else |
| Resource termination | Contract end, budget cut | exchange vs dependence |
| Substitution | New supplier, new entrant | dependence vs exchange |
| Public status change | Indictment, award, ranking shift | status affiliation vs affiliation |
| Disintermediation | A gains direct access to C | instrumental access vs affiliation |
| One-sided perturbation | Anything touching a single endpoint | everything vs common cause |

The last row is the one that runs on every shock. A tie that does not move under a
perturbation to one of its endpoints is scored toward common cause, and most apparent
relationships in an observational corpus should end up there.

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

## Status

Schema fixed. No entries committed yet. The Enron registry is built by hand before any
modelling code is written.
