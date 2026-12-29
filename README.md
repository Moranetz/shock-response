# shock-response

<img src="docs/best-friend.jpg" width="440" alt="A red coffee mug that says WORLD'S BEST FRIEND, with an asterisk. The small print says WHILE EMPLOYED.">

[![ci](https://github.com/Moranetz/shock-response/actions/workflows/ci.yml/badge.svg)](https://github.com/Moranetz/shock-response/actions/workflows/ci.yml)

This is a set of written predictions for people who study networks. Seven explanations each say what a tie should do when someone leaves, the money stops or a better option turns up. One of the seven is that there was never a relationship, only two people reacting to the same thing.

While both people stay put, duty, liking and a shared calendar can all look like regular contact. A departure separates some of them. If the calls pass to whoever takes over, they belonged to the role. If they follow the person out, they didn't.

Running it was humbling. The first version claimed its tests could separate explanations that they couldn't, and the checker now keeps those claims on file as failures. Of 21 pairs, 15 still can't be told apart, including friendship and no relationship at all. There are no real cases in it yet, so none of this has been proven right.

## What each explanation predicts

A relationship tells you almost nothing. Six mechanisms produce the same edge in a graph, and nothing computed from the edge separates them.

What separates them is what the tie does when something happens to it. An obligation tie transfers to the successor when the incumbent leaves. An exchange tie stops when the flow stops. A dependence tie dissolves when an alternative appears. A status tie is described differently depending on who is listening.

So the object here is a registry of perturbations and a library of mechanisms that disagree about what each perturbation should do, scored against what happened, rather than a graph.

## Contents

| | |
| --- | --- |
| [mechanisms/](mechanisms/) | Seven mechanisms, each with the prediction it makes under shock and what would falsify it. `matrix.toml` holds the same predictions as data |
| [shocks/](shocks/) | Registry schema and classes. Empty of entries |
| [benchmarks/](benchmarks/) | Task definitions, scoring rules and five baselines. No results yet |
| [predictions/](predictions/) | Append-only, externally anchored. Empty |
| [results/](results/) | Scored predictions and misses. Empty, because predictions is empty |
| [notes/](notes/) | Open problems and arguments with the method |
| [shock_response/](shock_response/) | Python package: the matrix loader, the claim checker, the record validators and the scorer |
| [claims.toml](claims.toml) | 21 sentences from the files above, each paired with the check that decides it |
| [tests/](tests/) | Unit tests. The fixtures under it are invented and say so |

## State

The shock registry, the predictions and the results are empty. No corpus has been
prepared, and none of the five baselines is implemented.

What exists is the design and the code that holds the design to its own words. The
mechanism files state outcomes. The matrix records them. The checker compares the
matrix against what the other files say the library separates.

## Run it

Python 3.11 or later and PyYAML.

```
pip install -r requirements.txt
python -m shock_response matrix
```

```
  1  endpoint-removal
  2  role-transfer
  3  resource-termination
  4  substitution
  5  public-status-change
  6  disintermediation
  7  one-sided-perturbation

              1          2          3          4          5          6          7
affiliation   persists   persists   persists   persists   persists   persists   .
brokerage     .          .          .          .          .          dissolves  .
common-cause  persists   persists   .          .          .          .          persists
dependence    .          .          persists   dissolves  .          .          .
exchange      .          .          dissolves  persists   .          .          .
obligation    transfers  transfers  .          .          .          .          .
status        .          .          .          .          off-vocab  .          .

. means the prose states no outcome for that pair.
```

| Command | What it does |
| --- | --- |
| `python -m shock_response matrix` | Prints the table above |
| `python -m shock_response claims` | Checks each sentence in `claims.toml` against the matrix. Exits 1 if one fails |
| `python -m shock_response gaps` | Lists the mechanism pairs no shock separates and the outcomes no mechanism predicts |
| `python -m shock_response validate` | Validates every record under `shocks/`, `predictions/` and `results/`. Today it reports an empty registry |
| `python -m shock_response score <prediction> <outcomes>` | Scores one prediction record against one outcome record |
| `python -m unittest discover -s tests -t .` | Runs the tests |

## What running it found

The first commit said endpoint removal separates obligation, affiliation and exchange.
Exchange states no outcome for a departure. It said role transfer separates obligation
from everything else, and four of the other six mechanisms state nothing for a role
transfer. It said a one-sided shock separates everything from common cause, and
affiliation predicts the same outcome as common cause under every one-sided shock the
library describes. Those three rows and the public status row in [shocks/](shocks/),
and two sentences in the mechanism files, were reworded to what the matrix supports. A test keeps the original
claims on file as failing.

`python -m shock_response gaps` reports that 15 of the 21 mechanism pairs are separated
by no shock class, and that affiliation and the null are one of them. The full list is in
[notes/](notes/).

## Verification

CI runs the tests, the claim checker and the registry validator on every push.

Each cell in the matrix quotes the sentence it was read from, and each claim quotes the
sentence it checks. Editing either sentence fails a test until the cell or the claim is
revisited. The scorer is tested against hand-worked values. The validators are tested on
an invented registry in `tests/fixtures/`.

The matrix is a reading of the prose. Three of its 17 cells are inferred from a sentence
that contrasts two mechanisms, and they are marked. Nothing here tests a mechanism
against an observed outcome, because no outcome has been recorded.

## The test that decides this

One of the benchmark baselines is a language model reading the same raw text with no network model at all. If it predicts tie survival as well as a relational model does, the network layer here is decoration.

That question gets answered before anything is built on top of it, and the answer is published whichever way it comes out.

## Method

Predictions are registered before outcomes exist and their commit hashes anchored outside this repository. Scoring rules are fixed at write time. Misses are reported with the model change they caused, and a miss that caused no change is recorded as that. Placebo cuts run beside every real one.

Mechanisms carry evidence grades, and the library includes a null. Most apparent relationships in an observational corpus should resolve to common cause, and a library that never returns that answer is not measuring anything.
