"""Tests for the all-algorithms runner (src/maxflow.py) and the graph loader.

Run from the project root with:
    python3 -m pytest tests -v
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from graph_loader import count_edges, load_graph   # noqa: E402
import maxflow                                     # noqa: E402


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text)
    return path


def test_loader_skips_lines_that_are_not_edges(tmp_path):
    path = write(tmp_path, "g.txt",
                 "# a comment\n"
                 "Input parameters format:\n"
                 "\n"
                 "s a 5\n"
                 "a t 3\n"
                 "not an edge line here\n"
                 "s t 2\n")
    graph = load_graph(path)
    assert graph == {"s": {"a": 5, "t": 2}, "a": {"t": 3}, "t": {}}
    assert count_edges(graph) == 3


def test_loader_adds_duplicate_edges(tmp_path):
    graph = load_graph(write(tmp_path, "g.txt", "s t 2\ns t 3\n"))
    assert graph["s"]["t"] == 5


def test_text_file_without_edges_is_skipped(tmp_path):
    result = maxflow.run_graph(write(tmp_path, "readme.txt", "Random graph\n"), "s", "t", 1)
    assert result["skipped"] == "no edges found"


def test_graph_without_sink_is_skipped(tmp_path):
    result = maxflow.run_graph(write(tmp_path, "g.txt", "s a 4\n"), "s", "t", 1)
    assert result["skipped"]


def test_all_three_algorithms_agree_on_small_graph(tmp_path):
    # Two disjoint paths of capacity 3 and 4, plus a cross edge: max flow 7.
    path = write(tmp_path, "g.txt", "s a 3\ns b 4\na t 3\nb t 4\na b 10\n")
    result = maxflow.run_graph(path, "s", "t", 2)
    assert result["agree"]
    assert set(result["flows"].values()) == {7}
    assert result["vertices"] == 4 and result["edges"] == 5


def test_default_run_uses_the_nine_sample_graphs():
    paths = maxflow.collect_paths([])
    assert len(paths) == 9
    assert all(p.is_file() for p in paths)


def test_main_on_samples_returns_success(capsys):
    assert maxflow.main([]) == 0
    out = capsys.readouterr().out
    assert "agree on 9/9" in out
