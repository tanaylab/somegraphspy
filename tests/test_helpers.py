"""
The helpers' fixture of SomeGraphs.js (see "The helpers' fixture" in its usage page): each case calls a helper, or takes
the value of a constant, and expects its result, or an error.
"""

# pylint: disable=missing-function-docstring

import json
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Mapping

import pytest

import somegraphspy.somegraphs_schema as schema
from somegraphspy import schema_common
from somegraphspy import schema_number_texts
from somegraphspy.somegraphs_schema import SchemaStruct

from .utilities import ERROR_OF_KIND
from .utilities import read_graph
from .utilities import read_wire

# The cases of the fixture, one JSON file each.
CASE_PATHS = sorted((Path(__file__).parent / "fixtures" / "helpers").glob("*.json"))

# The number of each text a case gives for a number which isn't finite.
_SPECIAL_NUMBERS = {"NaN": float("nan"), "Inf": float("inf"), "-Inf": float("-inf")}

# The type of the result of each helper which returns a struct with no ``kind`` on the wire.
_RESULT_TYPES = {"data_size": "MaybePixelSize", "cell_size": "FloatSize"}


def test_helpers_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_helpers_fixture(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    inputs = case["inputs"]
    if "constant" in inputs:
        value = _constant_value(inputs["constant"])
        if isinstance(value, SchemaStruct):
            assert value == _struct(case["expected"])
        else:
            assert value == case["expected"]
    elif "expected" in case:
        result = _helper_result(inputs)
        if isinstance(result, SchemaStruct):
            expected = case["expected"]
            assert result == read_wire(expected.get("kind", _RESULT_TYPES.get(inputs["function"])), expected)
        else:
            assert result == case["expected"]
    else:
        with pytest.raises(ERROR_OF_KIND[case["error"]]):
            _helper_result(inputs)


def _helper_result(inputs: Mapping[str, Any]) -> Any:
    # Call the helper of a case with its object (if it has one) and its other arguments.
    function = inputs["function"]
    arguments = inputs["arguments"]
    object_: Any = inputs.get("object")
    helpers: dict[str, Callable[[], Any]] = {
        "number_text": lambda: schema_number_texts.number_text(_number(object_), **arguments),
        "percent_text": lambda: schema_number_texts.percent_text(_number(object_), **arguments),
        "scientific_text": lambda: schema_number_texts.scientific_text(_number(object_), **arguments),
        "number_format": lambda: schema_common.number_format(**arguments),
        "percent_format": lambda: schema_common.percent_format(**arguments),
        "scientific_format": lambda: schema_common.scientific_format(**arguments),
        "log_hover_format": lambda: schema_common.log_hover_format(_struct(object_), **_log_arguments(arguments)),
        "categorical_palette": lambda: schema_common.categorical_palette(object_, **_palette_arguments(arguments)),
        "is_specified_field": lambda: schema_common.is_specified_field(_struct(object_), **arguments),
        "is_relevant_field": lambda: schema_common.is_relevant_field(_struct(object_), **arguments),
        "data_size": lambda: _heatmap_graph(object_).data_size(
            cell_size=_struct(arguments["cell_size"], "MaybeFloatSize")
        ),
        "cell_size": lambda: _heatmap_graph(object_).cell_size(data_size=_struct(arguments["data_size"], "PixelSize")),
    }
    return helpers[function]()


def _number(value: Any) -> float:
    # The number a case gives, which is a text if it isn't finite.
    return _SPECIAL_NUMBERS[value] if isinstance(value, str) else value


def _struct(value: Mapping[str, Any], type_name: str | None = None) -> Any:
    # The struct of the schema a case gives, of the ``type_name``, or else by its ``kind``.
    return read_wire(value["kind"] if type_name is None else type_name, value)


def _heatmap_graph(value: Mapping[str, Any]) -> schema.HeatmapGraph:
    # The heatmap graph a case gives.
    graph = read_graph(value)
    assert isinstance(graph, schema.HeatmapGraph)
    return graph


def _log_arguments(arguments: Mapping[str, Any]) -> dict[str, Any]:
    # The arguments of ``log_hover_format``, whose ``log_base`` (if any) is the ``LogBase`` of its name.
    log_base = arguments["log_base"]
    return {**arguments, "log_base": None if log_base is None else schema.LogBase(log_base)}


def _palette_arguments(arguments: Mapping[str, Any]) -> dict[str, Any]:
    # The arguments of ``categorical_palette``, whose ``palette`` (if it is a scale) is the Python pairs of its values
    # and colors.
    palette = arguments.get("palette")
    if isinstance(palette, list):
        return {**arguments, "palette": [tuple(pair) for pair in palette]}
    return dict(arguments)


def _constant_value(constant: str) -> Any:
    # The value of a constant, as a case writes it.
    value = getattr(schema, constant)
    if constant == "NAMED_COLOR_SCALES":
        return {name: [list(pair) for pair in value[name]] for name in sorted(value)}
    return value
