"""Compare two pinned Git trees using a fresh Python process per tree.
Run with python3 -I reproduction/verify.py from the evidence checkout.
"""

import subprocess
import sys
from itertools import combinations, pairwise, permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = "78192bab48d7ddd56da50d5b6e9884c19867cdd5"
FIX = "22d721ff9863a98ca2b30e66d324cf00ceae81d6"
BEFORE = "--before" in sys.argv
NAME = "networkx"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def setup(name):
    assert name == NAME
    rev = BASE if BEFORE else FIX
    print("base" if BEFORE else "patch", rev, flush=True)
    import io
    import tarfile

    # Export versioned source files only. The caller's working tree is untouched.
    payload = git("archive", "--format=tar", rev, NAME)
    target = Path(sys.argv[-1])
    with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
        archive.extractall(target, filter="data")
    sys.path.insert(0, str(target))
    pkg = __import__(NAME)
    assert Path(pkg.__file__).resolve().is_relative_to(target)
    return pkg


def extend(span, vector):
    return span | {x ^ vector for x in span}


def cycle_catalog(n, edges):
    bit = {e: 1 << i for i, e in enumerate(edges)}
    result = []
    for k in range(3, n + 1):
        for nodes in combinations(range(n), k):
            for tail in permutations(nodes[1:]):
                if tail[0] > tail[-1]:
                    continue
                route = (nodes[0],) + tail + (nodes[0],)
                mask = sum(bit[tuple(sorted(e))] for e in pairwise(route))
                result.append((mask, frozenset(nodes)))
    return result


def compare(catalog, graph, weights, cycles):
    available = [
        (sum(w for j, w in enumerate(weights) if (mask >> j) & 1), mask, nodes)
        for mask, nodes in catalog
        if (mask & graph) == mask
    ]
    span, optimal, rank = {0}, 0, 0
    by_nodes = {}
    for w, mask, nodes in sorted(available):
        by_nodes.setdefault(nodes, []).append((w, mask))
        if mask not in span:
            span = extend(span, mask)
            optimal += w
            rank += 1
    if len(cycles) != rank or any(len(set(c)) != len(c) for c in cycles):
        return False
    # The API promises node lists, not traversal order. Try every compatible
    # realization if a cycle has chords.
    for realization in product(*(by_nodes.get(frozenset(c), ()) for c in cycles)):
        if sum(w for w, _ in realization) != optimal:
            continue
        span = {0}
        for _, vector in realization:
            if vector in span:
                break
            span = extend(span, vector)
        else:
            return True
    return False


def graphs():
    nx = setup("networkx")
    total = failures = exceptions = 0
    labels = [0, (0, 1), (0, 0), ((0, 1), 1), "v"]
    for n in range(1, 6):
        edges = list(combinations(range(n), 2))
        catalog = cycle_catalog(n, edges)
        for mask in range(1 << len(edges)):
            for weighted in [False, True]:
                ws = [
                    1 + (7 * i + mask) % 11 if weighted else 1
                    for i in range(len(edges))
                ]
                G = nx.Graph()
                G.add_nodes_from(labels[:n])
                G.add_weighted_edges_from(
                    (labels[i], labels[j], ws[l])
                    for l, (i, j) in enumerate(edges)
                    if mask >> l & 1
                )
                total += 1
                try:
                    output = nx.minimum_cycle_basis(
                        G, weight="weight" if weighted else None
                    )
                except (nx.NetworkXException, KeyError, ValueError, IndexError):
                    exceptions += 1
                    continue
                result = [[labels.index(u) for u in row] for row in output]
                if not compare(catalog, mask, ws, result):
                    failures += 1
    print(
        f"NetworkX 1..5 vertices, {total // 2} simple graphs x 2 weight settings, "
        f"{failures} bad bases, {exceptions} exceptions"
    )
    print("Triangle result", nx.minimum_cycle_basis(nx.cycle_graph([0, (0, 1), 2])))
    cycle = nx.minimum_cycle_basis(nx.cycle_graph([0, (0, 1), 2]))
    if "--before" not in sys.argv:
        assert (
            len(cycle) == 1 and len(cycle[0]) == 3 and set(cycle[0]) == {0, (0, 1), 2}
        )
        assert (total, failures, exceptions) == (2198, 0, 0)
    else:
        assert failures > 0 and cycle == [[(0, 1)]]


def sat():
    # Path variables X[t,i] select one actual state i at step t.
    # This encodes exact length, including length zero. No stuttering edges.
    for tagged in [False, True]:
        labels = (0, (0, 1), 2)

        def node(v, layer, labels=labels, tagged=tagged):
            return (labels[v], layer) if tagged or layer else labels[v]

        states = list(dict.fromkeys(node(v, s) for v in range(3) for s in range(2)))

        def x(t, v, states=states):
            return 1 + t * len(states) + states.index(v)

        adj = {
            (node(i, s), node(j, s ^ int({i, j} == {1, 2})))
            for i, j in permutations(range(3), 2)
            for s in (0, 1)
        }
        outcomes = []
        for length in range(4):
            clauses = [[x(0, node(0, 0))], [x(length, node(0, 1))]]
            for t in range(length + 1):
                clauses.append([x(t, u) for u in states])
                clauses.extend([-x(t, u), -x(t, v)] for u, v in combinations(states, 2))
                if t < length:
                    clauses.extend(
                        [-x(t, u), -x(t + 1, v)]
                        for u, v in product(states, repeat=2)
                        if (u, v) not in adj
                    )
            cnf = f"p cnf {(length + 1) * len(states)} {len(clauses)}\n"
            cnf += "".join(" ".join(map(str, c)) + " 0\n" for c in clauses)
            result = subprocess.run(
                ["cadical", "-q"],
                input=cnf,
                text=True,
                capture_output=True,
                check=False,
            )
            assert result.returncode in (10, 20), result.stderr
            satisfiable = result.returncode == 10
            # Recheck the encoding and solver decision by plain enumeration.
            walks = [(node(0, 0),)]
            for _ in range(length):
                walks = [p + (b,) for p in walks for a, b in adj if p[-1] == a]
            assert satisfiable == any(p[-1] == node(0, 1) for p in walks)
            outcomes.append("SAT" if satisfiable else "UNSAT")
        print(
            "tagged" if tagged else "original",
            len(states),
            "states, length 0..3:",
            *outcomes,
        )
        assert outcomes.index("SAT") == (3 if tagged else 1)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    if len(sys.argv) == 1:
        if git("rev-parse", FIX + "^").decode().strip() != BASE:
            raise RuntimeError("The patch has a different base")
        sat()
        for flag in ("--before", "--after"):
            with TemporaryDirectory() as work:
                subprocess.run([sys.executable, "-I", __file__, flag, work], check=True)
    elif len(sys.argv) == 3 and sys.argv[1] in ("--before", "--after"):
        graphs()
    else:
        raise SystemExit("Run without arguments")
