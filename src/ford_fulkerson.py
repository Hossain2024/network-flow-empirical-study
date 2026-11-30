"""Ford-Fulkerson maximum-flow algorithm.

Based on Kleinberg & Tardos, Algorithm Design, Section 7.1:

    Max-Flow
        Initially f(e) = 0 for all e in G
        While there is an s-t path in the residual graph Gf
            Let P be a simple s-t path in Gf
            f = augment(f, P)
            Update the residual graph Gf
        Endwhile
        Return f

Implementation notes:
  * Instead of storing the flow f(e) on each edge, we store the residual
    graph directly: residual[u][v] = how much more flow can go from u to v.
    Pushing b units along u -> v is then just:
        residual[u][v] -= b    (forward edge: less spare capacity)
        residual[v][u] += b    (backward edge: b more units can be undone)
    This covers both the "forward edge" and "backward edge" cases of the
    textbook's augment() without having to tell them apart, and it handles
    graphs that contain both u -> v and v -> u correctly.
  * Augmenting paths are found with an iterative depth-first search (DFS),
    using an explicit stack instead of recursion so that large graphs do not
    hit Python's recursion limit.

Usage from the command line:
    python3 ford_fulkerson.py path/to/graph.txt
"""

import sys
import time

from graph_loader import load_graph


def build_residual_graph(graph):
    """Create the initial residual graph Gf for the zero flow.

    Every original edge u -> v starts with residual capacity equal to its
    capacity, and every reverse edge v -> u that does not already exist is
    added with residual capacity 0 (nothing to undo yet).

    Args:
        graph: dict of dicts, graph[u][v] = capacity (from load_graph).

    Returns:
        A new dict of dicts, residual[u][v] = residual capacity of u -> v.
        The input graph is not modified.
    """
    residual = {u: dict(neighbors) for u, neighbors in graph.items()}
    for u, neighbors in graph.items():
        for v in neighbors:
            residual.setdefault(v, {})
            residual[v].setdefault(u, 0)
    return residual


def find_augmenting_path(residual, s, t):
    """Find a simple s-t path in the residual graph using DFS.

    Only edges with residual capacity > 0 may be used.

    Args:
        residual: the residual graph, residual[u][v] = residual capacity.
        s: the source vertex.
        t: the sink vertex.

    Returns:
        A list of edges [(s, x1), (x1, x2), ..., (xk, t)] forming the path,
        or None if t cannot be reached from s.
    """
    parent = {s: None}      # how we reached each visited vertex
    stack = [s]
    while stack:
        u = stack.pop()
        if u == t:
            break
        for v, cap in residual[u].items():
            if cap > 0 and v not in parent:
                parent[v] = u
                stack.append(v)

    if t not in parent:
        return None

    # Walk back from t to s to recover the path, then reverse it.
    path = []
    v = t
    while parent[v] is not None:
        u = parent[v]
        path.append((u, v))
        v = u
    path.reverse()
    return path


def bottleneck(residual, path):
    """Return the smallest residual capacity of any edge on the path.

    This is the maximum amount of flow that can be pushed along the path.

    Args:
        residual: the residual graph.
        path: list of edges (u, v) from find_augmenting_path.

    Returns:
        The bottleneck capacity (a positive int).
    """
    return min(residual[u][v] for u, v in path)


def augment(residual, path):
    """Push the bottleneck amount of flow along the path.

    Updates the residual graph in place: for each edge u -> v on the path,
    the forward residual capacity decreases by b and the backward residual
    capacity increases by b.

    Args:
        residual: the residual graph (modified in place).
        path: list of edges (u, v) from find_augmenting_path.

    Returns:
        b, the amount of flow that was pushed.
    """
    b = bottleneck(residual, path)
    for u, v in path:
        residual[u][v] -= b
        residual[v][u] += b
    return b


def ford_fulkerson(graph, s="s", t="t", return_residual=False):
    """Compute the maximum s-t flow value using Ford-Fulkerson.

    Repeatedly finds an augmenting path in the residual graph and pushes
    flow along it, until no augmenting path remains.

    Args:
        graph: dict of dicts, graph[u][v] = capacity (from load_graph).
        s: the source vertex (default "s").
        t: the sink vertex (default "t").
        return_residual: if True, also return the final residual graph,
            which can be used to check the flow and find a minimum cut.

    Returns:
        The maximum flow value (int), or (value, residual) if
        return_residual is True.
    """
    if s == t:
        raise ValueError("source and sink must be different vertices")

    residual = build_residual_graph(graph)
    if s not in residual or t not in residual:
        return (0, residual) if return_residual else 0

    flow_value = 0
    path = find_augmenting_path(residual, s, t)
    while path is not None:
        flow_value += augment(residual, path)
        path = find_augmenting_path(residual, s, t)

    return (flow_value, residual) if return_residual else flow_value


def main():
    """Load the graph file given on the command line and print its max flow."""
    if len(sys.argv) != 2:
        print("Usage: python3 ford_fulkerson.py path/to/graph.txt")
        sys.exit(1)

    graph = load_graph(sys.argv[1])
    start = time.perf_counter()
    value = ford_fulkerson(graph)
    elapsed_ms = (time.perf_counter() - start) * 1000
    print(f"Ford-Fulkerson max flow: {value}  ({elapsed_ms:.2f} ms)")


if __name__ == "__main__":
    main()
