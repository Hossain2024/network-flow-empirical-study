"""Run Capacity Scaling Ford-Fulkerson on all nine sample graphs.

Displays:
    - Input graph filename
    - Number of vertices
    - Number of directed edges
    - Calculated maximum flow
    - Expected maximum flow
    - Correctness status
    - Execution time in milliseconds

Run from the project root:
    python src/run_scaling_samples.py
"""

import time
from pathlib import Path

from graph_loader import load_graph
from scaling_ford_fulkerson import scaling_ford_fulkerson

# Locate the supplied sample graph directory.
SAMPLES = (
    Path(__file__).resolve().parent.parent
    / "graphGenerationCode 2"
)

# Sample filenames and their expected maximum flow values.
# None indicates that no expected value was supplied.
SAMPLE_GRAPHS = [
    ("Bipartite/g1.txt", 150),
    ("Bipartite/g2.txt", 898),
    ("Bipartite/output.txt", None),
    ("FixedDegree/20v-3out-4min-355max.txt", 368),
    ("FixedDegree/100v-5out-25min-200max.txt", 517),
    ("Mesh/smallMesh.txt", 6),
    ("Mesh/mediumMesh.txt", None),
    ("Random/n10-m10-cmin5-cmax10-f30.txt", 25),
    ("Random/n100-m100-cmin10-cmax20-f949.txt", 949),
]

def main():
    """Execute all sample graphs and display a results table."""

    print("Capacity Scaling Ford-Fulkerson on sample graphs")

    # Display column headings.
    print(
        f"{'Graph':<45}"
        f"{'Vertices':>10}"
        f"{'Edges':>8}"
        f"{'Max flow':>10}"
        f"{'Expected':>10}"
        f"{'Match':>8}"
        f"{'Time (ms)':>12}"
    )

    print("-" * 103)

    matched = 0
    known = 0

    for filename, expected in SAMPLE_GRAPHS:

        # Load the input graph.
        graph = load_graph(str(SAMPLES / filename))

        # Count vertices and directed edges.
        vertices = len(graph)
        edges = sum(
            len(neighbors)
            for neighbors in graph.values()
        )

        # Measure algorithm execution time.
        start = time.perf_counter()

        value = scaling_ford_fulkerson(graph)

        elapsed_ms = (time.perf_counter() - start) * 1000

        # Compare the calculated and expected flow values.
        if expected is None:
            expected_display = "-"
            match = "-"
        else:
            known += 1
            expected_display = str(expected)

            if value == expected:
                match = "yes"
                matched += 1
            else:
                match = "no"

        # Display the results for the current graph.
        print(
            f"{filename:<45}"
            f"{vertices:>10}"
            f"{edges:>8}"
            f"{value:>10}"
            f"{expected_display:>10}"
            f"{match:>8}"
            f"{elapsed_ms:>12.2f}"
        )

    print("-" * 103)

    # Display the correctness summary.
    print(f"Total graphs executed: {len(SAMPLE_GRAPHS)}")

    print(
        f"{matched}/{known} graphs with a known "
        f"max flow matched."
    )

    print(
        f"{len(SAMPLE_GRAPHS) - known} graphs "
        f"without a documented expected max flow."
    )

if __name__ == "__main__":
    main()