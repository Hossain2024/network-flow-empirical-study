"""Load flow-network graph files into Python.

Graph files use the course's 3-column format, one directed edge per line:

    from_vertex  to_vertex  capacity

The source vertex is named "s" and the sink is named "t".
Fields may be separated by spaces or tabs.
"""


def load_graph(path):
    """Read a graph file where each line is 'from to capacity'.

    Args:
        path: path to the graph .txt file.

    Returns:
        A dict of dicts: graph[u][v] = capacity of edge u -> v.
        Every vertex appears as a key, even if it has no outgoing edges.
        If the same edge appears more than once, its capacities are added.
    """
    graph = {}
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) == 3:
                u, v, c = parts
                graph.setdefault(u, {})
                graph.setdefault(v, {})
                graph[u][v] = graph[u].get(v, 0) + int(float(c))
    return graph
