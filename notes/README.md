# Notes

Working notes, dead ends, and arguments with the method.

## Open problems

1. **Influence and homophily are generically confounded** in observational network data.
   Shock response is the workaround and it is partial: it identifies only where a
   perturbation lands on one endpoint and the other is plausibly unexposed.
2. **Informative missingness.** The probability a tie is observed is correlated with the
   status of its endpoints, and status is correlated with the thing being measured. High
   status communication is systematically less captured.
3. **Entity resolution error propagates multiplicatively.** One bad merge rewires the graph
   and every metric above it. There is probably a resolution confidence floor below which
   nothing downstream means anything, and it has not been measured.
4. **Mechanism transfer is untested.** Whether a prior learned in corporate email holds in
   open-source governance is the question that decides whether this is a method or a
   consulting engagement.

## What the matrix shows

[mechanisms/matrix.toml](../mechanisms/matrix.toml) records the outcome each mechanism
file states for each shock class, with the sentence it was read from. `python -m
shock_response gaps` computes the list below from it, and the test suite pins the
numbers, so this section and the library change together.

5. **15 of the 21 mechanism pairs are separated by no shock class** on Task 1 outcomes.
   The six that are separated: obligation from affiliation and from common cause,
   exchange from dependence, and affiliation from exchange, dependence and instrumental
   access. The rest share an outcome or have a mechanism that states none.
6. **Affiliation and common cause are one of the 15.** Both predict that the tie
   persists through a departure and through a role change. The library says they differ
   between shocks, where affiliation shows contact in the gaps and common cause follows
   an external calendar. Task 1 scores what happens across a shock, so the null and the
   only VERIFIED mechanism get the same score on every tie.
7. **No mechanism predicts `channel-shift`.** It is one of the four Task 1 outcomes and
   no mechanism file mentions it.
8. **Status affiliation predicts nothing Task 1 can score.** Its prediction is a gap
   between public citation and private contact. The four outcomes describe whether a
   tie survives, and that gap is a property of a tie that does.
9. **32 of the 49 mechanism and class pairs have no stated outcome.** Exchange,
   dependence, instrumental access and status say nothing about a departure, although
   "the broker leaving" is listed as a shock that identifies instrumental access.
10. **Three cells are read from a contrast** and are marked `basis = "contrast"` in the
    matrix. Dependence under resource termination and exchange under substitution both
    come from one sentence in dependence.md. Affiliation under disintermediation comes
    from brokerage.md. Each should be stated in its own mechanism file or dropped.
11. **The endpoint-removal class mixes cases the mechanisms treat differently.** Its
    examples are departure, death and retirement. Affiliation predicts the tie outlives
    a departure, and no tie outlives a death.
