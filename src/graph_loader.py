"""Load flow-network graph files into Python.

Graph files use the course's 3-column format, one directed edge per line:

    from_vertex  to_vertex  capacity

The source vertex is named "s" and the sink is named "t".
Fields may be separated by spaces or tabs.

Lines that are not edges are skipped instead of stopping the program:
blank lines, comment lines starting with "#", lines that do not have
exactly three fields, and lines whose capacity is not a number. This
lets the loader read graph files that carry a short header or notes,
and it means a stray text file in a graph folder does not crash a run.
"""


def load_graph(path):
    """Read a graph file where each line is 'from to capacity'.

    Args:
        path: path to the graph .txt file.

    Returns:
        A dict of dicts: graph[u][v] = capacity of edge u -> v.
        Every vertex appears as a key, even if it has no outgoing edges.
        If the same edge appears more than once, its capacities are added.
        A file with no valid edge lines returns an empty dict.
    """
    graph = {}
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) != 3 or parts[0].startswith("#"):
                continue
            u, v, c = parts
            try:
                capacity = int(float(c))
            except ValueError:
                continue  # not an edge line, e.g. "Input parameters format:"
            graph.setdefault(u, {})
            graph.setdefault(v, {})
            graph[u][v] = graph[u].get(v, 0) + capacity
    return graph


def count_edges(graph):
    """Return the number of directed edges in a graph from load_graph."""
    return sum(len(neighbors) for neighbors in graph.values())
