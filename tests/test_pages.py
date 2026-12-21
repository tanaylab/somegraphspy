"""
The page fixture of SomeGraphs.js (see "The page fixture" in its usage page): the page writer writes each case's
expected page from its inputs.
"""

# pylint: disable=missing-function-docstring

import base64
import json
from pathlib import Path
from typing import Any
from typing import Mapping

import pytest

from somegraphspy.pages import graph_placement_message
from somegraphspy.pages import page_html
from somegraphspy.pages import page_message
from somegraphspy.somegraphs_schema import Graph
from somegraphspy.somegraphs_schema import HeatmapGraph
from somegraphspy.somegraphs_schema import HeatmapGraphPlacement
from somegraphspy.somegraphs_schema import from_wire

# The cases of the page fixture, one JSON file each.
CASE_PATHS = sorted((Path(__file__).parent / "fixtures" / "pages").glob("*.json"))


def _buffers(wire: Mapping[str, Any]) -> list[bytes]:
    return [base64.b64decode(buffer) for buffer in wire["buffers"]]


def _graph(inputs: Mapping[str, Any]) -> Graph:
    return from_wire(Graph, json.loads(inputs["graph"]["json"]), _buffers(inputs["graph"]), name="graph")


def _page(inputs: Mapping[str, Any]) -> str:
    placement = inputs["placement"]
    return page_html(
        inputs["template"],
        _graph(inputs),
        page_message(inputs["graph"]["json"], _buffers(inputs["graph"])),
        placement_message=None if placement is None else page_message(placement["json"], _buffers(placement)),
        title=inputs["title"],
        base_path=inputs["base_path"],
        plotly=inputs["plotly"],
        bundle=inputs["bundle"],
        pdf=inputs["pdf"],
        subset=inputs["subset"],
        fonts_bytes={url: base64.b64decode(text) for url, text in inputs["fonts"].items()},
    )


def test_page_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_page_fixture(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    if "expected" in case:
        assert _page(case["inputs"]) == case["expected"]
    else:
        assert case["error"] is True
        with pytest.raises(Exception):
            _page(case["inputs"])


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_graph_placement_message(path: Path) -> None:
    inputs = json.loads(path.read_text(encoding="utf-8"))["inputs"]
    graph = _graph(inputs)
    placement_message = graph_placement_message(graph, page_message(inputs["graph"]["json"], _buffers(inputs["graph"])))
    placement = inputs["placement"]
    if placement is None:
        assert placement_message is None
    else:
        assert placement_message == page_message(placement["json"], _buffers(placement))


# The cases of a heatmap graph, which have a placement.
HEATMAP_CASE_PATHS = [
    path for path in CASE_PATHS if json.loads(path.read_text(encoding="utf-8"))["inputs"]["placement"]
]


@pytest.mark.parametrize("path", HEATMAP_CASE_PATHS, ids=lambda path: path.stem)
def test_side_placement_through_the_driver(path: Path) -> None:
    inputs = json.loads(path.read_text(encoding="utf-8"))["inputs"]
    graph = _graph(inputs)
    assert isinstance(graph, HeatmapGraph)
    placement = inputs["placement"]
    expected = from_wire(HeatmapGraphPlacement, json.loads(placement["json"]), _buffers(placement), name="placement")
    assert graph.rows_side().placement() == expected.rows
    assert graph.columns_side().placement() == expected.columns


def test_partial_standalone_page_is_an_error() -> None:
    case = json.loads(CASE_PATHS[0].read_text(encoding="utf-8"))
    inputs = dict(case["inputs"], plotly="plotly", bundle=None, pdf=None)
    with pytest.raises(ValueError, match="a standalone page needs"):
        _page(inputs)
