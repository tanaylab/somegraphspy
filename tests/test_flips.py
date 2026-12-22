"""
The flips' fixture of SomeGraphs.js (see "The flips' fixture" in its usage page): each case flips the axes of its graph,
and expects the flipped graph, or an error.
"""

# pylint: disable=missing-function-docstring

import json
from pathlib import Path

import pytest

from .utilities import assert_graph_state
from .utilities import read_graph

# The cases of the fixture, one JSON file each.
CASE_PATHS = sorted((Path(__file__).parent / "fixtures" / "flips").glob("*.json"))


def test_flips_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_flips_fixture(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    graph = read_graph(case["inputs"]["graph"])
    if "expected" in case:
        assert_graph_state(graph.flip_axes(), case["expected"]["graph"], case["expected"]["graph"])
    else:
        assert case["error"] == "invalid"
        with pytest.raises(ValueError, match="which has no axes to flip"):
            graph.flip_axes()


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_flip_leaves_the_graph_and_flips_in_place_alike(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    if "expected" in case:
        graph_json = case["inputs"]["graph"]
        graph = read_graph(graph_json)
        flipped = graph.flip_axes()
        assert_graph_state(graph, graph_json, graph_json)
        assert graph.flip_axes_in_place() is graph
        assert graph.data == flipped.data
        assert graph.configuration == flipped.configuration


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_flip_twice_gives_back_the_graph(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    if "expected" in case:
        graph_json = case["inputs"]["graph"]
        assert_graph_state(read_graph(graph_json).flip_axes().flip_axes(), graph_json, graph_json)
