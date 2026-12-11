"""Capacity Scaling Ford-Fulkerson maximum-flow algorithm.

Based on Kleinberg & Tardos, Algorithm Design, Section 7.3.

The algorithm improves upon regular Ford-Fulkerson by using
a scaling parameter delta to prioritize augmenting paths
with larger residual capacities.

Algorithm:
    1. Initialize the flow to zero.
    2. Find the maximum edge capacity C.
    3. Set delta to the largest power of 2 not exceeding C.
    4. While delta >= 1:
        a. Find an s-t path using edges with residual
           capacity greater than or equal to delta.
        b. Augment the flow along the path.
        c. Repeat until no eligible path remains.
        d. Divide delta by 2 using integer division.
    5. Return the maximum flow value.

Time Complexity:
    O(m^2 (1 + log C)) for C >= 1, where m is the
    number of directed edges and C is the maximum
    edge capacity.

Input:
    A directed flow network with nonnegative integer
    edge capacities.

Output:
    The maximum-flow value and optionally the final
    residual graph. Command-line execution also
    displays the runtime in milliseconds.

Usage from the command line:
    python src/scaling_ford_fulkerson.py path/to/graph.txt
"""

import sys
import time

from graph_loader import load_graph
from ford_fulkerson import build_residual_graph, augment


def calculate_delta(graph):
    """Calculate the initial capacity scaling parameter.
    Find the maximum edge capacity C and determine the
    largest power of 2 that is less than or equal to C.
    Args:
        graph: dict of dicts, graph[u][v] = capacity.
    Returns:
        The initial scaling parameter delta, or 0 if
        the graph has no positive edge capacities.
    """

    C = max(
        (cap for neighbors in graph.values()
         for cap in neighbors.values()),
        default=0
    )

    if C == 0:
        return 0
    delta = 1
    while delta * 2 <= C:
        delta *= 2

    return delta


def find_scaling_path(residual, s, t, delta):
    """Find an augmenting path using iterative DFS.
    Unlike regular Ford-Fulkerson, this search only
    considers edges with residual capacity >= delta.
    Args:
        residual: The residual graph.
        s: The source vertex.
        t: The sink vertex.
        delta: The current capacity scaling threshold.
    Returns:
        A list of edges forming an s-t path, or None
        if no eligible augmenting path exists.
    """

    parent = {s: None}
    stack = [s]

    #search for sink using eligible edges
    while stack:
        u = stack.pop()

        if u == t:
            break

        for v, cap in residual[u].items():

            #only consider edges that meet scaling, threshold and lead to unvisited vertices
            if cap >= delta and v not in parent:
                parent[v] = u
                stack.append(v)

    #no eligible augmenting path was found
    if t not in parent:
        return None

    #reconstruct the path from sink to source
    path = []
    v = t

    while parent[v] is not None:
        u = parent[v]
        path.append((u, v))
        v = u

    #reverse the path so it goes from source to sink
    path.reverse()

    return path

def scaling_ford_fulkerson(
    graph, s="s", t="t", return_residual=False
):
    """Compute the maximum s-t flow using capacity scaling.
    Repeatedly finds augmenting paths whose residual
    capacities meet the current scaling threshold.
    Once no eligible paths remain, delta is divided by 2.
    Args:
        graph: dict of dicts, graph[u][v] = capacity.
        s: The source vertex (default "s").
        t: The sink vertex (default "t").
        return_residual: If True, also return the final
                         residual graph.
    Returns:
        The maximum flow value (int), or a tuple
        (flow_value, residual) if return_residual is True.
    The original input graph is not modified.
    Edge capacities are assumed to be nonnegative integers.
    """
    if s == t:
        raise ValueError(
            "source and sink must be different vertices"
        )

    #initialize residual graph with zero flow
    residual = build_residual_graph(graph)

    #return zero if source or sink does not exist
    if s not in residual or t not in residual:
        return (0, residual) if return_residual else 0

    flow_value = 0

    #determine initial capacity scaling threshold
    delta = calculate_delta(graph)

    #outer loop: process each capacity scaling phase
    while delta >= 1:

        path = find_scaling_path(residual, s, t, delta)

        #inner loop: exhaust all augmenting paths that satisfy current scaling threshold
        while path is not None:

            #push the bottleneck amount of flow and update forward and reverse edges
            flow_value += augment(residual, path)

            #search for another eligible path
            path = find_scaling_path(
                residual, s, t, delta
            )

        #no eligible paths remain at this threshold reduce delta to allow smaller capacity edges
        delta //= 2

    #when delta reaches zero, no positive capacity augmenting paths remain in residual graph
    return (
        (flow_value, residual)
        if return_residual
        else flow_value
    )


def main():
    """Load an input graph and print its maximum flow.
    Execution time is measured in milliseconds.
    Graph loading is excluded from the measured time.
    """
    if len(sys.argv) != 2:
        print(
            "Usage: python scaling_ford_fulkerson.py "
            "path/to/graph.txt"
        )
        sys.exit(1)

    #load input graph from  specified file
    graph = load_graph(sys.argv[1])
    #start measuring execution time
    start = time.perf_counter()
    #run capacity scaling algorithm
    value = scaling_ford_fulkerson(graph)
    #calculate elapsed time in milliseconds
    elapsed_ms = (time.perf_counter() - start) * 1000
    #display maximum flow and execution time
    print(
        f"Scaling Ford-Fulkerson max flow: {value}  "
        f"({elapsed_ms:.2f} ms)"
    )

if __name__ == "__main__":
    main()
