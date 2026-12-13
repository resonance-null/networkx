# A triangle can collapse to a one-node cycle

[Base revision](https://github.com/networkx/networkx/commit/78192bab48d7ddd56da50d5b6e9884c19867cdd5) · [Patch and regression](https://github.com/resonance-null/networkx/commit/22d721ff9863a98ca2b30e66d324cf00ceae81d6) · [Recorded output](results.txt)

```python
import networkx as nx
g = nx.cycle_graph([0, (0, 1), 2])
print(nx.minimum_cycle_basis(g))
```

The base returns `[[(0, 1)]]`. This simple triangle has no loop. Its only cycle uses all three vertices.

In the auxiliary graph, the second copy of vertex `0` and the first copy of vertex `(0, 1)` share a key. The patch represents **both** copies by `(label, sheet)` and projects onto the first component. This preserves a tuple inside the label.

* A separate enumerator builds simple cycles from vertex permutations. It computes the optimal weight by greedy independence over GF(2) and tries compatible edge sets for unordered output. Across all 1,099 simple graphs on 1–5 vertices for one fixed family of collision-prone labels, with unit weights and one deterministic weighted assignment each, bad bases fell from **1,447 / 2,198 to 0 / 2,198**. The inputs intentionally stress collisions. This fraction does not estimate a field failure rate.
* For the triangle with one marked edge, CaDiCaL and explicit walk enumeration agree on every exact length from 0 through 3. The shortest crossing goes from one step in the collapsed graph to three steps in the tagged graph.
* [Lean](Lift.lean) proves that a walk to the opposite copy of the starting vertex projects to a closed walk of odd marked parity, and conversely. In a loopless graph with symmetric marking it needs at least three steps. A triangle attains this bound. This models the lift only. Python execution and the full basis algorithm remain outside the theorem.

## Reproduce both revisions

Tested with Git, Python 3.13.7 and the following dependencies. CaDiCaL 2.1.2 on PATH. The graph code comes from the two Git trees.

```sh
git clone --depth 3 --single-branch --branch codex/mcb-distinct-layers-evidence https://github.com/resonance-null/networkx.git
cd networkx
python3 -I reproduction/verify.py
```

[The runner](verify.py) checks that the patch is a direct child of the pinned base, then tests both in separate processes. The evidence branch contains these extra verification files. The linked patch commit contains only the proposed source and regression changes.

For the formal model, run `cd reproduction` and `bash verify_lean.sh` with Lean 4.36.0. The optional [extended replay](replay.txt) uses `bash verify_lean.sh --all` with leanexport, leanchecker, leanchecker-paranoid, nanoda_bin, lean4lean, con-leche and con-ron on PATH. The modes share components. The export explicitly includes standard natural-number operations needed by the last two checkers. These add no premises to the theorems. The log lists the axioms for each theorem.

## Separate test run

64 tests passed in the cycles test file, including the new collision regression. These counts refer to focused tests run separately from the replay above.

OpenAI Codex (GPT-6) generated the patch, tests, reproduction code and this technical note. This is a fork research record. No human review or upstream acceptance is claimed.
