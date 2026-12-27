"""
The puts' and copies' fixture of SomeGraphs.js (see "The puts' and copies' fixture" in its usage page): each case
calls a function on its sinks in its graph, and expects the graph's data (and configuration) after it, or what a get
returns. The cases of the functions which ``somegraphspy`` does run here.
"""

# pylint: disable=missing-function-docstring,duplicate-code

import json
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Sequence
from typing import TypeVar

import numpy.typing as npt
import pytest

from somegraphspy.somegraphs_schema import ArrangementData
from somegraphspy.somegraphs_schema import Graph
from somegraphspy.somegraphs_schema import HeatmapSide
from somegraphspy.somegraphs_schema import MatrixEntitiesData
from somegraphspy.somegraphs_schema import PartFields
from somegraphspy.somegraphs_schema import SchemaStruct
from somegraphspy.somegraphs_schema import SidePlacement
from somegraphspy.somegraphs_schema import Tree
from somegraphspy.somegraphs_schema import VectorEntitiesData
from somegraphspy.somegraphs_schema import copy_annotations
from somegraphspy.somegraphs_schema import copy_arrangement
from somegraphspy.somegraphs_schema import copy_configuration
from somegraphspy.somegraphs_schema import copy_entities
from somegraphspy.somegraphs_schema import copy_side
from somegraphspy.somegraphs_schema import get_matrix_names_data
from somegraphspy.somegraphs_schema import get_vector_names_data
from somegraphspy.somegraphs_schema import put_arrangement_data
from somegraphspy.somegraphs_schema import put_entities_data
from somegraphspy.somegraphs_schema import put_matrix_data
from somegraphspy.somegraphs_schema import put_matrix_names_data
from somegraphspy.somegraphs_schema import put_placement
from somegraphspy.somegraphs_schema import put_vector_data
from somegraphspy.somegraphs_schema import put_vector_mask_data
from somegraphspy.somegraphs_schema import put_vector_names_data
from somegraphspy.somegraphs_schema import put_vector_order_data
from somegraphspy.somegraphs_schema import put_vector_tree_data
from somegraphspy.somegraphs_schema import to_wire
from somegraphspy.somegraphs_schema import visit_graph_parts

from .utilities import ERROR_OF_KIND
from .utilities import assert_graph_state
from .utilities import read_graph
from .utilities import read_wire

# A struct of the schema, which a value of a wire message is read as.
Struct = TypeVar("Struct", bound=SchemaStruct)

# The folder of the fixture sets.
FIXTURES = Path(__file__).parent / "fixtures"

# The functions of the cases which run here.
FUNCTIONS = {
    "add_hovers",
    "clone_sharing_data",
    "copy_annotations",
    "copy_arrangement",
    "copy_configuration",
    "copy_entities",
    "copy_side",
    "get_matrix_names_data",
    "get_vector_names_data",
    "put_arrangement_data",
    "put_entities_data",
    "put_matrix_data",
    "put_matrix_names_data",
    "put_placement",
    "put_vector_data",
    "put_vector_mask_data",
    "put_vector_names_data",
    "put_vector_order_data",
    "put_vector_tree_data",
    "visit_graph_parts",
}

# The cases of the fixture which run here, one JSON file each.
CASE_PATHS = [
    path
    for path in sorted((FIXTURES / "puts_and_copies").glob("*.json"))
    if json.loads(path.read_text(encoding="utf-8"))["inputs"]["function"] in FUNCTIONS
]

# The views of each kind of graph, by their names, which name the sinks of the cases.
VIEWS = json.loads((FIXTURES / "somegraphs.views.json").read_text(encoding="utf-8"))["views"]


def test_puts_and_copies_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_puts_and_copies_fixture(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    inputs = case["inputs"]
    graph = read_graph(inputs["graph"])
    if "error" in case:
        with pytest.raises(ERROR_OF_KIND[case["error"]]):
            _case_result(graph, inputs)
        return
    result = _case_result(graph, inputs)
    if result is None:
        assert_graph_state(graph, case["expected"], inputs["graph"])
    elif isinstance(result, Graph):
        assert_graph_state(graph, case["expected"], inputs["graph"])
        assert_graph_state(result, case["expected"]["clone"], inputs["graph"])
    else:
        assert result == case["expected"]


# Run a case: call its function on its sinks in the ``graph``, with its arguments. Return what a get returns, or the
# clone of ``clone_sharing_data`` after its changes, or ``None`` for a put or a copy.
def _case_result(graph: Graph, inputs: Mapping[str, Any]) -> Mapping[str, Any] | Graph | None:
    function = inputs["function"]
    if function == "clone_sharing_data":
        return _changed_clone(graph, inputs["clone_changes"])
    if function == "visit_graph_parts":
        kinds: list[str] = []
        target = graph if inputs["sinks"] == [] else _resolved_sinks(graph, inputs["sinks"])
        visit_graph_parts(
            lambda part: kinds.append(type(part).__name__) if isinstance(part, SchemaStruct) else None, target
        )
        return {"kinds": sorted(kinds)}
    sinks = _resolved_sinks(graph, inputs["sinks"])
    if function == "get_vector_names_data":
        return {"names": _listed(get_vector_names_data(sinks))}
    if function == "get_matrix_names_data":
        name_per_row, name_per_column = get_matrix_names_data(sinks)
        return {"name_per_row": _listed(name_per_row), "name_per_column": _listed(name_per_column)}
    copy_runner = _COPY_RUNNERS.get(function)
    if copy_runner is not None:
        copy_runner(sinks, _copy_source(graph, inputs), inputs["arguments"])
        return None
    runner = _PUT_RUNNERS.get(function)
    if runner is None:
        raise AssertionError(f"no runner of the function {function}")
    runner(sinks, inputs["arguments"])
    return None


# Add the hovers of a case to its one sink, the entities whose method ``add_hovers`` is.
def _add_hovers(sinks: Any, given: Mapping[str, Any]) -> None:
    assert isinstance(sinks, VectorEntitiesData | MatrixEntitiesData)
    sinks.add_hovers(given["hovers"], title=given.get("title"))


# The side which a copy case copies from: the sink which its ``source`` argument names, in its ``source_graph`` if it
# has one, or else in the ``graph`` of the case.
def _copy_source(graph: Graph, inputs: Mapping[str, Any]) -> Any:
    source_graph = graph if "source_graph" not in inputs else read_graph(inputs["source_graph"])
    return _resolved_sink(source_graph, inputs["arguments"]["source"])


# The keyword arguments of a data put, from the arguments of a case. A hover format is a wire value.
def _data_options(given: Mapping[str, Any]) -> dict[str, Any]:
    options = {name: given[name] for name in ("title", "hover_title", "is_hovered") if name in given}
    if given.get("hover_format") is not None:
        options["hover_format"] = read_wire("HoverFormat", given["hover_format"])
    return options


# A tree (or ``None``), from its value in a wire message whose arrays are inline. A tree isn't a type of the schema. It
# is only a field of one, so it is read as the ``hclust`` of an arrangement.
def _read_tree(value: Any) -> Tree | None:
    empty_arrangement = json.loads(to_wire(ArrangementData())[0])["value"]
    return _read_struct(ArrangementData, {**empty_arrangement, "hclust": value}).hclust


# A value of a struct of the schema, from its value in a wire message whose arrays are inline.
def _read_struct(struct_type: type[Struct], value: Any) -> Struct:
    struct = read_wire(struct_type.__name__, value)
    assert isinstance(struct, struct_type)
    return struct


# Names as a list, as a case expects them.
def _listed(names: npt.NDArray[Any] | None) -> list[str] | None:
    return None if names is None else list(names)


# The clone of the ``graph`` which shares its data, after the ``clone_changes`` of a case: a field set, and an entry of
# a data vector changed in place.
def _changed_clone(graph: Graph, clone_changes: Mapping[str, Any]) -> Graph:
    clone = graph.clone_sharing_data()
    field = clone_changes["field"]
    setattr(_value_at(clone, field["path"][:-1]), field["path"][-1], field["value"])
    entry = clone_changes["entry"]
    _value_at(clone, entry["path"])[entry["index"]] = entry["value"]
    return clone


# The value at a path of field names from a value.
def _value_at(value: Any, path: Sequence[str]) -> Any:
    for name in path:
        value = getattr(value, name)
    return value


# The sinks of a case, from their names: a list of names gives a list of sinks.
def _resolved_sinks(graph: Graph, names: Mapping[str, Any] | Sequence[Mapping[str, Any]]) -> Any:
    if isinstance(names, list):
        return [_resolved_sink(graph, name) for name in names]
    assert isinstance(names, Mapping)
    return _resolved_sink(graph, names)


# A sink of a graph, from its name: its view, then the part at its index, its role, its half and its leaf.
def _resolved_sink(graph: Graph, name: Mapping[str, Any]) -> Any:
    method = getattr(graph, _view_method_name(name["view"], VIEWS[type(graph).__name__][name["view"]]))
    sink = method() if "index" not in name else method(index=name["index"])
    if "role" in name:
        sink = getattr(sink, name["role"])
    if "half" in name:
        sink = getattr(sink, name["half"])
    if "leaf" in name:
        sink = _leaf_of(sink, name["leaf"])
    return sink


# A leaf of a sink: of its data half if it is a view, of its data if it is a side, or its own.
def _leaf_of(sink: Any, leaf: str) -> Any:
    if isinstance(sink, HeatmapSide):
        return getattr(sink.data(), leaf)
    if not isinstance(sink, PartFields) and hasattr(sink, "configuration"):
        return getattr(sink.data, leaf)
    return getattr(sink, leaf)


# The method of a graph which returns a view. These are the names which ``view_method_names`` (in somegraphsts'
# ``scripts/generator/load_views.ts``) gives.
def _view_method_name(view_name: str, view: Mapping[str, Any]) -> str:
    kind = view["view"]
    if kind == "parts":
        return f"{view['part']}_part_fields"
    if kind in ("arrangement", "side"):
        return view_name
    return view_name + _VIEW_METHOD_SUFFIXES[kind]


# The suffix of the method which returns a view of each kind, after the view's name.
_VIEW_METHOD_SUFFIXES = {
    "axis": "_vector_fields",
    "colors": "_vector_fields",
    "sizes": "_vector_fields",
    "entities": "_entities",
    "vector_data": "_vector_data_fields",
    "matrix": "_matrix_fields",
    "annotations": "_colors_vector_fields",
}

# The runner of each put, by its function: it calls the put on the sinks of a case, with the case's arguments.
_PUT_RUNNERS: dict[str, Callable[[Any, Mapping[str, Any]], None]] = {
    "put_vector_data": lambda sinks, given: put_vector_data(sinks, given["value_per_entry"], **_data_options(given)),
    "put_vector_names_data": lambda sinks, given: put_vector_names_data(sinks, given["name_per_entry"]),
    "put_vector_mask_data": lambda sinks, given: put_vector_mask_data(sinks, given["is_shown_per_entry"]),
    "put_vector_order_data": lambda sinks, given: put_vector_order_data(sinks, given["order"]),
    "put_vector_tree_data": lambda sinks, given: put_vector_tree_data(sinks, _read_tree(given["hclust"])),
    "put_matrix_data": lambda sinks, given: put_matrix_data(
        sinks, given["value_per_row_per_column"], **_data_options(given)
    ),
    "put_matrix_names_data": lambda sinks, given: put_matrix_names_data(
        sinks, name_per_row=given["name_per_row"], name_per_column=given["name_per_column"]
    ),
    "add_hovers": _add_hovers,
    "put_entities_data": lambda sinks, given: put_entities_data(
        sinks, _read_struct(VectorEntitiesData, given["source"])
    ),
    "put_arrangement_data": lambda sinks, given: put_arrangement_data(
        sinks, _read_struct(ArrangementData, given["source"])
    ),
    "put_placement": lambda sinks, given: put_placement(sinks, _read_struct(SidePlacement, given["placement"])),
}

# The runner of each copy, by its function: it calls the copy into the sinks of a case, from its source side, with the
# case's arguments.
_COPY_RUNNERS: dict[str, Callable[[Any, Any, Mapping[str, Any]], None]] = {
    "copy_entities": lambda destination, source, _given: copy_entities(destination=destination, source=source),
    "copy_arrangement": lambda destination, source, _given: copy_arrangement(destination=destination, source=source),
    "copy_annotations": lambda destination, source, _given: copy_annotations(destination=destination, source=source),
    "copy_configuration": lambda destination, source, _given: copy_configuration(
        destination=destination, source=source
    ),
    "copy_side": lambda destination, source, given: copy_side(
        destination=destination, source=source, placement=_read_struct(SidePlacement, given["placement"])
    ),
}
