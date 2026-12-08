"""Test Preflow-Push on the sample graphs.

Checks:
    1. Expected maximum flow values.
    2. Capacity and flow conservation constraints.
    3. Max-flow min-cut theorem.
    4. Agreement with regular Ford-Fulkerson.

Run from the project root:
    python -m pytest tests/test_preflow_push.py -v
"""

import os
import pytest

from test_sample_graphs import (
    SAMPLES,
    SAMPLE_GRAPHS,
    UNLABELED_GRAPHS,
    check_valid_flow,
    min_cut_capacity,
    load_graph,
    ford_fulkerson,
)

from preflow_push import preflow_push

# All available sample graphs.
ALL_GRAPHS = [g[0] for g in SAMPLE_GRAPHS] + UNLABELED_GRAPHS

def run(filename):
    """Load a graph and execute Preflow-Push."""

    graph = load_graph(os.path.join(SAMPLES, filename))

    value, residual = preflow_push(graph, return_residual=True)

    return graph, value, residual

@pytest.mark.parametrize("filename,expected,source", SAMPLE_GRAPHS)
def test_expected_max_flow(filename, expected, source):
    """Check the maximum flow against the known answer."""

    _, value, _ = run(filename)

    assert value == expected, (
        f"{filename}: got {value}, expected {expected}"
    )

@pytest.mark.parametrize("filename", ALL_GRAPHS)
def test_flow_is_valid(filename):
    """Verify capacity and flow conservation constraints.

    At the end of preflow-push every vertex other than s and t has zero
    excess, so the preflow is a valid flow.
    """

    graph, value, residual = run(filename)

    check_valid_flow(graph, residual, value)

@pytest.mark.parametrize("filename", ALL_GRAPHS)
def test_flow_equals_min_cut(filename):
    """Verify that the calculated flow is maximum."""

    graph, value, residual = run(filename)

    cut, reachable = min_cut_capacity(graph, residual)

    assert "t" not in reachable
    assert cut == value

@pytest.mark.parametrize("filename", ALL_GRAPHS)
def test_matches_ford_fulkerson(filename):
    """Compare Preflow-Push against regular Ford-Fulkerson."""

    graph, preflow_value, _ = run(filename)

    regular_value = ford_fulkerson(graph)

    assert preflow_value == regular_value, (
        f"Preflow-Push: {preflow_value}, Regular: {regular_value}"
    )
