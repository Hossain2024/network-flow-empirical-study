# network-flow-empirical-study
Empirical comparison of Ford–Fulkerson, Scaling Ford–Fulkerson, and Preflow-Push max-flow algorithms on random, mesh, and bipartite graphs, measuring how graph size, density, and edge capacity affect runtime

## How to run

Requires Python 3 (tested with Python 3.13). The algorithms, `maxflow.py` and `benchmark.py` use only the standard library; `plot_results.py` also needs `pandas`, `numpy` and `matplotlib`, and the tests need `pytest`:

```
pip install pandas numpy matplotlib pytest
```

Run every command from the project root.

**Max flow from all three algorithms on any graph:**

```
python src/maxflow.py                          # the 9 supplied sample graphs
python src/maxflow.py path/to/graph.txt        # one graph file
python src/maxflow.py graph1.txt some_folder/  # several files and/or folders
python src/maxflow.py some_folder/ --repeat 5  # median time over 5 runs
```

For each graph this prints the max flow found by Ford-Fulkerson, Scaling Ford-Fulkerson and Preflow-Push, the time each took, and whether the three values agree. Folders are searched for `.txt` files; files with no edges (such as a readme) are listed as skipped.

Graph files have one directed edge per line, `from to capacity`, with the source named `s` and the sink named `t`.

**One algorithm at a time:**

```
python src/ford_fulkerson.py path/to/graph.txt
python src/scaling_ford_fulkerson.py path/to/graph.txt
python src/preflow_push.py path/to/graph.txt
```

**Full benchmark and plots:**

```
python src/generate_graphs.py   # writes the experiment graphs to generated_graphs/
python src/benchmark.py         # 30 timed runs per algorithm per graph -> results/*.csv
python src/plot_results.py      # charts -> results/figures/
```

**Tests:**

```
python -m pytest tests
```
