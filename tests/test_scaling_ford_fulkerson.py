"""Test Capacity Scaling Ford-Fulkerson on the sample graphs.

Checks:
    1. Expected maximum flow values.
    2. Capacity and flow conservation constraints.
    3. Max-flow min-cut theorem.
    4. Agreement with regular Ford-Fulkerson.


Testing Methodology:
    Reuses the supplied sample graphs and shared flow
    verification helpers from test_sample_graphs.py.

    Seven graphs are tested against known expected flow
    values. All nine graphs are tested for flow feasibility,
    minimum-cut equality, and agreement with regular
    Ford-Fulkerson.

    This produces 34 parametrized automated test cases.   
Run from the project root:
    python -m pytest tests/test_scaling_ford_fulkerson.py -v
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

from scaling_ford_fulkerson import scaling_ford_fulkerson


# All available sample graphs.
ALL_GRAPHS = [g[0] for g in SAMPLE_GRAPHS] + UNLABELED_GRAPHS


def run(filename):
    """Load a graph and execute Scaling Ford-Fulkerson.

    Args:
        filename: Relative path to a supplied sample graph.

    Returns:
        A tuple containing the original graph, maximum-flow
        value, and final residual graph for correctness testing.
    """

    graph = load_graph(os.path.join(SAMPLES, filename))

    value, residual = scaling_ford_fulkerson(
        graph, return_residual=True
    )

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
    """Verify capacity and flow conservation constraints."""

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
    """Compare scaling against regular Ford-Fulkerson."""

    graph, scaling_value, _ = run(filename)

    regular_value = ford_fulkerson(graph)

    assert scaling_value == regular_value, (
        f"Scaling: {scaling_value}, Regular: {regular_value}"
    )
