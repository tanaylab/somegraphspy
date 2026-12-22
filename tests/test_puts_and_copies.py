"""
The puts' and copies' fixture of SomeGraphs.js (see "The puts' and copies' fixture" in its usage page): each case
calls a function on its graph, and expects the graph's data (and configuration) after it. The cases of the functions
which ``somegraphspy`` does run here.
"""

# pylint: disable=missing-function-docstring

import json
from pathlib import Path
from typing import Any
from typing import Mapping
from typing import Sequence

import pytest

import somegraphspy.somegraphs_schema as schema
from somegraphspy.somegraphs_schema import SCHEMA_VERSION
from somegraphspy.somegraphs_schema import Graph
from somegraphspy.somegraphs_schema import SchemaStruct
from somegraphspy.somegraphs_schema import from_wire

# The functions of the cases which run here.
FUNCTIONS = {"clone_sharing_data"}

# The cases of the fixture which run here, one JSON file each.
CASE_PATHS = [
    path
    for path in sorted((Path(__file__).parent / "fixtures" / "puts_and_copies").glob("*.json"))
    if json.loads(path.read_text(encoding="utf-8"))["inputs"]["function"] in FUNCTIONS
]


# A value of a type of the schema, from the value of a wire message whose arrays are inline.
def _read_wire(type_name: str, value: Any) -> SchemaStruct:
    message = json.dumps({"version": SCHEMA_VERSION, "buffers": [], "value": value})
    return from_wire(getattr(schema, type_name), message, name=type_name)


# The graph of a case. Without a configuration, the graph has the default configuration.
def _read_graph(graph_json: Mapping[str, Any]) -> Graph:
    kind = graph_json["kind"]
    graph = getattr(schema, kind)()
    graph.data = _read_wire(f"{kind}Data", graph_json["data"])
    if "configuration" in graph_json:
        graph.configuration = _read_wire(f"{kind}Configuration", graph_json["configuration"])
    return graph


# The value at a path of field names from a value.
def _value_at(value: Any, path: Sequence[str]) -> Any:
    for name in path:
        value = getattr(value, name)
    return value


# Check the data of a graph after a case, and its configuration if the case gives one.
def _check_graph_state(graph: Graph, expected: Mapping[str, Any], graph_json: Mapping[str, Any]) -> None:
    assert graph.data == _read_wire(f"{graph_json['kind']}Data", expected["data"])
    if "configuration" in graph_json:
        assert graph.configuration == _read_wire(f"{graph_json['kind']}Configuration", expected["configuration"])


def test_puts_and_copies_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_clone_sharing_data_fixture(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    inputs = case["inputs"]
    graph = _read_graph(inputs["graph"])
    clone = graph.clone_sharing_data()
    field = inputs["clone_changes"]["field"]
    setattr(_value_at(clone, field["path"][:-1]), field["path"][-1], field["value"])
    entry = inputs["clone_changes"]["entry"]
    _value_at(clone, entry["path"])[entry["index"]] = entry["value"]
    _check_graph_state(graph, case["expected"], inputs["graph"])
    _check_graph_state(clone, case["expected"]["clone"], inputs["graph"])
