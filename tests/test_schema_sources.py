"""
Test the views and the sources of the generated graphs, where no case of the puts' and copies' fixture holds the
behavior (framework-S-PY-7c): the views reference the graph's own objects, parts are added through the graph, a Python
source function fills a graph through the views, and the visits reach the graph's own objects.
"""

# pylint: disable=missing-function-docstring

from typing import Any
from typing import List
from typing import Sequence

import numpy as np

from somegraphspy import somegraphs_schema as schema
from somegraphspy.somegraphs_schema import visit_configuration_sinks
from somegraphspy.somegraphs_schema import visit_data_sinks
from somegraphspy.somegraphs_schema import visit_graph_parts


def _values(values_data: schema.VectorTitledData) -> List[Any]:
    values = values_data.vector
    assert values is not None
    return list(values)


def _points_graph() -> schema.PointsGraph:
    return schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]), y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0])
    )


def _heatmap_graph() -> schema.HeatmapGraph:
    return schema.heatmap_graph(entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]])))


def test_views_reference_the_graph() -> None:
    graph = _points_graph()

    fields = graph.x_axis_vector_fields()
    assert isinstance(fields, schema.VectorFields)
    assert fields.data.values is graph.data.x
    assert fields.data.entities is graph.data.points.entities
    assert fields.configuration.axis is graph.configuration.x_axis

    colors = graph.points_colors_vector_fields()
    assert colors.data.values is graph.data.points.colors
    assert colors.data.entities is graph.data.points.entities
    assert colors.configuration.colors is graph.configuration.points.colors
    assert colors.configuration.scale is graph.configuration.points.colors.scale

    sizes = graph.points_sizes_vector_fields()
    assert sizes.data.values is graph.data.points.sizes
    assert sizes.configuration.sizes is graph.configuration.points.sizes

    assert graph.points_entities() is graph.data.points.entities
    assert graph.edges_entities() is graph.data.edges.entities


def test_part_and_data_only_views() -> None:
    graph = schema.lines_graph(
        lines=[
            schema.LineData(x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[1.0, 2.0])),
            schema.LineData(x=schema.VectorTitledData(vector=[1.0, 3.0]), y=schema.VectorTitledData(vector=[2.0, 4.0])),
        ]
    )
    part = graph.line_part_fields(index=1)
    assert isinstance(part, schema.PartFields)
    assert part.index == 1
    assert part.data is graph.data.lines[1]
    assert part.x.data.values is graph.data.lines[1].x
    assert part.y.data.values is graph.data.lines[1].y
    assert part.entities is graph.data.lines[1].points
    assert part.x.configuration.axis is graph.configuration.x_axis

    heatmap = _heatmap_graph()
    entries = heatmap.entries_matrix_fields()
    assert isinstance(entries, schema.MatrixFields)
    assert entries.data.values is heatmap.data.entries
    assert entries.data.entities is heatmap.data.cells
    assert entries.data.rows_entities is heatmap.data.rows.entities
    assert entries.data.columns_entities is heatmap.data.columns.entities
    assert entries.configuration.colors is heatmap.configuration.entries.colors
    assert entries.configuration.scale is heatmap.configuration.entries.colors.scale

    groups = heatmap.rows_groups_vector_data_fields()
    assert isinstance(groups, schema.VectorDataFields)
    assert groups.values is heatmap.data.rows.arrangement.groups
    assert groups.entities is heatmap.data.rows.entities
    order_by = heatmap.columns_order_by_vector_data_fields()
    assert order_by.values is heatmap.data.columns.arrangement.order_by
    assert order_by.entities is heatmap.data.columns.entities
    assert heatmap.rows_order_by_vector_data_fields().values is heatmap.data.rows.arrangement.order_by
    assert heatmap.rows_entities() is heatmap.data.rows.entities
    assert heatmap.rows_arrangement() is heatmap.data.rows.arrangement
    assert heatmap.columns_arrangement() is heatmap.data.columns.arrangement

    side = heatmap.columns_side()
    assert isinstance(side, schema.HeatmapSide)
    assert not side.is_rows
    assert side.data() is heatmap.data.columns
    assert side.configuration() is heatmap.configuration.columns

    visited: List[Any] = []
    visit_data_sinks(visited.append, side)
    assert [type(leaf) for leaf in visited] == [schema.VectorEntitiesData, schema.ArrangementData]
    assert visited[1] is heatmap.data.columns.arrangement


def test_add_parts() -> None:
    bars = schema.series_bars_graph(bars=schema.VectorEntitiesData(names=["a", "b"]))

    series = schema.SeriesData(name="first", values=schema.VectorTitledData(vector=[1.0, 2.0]))
    part = bars.add_series(series)
    assert isinstance(part, schema.PartFields)
    assert part.index == 0
    assert part.name == "first"
    assert part.values.data.values is series.values
    assert part.entities is bars.data.series[0].bars
    assert bars.data.series[0].name == "first"

    part = bars.add_series()
    assert part.index == 1
    part.values.data.values.vector = [3.0, 4.0]
    part.name = "second"
    assert _values(bars.data.series[1].values) == [3.0, 4.0]
    assert bars.data.series[1].name == "second"
    assert bars.series_part_fields(index=1).data is bars.data.series[1]

    assert bars.add_annotation() == 0
    bars.annotations_colors_vector_fields(index=0).data.values.vector = [1.0, 0.0]
    assert bars.add_annotation(schema.AnnotationData(values=schema.VectorTitledData(vector=[0.0, 1.0]))) == 1
    assert len(bars.data.annotations) == 2
    assert bars.bars_entities() is bars.data.bars
    bars.compile()

    lines = schema.lines_graph()
    assert lines.add_line(schema.LineData(name="first")).index == 0
    line = lines.add_line()
    assert line.index == 1
    line.x.data.values.vector = [1.0, 2.0]
    assert _values(lines.data.lines[1].x) == [1.0, 2.0]

    distributions = schema.distributions_graph()
    assert distributions.add_distribution().index == 0
    distribution = distributions.add_distribution(schema.DistributionData(name="second"))
    assert distribution.index == 1
    assert distributions.data.distributions[1].name == "second"
    assert distribution.values.data.values is distributions.data.distributions[1].values

    heatmap = _heatmap_graph()
    assert heatmap.add_rows_annotation() == 0
    assert heatmap.add_columns_annotation(schema.AnnotationData(values=schema.VectorTitledData(vector=[1.0, 0.0]))) == 0
    heatmap.rows_annotations_colors_vector_fields(index=0).data.values.vector = [0.0, 1.0]
    assert len(heatmap.data.rows.annotations) == 1
    assert len(heatmap.data.columns.annotations) == 1
    heatmap.compile()


def _source(fields: schema.VectorFields, values: Sequence[float], title: str) -> None:
    fields.data.values.vector = values
    fields.data.values.title = title
    fields.data.entities.add_hovers([str(value) for value in values], title=title)


def test_python_source_function() -> None:
    graph = schema.points_graph()
    _source(graph.x_axis_vector_fields(), [1.0, 2.0, 3.0], "X")
    _source(graph.y_axis_vector_fields(), [1.0, 4.0, 9.0], "Y")
    _source(graph.points_colors_vector_fields(), [0.0, 1.0, 2.0], "C")

    direct = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0], title="X"),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0], title="Y"),
        points=schema.PointsData(
            colors=schema.VectorTitledData(vector=[0.0, 1.0, 2.0], title="C"),
            entities=schema.VectorEntitiesData(
                hover_lines=[
                    ["X: 1.0", "X: 2.0", "X: 3.0"],
                    ["Y: 1.0", "Y: 4.0", "Y: 9.0"],
                    ["C: 0.0", "C: 1.0", "C: 2.0"],
                ]
            ),
        ),
    )
    assert graph.compile().to_json() == direct.compile().to_json()


def test_visit_sinks() -> None:
    graph = _points_graph()

    visited: List[Any] = []
    visit_data_sinks(visited.append, [graph.x_axis_vector_fields(), graph.data.points.colors])
    assert [type(leaf) for leaf in visited] == [
        schema.VectorTitledData,
        schema.VectorEntitiesData,
        schema.VectorTitledData,
    ]
    assert visited[0] is graph.data.x
    assert visited[1] is graph.data.points.entities
    assert visited[2] is graph.data.points.colors

    visited = []
    visit_configuration_sinks(visited.append, graph.points_colors_vector_fields())
    colors = [leaf for leaf in visited if isinstance(leaf, schema.ColorsConfiguration)]
    assert colors
    assert all(leaf is graph.configuration.points.colors for leaf in colors)


def test_visit_graph_parts() -> None:
    graph = _points_graph()

    visited: List[Any] = []
    visit_graph_parts(visited.append, graph)
    assert isinstance(visited[0], schema.PointsGraph)
    assert any(part is graph.data.points.colors for part in visited)
    assert any(part is graph.configuration.points.colors for part in visited)
    assert not any(isinstance(part, schema.ScaleConfiguration) for part in visited)

    def show_legend(part: Any) -> None:
        if hasattr(part, "legend"):
            part.legend.show = True

    visit_graph_parts(show_legend, graph)
    assert graph.configuration.points.colors.legend.show
    assert graph.configuration.edges.sizes.legend.show

    lines = schema.lines_graph()
    visit_graph_parts(show_legend, lines)
    assert lines.configuration.legend.show
