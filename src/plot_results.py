"""Generate figures for the TCSS 543A maximum-flow empirical study.

Team Flowstate.

Input:
    results/benchmark_results.csv
    results/benchmark_raw_timings.csv

Output:
    Eight performance comparison figures saved as PNG
    files in results/figures/.
    Grouped experimental statistics saved in
    results/experiment_summary.csv.

The script compares algorithm performance across graph
size, optional edge probability, capacity limits, mesh
dimensions, and bipartite partition sizes.

Additional figures visualize algorithm speedup, runtime
distributions, and Preflow-Push sensitivity to graph instances.

Run from the project root:
    python src/plot_results.py
"""

from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib

#use a non interactive backend so figures can be saved without requiring a graphical display
matplotlib.use("Agg")

import matplotlib.pyplot as plt


# Project directories.
ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"


# Algorithms included in the empirical comparison.
ALGORITHMS = [
    "Ford-Fulkerson",
    "Capacity Scaling",
    "Preflow-Push"
]


def load_results():
    """Read benchmark data and extract experimental parameters."""

    data = pd.read_csv(
        RESULTS / "benchmark_results.csv"
    )

    raw = pd.read_csv(
        RESULTS / "benchmark_raw_timings.csv"
    )

    # Separate generated graphs from supplied sample graphs.
    generated = data[
        data["origin"].eq("Generated")
    ].copy()

    # Extract experimental parameters from graph filenames.
    patterns = {
        "n": r"random_n(\d+)_",
        "p": r"random_n\d+_p([\d.]+)_",
        "capacity_limit": r"_c\d+-(\d+)_seed",
        "mesh_size": r"mesh_(\d+)x\d+_",
        "partition_size": r"bipartite_L(\d+)_",
        "seed": r"_seed(\d+)\.txt$"
    }

    for column, pattern in patterns.items():

        generated[column] = pd.to_numeric(
            generated["graph"].str.extract(pattern)[0]
        )

    return data, raw, generated


def save_figure(fig, filename):
    """Save a figure at report-ready resolution."""

    fig.tight_layout()

    fig.savefig(
        FIGURES / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(f"Saved {filename}")


#aggregate  mean runtime of each graph instance.
#the resulting mean and standard deviation describe
#performance variation across the three graph seeds, 
#rather than variation across repeated executions of single graph
def plot_experiment(
    data,
    parameter,
    xlabel,
    title,
    filename,
    labels=None,
    log_x=False
):
    """Plot mean runtimes across independent graph instances."""

    #calculate statistics across the three graph seeds.
    summary = data.groupby(
        [parameter, "algorithm"]
    )["mean_ms"].agg(
        ["mean", "std", "count"]
    )

    # Verify that each configuration contains three graphs.
    if summary.empty or not summary["count"].eq(3).all():

        raise ValueError(
            f"Expected three graph instances per setting: {title}"
        )

    fig, ax = plt.subplots(
        figsize=(7, 4.5)
    )

    # Plot each algorithm separately.
    for algorithm in ALGORITHMS:

        values = summary.xs(
            algorithm,
            level="algorithm"
        ).sort_index()

        ax.plot(
            values.index,
            values["mean"],
            marker="o",
            label=algorithm
        )

        # Display individual graph means as smaller points.
        subset = data[
            data["algorithm"].eq(algorithm)
        ]

        ax.scatter(
            subset[parameter],
            subset["mean_ms"],
            s=14,
            alpha=0.45,
            color=ax.lines[-1].get_color()
        )

    # Use a logarithmic horizontal axis when requested.
    if log_x:
        ax.set_xscale("log")

    # Use a logarithmic runtime axis to make large
    # performance differences easier to compare.
    ax.set_yscale("log")

    ticks = sorted(
        data[parameter].unique()
    )

    ax.set_xticks(
        ticks,
        labels=(
            labels
            if labels is not None
            else [f"{x:g}" for x in ticks]
        )
    )

    ax.set(
        xlabel=xlabel,
        ylabel="Runtime (ms, log scale)",
        title=title
    )

    ax.grid(True, alpha=0.25)

    ax.legend()

    save_figure(fig, filename)

    return summary.reset_index().assign(
        experiment=title
    )


def plot_speedup(data):
    """Compare speedup relative to regular Ford-Fulkerson."""

    # Calculate average runtime within each graph family.
    means = data.groupby(
        ["category", "algorithm"]
    )["mean_ms"].mean().unstack()

    # Speedup = Ford-Fulkerson runtime / algorithm runtime.
    ratios = means.div(
        means["Ford-Fulkerson"],
        axis=0
    ).rdiv(1)

    ax = ratios[ALGORITHMS].plot.bar(
        figsize=(7, 4.5),
        rot=0
    )

    # A speedup of 1 represents equal performance.
    ax.axhline(
        1,
        linestyle="--",
        linewidth=1,
        color="gray"
    )

    ax.set(
        ylabel="Speedup (FF runtime / algorithm runtime)",
        xlabel="Graph family",
        title="Speedup on generated graphs"
    )

    ax.legend()

    save_figure(
        ax.figure,
        "06_speedup_comparison.png"
    )


def plot_distribution(raw):
    """Compare repeated runtime measurements on one graph."""

    # Select the same graph for all three algorithms.
    graph = "random_n250_p0.1_c1-100_seed42.txt"

    subset = raw[
        raw["graph"].eq(graph)
    ]

    values = [
        subset.loc[
            subset["algorithm"].eq(algorithm),
            "runtime_ms"
        ]
        for algorithm in ALGORITHMS
    ]

    # Verify that each algorithm has 30 measurements.
    if any(len(value) != 30 for value in values):

        raise ValueError(
            "Expected 30 timings per algorithm "
            "for distribution plot."
        )

    fig, ax = plt.subplots(
        figsize=(7, 4.5)
    )

    # Box plots display runtime distributions and outliers.
    ax.boxplot(values)

    ax.set_xticks(
        [1, 2, 3],
        ALGORITHMS
    )

    ax.set_yscale("log")

    ax.set(
        ylabel="Runtime (ms, log scale)",
        title="Runtime distribution: 250 vertices, seed 42"
    )

    ax.grid(
        True,
        axis="y",
        alpha=0.25
    )

    save_figure(
        fig,
        "07_runtime_distribution.png"
    )


def plot_preflow_seeds(generated):
    """Compare Preflow-Push runtime across graph seeds."""

    # Select the three largest generated random graphs
    # from the graph-size experiment.
    subset = generated[
        (generated["n"] == 250)
        & (generated["p"] == 0.1)
        & (generated["capacity_limit"] == 100)
        & generated["algorithm"].eq("Preflow-Push")
    ].sort_values("seed")

    fig, ax = plt.subplots(
        figsize=(7, 4.5)
    )

    # Error bars represent the standard deviation
    # across repeated executions of each graph.
    ax.bar(
        subset["seed"].astype(int).astype(str),
        subset["mean_ms"],
        yerr=subset["std_dev_ms"],
        capsize=5
    )

    ax.set_yscale("log")

    ax.set(
        xlabel="Graph seed",
        ylabel="Runtime (ms, log scale)",
        title="Preflow-Push sensitivity to graph instance"
    )

    ax.grid(
        True,
        axis="y",
        alpha=0.25
    )

    save_figure(
        fig,
        "08_preflow_seed_comparison.png"
    )


def main():
    """Generate all figures and export experiment statistics."""

    # Create the output directory if necessary.
    FIGURES.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 70)
    print("NETWORK FLOW EMPIRICAL VISUALIZATION")
    print("=" * 70)

    # Load aggregate and individual timing measurements.
    data, raw, generated = load_results()

    print(f"Aggregate data rows: {len(data)}")
    print(f"Raw timing measurements: {len(raw)}")
    print(f"Generated graph results: {len(generated)}")

    print("-" * 70)

    # Select generated random graphs.
    random_graphs = generated[
        generated["category"].eq("Random")
    ]

    summaries = []

    # --------------------------------------------------
    # Experiment A: Effect of graph size
    # --------------------------------------------------

    size_data = random_graphs[
        (random_graphs["p"] == 0.1)
        & (random_graphs["capacity_limit"] == 100)
    ]

    summaries.append(
        plot_experiment(
            size_data,
            "n",
            "Number of vertices",
            "Effect of random graph size",
            "01_graph_size.png"
        )
    )

    # --------------------------------------------------
    # Experiment B: Effect of graph density
    # --------------------------------------------------

    density_data = random_graphs[
        (random_graphs["n"] == 100)
        & (random_graphs["capacity_limit"] == 100)
    ]

    summaries.append(
        plot_experiment(
            density_data,
            "p",
            "Optional edge probability",
            "Effect of random graph density",
            "02_graph_density.png"
        )
    )

    # --------------------------------------------------
    # Experiment C: Effect of edge capacity
    # --------------------------------------------------

    capacity_data = random_graphs[
        (random_graphs["n"] == 100)
        & (random_graphs["p"] == 0.1)
    ]

    summaries.append(
        plot_experiment(
            capacity_data,
            "capacity_limit",
            "Maximum allowed edge capacity",
            "Effect of edge capacity",
            "03_edge_capacity.png",
            log_x=True
        )
    )

    # --------------------------------------------------
    # Experiment D: Mesh graph comparison
    # --------------------------------------------------

    mesh_data = generated[
        generated["category"].eq("Mesh")
    ]

    summaries.append(
        plot_experiment(
            mesh_data,
            "mesh_size",
            "Mesh dimensions",
            "Mesh graph comparison",
            "04_mesh_comparison.png",
            labels=["5x5", "10x10", "20x20"]
        )
    )

    # --------------------------------------------------
    # Experiment E: Bipartite graph comparison
    # --------------------------------------------------

    bipartite_data = generated[
        generated["category"].eq("Bipartite")
    ]

    summaries.append(
        plot_experiment(
            bipartite_data,
            "partition_size",
            "Bipartite partition sizes",
            "Bipartite graph comparison",
            "05_bipartite_comparison.png",
            labels=["10x10", "25x25", "50x50"]
        )
    )

    # --------------------------------------------------
    # Additional performance comparisons
    # --------------------------------------------------

    plot_speedup(generated)

    plot_distribution(raw)

    plot_preflow_seeds(generated)

    # --------------------------------------------------
    # Export grouped experiment statistics
    # --------------------------------------------------

    # Normalize the experimental parameter column so
    # all experiment summaries can be combined.
    for frame in summaries:

        frame.rename(
            columns={
                frame.columns[0]: "parameter_value"
            },
            inplace=True
        )

    experiment_summary = pd.concat(
        summaries,
        ignore_index=True
    )

    summary_filepath = (
        RESULTS / "experiment_summary.csv"
    )

    experiment_summary.to_csv(
        summary_filepath,
        index=False
    )

    print("=" * 70)
    print("VISUALIZATION SUMMARY")
    print("=" * 70)

    print("Figures generated: 8")

    print(
        f"Experiment summary rows: "
        f"{len(experiment_summary)}"
    )

    print(f"Figures saved to: {FIGURES}")

    print(
        f"Experiment summary saved to: "
        f"{summary_filepath}"
    )

    print("=" * 70)


if __name__ == "__main__":
    main()