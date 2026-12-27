"""
Test that auto-completion works through the nested structures of the generated types (framework-S-PY-7d).

A refactor of the generator which replaces the declared fields with something else would still pass all the other
tests, so this is worth a test of its own.
"""

# pylint: disable=missing-function-docstring

from typing import Sequence

import jedi  # type: ignore

import somegraphspy as sg
from somegraphspy import somegraphs_schema as schema


def _completions(code: str) -> Sequence[str]:
    script = jedi.Script(code="from somegraphspy import somegraphs_schema as schema\n" + code)
    return [completion.name for completion in script.complete()]


def test_complete_the_fields_of_a_configuration() -> None:
    names = _completions("schema.PointsGraphConfiguration().")
    for name in ("figure", "x_axis", "y_axis", "points", "borders", "edges", "edges_over_points"):
        assert name in names


def test_complete_through_nested_fields() -> None:
    names = _completions("schema.PointsGraphConfiguration().figure.")
    for name in ("margins", "size", "data_size", "background_color"):
        assert name in names

    names = _completions("schema.PointsGraphConfiguration().figure.size.")
    for name in ("width", "height"):
        assert name in names

    names = _completions("schema.PointsGraphConfiguration().points.colors.scale.")
    for name in ("minimum", "maximum", "log_base", "percent", "include_hidden"):
        assert name in names


def test_complete_the_fields_of_a_graph() -> None:
    names = _completions("schema.points_graph().")
    for name in ("data", "configuration", "compile", "render", "save", "show", "flip_axes"):
        assert name in names

    names = _completions("schema.points_graph().data.")
    for name in ("x", "y", "points", "borders", "edges", "figure_title"):
        assert name in names

    names = _completions("schema.points_graph().data.points.")
    for name in ("colors", "sizes", "entities"):
        assert name in names

    names = _completions("schema.points_graph().data.points.entities.")
    for name in ("names", "hover_lines", "mask", "order"):
        assert name in names


def test_complete_the_values_of_an_enum() -> None:
    names = _completions("schema.LineStyle.")
    for name in ("SolidLine", "DashLine", "DotLine", "DashDotLine"):
        assert name in names

    names = _completions("schema.DistributionStyle.")
    for name in ("CurveDistribution", "ViolinDistribution", "BoxDistribution", "CumulativeDistribution"):
        assert name in names


def test_dir_lists_the_fields_at_run_time() -> None:
    names = dir(schema.PointsGraphConfiguration())
    for name in ("figure", "x_axis", "edges_over_points"):
        assert name in names

    names = dir(schema.PointsGraphConfiguration().figure)
    for name in ("margins", "size", "data_size"):
        assert name in names

    names = dir(schema.PointsGraphConfiguration().figure.size)
    for name in ("width", "height"):
        assert name in names


def test_the_enums_namespace_lists_all_the_enums() -> None:
    script = jedi.Script(code="import somegraphspy as sg\nsg.enums.")
    names = [completion.name for completion in script.complete()]
    for name in sg.enums.__all__:
        assert name in names

    # Typing a couple of letters is enough to get to the namespace.
    script = jedi.Script(code="import somegraphspy as sg\nsg.e")
    assert "enums" in [completion.name for completion in script.complete()]


def test_the_enums_namespace_holds_the_same_types() -> None:
    for name in sg.enums.__all__:
        assert getattr(sg.enums, name) is getattr(sg, name)


def test_the_enums_namespace_names_every_enum() -> None:
    enum_names = {
        name
        for name in schema.__all__
        if isinstance(getattr(schema, name), type)
        and issubclass(getattr(schema, name), schema.SchemaEnum)
        and getattr(schema, name) is not schema.SchemaEnum
    }
    assert set(sg.enums.__all__) == enum_names
