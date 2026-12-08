# ## Preflow-Push (James Godwin)

### Test environment
- OS: macOS 27.0.1 (build 26A434), MacBook Air
- Python: 3.13.3 (standard library only; no third-party packages)
- Java: OpenJDK 17.0.7 (Temurin), used only to run the course graph generators

### How to run
From the project folder:

    python3 src/preflow_push.py <graph_file>

Example:

    python3 src/preflow_push.py "graphGenerationCode 2/Mesh/smallMesh.txt"

The program prints `Preflow-Push max flow: <value>  (<time> ms)`. The source
and sink are fixed as `s` and `t`.

To generate a new mesh graph (rows, columns, max capacity, output file):

    cd "graphGenerationCode 2/Mesh"
    javac MeshGenerator.java
    java MeshGenerator 40 40 100 mesh40.txt

### Input format
One directed edge per line: tail head capacity, separated by spaces or tabs.
The source is s and the sink is t. Vertex names may be numbers, mesh
coordinates such as (2,5), or labels such as v12, l4, r7.

### Code structure
| Routine | Description |
|---|---|
| build_residual_graph | Copies the capacity graph and adds a zero-capacity reverse edge for every edge, giving the residual graph for the zero flow. |
| preflow_push | Runs FIFO preflow-push: saturates the edges out of `s`, then pushes and relabels active vertices until none have excess, and returns the flow value at `t` (and optionally the residual graph). |
| enqueue (inner helper of preflow_push) | Adds a vertex to the FIFO queue if it has excess, is not `s` or `t`, and is not already queued. |
| main | Reads the graph file named on the command line, times the algorithm (excluding file loading) and prints the max flow. |
| load_graph (`src/graph_loader.py`, shared) | Reads a `from to capacity` file into `graph[u][v] = capacity`, adding capacities of repeated edges. |

### Output on the test files
| Graph file | Type | Max flow | Expected | Time (ms) |
|---|---|---|---|---|
| smallMesh.txt | Mesh | 6 | 6 | 0.05 |
| mediumMesh.txt | Mesh | 39 | 39 | 26.95 |
| mesh40.txt (40x40, cap 1–100) | Mesh | 1263 | 1263 | 2349.08 |
| 20v-3out-4min-355max.txt | Fixed degree | 368 | 368 | 1.07 |
| 100v-5out-25min-200max.txt | Fixed degree | 517 | 517 | 38.97 |
| g1.txt | Bipartite | 150 | 150 | 0.26 |
| g2.txt | Bipartite | 898 | 898 | 23.79 |
| output.txt | Bipartite | 18471 | 18471 | 49.12 |
| n10-m10-cmin5-cmax10-f30.txt | Random | 25 | 25* | 0.06 |
| n100-m100-cmin10-cmax20-f949.txt | Random | 949 | 949 | 140.37 |

*The filename says 30, but the edges leaving s only add up to 29, so 30
is impossible. The correct maximum flow is 25.

### Implementation note
An earlier version scanned every vertex after each discharge to find new
active vertices. On the 40x40 mesh that took 172 seconds. Adding a vertex
to the queue at the moment it receives excess brought the time down to
about 2 seconds, with the same answers.

Tests: `tests/test_preflow_push.py` checks expected values, flow validity,
max-flow min-cut and agreement with Ford-Fulkerson (34 tests).

### Screenshot: screenshots/preflow_push_all_graphs.png
This screenshot shows one run of the full check on macOS 27.0.1 with Python 3.13.3.

- The first line, `93 passed`, is the complete test suite: 59 tests for
  Ford-Fulkerson and scaling Ford-Fulkerson, plus 34 for preflow-push. The
  preflow-push tests check the known max flow values, that the final flow obeys
  capacity and conservation constraints, that the flow equals the capacity of
  the minimum cut (so it is maximum), and that it agrees with Ford-Fulkerson.
- Each `==` line names an input graph, and the line under it shows the max
  flow preflow-push found and its running time in milliseconds, excluding file
  loading.
- All ten max flows match the expected values: g1 150, g2 898, output.txt 18471,
  100v-5out 517, 20v-3out 368, mediumMesh 39, mesh40 1263, smallMesh 6,
  n10 25 and n100 949.
- The n10 file's name says the flow is 30, but the edges leaving s cannot carry
  more than 25, so 25 is correct.
- The 40x40 mesh (mesh40.txt, 1,600 internal vertices) takes about 2.2 seconds,
  far longer than the other graphs. Mesh graphs have long paths and many
  vertices at equal height, so preflow-push spends many push and relabel steps
  moving excess back and forth before it settles.