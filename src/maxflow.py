"""Run all three max-flow algorithms on any graph files and print the flows.

This is the main entry point for checking the project on new inputs. For
each input graph it runs:

    1. Ford-Fulkerson                 (Kleinberg & Tardos 7.1)
    2. Capacity Scaling Ford-Fulkerson (Kleinberg & Tardos 7.3)
    3. Preflow-Push                   (Kleinberg & Tardos 7.4)

and prints the maximum flow value each one finds, how long each took, and
whether the three values agree.

Usage (run from the project root):

    python src/maxflow.py                      # the 9 supplied sample graphs
    python src/maxflow.py graph.txt            # one graph file
    python src/maxflow.py a.txt b.txt folder/  # several files and/or folders
    python src/maxflow.py folder/ --repeat 5   # median time over 5 runs

Folders are searched recursively for .txt files. Files that contain no
edges (for example a readme) or that have no "s" or "t" vertex are listed
as skipped instead of stopping the run.

Input format: one directed edge per line, "from to capacity", with the
source named "s" and the sink named "t" (see graph_loader.py).

Exit status: 0 if every graph that ran had matching flows from all three
algorithms, 1 if any graph produced different values, 2 for usage errors.
"""

import argparse
import statistics
import sys
import time
from pathlib import Path

from graph_loader import count_edges, load_graph
from ford_fulkerson import ford_fulkerson
from scaling_ford_fulkerson import scaling_ford_fulkerson
from preflow_push import preflow_push

ROOT_DIR = Path(__file__).resolve().parent.parent

# The nine sample graphs supplied with the assignment, used when no
# paths are given on the command line.
SAMPLE_DIR = ROOT_DIR / "graphGenerationCode 2"
SAMPLE_GRAPHS = [
    "Bipartite/g1.txt",
    "Bipartite/g2.txt",
    "Bipartite/output.txt",
    "FixedDegree/20v-3out-4min-355max.txt",
    "FixedDegree/100v-5out-25min-200max.txt",
    "Mesh/smallMesh.txt",
    "Mesh/mediumMesh.txt",
    "Random/n10-m10-cmin5-cmax10-f30.txt",
    "Random/n100-m100-cmin10-cmax20-f949.txt",
]

# Display name -> function. Every function takes (graph, s, t) and
# returns the max flow value.
ALGORITHMS = {
    "Ford-Fulkerson": ford_fulkerson,
    "Scaling FF": scaling_ford_fulkerson,
    "Preflow-Push": preflow_push,
}


def collect_paths(args_paths):
    """Turn command-line paths into a sorted list of graph files.

    Args:
        args_paths: list of path strings; each is a file or a folder.
            An empty list means "use the supplied sample graphs".

    Returns:
        A list of Path objects for the .txt files to run, in order.

    Raises:
        FileNotFoundError: if a given path does not exist.
    """
    if not args_paths:
        return [SAMPLE_DIR / name for name in SAMPLE_GRAPHS]

    files = []
    for raw in args_paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.rglob("*.txt")))
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(f"no such file or folder: {raw}")
    return files


def time_algorithm(function, graph, s, t, repeat):
    """Run one algorithm `repeat` times and return its flow and median time.

    Graph loading is not timed; only the algorithm call is.

    Args:
        function: one of the max-flow functions in ALGORITHMS.
        graph: dict of dicts from load_graph (not modified).
        s, t: source and sink vertex names.
        repeat: number of timed runs (at least 1).

    Returns:
        (flow_value, median_milliseconds)
    """
    times = []
    flow = None
    for _ in range(repeat):
        start = time.perf_counter()
        flow = function(graph, s, t)
        times.append((time.perf_counter() - start) * 1000)
    return flow, statistics.median(times)


def run_graph(path, s, t, repeat):
    """Load one graph file and run all three algorithms on it.

    Args:
        path: Path to the graph file.
        s, t: source and sink vertex names.
        repeat: number of timed runs per algorithm.

    Returns:
        A dict describing the result. It has "skipped" set to a reason
        string if the graph could not be run, otherwise it holds the
        vertex and edge counts, each algorithm's flow and time, and
        whether all flows agree.
    """
    graph = load_graph(path)
    result = {"path": path, "skipped": None}

    if not graph:
        result["skipped"] = "no edges found"
        return result
    if s not in graph or t not in graph:
        result["skipped"] = f"no '{s}' or '{t}' vertex"
        return result

    result["vertices"] = len(graph)
    result["edges"] = count_edges(graph)
    result["flows"] = {}
    result["times"] = {}
    for name, function in ALGORITHMS.items():
        flow, ms = time_algorithm(function, graph, s, t, repeat)
        result["flows"][name] = flow
        result["times"][name] = ms
    result["agree"] = len(set(result["flows"].values())) == 1
    return result


def display_name(path):
    """Shorten a graph path for the table: 'Folder/file.txt'."""
    return f"{path.parent.name}/{path.name}" if path.parent.name else path.name


def print_table(results, repeat):
    """Print one row per graph with all three flows and times."""
    names = list(ALGORITHMS)
    width = max([len(display_name(r["path"])) for r in results] + [5]) + 2

    short = {"Ford-Fulkerson": "FF", "Scaling FF": "Scaling", "Preflow-Push": "Preflow"}

    header = (f"{'Graph':<{width}}{'V':>6}{'E':>7}"
              + "".join(f"{short[n] + ' flow':>14}" for n in names)
              + "".join(f"{short[n] + ' ms':>12}" for n in names)
              + f"{'Agree':>7}")
    timing_note = f"median of {repeat} runs" if repeat > 1 else "1 run each"
    print(f"Max flow from each algorithm ({timing_note})")
    print("-" * len(header))
    print(header)
    print("-" * len(header))

    for r in results:
        label = display_name(r["path"])
        if r["skipped"]:
            print(f"{label:<{width}}  skipped: {r['skipped']}")
            continue
        flows = "".join(f"{r['flows'][n]:>14}" for n in names)
        times = "".join(f"{r['times'][n]:>12.2f}" for n in names)
        print(f"{label:<{width}}{r['vertices']:>6}{r['edges']:>7}{flows}{times}"
              f"{'yes' if r['agree'] else 'NO':>7}")
    print("-" * len(header))


def main(argv=None):
    """Parse arguments, run every graph, print the table and a summary."""
    parser = argparse.ArgumentParser(
        description="Run Ford-Fulkerson, Scaling Ford-Fulkerson and "
                    "Preflow-Push on graph files and print each max flow.")
    parser.add_argument("paths", nargs="*",
                        help="graph files or folders (default: the 9 sample graphs)")
    parser.add_argument("--repeat", type=int, default=1,
                        help="timed runs per algorithm; the median is shown (default 1)")
    parser.add_argument("-s", "--source", default="s", help="source vertex (default s)")
    parser.add_argument("-t", "--sink", default="t", help="sink vertex (default t)")
    args = parser.parse_args(argv)

    if args.repeat < 1:
        parser.error("--repeat must be at least 1")
    try:
        paths = collect_paths(args.paths)
    except FileNotFoundError as error:
        parser.error(str(error))
    if not paths:
        parser.error("no .txt graph files found")

    results = [run_graph(p, args.source, args.sink, args.repeat) for p in paths]
    print_table(results, args.repeat)

    ran = [r for r in results if not r["skipped"]]
    disagree = [r for r in ran if not r["agree"]]
    print(f"Graphs run: {len(ran)}   skipped: {len(results) - len(ran)}   "
          f"all three algorithms agree on {len(ran) - len(disagree)}/{len(ran)}")
    for r in disagree:
        print(f"  MISMATCH {display_name(r['path'])}: {r['flows']}")
    return 1 if disagree else 0


if __name__ == "__main__":
    sys.exit(main())
