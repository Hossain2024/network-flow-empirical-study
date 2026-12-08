"""Run Ford-Fulkerson on the sample graphs provided by the professor.

For each sample graph this prints the number of vertices and edges, the max
flow found by Ford-Fulkerson, the expected max flow (where one is documented),
and how long the algorithm took.

Usage (from the project root):
    python3 src/run_samples.py                 # all sample graphs
    python3 src/run_samples.py path/to/g.txt   # one or more specific files
"""

import os
import sys
import time

from graph_loader import load_graph
from ford_fulkerson import ford_fulkerson

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "graphGenerationCode 2")

# Sample graphs and their documented max flow (None = not documented).
SAMPLE_GRAPHS = [
    ("Bipartite/g1.txt", 150),
    ("Bipartite/g2.txt", 898),
    ("Bipartite/output.txt", None),
    ("FixedDegree/20v-3out-4min-355max.txt", 368),
    ("FixedDegree/100v-5out-25min-200max.txt", 517),
    ("Mesh/smallMesh.txt", 6),
    ("Mesh/mediumMesh.txt", None),
    # Filename says f30, but the true max is 25: s has only 8 + 7 + 10 = 25
    # capacity to real vertices (its 4th edge goes to a dead-end vertex
    # created by the generator's sink bug).
    ("Random/n10-m10-cmin5-cmax10-f30.txt", 25),
    ("Random/n100-m100-cmin10-cmax20-f949.txt", 949),
]


def run_one(path):
    """Load one graph file, run Ford-Fulkerson, and return its statistics.

    Returns:
        (number of vertices, number of edges, max flow, time in milliseconds)
    """
    graph = load_graph(path)
    num_vertices = len(graph)
    num_edges = sum(len(neighbors) for neighbors in graph.values())
    start = time.perf_counter()
    value = ford_fulkerson(graph)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return num_vertices, num_edges, value, elapsed_ms


def main():
    """Run every requested graph and print the results as a table."""
    if len(sys.argv) > 1:
        jobs = [(path, None) for path in sys.argv[1:]]
        label = lambda path: os.path.basename(path)
    else:
        jobs = [(os.path.join(SAMPLES, name), expected) for name, expected in SAMPLE_GRAPHS]
        label = lambda path: os.path.relpath(path, SAMPLES)

    header = f"{'Graph':<42} {'Vertices':>8} {'Edges':>7} {'Max flow':>9} {'Expected':>9} {'Match':>6} {'Time (ms)':>10}"
    print("Ford-Fulkerson (DFS) on sample graphs")
    print(header)
    print("-" * len(header))

    passed = checked = 0
    for path, expected in jobs:
        v, e, value, ms = run_one(path)
        if expected is None:
            expected_str, match = "-", "-"
        else:
            checked += 1
            passed += value == expected
            expected_str, match = str(expected), ("yes" if value == expected else "NO")
        print(f"{label(path):<42} {v:>8} {e:>7} {value:>9} {expected_str:>9} {match:>6} {ms:>10.2f}")

    print("-" * len(header))
    if checked:
        print(f"{passed}/{checked} graphs with a known max flow matched.")


if __name__ == "__main__":
    main()
