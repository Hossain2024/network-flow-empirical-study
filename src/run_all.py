"""Run all three max-flow algorithms on graph files and print the results.

For each graph this prints the max flow found by Ford-Fulkerson, Scaling
Ford-Fulkerson, and Preflow-Push, whether the three agree, and how long each
algorithm took in milliseconds. The same table is also saved as a CSV file
(results/all_algorithms_results.csv), which opens in Excel or Google Sheets,
and as a text file with a boxed table (results/all_algorithms_results.txt).
Each algorithm gets its own freshly loaded copy
of the graph, so no algorithm can affect another's input or timing.

Usage (from the project root):
    python3 src/run_all.py                 # all sample graphs
    python3 src/run_all.py path/to/g.txt   # one or more specific graph files
"""

import csv
import os
import platform
import sys
import time

from graph_loader import load_graph
from ford_fulkerson import ford_fulkerson
from scaling_ford_fulkerson import scaling_ford_fulkerson
from preflow_push import preflow_push

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "graphGenerationCode 2")
RESULTS_FILE = os.path.join(ROOT, "results", "all_algorithms_results.csv")
TABLE_FILE = os.path.join(ROOT, "results", "all_algorithms_results.txt")

# Full algorithm names used as column headings in the text tables.
FULL_NAMES = ["Ford-Fulkerson", "Scaling FF", "Preflow-Push"]

# Sample graphs, relative to SAMPLES.
SAMPLE_GRAPHS = [
    "Bipartite/g1.txt",
    "Bipartite/g2.txt",
    "Bipartite/output.txt",
    "FixedDegree/20v-3out-4min-355max.txt",
    "FixedDegree/100v-5out-25min-200max.txt",
    "Mesh/smallMesh.txt",
    "Mesh/mediumMesh.txt",
    "Mesh/mesh40.txt",
    "Random/n10-m10-cmin5-cmax10-f30.txt",
    "Random/n100-m100-cmin10-cmax20-f949.txt",
]

# (column name, function) for each algorithm, in the order they are printed.
ALGORITHMS = [
    ("FF", ford_fulkerson),
    ("Scaling FF", scaling_ford_fulkerson),
    ("Preflow-Push", preflow_push),
]


def time_algorithm(algorithm, path):
    """Load a fresh copy of the graph and time one algorithm on it.

    Loading the file is not included in the time.

    Returns:
        (max flow value, time in milliseconds)
    """
    graph = load_graph(path)
    start = time.perf_counter()
    value = algorithm(graph)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return value, elapsed_ms


def run_graph(path):
    """Run every algorithm on one graph file.

    Returns:
        (number of vertices, number of edges, list of (flow, ms) per algorithm)
    """
    graph = load_graph(path)
    num_vertices = len(graph)
    num_edges = sum(len(neighbors) for neighbors in graph.values())
    results = [time_algorithm(algorithm, path) for _, algorithm in ALGORITHMS]
    return num_vertices, num_edges, results


def save_csv(rows):
    """Write the results table to RESULTS_FILE, replacing any older copy.

    Args:
        rows: one list of values per graph, in the same order as the header.
    """
    names = [name for name, _ in ALGORITHMS]
    header = (["Graph", "Vertices", "Edges"]
              + [f"{name} max flow" for name in names]
              + ["All agree"]
              + [f"{name} time (ms)" for name in names])
    os.makedirs(os.path.dirname(RESULTS_FILE), exist_ok=True)
    with open(RESULTS_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def short_name(name):
    """Shorten a graph label for the text table.

    Drops ".txt" and keeps only the part of the file name before the first
    dash, e.g. "FixedDegree/20v-3out-4min-355max.txt" -> "FixedDegree/20v".
    """
    folder, filename = os.path.split(name)
    filename = filename.removesuffix(".txt").split("-")[0]
    return os.path.join(folder, filename)


def box_table(header, rows):
    """Draw a table with box-drawing lines, one box row per data row.

    Args:
        header: list of column headings.
        rows: list of rows; each row is a list of values, one per column.

    Returns:
        The table as one string (lines joined by newlines).
    """
    cells = [[str(value) for value in row] for row in [header] + rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(header))]

    def line(left, middle, right):
        """Return one horizontal border line of the table using the given corner/joint characters."""
        return left + middle.join("─" * (w + 2) for w in widths) + right

    def text_row(row):
        """Return one table row with each value left-aligned and padded to its column width."""
        return "│" + "│".join(f" {value:<{w}} " for value, w in zip(row, widths)) + "│"

    out = [line("┌", "┬", "┐"), text_row(cells[0])]
    for row in cells[1:]:
        out.append(line("├", "┼", "┤"))
        out.append(text_row(row))
    out.append(line("└", "┴", "┘"))
    return "\n".join(out)


def save_tables(graph_names, all_flows, all_times):
    """Write one table of max flows and running times to TABLE_FILE.

    Args:
        graph_names: one short name per graph (e.g. "Bipartite/g1").
        all_flows: per graph, the max flow from each algorithm.
        all_times: per graph, the time in ms of each algorithm.
    """
    header = (["Graph"] + FULL_NAMES
              + ["FF ms", "Scaling FF ms", "Preflow-Push ms"])
    rows = [[name] + flows + [f"{ms:.2f}" for ms in times]
            for name, flows, times in zip(graph_names, all_flows, all_times)]
    text = (
        f"Python {platform.python_version()} on {platform.platform()}\n\n"
        "Max flow and running time\n"
        + box_table(header, rows)
        + "\n"
    )
    os.makedirs(os.path.dirname(TABLE_FILE), exist_ok=True)
    with open(TABLE_FILE, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    """Run all algorithms on every requested graph and print a results table."""
    if len(sys.argv) > 1:
        paths = sys.argv[1:]
        label = os.path.basename
    else:
        paths = [os.path.join(SAMPLES, name) for name in SAMPLE_GRAPHS]
        label = lambda path: os.path.relpath(path, SAMPLES)

    print("Max flow and running time (ms) for all three algorithms")
    print(f"Python {platform.python_version()} on {platform.platform()}")
    print()

    names = [name for name, _ in ALGORITHMS]
    flow_cols = " ".join(f"{name:>12}" for name in names)
    time_cols = " ".join(f"{name + ' ms':>15}" for name in names)
    header = f"{'Graph':<40} {'V':>5} {'E':>6} {flow_cols} {'Agree':>6} {time_cols}"
    print(header)
    print("-" * len(header))

    agreed = 0
    rows = []
    short_names, all_flows, all_times = [], [], []
    for path in paths:
        v, e, results = run_graph(path)
        flows = [flow for flow, _ in results]
        same = len(set(flows)) == 1
        agreed += same
        flow_str = " ".join(f"{flow:>12}" for flow in flows)
        time_str = " ".join(f"{ms:>15.2f}" for _, ms in results)
        print(f"{label(path):<40} {v:>5} {e:>6} {flow_str} {'yes' if same else 'NO':>6} {time_str}")
        rows.append([label(path), v, e] + flows + ["yes" if same else "NO"]
                    + [round(ms, 2) for _, ms in results])
        short_names.append(short_name(label(path)))
        all_flows.append(flows)
        all_times.append([ms for _, ms in results])

    print("-" * len(header))
    print(f"All three algorithms agreed on {agreed}/{len(paths)} graphs.")

    save_csv(rows)
    save_tables(short_names, all_flows, all_times)
    print(f"Tables saved to {os.path.relpath(RESULTS_FILE, ROOT)} "
          f"and {os.path.relpath(TABLE_FILE, ROOT)}")


if __name__ == "__main__":
    main()
