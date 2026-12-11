"""Generate input graphs for the network flow empirical study.
The generated graphs use the following format:
    source_vertex destination_vertex capacity

Random seeds are used to make graph generation reproducible.

Run from the project root:
    python src/generate_graphs.py
"""

import random
from pathlib import Path

#directory where generated graphs will be stored
OUTPUT_DIR = (
    Path(__file__).resolve().parent.parent
    / "generated_graphs"
)

def generate_random_graph(
    n, p, min_capacity, max_capacity, seed
):
    """Generate a directed random flow network.

    n: Total number of vertices, including s and t.
    p: Probability of generating an optional edge.
    min_capacity: Minimum edge capacity.
    max_capacity: Maximum allowed edge capacity.
    seed: Random seed for reproducibility.

    Returns a dictionary containing directed edges
    and their capacities.
    """

    if n < 2:
        raise ValueError("At least two vertices are required.")

    if not 0 <= p <= 1:
        raise ValueError("Probability must be between 0 and 1.")

    if not 1 <= min_capacity <= max_capacity:
        raise ValueError("Invalid capacity range.")

    #use independent random generators for topology and capacities
    #this preserves graph structure when only the capacity
    #range changes for fixed vertex count, probability, and seed
    #it allows capacity experiment to isolate capacity effects
    #without changing underlying network topology
    topology_rng = random.Random(seed)
    capacity_rng = random.Random(seed + 1)

    #create the source, intermediate vertices, and sink
    vertices = (
        ["s"]
        + [f"v{i}" for i in range(1, n - 1)]
        + ["t"]
    )

    edge_pairs = set()

    #guarantee at least one path from source to sink
    #this also ensures that every vertex appears in  file
    for i in range(len(vertices) - 1):
        u = vertices[i]
        v = vertices[i + 1]

        edge_pairs.add((u, v))

    #generate extra directed edges
    for u in vertices:
        for v in vertices:

            #exclude self loops
            if u == v:
                continue

            #exclude edges entering source or leaving sink
            if v == "s" or u == "t":
                continue

            #avoid duplicate edges
            if (u, v) in edge_pairs:
                continue

            #generate an edge with probability p
            if topology_rng.random() < p:
                edge_pairs.add((u, v))

    #assign capacities to generated edges
    edges = {}

    for u, v in sorted(edge_pairs):
        edges[(u, v)] = capacity_rng.randint(
            min_capacity, max_capacity
        )

    return edges


def save_graph(edges, filename, graph_type="Random"):
    """Save a graph as a directed edge-list text file.
    Args:
        edges: Dictionary mapping (u, v) pairs to capacities.
        filename: Name of the output text file.
        graph_type: Output subdirectory identifying the graph family.
    Returns:
        Path to the saved graph file.
    Each output line contains a starting vertex, destination
    vertex, and integer edge capacity.
    """
    directory = OUTPUT_DIR / graph_type
    directory.mkdir(parents=True, exist_ok=True)
    filepath = directory / filename

    with filepath.open("w", encoding="utf-8") as file:
        for (u, v), capacity in edges.items():
            file.write(f"{u} {v} {capacity}\n")

    return filepath

def generate_and_save_random_graph(
    n, p, min_capacity, max_capacity, seed
):
    """Generate, save, and display information about a random graph."""

    #generate directed flow network
    edges = generate_random_graph( n, p, min_capacity, max_capacity,seed )

    #construct  filename describing graph parameters
    filename = (
        f"random_n{n}_p{p}_"
        f"c{min_capacity}-{max_capacity}_"
        f"seed{seed}.txt"
    )

    #save  graph to output directory
    save_graph(edges, filename)

    #display generated graph information
    print(
        f"{filename}: "
        f"{n} vertices, {len(edges)} edges"
    )

def generate_mesh_graph(
    rows, cols, min_capacity, max_capacity, seed
):
    """Generate a directed rectangular mesh flow network.

    Each grid vertex connects to its right and bottom
    neighbors when those neighbors exist.

    A separate source connects to the left boundary.
    A separate sink receives edges from the right boundary.
    """

    if rows < 1 or cols < 1:
        raise ValueError("Invalid mesh dimensions.")

    if not 1 <= min_capacity <= max_capacity:
        raise ValueError("Invalid capacity range.")

    rng = random.Random(seed)

    edges = {}

    #generate internal mesh edges
    for row in range(rows):
        for col in range(cols):

            u = f"v{row}_{col}"

            #connect to right neighbor
            if col < cols - 1:

                v = f"v{row}_{col + 1}"
                edges[(u, v)] = rng.randint(min_capacity, max_capacity)

            #connect to bottom neighbor
            if row < rows - 1:

                v = f"v{row + 1}_{col}"
                edges[(u, v)] = rng.randint(min_capacity, max_capacity)

    #connect source to every left boundary vertex
    for row in range(rows):

        v = f"v{row}_0"
        edges[("s", v)] = rng.randint(min_capacity, max_capacity)

    #connect every right boundary vertex to sink
    for row in range(rows):

        u = f"v{row}_{cols - 1}"
        edges[(u, "t")] = rng.randint(min_capacity, max_capacity)

    return edges    

def generate_mesh_experiment():
    """Generate mesh graphs with varying grid dimensions."""

    dimensions = [(5, 5), (10, 10), (20, 20)]
    seeds = [42, 43, 44]
    min_capacity = 1
    max_capacity = 100

    print("\nExperiment D: Mesh graphs")
    print("-" * 70)

    count = 0

    for seed in seeds:
        for rows, cols in dimensions:

            edges = generate_mesh_graph(rows,cols,min_capacity,max_capacity,seed)

            filename = (
                f"mesh_{rows}x{cols}_"
                f"c{min_capacity}-{max_capacity}_"
                f"seed{seed}.txt"
            )

            save_graph(edges, filename, "Mesh")

            #include separate source and sink
            n = rows * cols + 2

            print(
                f"{filename}: "
                f"{n} vertices, {len(edges)} edges"
            )

            count += 1

    return count

def generate_bipartite_graph(
    left_size, right_size, p,
    min_capacity, max_capacity, seed
):
    """Generate a directed bipartite flow network.

    The source connects to all left partition vertices.
    Left vertices connect to right vertices with
    probability p.
    All right partition vertices connect to the sink.
    """

    if left_size < 1 or right_size < 1:
        raise ValueError("Invalid partition sizes.")

    if not 0 <= p <= 1:
        raise ValueError("Probability must be between 0 and 1.")

    if not 1 <= min_capacity <= max_capacity:
        raise ValueError("Invalid capacity range.")

    #separate topology and capacity random generators
    topology_rng = random.Random(seed)
    capacity_rng = random.Random(seed + 1)

    #create two disjoint vertex partitions
    left_vertices = [
        f"L{i}" for i in range(1, left_size + 1)
    ]

    right_vertices = [
        f"R{i}" for i in range(1, right_size + 1)
    ]

    edge_pairs = set()

    #connect source to every left vertex
    for u in left_vertices:
        edge_pairs.add(("s", u))

    #connect every right vertex to sink
    for v in right_vertices:
        edge_pairs.add((v, "t"))

    #guarantee at least one source to sink path
    edge_pairs.add(
        (left_vertices[0], right_vertices[0])
    )

    #generate edges between two partitions
    for u in left_vertices:
        for v in right_vertices:

            if (u, v) in edge_pairs:
                continue

            if topology_rng.random() < p:
                edge_pairs.add((u, v))

    #assign capacities to all directed edges
    edges = {}

    for u, v in sorted(edge_pairs):
        edges[(u, v)] = capacity_rng.randint(
            min_capacity, max_capacity
        )

    return edges

def generate_bipartite_experiment():
    """Generate bipartite graphs with varying partition sizes."""

    partitions = [(10, 10), (25, 25), (50, 50)]
    seeds = [42, 43, 44]

    p = 0.25
    min_capacity = 1
    max_capacity = 100

    print("\nExperiment E: Bipartite graphs")
    print("-" * 70)

    count = 0

    for seed in seeds:
        for left_size, right_size in partitions:

            edges = generate_bipartite_graph(
                left_size,
                right_size,
                p,
                min_capacity,
                max_capacity,
                seed
            )

            filename = (
                f"bipartite_L{left_size}_R{right_size}_"
                f"p{p}_c{min_capacity}-{max_capacity}_"
                f"seed{seed}.txt"
            )

            save_graph(edges, filename, "Bipartite")

            #include both partitions, source, and sink
            n = left_size + right_size + 2

            print(
                f"{filename}: "
                f"{n} vertices, {len(edges)} edges"
            )

            count += 1

    return count

def main():
    """Generate input graphs for five controlled experiments.

    Experiments:
        A. Vary the number of vertices.
        B. Vary the optional edge probability.
        C. Vary the maximum allowed edge capacity.
        D. Vary mesh dimensions.
        E. Vary bipartite partition sizes.

    Generates 48 distinct graph files using the configured
    parameters and random seeds.
    """

    #experimental parameters
    sizes = [10, 50, 100, 250]
    densities = [0.05, 0.10, 0.25, 0.50]
    capacities = [10, 100, 1000, 10000]
    seeds = [42, 43, 44]

    #default parameters used when variable is held constant
    default_n = 100
    default_p = 0.10
    min_capacity = 1
    default_max_capacity = 100

    #track generated configurations to avoid duplicate graphs
    generated = set()

    # Experiment A: Vary the number of vertices

    print("\nExperiment A: Varying graph size")
    print("-" * 70)

    for seed in seeds:
        for n in sizes:

            configuration = (
                n,
                default_p,
                min_capacity,
                default_max_capacity,
                seed
            )

            if configuration not in generated:

                generate_and_save_random_graph(
                    *configuration
                )

                generated.add(configuration)

    # Experiment B: Vary the edge probability

    print("\nExperiment B: Varying graph density")
    print("-" * 70)

    for seed in seeds:
        for p in densities:

            configuration = (
                default_n,
                p,
                min_capacity,
                default_max_capacity,
                seed
            )

            if configuration not in generated:

                generate_and_save_random_graph(
                    *configuration
                )

                generated.add(configuration)

    # Experiment C: Vary the maximum edge capacity

    print("\nExperiment C: Varying edge capacities")
    print("-" * 70)

    for seed in seeds:
        for max_capacity in capacities:

            configuration = (
                default_n,
                default_p,
                min_capacity,
                max_capacity,
                seed
            )

            if configuration not in generated:

                generate_and_save_random_graph(
                    *configuration
                )

                generated.add(configuration)

       # Experiment D: Generate mesh graphs
    mesh_count = generate_mesh_experiment()

    # Experiment E: Generate bipartite graphs
    bipartite_count = generate_bipartite_experiment()

    #calculate total number of generated graphs
    total_count = (
        len(generated)
        + mesh_count
        + bipartite_count
    )

    #display overall generation summary
    print("\n" + "-" * 70)
    print("Graph generation completed.")
    print(f"Random graphs generated: {len(generated)}")
    print(f"Mesh graphs generated: {mesh_count}")
    print(f"Bipartite graphs generated: {bipartite_count}")
    print(f"Total graphs generated: {total_count}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()