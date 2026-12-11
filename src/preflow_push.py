"""Preflow-push (push-relabel) maximum-flow algorithm, FIFO variant.

TCSS 543A Final Project, Team Flow State. Author: James Godwin.
Based on Kleinberg & Tardos, Algorithm Design, Section 7.4.

Uses the same graph representation as the other project algorithms:
graph[u][v] is the capacity of directed edge u -> v (from graph_loader).

Implementation notes:
  * The residual graph stores residual[u][v] = remaining capacity from u to v.
    Edges given in both directions (u->v and v->u) share one residual pair,
    which gives the correct max flow value.
  * Initial preflow: h(s) = n, and every edge leaving s is saturated.
  * Active vertices (excess > 0, not s or t) wait in a FIFO queue. A vertex is
    queued at the moment a push gives it excess, so no full scan is needed.
  * Push: if residual[v][w] > 0 and h(v) == h(w) + 1, move
    min(excess(v), residual[v][w]) units from v to w.
  * Relabel: set h(v) to 1 + the lowest height among v's residual neighbors.
    K&T raises h(v) by 1 each time; both rules are valid, ours needs fewer
    relabel steps.
  * The flow value is the excess that reaches t.

Usage from the command line (run from the repo root):
    python3 src/preflow_push.py path/to/graph.txt
"""

import sys
import time
from collections import deque
from graph_loader import load_graph

# Copy the capacity graph and add zero-capacity reverse edges
def build_residual_graph(graph):
    residual = {vertex: dict(neighbors) for vertex, neighbors in graph.items()}
    for tail, neighbors in graph.items():
        for head in neighbors:
            residual.setdefault(head, {})
            residual[head].setdefault(tail, 0)
    return residual

def preflow_push(graph, s="s", t="t", return_residual=False):
    """Compute the maximum ``s``-to-``t`` flow using FIFO preflow-push.

    Args:
        graph: Capacity adjacency map, ``graph[u][v] = capacity``.
        s: Source vertex (defaults to ``"s"").
        t: Sink vertex (defaults to ``"t"").
        return_residual: Also return the final residual graph if true.

    Returns:
        The maximum flow value, or ``(value, residual)`` when requested.
    """
    if s == t:
        raise ValueError("source and sink must be different vertices")

    residual = build_residual_graph(graph)
    if s not in residual or t not in residual:
        return (0, residual) if return_residual else 0

    vertices = list(residual)
    height = dict.fromkeys(vertices, 0)
    excess = dict.fromkeys(vertices, 0)
    height[s] = len(vertices)

    active = deque()
    in_queue = set()

    def enqueue(vertex):
        if vertex not in (s, t) and excess[vertex] > 0 and vertex not in in_queue:
            active.append(vertex)
            in_queue.add(vertex)

    # Saturates all source edges to create the initial preflow
    for head in list(residual[s]):
        amount = residual[s][head]
        if amount > 0:
            residual[s][head] -= amount
            residual[head][s] += amount
            excess[s] -= amount
            excess[head] += amount
            enqueue(head)

    while active:
        tail = active.popleft()
        in_queue.remove(tail)

        while excess[tail] > 0:
            pushed = False
            for head, capacity in list(residual[tail].items()):
                if capacity > 0 and height[tail] == height[head] + 1:
                    amount = min(excess[tail], capacity)
                    was_inactive = excess[head] == 0
                    residual[tail][head] -= amount
                    residual[head][tail] += amount
                    excess[tail] -= amount
                    excess[head] += amount
                    if was_inactive:
                        enqueue(head)
                    pushed = True
                    if excess[tail] == 0:
                        break

            if not pushed:
                available_heights = [
                    height[head]
                    for head, capacity in residual[tail].items()
                    if capacity > 0
                ]
                if not available_heights:
                    raise RuntimeError(
                        f"active vertex {tail!r} has no residual outgoing edge"
                    )
                height[tail] = min(available_heights) + 1

        enqueue(tail)

    flow_value = excess[t]
    return (flow_value, residual) if return_residual else flow_value

# Load a graph file from the command line and print its max flow - main entry into program
def main():

    if len(sys.argv) != 2:
        print("Usage: python3 preflow_push.py path/to/graph.txt")
        sys.exit(1)

    graph = load_graph(sys.argv[1])
    start = time.perf_counter()
    value = preflow_push(graph)
    elapsed_ms = (time.perf_counter() - start) * 1000
    print(f"Preflow-Push max flow: {value}  ({elapsed_ms:.2f} ms)")


if __name__ == "__main__":
    main()
