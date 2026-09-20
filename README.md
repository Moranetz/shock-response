# shock-response

A relationship tells you almost nothing. Six mechanisms produce the same edge in a graph, and nothing computed from the edge separates them.

What separates them is what the tie does when something happens to it. An obligation tie transfers to the successor when the incumbent leaves. An exchange tie stops when the flow stops. A dependence tie dissolves when an alternative appears. A status tie is described differently depending on who is listening.

So the object here is a registry of perturbations and a library of mechanisms that disagree about what each perturbation should do, scored against what happened, rather than a graph.

## Contents

| | |
| --- | --- |
| [mechanisms/](mechanisms/) | Seven mechanisms, each with the prediction it makes under shock and what would falsify it |
| [shocks/](shocks/) | Registry schema and classes. Empty of entries |
| [benchmarks/](benchmarks/) | Task definitions, scoring rules and five baselines. No results yet |
| [predictions/](predictions/) | Append-only, externally anchored. Empty |
| [results/](results/) | Scored predictions and misses. Empty, because predictions is empty |
| [notes/](notes/) | Open problems and arguments with the method |

## State

Four of those six directories hold design rather than data. That is the accurate state of the work on the date of the last commit, and this section gets updated when it changes rather than when it would be convenient.

## The test that decides this

One of the benchmark baselines is a language model reading the same raw text with no network model at all. If it predicts tie survival as well as a relational model does, the network layer here is decoration.

That question gets answered before anything is built on top of it, and the answer is published whichever way it comes out.

## Method

Predictions are registered before outcomes exist and their commit hashes anchored outside this repository. Scoring rules are fixed at write time. Misses are reported with the model change they caused, and a miss that caused no change is recorded as that. Placebo cuts run beside every real one.

Mechanisms carry evidence grades, and the library includes a null. Most apparent relationships in an observational corpus should resolve to common cause, and a library that never returns that answer is not measuring anything.
