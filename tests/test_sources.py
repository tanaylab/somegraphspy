"""
Test the data source views: they reference the graph's own objects, hovers are added through them, and a Python source
function fills a graph the same way Julia would.
"""

# pylint: disable=wildcard-import,unused-wildcard-import,missing-function-docstring
# flake8: noqa: F403,F405

from typing import Any
from typing import List
from typing import Sequence

import numpy as np
import pytest
from plotly.io import from_json  # type: ignore

import somegraphspy as sg
from somegraphspy.julia_import import _from_julia
from somegraphspy.julia_import import jl

_IS_SAME = jl.seval("(a, b) -> a === b")

_SEPARATOR = "\N{NARROW NO-BREAK SPACE}"  # NOT F-STRING


def _is_same(left: Any, right: Any) -> bool:
    # A visited part of a type with no wrapper class comes as the Julia value itself.
    return bool(_IS_SAME(getattr(left, "jl_obj", left), getattr(right, "jl_obj", right)))


def _hover_texts(entities: sg.VectorEntitiesData | sg.MatrixEntitiesData) -> np.ndarray:
    # The texts of the hover lines, by SomeGraphs.jl's own struct of the schema's entities.
    some_graphs_entities = jl.SomeGraphs.SchemaConverter.some_graphs_value(entities.jl_obj)
    texts = _from_julia(jl.SomeGraphs.Common.hover_lines_texts(some_graphs_entities.hover_lines))
    assert texts is not None
    return texts


def _hovers(entities: sg.VectorEntitiesData) -> List[str]:
    return list(_hover_texts(entities))


def _values(values_data: sg.VectorTitledData) -> List[Any]:
    values = values_data.vector
    assert values is not None
    return list(values)


def _points_graph() -> sg.PointsGraph:
    return sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]), y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]))


def test_views_reference_the_graph() -> None:
    graph = _points_graph()

    fields = graph.x_axis_vector_fields()
    assert isinstance(fields, sg.VectorFields)
    assert _is_same(fields.data.values, graph.data.x)
    assert _is_same(fields.data.entities, graph.data.points.entities)
    assert _is_same(fields.configuration.axis, graph.configuration.x_axis)

    fields = graph.points_colors_vector_fields()
    assert _is_same(fields.data.values, graph.data.points.colors)
    assert _is_same(fields.data.entities, graph.data.points.entities)
    assert _is_same(fields.configuration.colors, graph.configuration.points.colors)
    assert _is_same(fields.configuration.scale, graph.configuration.points.colors.scale)

    fields = graph.points_sizes_vector_fields()
    assert _is_same(fields.data.values, graph.data.points.sizes)
    assert _is_same(fields.configuration.sizes, graph.configuration.points.sizes)

    assert _is_same(graph.points_entities(), graph.data.points.entities)
    assert _is_same(graph.edges_entities(), graph.data.edges.entities)


def test_part_and_data_only_views() -> None:
    graph = sg.lines_graph(
        lines=[
            sg.LineData(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0])),
            sg.LineData(x=sg.VectorTitledData(vector=[1.0, 3.0]), y=sg.VectorTitledData(vector=[2.0, 4.0])),
        ]
    )
    part = graph.line_part_fields(index=2)
    assert isinstance(part, sg.PartFields)
    assert part.index == 2
    assert _is_same(part.data, graph.data.lines[1])
    assert _is_same(part.x.data.values, graph.data.lines[1].x)
    assert _is_same(part.y.data.values, graph.data.lines[1].y)
    assert _is_same(part.entities, graph.data.lines[1].points)
    assert _is_same(part.x.configuration.axis, graph.configuration.x_axis)

    heatmap = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]])))
    entries = heatmap.entries_matrix_fields()
    assert isinstance(entries, sg.MatrixFields)
    assert _is_same(entries.data.values, heatmap.data.entries)
    assert _is_same(entries.data.entities, heatmap.data.cells)
    assert _is_same(entries.data.rows_entities, heatmap.data.rows.entities)
    assert _is_same(entries.data.columns_entities, heatmap.data.columns.entities)
    assert _is_same(entries.configuration.colors, heatmap.configuration.entries.colors)
    assert _is_same(entries.configuration.scale, heatmap.configuration.entries.colors.scale)

    groups = heatmap.rows_groups_vector_data_fields()
    assert isinstance(groups, sg.VectorDataFields)
    assert _is_same(groups.values, heatmap.data.rows.arrangement.groups)
    assert _is_same(groups.entities, heatmap.data.rows.entities)
    order_by = heatmap.columns_order_by_vector_data_fields()
    assert _is_same(order_by.values, heatmap.data.columns.arrangement.order_by)
    assert _is_same(order_by.entities, heatmap.data.columns.entities)
    assert _is_same(heatmap.rows_order_by_vector_data_fields().values, heatmap.data.rows.arrangement.order_by)
    assert _is_same(heatmap.rows_entities(), heatmap.data.rows.entities)
    assert _is_same(heatmap.rows_arrangement(), heatmap.data.rows.arrangement)
    assert _is_same(heatmap.columns_arrangement(), heatmap.data.columns.arrangement)

    side = heatmap.columns_side()
    assert isinstance(side, sg.HeatmapSide)
    assert not side.is_rows
    assert _is_same(side.data(), heatmap.data.columns)
    assert _is_same(side.configuration(), heatmap.configuration.columns)
    assert list(side.placement().order) == list(heatmap.placement().columns.order)

    visited: List[Any] = []
    sg.visit_data_sinks(visited.append, side)
    assert len(visited) == 2
    assert isinstance(visited[0], sg.VectorEntitiesData)
    assert isinstance(visited[1], sg.ArrangementData)
    assert _is_same(visited[1], heatmap.data.columns.arrangement)


def test_add_parts() -> None:
    bars = sg.series_bars_graph(bars=sg.VectorEntitiesData(names=["a", "b"]))

    series = sg.SeriesData(name="first", values=sg.VectorTitledData(vector=[1.0, 2.0]))
    part = bars.add_series(series)
    assert isinstance(part, sg.PartFields)
    assert part.index == 1
    assert part.name == "first"
    assert _is_same(part.values.data.values, series.values)
    assert _is_same(part.entities, series.bars)
    assert bars.data.series[0].name == "first"

    part = bars.add_series()
    assert part.index == 2
    part.values.data.values.vector = [3.0, 4.0]
    part.name = "second"
    assert _values(bars.data.series[1].values) == [3.0, 4.0]
    assert bars.data.series[1].name == "second"
    assert _is_same(bars.series_part_fields(index=2).data, bars.data.series[1])

    assert bars.add_annotation() == 1
    bars.annotations_colors_vector_fields(index=1).data.values.vector = [1.0, 0.0]
    assert bars.add_annotation(sg.AnnotationData(values=sg.VectorTitledData(vector=[0.0, 1.0]))) == 2
    assert len(bars.data.annotations) == 2
    assert _is_same(bars.bars_entities(), bars.data.bars)
    bars.validate()

    lines = sg.lines_graph()
    assert lines.add_line(sg.LineData(name="first")).index == 1
    part = lines.add_line()
    assert part.index == 2
    part.x.data.values.vector = [1.0, 2.0]
    assert _values(lines.data.lines[1].x) == [1.0, 2.0]

    distributions = sg.distributions_graph()
    assert distributions.add_distribution().index == 1
    part = distributions.add_distribution(sg.DistributionData(name="second"))
    assert part.index == 2
    assert distributions.data.distributions[1].name == "second"
    assert _is_same(part.values.data.values, distributions.data.distributions[1].values)

    heatmap = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]])))
    assert heatmap.add_rows_annotation() == 1
    assert heatmap.add_columns_annotation(sg.AnnotationData(values=sg.VectorTitledData(vector=[1.0, 0.0]))) == 1
    heatmap.rows_annotations_colors_vector_fields(index=1).data.values.vector = [0.0, 1.0]
    assert len(heatmap.data.rows.annotations) == 1
    assert len(heatmap.data.columns.annotations) == 1
    heatmap.validate()


def test_add_hovers() -> None:
    graph = _points_graph()
    entities = graph.data.points.entities
    entities.add_hovers(["a", "b", "c"])
    entities.add_hovers(["1", "2", "3"], title="N")
    assert _hovers(graph.data.points.entities) == ["a<br>N: 1", "b<br>N: 2", "c<br>N: 3"]

    # Hovers added through one view of the points are seen through all of them.
    graph.x_axis_vector_fields().data.entities.add_hovers(["x", "y", "z"], title="L")
    assert _hovers(graph.points_colors_vector_fields().data.entities) == [
        "a<br>N: 1<br>L: x",
        "b<br>N: 2<br>L: y",
        "c<br>N: 3<br>L: z",
    ]

    try:
        entities.add_hovers(["too", "few"])
        raise AssertionError("hovers of the wrong size were accepted")
    except RuntimeError as exception:
        assert "invalid size of added hovers" in str(exception)


def test_add_matrix_hovers() -> None:
    heatmap = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])))
    heatmap.data.cells.add_hovers(np.array([["a", "b", "c"], ["d", "e", "f"]]), title="L")
    hovers = _hover_texts(heatmap.data.cells)
    assert hovers.shape == (2, 3)
    assert hovers[0, 2] == "L: c"
    assert hovers[1, 0] == "L: d"
    heatmap.validate()


def _source(fields: sg.VectorFields, values: Sequence[float], title: str) -> None:
    fields.data.values.vector = values
    fields.data.values.title = title
    fields.data.entities.add_hovers([str(value) for value in values], title=title)


def test_python_source_function() -> None:
    graph = sg.points_graph()
    _source(graph.x_axis_vector_fields(), [1.0, 2.0, 3.0], "X")
    _source(graph.y_axis_vector_fields(), [1.0, 4.0, 9.0], "Y")
    _source(graph.points_colors_vector_fields(), [0.0, 1.0, 2.0], "C")
    graph.validate()

    julia_json = jl.seval(
        "SomeGraphs.graph_to_json(SomeGraphs.points_graph(; "
        'x = SomeGraphs.VectorTitledData(; vector = [1.0, 2.0, 3.0], title = "X"), '
        'y = SomeGraphs.VectorTitledData(; vector = [1.0, 4.0, 9.0], title = "Y"), '
        "points = SomeGraphs.PointsData(; "
        'colors = SomeGraphs.VectorTitledData(; vector = [0.0, 1.0, 2.0], title = "C"), '
        'entities = SomeGraphs.VectorEntitiesData(; hover_lines = [["X: 1.0", "X: 2.0", "X: 3.0"], '
        '["Y: 1.0", "Y: 4.0", "Y: 9.0"], ["C: 0.0", "C: 1.0", "C: 2.0"]]))))'
    )
    julia_figure = from_json(str(julia_json))
    julia_figure.layout.template = "none"
    assert graph.compile().to_json() == julia_figure.to_json()


def test_visit_sinks() -> None:
    graph = _points_graph()

    visited: List[Any] = []
    sg.visit_data_sinks(visited.append, [graph.x_axis_vector_fields(), graph.data.points.colors])
    assert [type(sink) for sink in visited] == [sg.VectorTitledData, sg.VectorEntitiesData, sg.VectorTitledData]
    assert _is_same(visited[0], graph.data.x)
    assert _is_same(visited[1], graph.data.points.entities)
    assert _is_same(visited[2], graph.data.points.colors)

    visited = []
    sg.visit_configuration_sinks(visited.append, graph.points_colors_vector_fields())
    assert any(isinstance(sink, sg.ColorsConfiguration) for sink in visited)
    assert all(
        _is_same(sink, graph.configuration.points.colors)
        for sink in visited
        if isinstance(sink, sg.ColorsConfiguration)
    )


def test_visit_graph_parts() -> None:
    graph = _points_graph()

    visited: List[Any] = []
    sg.visit_graph_parts(visited.append, graph)
    assert isinstance(visited[0], sg.PointsGraph)
    assert any(_is_same(part, graph.data.points.colors) for part in visited)
    assert any(_is_same(part, graph.configuration.points.colors) for part in visited)
    assert not any(isinstance(part, sg.ScaleConfiguration) for part in visited)

    def show_legend(part: Any) -> None:
        if hasattr(part, "legend"):
            part.legend.show = True

    sg.visit_graph_parts(show_legend, graph)
    assert graph.configuration.points.colors.legend.show
    assert graph.configuration.edges.sizes.legend.show

    lines = sg.lines_graph()
    sg.visit_graph_parts(show_legend, lines)
    assert lines.configuration.legend.show


def _given_list(values: Any) -> List[Any]:
    assert values is not None
    return list(values)


def test_puts() -> None:
    graph = _points_graph()
    sg.put_vector_data(graph.x_axis_vector_fields(), np.array([5.0, 6.0, 7.0]), title="X")
    sg.put_vector_names_data(graph.points_entities(), ["a", "b", "c"])
    sg.put_vector_mask_data(graph.points_entities(), [True, False, True])
    sg.put_vector_order_data(graph.points_entities(), [3, 1, 2])
    assert _values(graph.data.x) == [5.0, 6.0, 7.0]
    assert _hovers(graph.data.points.entities) == ["X: 5.00", "X: 6.00", "X: 7.00"]
    assert _given_list(graph.data.points.entities.names) == ["a", "b", "c"]
    assert _given_list(graph.data.points.entities.mask) == [True, False, True]
    assert _given_list(graph.data.points.entities.order) == [3, 1, 2]

    heatmap = sg.heatmap_graph()
    sg.put_matrix_data(heatmap.entries_matrix_fields(), np.array([[1.0, 2.0], [3.0, 4.0]]), title="M")
    sg.put_matrix_names_data(heatmap.entries_matrix_fields(), name_per_row=["r1", "r2"], name_per_column=["c1", "c2"])
    matrix = heatmap.data.entries.matrix
    assert matrix is not None
    assert matrix[0, 1] == 2.0
    assert _given_list(heatmap.data.rows.entities.names) == ["r1", "r2"]
    assert _given_list(heatmap.data.columns.entities.names) == ["c1", "c2"]

    # Entities which already have names keep them: the same names are a no-op, and other names are an error.
    sg.put_vector_names_data(heatmap.rows_side(), ["r1", "r2"])
    assert _given_list(heatmap.data.rows.entities.names) == ["r1", "r2"]
    with pytest.raises(Exception, match="the entities already have other names"):
        sg.put_vector_names_data(heatmap.rows_side(), ["s1", "s2"])
    assert _given_list(heatmap.data.rows.entities.names) == ["r1", "r2"]


def test_hover_formats() -> None:
    values = np.array([0.012345, 250000.0])
    for hover_format, hovers in (
        (sg.number_format(digits=2), ["F: 0.01", f"F: 250{_SEPARATOR}000.00"]),
        (sg.number_format(digits=2, separated=False), ["F: 0.01", "F: 250000.00"]),
        (sg.number_format(sigdigits=3), [f"F: 0.012{_SEPARATOR}3", f"F: 250{_SEPARATOR}000"]),
        (sg.scientific_format(digits=2), ["F: 1.23e-02", "F: 2.50e+05"]),
        (sg.percent_format(digits=1), ["F: 1.2%", f"F: 25{_SEPARATOR}000{_SEPARATOR}000.0%"]),
        (sg.percent_format(sigdigits=3), ["F: 1.23%", f"F: 25{_SEPARATOR}000{_SEPARATOR}000%"]),
        (
            sg.log_hover_format(sg.number_format(sigdigits=3), log_base=sg.LogBase.Log10Base),
            [f"F: 0.012{_SEPARATOR}3 (<sub>10</sub>-1.91)", f"F: 250{_SEPARATOR}000 (<sub>10</sub>5.40)"],
        ),
    ):
        graph = _points_graph()
        sg.put_vector_data(graph.x_axis_vector_fields(), values, title="F", hover_format=hover_format)
        assert _values(graph.data.x) == [0.012345, 250000.0]
        assert _hovers(graph.data.points.entities) == hovers

    heatmap = sg.heatmap_graph()
    sg.put_matrix_data(
        heatmap.entries_matrix_fields(),
        np.array([[0.25, 1.0], [0.5, 0.0]]),
        hover_format=sg.percent_format(digits=1),
    )
    assert _hover_texts(heatmap.data.cells)[0, 1] == "100.0%"


def test_gets() -> None:
    graph = _points_graph()
    assert sg.get_vector_names_data(graph.points_colors_vector_fields()) is None
    sg.put_vector_names_data(graph.points_entities(), ["a", "b", "c"])
    assert _given_list(sg.get_vector_names_data(graph.points_colors_vector_fields())) == ["a", "b", "c"]

    heatmap = sg.heatmap_graph()
    assert sg.get_matrix_names_data(heatmap.entries_matrix_fields()) == (None, None)
    sg.put_matrix_names_data(heatmap.entries_matrix_fields(), name_per_row=["r1", "r2"], name_per_column=["c1", "c2"])
    name_per_row, name_per_column = sg.get_matrix_names_data(heatmap.entries_matrix_fields())
    assert _given_list(name_per_row) == ["r1", "r2"]
    assert _given_list(name_per_column) == ["c1", "c2"]


def test_fill_side() -> None:
    values = np.array([[0.0, 5.0, 1.0, 6.0], [0.0, 5.0, 1.0, 6.0]])
    base = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    base.data.columns.entities.names = ["A", "B", "C", "D"]
    base.data.columns.arrangement.subgroups.vector = ["P", "Q", "R", "S"]
    base.data.columns.arrangement.groups.vector = [1, 1, 2, 2]
    base.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    base.configuration.columns.dendogram_size = 40

    other = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=np.array([[9.0, 8.0, 7.0, 6.0], [5.0, 4.0, 3.0, 2.0]])))
    sg.fill_side(other.columns_side(), base.columns_side())
    other.validate()
    assert list(other.placement().columns.order) == list(base.placement().columns.order)
    assert _given_list(other.data.columns.entities.names) == ["A", "B", "C", "D"]
    assert _given_list(other.data.columns.arrangement.groups.vector) == [1, 1, 2, 2]
    assert other.data.columns.arrangement.subgroups.vector is None
    assert other.configuration.columns.order_source is None
    assert other.configuration.columns.dendogram_size == 40

    another = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    sg.fill_placement(another.columns_side(), base.placement().columns)
    assert list(another.placement().columns.order) == list(base.placement().columns.order)


def test_fill_parts_of_a_side() -> None:
    # Each fill of a part of a side, from a side, and the fills of entities and arrangements from their data.
    values = np.array([[0.0, 5.0, 1.0, 6.0], [0.0, 5.0, 1.0, 6.0]])
    base = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    base.data.columns.entities.names = ["A", "B", "C", "D"]
    base.data.columns.arrangement.groups.vector = [1, 1, 2, 2]
    base.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    base.configuration.columns.dendogram_size = 40

    other = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    sg.fill_entities(other.columns_side(), base.columns_side())
    sg.fill_arrangement(other.columns_side(), base.columns_side())
    sg.fill_annotations(other.columns_side(), base.columns_side())
    sg.fill_configuration(other.columns_side(), base.columns_side())
    assert _given_list(other.data.columns.entities.names) == ["A", "B", "C", "D"]
    assert _given_list(other.data.columns.arrangement.groups.vector) == [1, 1, 2, 2]
    assert len(other.data.columns.annotations) == len(base.data.columns.annotations)
    assert other.configuration.columns.dendogram_size == 40

    another = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    sg.fill_entities(another.columns_side(), base.data.columns.entities)
    sg.fill_arrangement(another.columns_side(), base.data.columns.arrangement)
    sg.fill_placement(another.columns_side(), base.columns_side())
    assert _given_list(another.data.columns.entities.names) == ["A", "B", "C", "D"]
    assert _given_list(another.data.columns.arrangement.groups.vector) == [1, 1, 2, 2]
    assert list(another.placement().columns.order) == list(base.placement().columns.order)
