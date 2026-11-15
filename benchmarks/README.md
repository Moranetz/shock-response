# Benchmarks

## Task 1: tie survival across a shock

Given a corpus frozen at an availability cutoff and a dated shock, predict for each
eligible tie whether it survives the observation window.

**Outcomes.** `persists` · `dissolves` · `transfers` (the tie moves to a successor) ·
`channel-shift` (contact falls on the observed channel while co-presence rises).

**Scoring.** Brier per tie, log score pooled. The rule is written into the prediction
record before the holdout opens and cannot be changed afterwards.

A forecast is a probability for each of the four outcomes, summing to one. The Brier
score for a tie is the sum over outcomes of the squared difference between the forecast
probability and 1 for the observed outcome, 0 for the others. It runs from 0 to 2, and a
uniform forecast scores 0.75. The log score for a tie is the negative natural log of the
probability given to the observed outcome, and the pooled figure is its mean over every
scored tie. A forecast that gave the observed outcome zero scores infinity and is
reported that way. Both are in [shock_response/scoring.py](../shock_response/scoring.py).

**Baselines, chosen to be hard to beat.**

| Baseline | Why it is here |
| --- | --- |
| Contact volume rank | The thing every product already does |
| Recency | Beats most models on most relational tasks |
| Degree centrality | The standard network answer |
| Language model on raw text, no graph | The one that decides whether any of this is necessary |
| Human analyst, same window, one day | The commercial comparison |

The fourth baseline is the point of the benchmark. If a language model reading the raw
window predicts tie survival as well as a relational model, the network layer is
decoration and this repository should say so.

**Placebo cuts.** At least four cut points on quiet periods where no shock occurred. A
system that predicts movement at a quiet cut is reading pattern into noise, and the
placebo result is reported beside the real one.

## Status

Task definition fixed and the scoring rule implemented and tested. No corpus has been
prepared, none of the five baselines is implemented, and placebo cuts are not
implemented. No results exist yet, and there is no scoreboard until there are.

Two parts of the task definition do not yet meet the mechanism library. No mechanism
predicts `channel-shift`, and the status mechanism predicts something none of the four
outcomes can express. Both are in [notes/](../notes/).
