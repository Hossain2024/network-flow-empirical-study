"""Test Ford-Fulkerson on the sample graphs provided with the assignment.

For every sample graph this checks that:
  1. the max flow equals the known expected value,
  2. the flow is valid (capacity and conservation constraints hold), and
  3. the flow is maximum: the s-t cut found from the final residual graph
     has capacity equal to the flow value (max-flow min-cut theorem).

Run from the project root with:
    python3 -m pytest tests -v
"""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from graph_loader import load_graph          # noqa: E402
from ford_fulkerson import ford_fulkerson    # noqa: E402

SAMPLES = os.path.join(ROOT, "graphGenerationCode 2")

# (file relative to SAMPLES, expected max flow, where the expected value comes from)
SAMPLE_GRAPHS = [
    ("Mesh/smallMesh.txt", 6, "worked out by hand: 3 edges of capacity 2 out of s"),
    ("FixedDegree/20v-3out-4min-355max.txt", 368, "FixedDegree/readme.txt"),
    ("FixedDegree/100v-5out-25min-200max.txt", 517, "FixedDegree/readme.txt"),
    ("Bipartite/g1.txt", 150, "Bipartite/read me.txt"),
    ("Bipartite/g2.txt", 898, "Bipartite/read me.txt"),
    ("Random/n100-m100-cmin10-cmax20-f949.txt", 949, "filename (f949)"),
    # The filename says f30, but s only has 8 + 7 + 10 = 25 capacity going to
    # real vertices (its 4th edge goes to a dead-end vertex created by the
    # generator's sink bug), so 25 is the true maximum.
    ("Random/n10-m10-cmin5-cmax10-f30.txt", 25, "edges out of s (filename's 30 is wrong)"),
]

# Sample graphs with no documented max flow: only validity and min cut are checked.
UNLABELED_GRAPHS = [
    "Mesh/mediumMesh.txt",
    "Bipartite/output.txt",
]


def flow_on_edges(graph, residual):
    """Recover the flow on each original edge from the final residual graph.

    For an original edge u -> v, the flow is capacity - residual. When the
    graph also has an edge v -> u, both share the same residual pair, so the
    net flow is split back onto the two edges.
    """
    flow = {}
    for u in graph:
        for v, cap in graph[u].items():
            reverse_cap = graph.get(v, {}).get(u, 0)
            net = cap - residual[u][v]          # net flow u -> v
            # net is in [-reverse_cap, cap]; positive part goes on u -> v
            flow[(u, v)] = max(net, 0) if reverse_cap else net
    return flow


def check_valid_flow(graph, residual, value, s="s", t="t"):
    """Assert the capacity and conservation constraints hold."""
    flow = flow_on_edges(graph, residual)

    for (u, v), f in flow.items():
        assert 0 <= f <= graph[u][v], f"edge {u}->{v} has flow {f}, capacity {graph[u][v]}"

    balance = {v: 0 for v in graph}
    for (u, v), f in flow.items():
        balance[u] -= f
        balance[v] += f
    for v, b in balance.items():
        if v not in (s, t):
            assert b == 0, f"vertex {v} has flow in - flow out = {b}"
    assert balance[t] == value, f"flow into t is {balance[t]}, expected {value}"
    assert -balance[s] == value, f"flow out of s is {-balance[s]}, expected {value}"


def min_cut_capacity(graph, residual, s="s"):
    """Return (capacity of the cut found from the residual graph, reachable set)."""
    reachable, stack = {s}, [s]
    while stack:
        u = stack.pop()
        for v, cap in residual[u].items():
            if cap > 0 and v not in reachable:
                reachable.add(v)
                stack.append(v)
    capacity = sum(c for u in reachable for v, c in graph[u].items() if v not in reachable)
    return capacity, reachable


def run(filename):
    """Load a sample graph and run Ford-Fulkerson on it."""
    graph = load_graph(os.path.join(SAMPLES, filename))
    value, residual = ford_fulkerson(graph, return_residual=True)
    return graph, value, residual


@pytest.mark.parametrize("filename,expected,source", SAMPLE_GRAPHS)
def test_expected_max_flow(filename, expected, source):
    """Max flow on each labelled sample graph matches the known value."""
    _, value, _ = run(filename)
    assert value == expected, f"{filename}: got {value}, expected {expected} ({source})"


@pytest.mark.parametrize("filename", [g[0] for g in SAMPLE_GRAPHS] + UNLABELED_GRAPHS)
def test_flow_is_valid(filename):
    """The flow found obeys capacity and conservation constraints."""
    graph, value, residual = run(filename)
    check_valid_flow(graph, residual, value)


@pytest.mark.parametrize("filename", [g[0] for g in SAMPLE_GRAPHS] + UNLABELED_GRAPHS)
def test_flow_equals_min_cut(filename):
    """The flow equals the capacity of an s-t cut, so it is maximum."""
    graph, value, residual = run(filename)
    cut, reachable = min_cut_capacity(graph, residual)
    assert "t" not in reachable, "t is still reachable: an augmenting path was missed"
    assert cut == value, f"cut capacity {cut} != flow {value}"
