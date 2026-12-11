"""Centralized maximum-flow algorithm benchmark.

Compares three maximum-flow algorithms:
    1. Ford-Fulkerson
    2. Capacity Scaling Ford-Fulkerson
    3. Preflow-Push

The benchmark executes each algorithm on the supplied
sample graphs and the generated experimental graphs.

Algorithm execution order rotates between repetitions
to reduce systematic timing bias.

Runtime measurements exclude graph loading, correctness
verification, terminal output, and CSV file writing.

Both aggregate statistics and individual runtime
measurements are exported to CSV files.

Run from the project root:
    python src/benchmark.py
"""

import csv
import time
import statistics
import platform
from pathlib import Path

from graph_loader import load_graph
from ford_fulkerson import ford_fulkerson
from scaling_ford_fulkerson import scaling_ford_fulkerson
from preflow_push import preflow_push


# Project directories.
ROOT_DIR = Path(__file__).resolve().parent.parent

SAMPLE_DIR = ROOT_DIR / "graphGenerationCode 2"
GENERATED_DIR = ROOT_DIR / "generated_graphs"
RESULTS_DIR = ROOT_DIR / "results"

# Number of timed executions per algorithm per graph.
REPETITIONS = 30

# Algorithms included in the empirical comparison.
ALGORITHMS = {
    "Ford-Fulkerson": ford_fulkerson,
    "Capacity Scaling": scaling_ford_fulkerson,
    "Preflow-Push": preflow_push
}


# Supplied sample graphs and known expected flows.
# None indicates that no expected flow is documented.
# The small random graph has a verified maximum flow
# of 25 despite the value of 30 in its filename.
SAMPLE_GRAPHS = {
    "Bipartite/g1.txt": 150,
    "Bipartite/g2.txt": 898,
    "Bipartite/output.txt": None,
    "FixedDegree/20v-3out-4min-355max.txt": 368,
    "FixedDegree/100v-5out-25min-200max.txt": 517,
    "Mesh/smallMesh.txt": 6,
    "Mesh/mediumMesh.txt": None,
    "Random/n10-m10-cmin5-cmax10-f30.txt": 25,
    "Random/n100-m100-cmin10-cmax20-f949.txt": 949
}


def collect_graph_files():
    """Collect supplied and generated graph files."""

    graph_files = []

    # Collect the nine supplied sample graphs.
    for filename, expected_flow in SAMPLE_GRAPHS.items():

        filepath = SAMPLE_DIR / filename

        if not filepath.is_file():
            raise FileNotFoundError(filepath)

        graph_files.append({
            "path": filepath,
            "name": filename,
            "category": filepath.parent.name,
            "origin": "Supplied",
            "expected_flow": expected_flow
        })

    # Collect all generated experimental graphs.
    if not GENERATED_DIR.is_dir():
        raise FileNotFoundError(GENERATED_DIR)

    for filepath in sorted(GENERATED_DIR.rglob("*.txt")):

        graph_files.append({
            "path": filepath,
            "name": filepath.name,
            "category": filepath.parent.name,
            "origin": "Generated",
            "expected_flow": None
        })

    return graph_files


def benchmark_algorithms(graph, repetitions):
    """Benchmark all algorithms using rotating execution order.

    Args:
        graph: Directed flow network represented as an
        adjacency dictionary.
        repetitions: Number of timed executions per algorithm.

    Returns:
        A dictionary containing maximum-flow values, mean,
        median, minimum, maximum, sample standard deviation,
        and individual runtime measurements for each algorithm.

    Each algorithm receives one untimed warm-up execution.
    Execution order rotates to reduce systematic timing bias.
    All measured runtimes are expressed in milliseconds.
    """

    if repetitions < 1:
        raise ValueError("At least one repetition is required.")

    names = list(ALGORITHMS)

    # Store individual runtime measurements.
    runtimes = {name: [] for name in names}

    # Store maximum flow values.
    flow_values = {name: [] for name in names}

    # Perform one untimed warm-up for each algorithm.
    warmup_flows = {}

    for name in names:

        warmup_flows[name] = ALGORITHMS[name](
            graph,
            "s",
            "t"
        )

    # Rotate algorithm execution order each repetition.
    #
    # Repetition 1: Ford-Fulkerson, Scaling, Preflow-Push
    # Repetition 2: Scaling, Preflow-Push, Ford-Fulkerson
    # Repetition 3: Preflow-Push, Ford-Fulkerson, Scaling
    #
    # This pattern repeats for all remaining repetitions.
    for repetition in range(repetitions):

        offset = repetition % len(names)

        execution_order = (
            names[offset:] + names[:offset]
        )

        for name in execution_order:

            algorithm = ALGORITHMS[name]

            # Measure only the algorithm execution.
            start = time.perf_counter()

            flow_value = algorithm(graph, "s", "t")

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            runtimes[name].append(elapsed_ms)
            flow_values[name].append(flow_value)

    results = {}

    # Calculate statistics for each algorithm.
    for name in names:

        times = runtimes[name]
        values = flow_values[name]

        # Verify consistency across all executions.
        if any(
            value != warmup_flows[name]
            for value in values
        ):
            raise RuntimeError(
                f"{name} returned inconsistent flow values."
            )

        results[name] = {
            "max_flow": values[0],
            "mean_ms": statistics.mean(times),
            "median_ms": statistics.median(times),
            "min_ms": min(times),
            "max_ms": max(times),
            "std_dev_ms": (
                statistics.stdev(times)
                if repetitions > 1 else 0.0
            ),
            "raw_timings": times
        }

    return results


def calculate_min_cut(graph, residual, source="s", sink="t"):
    """Calculate the cut capacity using residual reachability.

    Args:
        graph: Original directed network.
        residual: Final residual graph.
        source: Source vertex.
        sink: Sink vertex.

    Returns:
        Total original edge capacity crossing from the
        reachable vertex set to the unreachable vertex set.

    Raises:
        RuntimeError: If the sink remains reachable from
        the source in the residual graph.
    """

    reachable = {source}
    stack = [source]

    # Find vertices reachable from the source
    # through positive residual-capacity edges.
    while stack:

        u = stack.pop()

        for v, capacity in residual[u].items():

            if capacity > 0 and v not in reachable:

                reachable.add(v)
                stack.append(v)

    # A maximum-flow residual graph must not contain
    # an augmenting path from the source to the sink.
    if sink in reachable:

        raise RuntimeError(
            "Sink is still reachable in the residual graph."
        )

    # Sum original capacities crossing the cut.
    cut_capacity = 0

    for u in reachable:

        for v, capacity in graph[u].items():

            if v not in reachable:

                cut_capacity += capacity

    return cut_capacity


def validate_flow(graph, residual, flow_value, s="s", t="t"):
    """Verify capacity constraints and flow conservation.

    The residual graph may contain edges in both directions.
    Net flow is reconstructed from the difference between
    original and residual capacities.

    This validation checks:
        1. Nonnegative residual capacities.
        2. Preservation of residual-pair capacity.
        3. Capacity constraints.
        4. Flow conservation at intermediate vertices.
        5. Source and sink flow balances.

    Args:
        graph: Original directed network.
        residual: Residual graph produced by the algorithm.
        flow_value: Reported maximum-flow value.
        s: Source vertex.
        t: Sink vertex.

    Returns:
        True if all flow feasibility checks pass;
        otherwise, False.
    """

    vertices = set(graph) | set(residual)

    if s not in vertices or t not in vertices:
        return False

    if flow_value < 0:
        return False

    # Store the net outgoing flow of each vertex.
    balance = {
        vertex: 0
        for vertex in vertices
    }

    for u in vertices:

        original_neighbors = graph.get(u, {})
        residual_neighbors = residual.get(u, {})

        neighbors = (
            set(original_neighbors)
            | set(residual_neighbors)
        )

        for v in neighbors:

            if v not in vertices:
                return False

            # Original capacities in both directions.
            capacity_uv = graph.get(u, {}).get(v, 0)
            capacity_vu = graph.get(v, {}).get(u, 0)

            # Residual capacities in both directions.
            residual_uv = residual.get(u, {}).get(v, 0)
            residual_vu = residual.get(v, {}).get(u, 0)

            # Residual capacities cannot be negative.
            if residual_uv < 0 or residual_vu < 0:
                return False

            # Residual pairs must preserve total capacity.
            if (
                residual_uv + residual_vu
                != capacity_uv + capacity_vu
            ):
                return False

            # Recover the net flow from u to v.
            net_flow = capacity_uv - residual_uv

            # Verify capacity constraints in both directions.
            if not -capacity_vu <= net_flow <= capacity_uv:
                return False

            balance[u] += net_flow

    # Verify flow conservation at intermediate vertices.
    for vertex in vertices:

        if vertex not in (s, t):

            if balance[vertex] != 0:
                return False

    # Verify the source and sink flow values.
    if balance[s] != flow_value:
        return False

    if balance[t] != -flow_value:
        return False

    return True


def benchmark_graph(graph_info):
    """Benchmark all three algorithms on one input graph."""

    graph = load_graph(str(graph_info["path"]))

    # Calculate graph characteristics.
    vertices = len(graph)

    edges = sum(
        len(neighbors)
        for neighbors in graph.values()
    )

    max_capacity = max(
        (
            capacity
            for neighbors in graph.values()
            for capacity in neighbors.values()
        ),
        default=0
    )

    # Benchmark all algorithms using rotating order.
    algorithm_results = benchmark_algorithms(
        graph,
        REPETITIONS
    )

    # Verify each algorithm outside the timed executions.
    for name, algorithm in ALGORITHMS.items():

        result = algorithm_results[name]

        # Obtain the residual graph for correctness checks.
        flow_value, residual = algorithm(
            graph,
            "s",
            "t",
            return_residual=True
        )

        # Calculate the minimum cut capacity.
        cut_capacity = calculate_min_cut(
            graph,
            residual
        )

        result["min_cut"] = cut_capacity

        # Verify capacity constraints and flow conservation.
        result["flow_valid"] = validate_flow(
            graph,
            residual,
            flow_value
        )

        # Verify the maximum-flow/minimum-cut relationship
        # and consistency with the timed executions.
        result["min_cut_match"] = (
            flow_value == cut_capacity
            and flow_value == result["max_flow"]
        )

        algorithm_results[name] = result

    # Verify agreement between all three algorithms.
    flow_values = [
        result["max_flow"]
        for result in algorithm_results.values()
    ]

    flow_match = len(set(flow_values)) == 1

    # Verify the known expected flow when available.
    expected_flow = graph_info["expected_flow"]

    expected_match = (
        all(value == expected_flow for value in flow_values)
        if expected_flow is not None else None
    )

    # Verify that all algorithms satisfy the min-cut check.
    min_cut_match = all(
        result["min_cut_match"]
        for result in algorithm_results.values()
    )

    # Verify that all algorithms produce feasible flows.
    all_flows_valid = all(
        result["flow_valid"]
        for result in algorithm_results.values()
    )

    # Regular Ford-Fulkerson is the performance baseline.
    baseline_time = algorithm_results[
        "Ford-Fulkerson"
    ]["mean_ms"]

    # Calculate speedup relative to regular Ford-Fulkerson.
    for result in algorithm_results.values():

        result["speedup"] = (
            baseline_time / result["mean_ms"]
            if result["mean_ms"] > 0 else None
        )

    return {
        "graph": graph_info["name"],
        "category": graph_info["category"],
        "origin": graph_info["origin"],
        "vertices": vertices,
        "edges": edges,
        "max_capacity": max_capacity,
        "expected_flow": expected_flow,
        "expected_match": expected_match,
        "flow_match": flow_match,
        "min_cut_match": min_cut_match,
        "all_flows_valid": all_flows_valid,
        "algorithms": algorithm_results
    }


def print_result(result):
    """Display a combined benchmark result in the terminal."""

    algorithms = result["algorithms"]

    ff = algorithms["Ford-Fulkerson"]
    scaling = algorithms["Capacity Scaling"]
    push = algorithms["Preflow-Push"]

    # A graph passes only if all correctness checks pass.
    passed = (
        result["flow_match"]
        and result["min_cut_match"]
        and result["all_flows_valid"]
        and result["expected_match"] is not False
    )

    status = "PASS" if passed else "FAIL"

    print(
        f"{result['graph']:<55}"
        f"{result['vertices']:>7}"
        f"{result['edges']:>8}"
        f"{ff['max_flow']:>10}"
        f"{ff['mean_ms']:>12.3f}"
        f"{scaling['mean_ms']:>12.3f}"
        f"{push['mean_ms']:>12.3f}"
        f"{status:>8}",
        flush=True
    )


def save_results(results):
    """Export aggregate benchmark statistics to a CSV file."""

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filepath = RESULTS_DIR / "benchmark_results.csv"

    fieldnames = [
        "graph",
        "category",
        "origin",
        "vertices",
        "edges",
        "max_capacity",
        "algorithm",
        "repetitions",
        "max_flow",
        "expected_flow",
        "expected_match",
        "flow_match",
        "min_cut",
        "min_cut_match",
        "flow_valid",
        "mean_ms",
        "median_ms",
        "min_ms",
        "max_ms",
        "std_dev_ms",
        "speedup",
        "python_version",
        "operating_system"
    ]

    with filepath.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        # Write one row per graph per algorithm.
        for result in results:

            for name, stats in result["algorithms"].items():

                writer.writerow({
                    "graph": result["graph"],
                    "category": result["category"],
                    "origin": result["origin"],
                    "vertices": result["vertices"],
                    "edges": result["edges"],
                    "max_capacity": result["max_capacity"],
                    "algorithm": name,
                    "repetitions": REPETITIONS,
                    "max_flow": stats["max_flow"],
                    "expected_flow": result["expected_flow"],
                    "expected_match": result["expected_match"],
                    "flow_match": result["flow_match"],
                    "min_cut": stats["min_cut"],
                    "min_cut_match": stats["min_cut_match"],
                    "flow_valid": stats["flow_valid"],
                    "mean_ms": stats["mean_ms"],
                    "median_ms": stats["median_ms"],
                    "min_ms": stats["min_ms"],
                    "max_ms": stats["max_ms"],
                    "std_dev_ms": stats["std_dev_ms"],
                    "speedup": stats["speedup"],
                    "python_version": platform.python_version(),
                    "operating_system": platform.platform()
                })

    return filepath


def save_raw_timings(results):
    """Export every individual timed algorithm execution.

    Raw measurements allow further statistical analysis,
    including runtime distributions, outlier investigation,
    and independent calculation of aggregate statistics.
    """

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filepath = RESULTS_DIR / "benchmark_raw_timings.csv"

    fieldnames = [
        "graph",
        "category",
        "origin",
        "vertices",
        "edges",
        "max_capacity",
        "algorithm",
        "repetition",
        "execution_position",
        "max_flow",
        "runtime_ms"
    ]

    names = list(ALGORITHMS)

    with filepath.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        # Write one row per individual timed execution.
        for result in results:

            for name, stats in result["algorithms"].items():

                for repetition, runtime in enumerate(
                    stats["raw_timings"],
                    start=1
                ):

                    # Reconstruct the execution order for
                    # this repetition.
                    offset = (
                        repetition - 1
                    ) % len(names)

                    execution_order = (
                        names[offset:] + names[:offset]
                    )

                    # Record whether the algorithm executed
                    # first, second, or third.
                    position = (
                        execution_order.index(name) + 1
                    )

                    writer.writerow({
                        "graph": result["graph"],
                        "category": result["category"],
                        "origin": result["origin"],
                        "vertices": result["vertices"],
                        "edges": result["edges"],
                        "max_capacity": result["max_capacity"],
                        "algorithm": name,
                        "repetition": repetition,
                        "execution_position": position,
                        "max_flow": stats["max_flow"],
                        "runtime_ms": runtime
                    })

    return filepath


def main():
    """Execute the complete maximum-flow empirical benchmark."""

    graph_files = collect_graph_files()

    results = []

    print("=" * 124)
    print("NETWORK FLOW EMPIRICAL BENCHMARK")
    print("=" * 124)

    # Display the experimental environment.
    print(f"Python version: {platform.python_version()}")
    print(f"Operating system: {platform.platform()}")
    print(f"Input graphs: {len(graph_files)}")
    print(f"Algorithms: {len(ALGORITHMS)}")
    print(f"Repetitions per algorithm: {REPETITIONS}")
    print("Execution order: Rotating")
    print("Warm-up executions per algorithm per graph: 1")

    # Calculate the total number of timed executions.
    total_executions = (
        len(graph_files)
        * len(ALGORITHMS)
        * REPETITIONS
    )

    print(f"Total timed executions: {total_executions}")

    print("-" * 124)

    # Display the benchmark table header.
    print(
        f"{'Graph':<55}"
        f"{'V':>7}"
        f"{'E':>8}"
        f"{'Flow':>10}"
        f"{'FF (ms)':>12}"
        f"{'Scale (ms)':>12}"
        f"{'Push (ms)':>12}"
        f"{'Status':>8}"
    )

    print("-" * 124)

    # Measure the total benchmark duration.
    benchmark_start = time.perf_counter()

    # Execute the benchmark on every graph.
    for graph_info in graph_files:

        result = benchmark_graph(graph_info)

        results.append(result)

        print_result(result)

    total_seconds = (
        time.perf_counter() - benchmark_start
    )

    # Export aggregate and individual runtime measurements.
    filepath = save_results(results)
    raw_filepath = save_raw_timings(results)

    # Count graphs that passed all correctness checks.
    passed = sum(
        result["flow_match"]
        and result["min_cut_match"]
        and result["all_flows_valid"]
        and result["expected_match"] is not False
        for result in results
    )

    # Count graphs that passed each individual check.
    agreement_passed = sum(
        result["flow_match"]
        for result in results
    )

    min_cut_passed = sum(
        result["min_cut_match"]
        for result in results
    )

    feasibility_passed = sum(
        result["all_flows_valid"]
        for result in results
    )

    known_expected = sum(
        result["expected_flow"] is not None
        for result in results
    )

    expected_passed = sum(
        result["expected_match"] is True
        for result in results
    )

    # Display the final benchmark summary.
    print("=" * 124)
    print("BENCHMARK SUMMARY")
    print("=" * 124)

    print(f"Graphs tested: {len(results)}")
    print(f"Correctness checks passed: {passed}/{len(results)}")
    print(f"Correctness checks failed: {len(results) - passed}")

    print("-" * 124)

    print(
        f"Algorithm agreement checks: "
        f"{agreement_passed}/{len(results)}"
    )

    print(
        f"Minimum cut checks: "
        f"{min_cut_passed}/{len(results)}"
    )

    print(
        f"Flow feasibility checks: "
        f"{feasibility_passed}/{len(results)}"
    )

    print(
        f"Known expected flow checks: "
        f"{expected_passed}/{known_expected}"
    )

    print("-" * 124)

    print(f"Total timed executions: {total_executions}")
    print(f"Total benchmark duration: {total_seconds:.2f} seconds")
    print(f"CSV results saved to: {filepath}")
    print(f"Raw timings saved to: {raw_filepath}")

    print("=" * 124)


if __name__ == "__main__":
    main()