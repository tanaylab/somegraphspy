"""
The puts' and copies' fixture of SomeGraphs.js (see "The puts' and copies' fixture" in its usage page): each case
calls a function on its graph, and expects the graph's data (and configuration) after it. The cases of the functions
which ``somegraphspy`` does run here.
"""

# pylint: disable=missing-function-docstring

import json
from pathlib import Path
from typing import Any
from typing import Sequence

import pytest

from .utilities import assert_graph_state
from .utilities import read_graph

# The functions of the cases which run here.
FUNCTIONS = {"clone_sharing_data"}

# The cases of the fixture which run here, one JSON file each.
CASE_PATHS = [
    path
    for path in sorted((Path(__file__).parent / "fixtures" / "puts_and_copies").glob("*.json"))
    if json.loads(path.read_text(encoding="utf-8"))["inputs"]["function"] in FUNCTIONS
]


# The value at a path of field names from a value.
def _value_at(value: Any, path: Sequence[str]) -> Any:
    for name in path:
        value = getattr(value, name)
    return value


def test_puts_and_copies_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_clone_sharing_data_fixture(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    inputs = case["inputs"]
    graph = read_graph(inputs["graph"])
    clone = graph.clone_sharing_data()
    field = inputs["clone_changes"]["field"]
    setattr(_value_at(clone, field["path"][:-1]), field["path"][-1], field["value"])
    entry = inputs["clone_changes"]["entry"]
    _value_at(clone, entry["path"])[entry["index"]] = entry["value"]
    assert_graph_state(graph, case["expected"], inputs["graph"])
    assert_graph_state(clone, case["expected"]["clone"], inputs["graph"])
