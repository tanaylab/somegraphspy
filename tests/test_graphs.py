"""
Test the graphs.

Each Julia code of ``JULIA_CODES`` has a twin here, built by the builders with the same values. The twin's figure
(compiled through Julia, by the graph operations which somegraphspy registers) must be the figure of the Julia code.
"""

# pylint: disable=missing-function-docstring

import copy
import json
from typing import Any
from typing import Dict
from typing import List

import numpy as np
import plotly.graph_objects as go  # type: ignore
import pytest
import scipy.cluster.hierarchy as sch  # type: ignore
from plotly.io import from_json  # type: ignore

import somegraphspy as sg
import somegraphspy.somegraphs_schema as schema
from somegraphspy.julia_bridge import _julia_graph
from somegraphspy.julia_import import jl
from somegraphspy.somegraphs_schema import put_vector_tree_data

#: A Julia module for evaluating the Julia code with the ``SomeGraphs`` names in scope, without leaking them into
#: ``Main``.
_JULIA_TESTS = jl.seval("module SomeGraphsPyTests; using SomeGraphs; end")

#: The Julia code of each graph which has a twin in ``TWINS``.
JULIA_CODES = {
    "points": (
        "points_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        'y = VectorTitledData(; vector = [1.0, 4.0, 9.0]), figure_title = "t")'
    ),
    "points_box": (
        "points_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        "y = VectorTitledData(; vector = [1.0, 4.0, 9.0]), selection = SelectionData(; box = (1.5, 3.0, 2.0, 9.0)))"
    ),
    "points_polygon": (
        "points_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        "y = VectorTitledData(; vector = [1.0, 4.0, 9.0]), "
        "selection = SelectionData(; polygon = [(1.0, 0.0), (3.0, 5.0), (2.0, 10.0)]))"
    ),
    "line": (
        "line_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        "y = VectorTitledData(; vector = [1.0, 4.0, 9.0]))"
    ),
    "lines": (
        "lines_graph(; lines = [LineData(; x = VectorTitledData(; vector = [1.0, 2.0]), "
        "y = VectorTitledData(; vector = [1.0, 2.0])), LineData(; x = VectorTitledData(; vector = [1.0, 3.0]), "
        "y = VectorTitledData(; vector = [2.0, 4.0]))])"
    ),
    "bars": (
        "bars_graph(; values = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        'bars = VectorEntitiesData(; names = ["a", "b", "c"]))'
    ),
    "series_bars": (
        "series_bars_graph(; series = [SeriesData(; values = VectorTitledData(; vector = [1.0, 2.0])), "
        "SeriesData(; values = VectorTitledData(; vector = [3.0, 4.0]))], "
        'bars = VectorEntitiesData(; names = ["a", "b"]))'
    ),
    "series_bars_hovers": (
        "series_bars_graph(; series = [SeriesData(; values = VectorTitledData(; vector = [1.0, 2.0]), "
        'bars = VectorEntitiesData(; hover_lines = [["a1", "b1"]])), '
        "SeriesData(; values = VectorTitledData(; vector = [3.0, 4.0]), "
        'bars = VectorEntitiesData(; hover_lines = [["a2", "b2"]]))], bars = VectorEntitiesData(; names = ["a", "b"]))'
    ),
    "distribution": (
        "distribution_graph(; distribution = DistributionData(; "
        "values = VectorTitledData(; vector = [0.0, 0.0, 1.0, 1.0, 1.0, 3.0])))"
    ),
    "distributions": (
        "distributions_graph(; distributions = [DistributionData(; "
        "values = VectorTitledData(; vector = [0.0, 1.0, 1.0, 2.0])), "
        "DistributionData(; values = VectorTitledData(; vector = [1.0, 2.0, 2.0, 3.0]))])"
    ),
    "heatmap": "heatmap_graph(; entries = MatrixTitledData(; matrix = [1.0 2.0 3.0; 4.0 5.0 6.0]))",
    "heatmap_groups_ticks": (
        "heatmap_graph(; entries = MatrixTitledData(; matrix = [1.0 2.0 3.0 4.0; 5.0 6.0 7.0 8.0]), "
        "columns = HeatmapSideData(; "
        "arrangement = ArrangementData(; groups = VectorOnlyData(; vector = [1, 1, 2, 2]))), "
        "configuration = HeatmapGraphConfiguration(; columns = HeatmapSideConfiguration(; ticks_source = GroupsTicks)))"
    ),
}

#: The twin of each Julia code of ``JULIA_CODES``.
TWINS = {
    "points": schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        figure_title="t",
    ),
    "points_box": schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        selection=schema.SelectionData(box=(1.5, 3.0, 2.0, 9.0)),
    ),
    "points_polygon": schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        selection=schema.SelectionData(polygon=[(1.0, 0.0), (3.0, 5.0), (2.0, 10.0)]),
    ),
    "line": schema.line_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]), y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0])
    ),
    "lines": schema.lines_graph(
        lines=[
            schema.LineData(x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[1.0, 2.0])),
            schema.LineData(x=schema.VectorTitledData(vector=[1.0, 3.0]), y=schema.VectorTitledData(vector=[2.0, 4.0])),
        ]
    ),
    "bars": schema.bars_graph(
        values=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]), bars=schema.VectorEntitiesData(names=["a", "b", "c"])
    ),
    "series_bars": schema.series_bars_graph(
        series=[
            schema.SeriesData(values=schema.VectorTitledData(vector=[1.0, 2.0])),
            schema.SeriesData(values=schema.VectorTitledData(vector=[3.0, 4.0])),
        ],
        bars=schema.VectorEntitiesData(names=["a", "b"]),
    ),
    "series_bars_hovers": schema.series_bars_graph(
        series=[
            schema.SeriesData(
                values=schema.VectorTitledData(vector=[1.0, 2.0]),
                bars=schema.VectorEntitiesData(hover_lines=[["a1", "b1"]]),
            ),
            schema.SeriesData(
                values=schema.VectorTitledData(vector=[3.0, 4.0]),
                bars=schema.VectorEntitiesData(hover_lines=[["a2", "b2"]]),
            ),
        ],
        bars=schema.VectorEntitiesData(names=["a", "b"]),
    ),
    "distribution": schema.distribution_graph(
        distribution=schema.DistributionData(values=schema.VectorTitledData(vector=[0.0, 0.0, 1.0, 1.0, 1.0, 3.0]))
    ),
    "distributions": schema.distributions_graph(
        distributions=[
            schema.DistributionData(values=schema.VectorTitledData(vector=[0.0, 1.0, 1.0, 2.0])),
            schema.DistributionData(values=schema.VectorTitledData(vector=[1.0, 2.0, 2.0, 3.0])),
        ]
    ),
    "heatmap": schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]))
    ),
    "heatmap_groups_ticks": schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]])),
        columns=schema.HeatmapSideData(
            arrangement=schema.ArrangementData(groups=schema.VectorOnlyData(vector=[1, 1, 2, 2]))
        ),
        configuration=schema.HeatmapGraphConfiguration(
            columns=schema.HeatmapSideConfiguration(ticks_source=schema.TicksSource.GroupsTicks)
        ),
    ),
}


def test_every_graph_has_a_twin() -> None:
    assert sorted(TWINS) == sorted(JULIA_CODES)


def _julia_figure_json(julia_code: str) -> str:
    # The JSON text of the figure of the graph built by the Julia code, as ``GraphFigure.to_json`` writes it.
    figure = from_json(str(_JULIA_TESTS.seval("figure_to_json(compile_graph(" + julia_code + "))")))
    figure.layout.template = "none"
    return figure.to_json()


def _drawn_figure(figure_json: str) -> Dict[str, Any]:
    # The figure of the JSON text, less its layout's ``uirevision``. The revision hashes the bytes of the data arrays,
    # and the schema sends a list of floats as ``float32`` and of ints as ``int32``, where the Julia code makes
    # ``Float64`` and ``Int64``. The revision only tells one figure of a graph from the next, so it isn't part of what
    # is drawn.
    figure = json.loads(figure_json)
    revision = figure["layout"].pop("uirevision")
    assert isinstance(revision, str) and len(revision) == 16
    return figure


@pytest.mark.parametrize("name", sorted(JULIA_CODES.keys()))
def test_twin_matches_the_julia_graph(name: str) -> None:
    assert _drawn_figure(TWINS[name].compile().to_json()) == _drawn_figure(_julia_figure_json(JULIA_CODES[name]))


#: Values which cluster columns 0 and 2 together, as 1 and 3, so the clustered order puts the close 1 and 2 side by
#: side.
_CLUSTERED_VALUES = np.array([[0.0, 5.0, 1.0, 6.0], [0.0, 5.0, 1.0, 6.0]])


def _points_graph(**kwargs: Any) -> schema.PointsGraph:
    # A points graph of two points, with the other fields of the ``kwargs``.
    kwargs.setdefault("x", schema.VectorTitledData(vector=[1.0, 2.0]))
    kwargs.setdefault("y", schema.VectorTitledData(vector=[1.0, 4.0]))
    return schema.points_graph(**kwargs)


def _columns_order(graph: schema.HeatmapGraph) -> List[int]:
    # The (0-based) order of the columns of the placement of the heatmap ``graph``.
    return list(graph.columns_side().placement().order)


def test_heatmap_matrix_is_not_transposed() -> None:
    values = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    graph = schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=values),
        rows=schema.HeatmapSideData(entities=schema.VectorEntitiesData(names=["r1", "r2"])),
        columns=schema.HeatmapSideData(entities=schema.VectorEntitiesData(names=["c1", "c2", "c3"])),
    )
    read_back = graph.data.entries.matrix
    assert read_back is not None
    assert read_back.shape == values.shape
    assert read_back[0, 2] == values[0, 2]
    julia_matrix = _julia_graph(graph).data.entries.matrix
    assert tuple(julia_matrix.shape) == values.shape
    assert julia_matrix[0, 2] == values[0, 2]


def test_configuration_is_shared_with_the_graph() -> None:
    configuration = schema.PointsGraphConfiguration()
    graph = _points_graph(configuration=configuration)
    configuration.figure.size.width = 700
    assert graph.configuration.figure.size.width == 700


def test_deepcopy_is_independent() -> None:
    # A struct has no ``copy()``: ``copy.deepcopy`` copies it, its data arrays included (framework-SG-A2 of the mined
    # fixes, the user, 2026-12-27). ``clone_sharing_data`` is the copy which shares the data.
    graph = _points_graph()
    graph.configuration.figure.size.width = 500
    graph.data.points.entities.names = ["a", "b"]
    twin = copy.deepcopy(graph)
    assert twin == graph and twin is not graph
    twin.configuration.figure.size.width = 600
    twin.data.points.entities.names = ["c", "d"]
    vector = twin.data.x.vector
    assert vector is not None
    vector[0] = 9.0
    assert graph.configuration.figure.size.width == 500
    names = graph.data.points.entities.names
    assert names is not None and list(names) == ["a", "b"]
    original_vector = graph.data.x.vector
    assert original_vector is not None and original_vector[0] == 1.0
    with pytest.raises(ValueError):
        twin.configuration.figure.size.width = "wide"  # type: ignore
    assert not hasattr(graph, "copy")


def test_legend_configuration() -> None:
    legend = schema.LegendConfiguration(show=True, width=100, height=0.5, column=2, order=0.5)
    assert (legend.show, legend.width, legend.height, legend.column, legend.order) == (True, 100, 0.5, 2, 0.5)
    configuration = schema.PointsGraphConfiguration(figure=schema.FigureConfiguration(legends_gap=20))
    configuration.points.colors.legend = legend
    assert configuration.points.colors.legend.column == 2
    assert configuration.figure.legends_gap == 20


def test_same_scale() -> None:
    assert not schema.PointsGraphConfiguration().same_scale
    assert schema.LineGraphConfiguration(same_scale=True).same_scale
    assert schema.LinesGraphConfiguration(same_scale=True).same_scale
    graph = _points_graph(configuration=schema.PointsGraphConfiguration(same_scale=True))
    assert graph.compile().figure.layout.yaxis.scaleanchor == "x"


def test_ticks_digits() -> None:
    assert schema.ScaleConfiguration().ticks_digits is None
    graph = _points_graph(
        configuration=schema.PointsGraphConfiguration(
            x_axis=schema.AxisConfiguration(scale=schema.ScaleConfiguration(ticks_digits=2))
        )
    )
    assert graph.configuration.x_axis.scale.ticks_digits == 2
    assert graph.compile().figure.layout.xaxis.tickformat == ".2f"


def test_outline() -> None:
    assert schema.ScattersConfiguration().outline_width == 1
    assert schema.ScattersConfiguration().outline_color == "white"
    graph = _points_graph(
        configuration=schema.PointsGraphConfiguration(
            points=schema.ScattersConfiguration(outline_width=2, outline_color="black")
        )
    )
    marker_line = graph.compile().figure.data[0].marker.line
    assert (marker_line.width, marker_line.color) == (2, "black")


def test_sub_graphs() -> None:
    assert not schema.SeriesBarsGraphConfiguration().sub_graphs.separate
    sub_graphs = schema.DistributionsGraphConfiguration().sub_graphs
    assert (sub_graphs.separate, sub_graphs.gap, sub_graphs.minimal_size) == (True, 10, 10)
    configuration = schema.SeriesBarsGraphConfiguration(
        sub_graphs=schema.SubGraphsConfiguration(separate=True, gap=20, minimal_size=30)
    )
    sub_graphs = configuration.sub_graphs
    assert (sub_graphs.separate, sub_graphs.gap, sub_graphs.minimal_size) == (True, 20, 30)


def test_axis_position() -> None:
    assert schema.AxisConfiguration().position == schema.AxisPosition.EdgePosition
    assert schema.PointsGraphConfiguration().x_axis.position == schema.AxisPosition.MinimumPosition
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        configuration=schema.PointsGraphConfiguration(
            y_axis=schema.AxisConfiguration(position=schema.AxisPosition.ValuePosition, position_value=2.0)
        ),
    )
    assert graph.configuration.y_axis.position == schema.AxisPosition.ValuePosition
    assert graph.configuration.y_axis.position_value == 2.0
    assert graph.compile().figure.layout.yaxis.anchor == "free"


def test_fonts() -> None:
    font = schema.FontConfiguration()
    assert (font.size, font.is_bold, font.is_italic) == (12, False, False)
    axis = schema.AxisConfiguration()
    assert (axis.ticks_font.size, axis.ticks_font.is_bold, axis.title_font.size, axis.title_font.is_bold) == (
        12,
        False,
        14,
        True,
    )
    figure = schema.FigureConfiguration()
    assert (figure.title_font.size, figure.title_font.is_bold) == (17, True)
    legend = schema.LegendConfiguration()
    assert (legend.font.size, legend.font.is_bold, legend.title_font.size, legend.title_font.is_bold) == (
        12,
        False,
        14,
        True,
    )
    bars = schema.BarsGraphConfiguration()
    assert (bars.annotations_font.size, bars.annotations_font.is_bold) == (12, True)
    assert schema.SeriesBarsGraphConfiguration().annotations_font.is_bold
    side = schema.HeatmapSideConfiguration(
        ticks_font=schema.FontConfiguration(size=8),
        title_font=schema.FontConfiguration(size=10),
        annotations_font=schema.FontConfiguration(size=9, is_italic=True),
    )
    assert (side.ticks_font.size, side.title_font.size, side.title_font.is_bold) == (8, 10, False)
    assert (side.annotations_font.size, side.annotations_font.is_bold, side.annotations_font.is_italic) == (
        9,
        False,
        True,
    )
    graph = _points_graph(
        configuration=schema.PointsGraphConfiguration(
            x_axis=schema.AxisConfiguration(ticks_font=schema.FontConfiguration(size=20, is_italic=True))
        )
    )
    tick_font = graph.compile().figure.layout.xaxis.tickfont
    assert (tick_font.size, tick_font.weight, tick_font.style) == (20, "normal", "italic")


def test_alternate_names() -> None:
    assert not schema.HeatmapSideConfiguration().alternate_names
    graph = schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])),
        rows=schema.HeatmapSideData(entities=schema.VectorEntitiesData(names=["R1", "R2"])),
        columns=schema.HeatmapSideData(entities=schema.VectorEntitiesData(names=["C1", "C2", "C3"])),
        configuration=schema.HeatmapGraphConfiguration(columns=schema.HeatmapSideConfiguration(alternate_names=True)),
    )
    assert graph.configuration.columns.alternate_names
    assert list(graph.compile().figure.layout.xaxis.ticktext) == ["C1", "C3"]


def test_bars_gap() -> None:
    assert schema.BarsConfiguration().gap == 2
    assert schema.BarsConfiguration(gap=5).gap == 5


def test_point_labels() -> None:
    assert [member.name for member in schema.LabelDirection][:2] == ["AnyDirection", "UpDirection"]
    labels = schema.PointsGraphConfiguration().labels
    assert (labels.font.size, labels.color, labels.background_color) == (12, "black", None)
    directions = [schema.LabelDirection.UpDirection, None, schema.LabelDirection.AnyDirection]
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        points=schema.PointsData(
            entities=schema.VectorEntitiesData(names=["A", "B", "C"]), label_directions=directions
        ),
        configuration=schema.PointsGraphConfiguration(
            labels=schema.LabelsConfiguration(font=schema.FontConfiguration(size=10, is_bold=True))
        ),
    )
    label_directions = graph.data.points.label_directions
    assert label_directions is not None
    assert list(label_directions) == directions
    annotations = graph.compile().figure.layout.annotations
    assert sorted(annotation.text for annotation in annotations) == ["A", "C"]
    assert (annotations[0].font.size, annotations[0].font.weight) == (10, "bold")


def test_annotations() -> None:
    graph = schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]])),
        rows=schema.HeatmapSideData(
            annotations=[
                schema.AnnotationData(
                    values=schema.VectorTitledData(vector=["x", "y"], title="kind"),
                    colors=schema.ColorsConfiguration(palette={"x": "red", "y": "green"}),
                )
            ]
        ),
    )
    graph.compile()
    assert len(graph.data.rows.annotations) == 1
    assert graph.data.rows.annotations[0].values.title == "kind"
    vector = graph.data.rows.annotations[0].values.vector
    assert vector is not None
    assert list(vector) == ["x", "y"]


def test_heatmap_layout() -> None:
    graph = schema.heatmap_graph(entries=schema.MatrixTitledData(matrix=_CLUSTERED_VALUES))
    assert graph.configuration.columns.tree_source is None
    assert graph.configuration.columns.order_source is None

    graph.configuration.columns.order_source = schema.OrderSource.GruvaeusWainerTreeReorder
    assert graph.configuration.columns.order_source == schema.OrderSource.GruvaeusWainerTreeReorder
    clustered_order = _columns_order(graph)
    assert clustered_order in ([0, 2, 1, 3], [3, 1, 2, 0])
    tree = graph.columns_side().placement().hclust
    assert tree is not None

    # The order and the tree of one graph lay out another.
    other_graph = schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=_CLUSTERED_VALUES),
        columns=schema.HeatmapSideData(
            entities=schema.VectorEntitiesData(order=clustered_order), arrangement=schema.ArrangementData(hclust=tree)
        ),
    )
    other_graph.compile()
    other_order = other_graph.data.columns.entities.order
    assert other_order is not None
    assert list(other_order) == clustered_order
    assert other_graph.data.columns.arrangement.hclust is not None
    assert _columns_order(other_graph) == clustered_order

    other_graph.configuration.columns.tree_source = schema.TreeSource.ClusteredTree
    with pytest.raises(ValueError, match="arrangement.hclust"):
        other_graph.compile()

    # Values order the columns by ascending value, and entries with the same value keep their order.
    ordered_graph = schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=_CLUSTERED_VALUES),
        columns=schema.HeatmapSideData(
            arrangement=schema.ArrangementData(order_by=schema.VectorOnlyData(vector=[3, 1, 2, 1]))
        ),
    )
    assert _columns_order(ordered_graph) == [1, 3, 2, 0]


def test_heatmap_banded_anti_robinson_order() -> None:
    graph = schema.heatmap_graph(entries=schema.MatrixTitledData(matrix=_CLUSTERED_VALUES))
    graph.configuration.columns.order_source = schema.OrderSource.BandedAntiRobinsonTreeReorder
    assert graph.configuration.columns.order_source == schema.OrderSource.BandedAntiRobinsonTreeReorder
    assert _columns_order(graph) in ([0, 2, 1, 3], [3, 1, 2, 0])
    assert graph.columns_side().placement().hclust is not None


def test_linkage_matrix() -> None:
    values = np.array([[0.0, 5.0, 1.0, 6.0, 2.0], [0.0, 5.0, 1.0, 6.0, 3.0]])

    # A tree computed by the page is a valid SciPy tree, whose leaves are the order the graph is shown in.
    graph = schema.heatmap_graph(entries=schema.MatrixTitledData(matrix=values))
    graph.configuration.columns.order_source = schema.OrderSource.GruvaeusWainerTreeReorder
    page_tree = graph.columns_side().placement().hclust
    assert isinstance(page_tree, schema.Tree)
    assert page_tree.linkage_matrix.shape == (4, 4)
    assert sch.is_valid_linkage(page_tree.linkage_matrix)
    assert list(sch.leaves_list(page_tree.linkage_matrix)) == _columns_order(graph)

    # A tree computed by SciPy lays out a graph in the order of its leaves, and comes back as it was given.
    linkage_matrix = sch.linkage(values.T, method="average")
    expected_order = list(sch.leaves_list(linkage_matrix))
    scipy_tree = schema.Tree(linkage_matrix=linkage_matrix, order=expected_order, linkage="average")

    other = schema.heatmap_graph(entries=schema.MatrixTitledData(matrix=values))
    other.data.columns.arrangement.hclust = scipy_tree
    assert _columns_order(other) == expected_order
    assert other.data.columns.arrangement.hclust is scipy_tree

    arranged = schema.heatmap_graph(
        entries=schema.MatrixTitledData(matrix=values),
        columns=schema.HeatmapSideData(arrangement=schema.ArrangementData(hclust=scipy_tree)),
    )
    assert _columns_order(arranged) == expected_order

    put = schema.heatmap_graph(entries=schema.MatrixTitledData(matrix=values))
    put_vector_tree_data(put.columns_side(), scipy_tree)
    assert _columns_order(put) == expected_order

    other.data.columns.arrangement.hclust = None
    assert other.data.columns.arrangement.hclust is None


def test_points_order() -> None:
    graph = _points_graph(points=schema.PointsData(entities=schema.VectorEntitiesData(order=[1, 0])))
    graph.compile()
    order = graph.data.points.entities.order
    assert order is not None
    assert list(order) == [1, 0]


def test_selection_round_trip() -> None:
    graph = _points_graph()
    graph.data.selection.box = (0.5, 1.5, 0.5, 1.5)
    graph.compile()
    assert graph.data.selection.box == schema.Box(x0=0.5, x1=1.5, y0=0.5, y1=1.5)
    graph.data.selection.box = None
    graph.data.selection.polygon = [(0.0, 0.0), (2.0, 0.0), (1.0, 2.0)]
    graph.compile()
    polygon = graph.data.selection.polygon
    assert polygon is not None
    assert list(polygon) == [
        schema.Point(x=0.0, y=0.0),
        schema.Point(x=2.0, y=0.0),
        schema.Point(x=1.0, y=2.0),
    ]


def test_invalid_graph_is_rejected() -> None:
    graph = _points_graph(y=schema.VectorTitledData(vector=[1.0]))
    with pytest.raises(ValueError, match="graph.data.y.vector"):
        graph.compile()


def test_sizes() -> None:
    # The sizes of a compiled figure and of a drawing, and a figure too small for the graph is an error.
    graph = _points_graph()
    sizes = graph.compile().sizes
    assert (sizes.figure.width, sizes.figure.height) == (700, 450)
    plot = sizes.plot
    assert 0 < plot.left and plot.left + plot.width < 700 and 0 < plot.top and plot.top + plot.height < 450
    data = sizes.data
    assert (data.left, data.top, data.width, data.height) == (plot.left, plot.top, plot.width, plot.height)
    used_data = sizes.used_data
    assert (used_data.left, used_data.top, used_data.width, used_data.height) == (
        data.left,
        data.top,
        data.width,
        data.height,
    )
    assert sizes.net_data.width == plot.width
    assert sizes.minimal.width == 700 - plot.width + graph.configuration.figure.minimal_net_data_size.width
    rectangle = schema.PixelRectangle(left=1, top=2, width=3, height=4)
    assert (rectangle.left, rectangle.top, rectangle.width, rectangle.height) == (1, 2, 3, 4)
    graph.configuration.figure.size.width = sizes.minimal.width - 1
    with pytest.raises(ValueError, match="too low graph.configuration.figure.size.width"):
        graph.compile()

    # The size of the data area may be given instead of the figure's.
    graph.configuration.figure.size = schema.MaybePixelSize()
    graph.configuration.figure.data_size = schema.MaybePixelSize(width=300)
    assert graph.compile().sizes.data.width == 300
    drawing_sizes = graph.render(format=schema.DrawingFormat.PngFormat).sizes
    assert drawing_sizes is not None and drawing_sizes.data.width == 300
    assert graph.render(format=schema.DrawingFormat.HtmlFormat).sizes is None


def test_standalone_html() -> None:
    drawing = _points_graph().render(format=schema.DrawingFormat.StandaloneHtmlFormat)
    assert drawing.format == schema.DrawingFormat.StandaloneHtmlFormat
    html = drawing.content
    assert isinstance(html, str)
    assert "plotly.js v4.3.1" in html
    assert 'src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min' not in html


def test_fig_has_no_template() -> None:
    template = _points_graph().compile().figure.layout.template
    assert not template.data.bar
    assert not template.layout.plot_bgcolor


def test_images() -> None:
    configuration = schema.PointsGraphConfiguration(
        figure=schema.FigureConfiguration(size=schema.MaybePixelSize(width=300, height=200))
    )
    graph = _points_graph(configuration=configuration)
    svg = graph.render(format=schema.DrawingFormat.SvgFormat).content
    assert isinstance(svg, str)
    assert svg.startswith("<svg")
    assert 'width="300"' in svg
    png = graph.render(format=schema.DrawingFormat.PngFormat).content
    assert isinstance(png, bytes)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_drawings() -> None:
    # Each format's content is what a file of the format holds.
    graph = _points_graph()
    starts = {
        schema.DrawingFormat.PngFormat: b"\x89PNG",
        schema.DrawingFormat.SvgFormat: "<svg",
        schema.DrawingFormat.PdfFormat: b"%PDF",
        schema.DrawingFormat.HtmlFormat: "<!doctype html>",
        schema.DrawingFormat.StandaloneHtmlFormat: "<!doctype html>",
    }
    for drawing_format, start in starts.items():
        drawing = graph.render(format=drawing_format)
        assert drawing.format == drawing_format
        assert isinstance(drawing.content, type(start))
        assert drawing.content.lstrip().startswith(start)  # type: ignore
        assert (drawing.sizes is None) == drawing_format.value.endswith("HtmlFormat")
        assert drawing.graph_kind == "PointsGraph"
    assert graph.compile().graph_kind == "PointsGraph"
    for wrong_format in ("PngFormat", "png", "jpg"):
        with pytest.raises(ValueError, match=f"^format: expected a DrawingFormat, got str: '{wrong_format}'$"):
            graph.render(format=wrong_format)  # type: ignore


def test_figure_is_a_plotly_figure() -> None:
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        figure_title="t",
        configuration=schema.PointsGraphConfiguration(
            figure=schema.FigureConfiguration(size=schema.MaybePixelSize(width=800))
        ),
    )
    graph_figure = graph.compile()
    figure = graph_figure.figure
    assert isinstance(figure, go.Figure)
    assert graph_figure.sizes.figure.width == 800
    assert from_json(graph_figure.to_json()).layout.width == 800
    assert len(figure.data) == 1
    assert len(figure.data[0].x) == 3
    assert figure.layout.width == 800
    assert figure.layout.title.text == "t"


def test_palette_order_is_legend_order() -> None:
    configuration = schema.PointsGraphConfiguration()
    configuration.points.colors.palette = {"c": "red", "a": "green", "b": "blue"}
    configuration.points.colors.legend.show = True
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        points=schema.PointsData(colors=schema.VectorTitledData(vector=["a", "b", "c"])),
        configuration=configuration,
    )
    assert [trace.name for trace in graph.compile().figure.data if trace.name in ("a", "b", "c")] == ["c", "a", "b"]


def test_automatic_colors_empty_color() -> None:
    assert schema.EMPTY_CATEGORY_COLOR == "grey"
    assert schema.AutomaticColors().empty_color == schema.EMPTY_CATEGORY_COLOR
    assert schema.AutomaticColors(empty_color=None).empty_color is None
    configuration = schema.PointsGraphConfiguration()
    configuration.points.colors.palette = schema.AutomaticColors(empty_color="black")
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        points=schema.PointsData(colors=schema.VectorTitledData(vector=["a", "", "b"])),
        configuration=configuration,
    )
    # The empty value's trace takes no default color, so the trace after it gets Plotly's second default color.
    assert [trace.marker.color for trace in graph.compile().figure.data] == [None, "black", "#ff7f0e"]


def test_bare_graph_shows_its_type() -> None:
    graph = _points_graph()
    assert repr(graph) == "PointsGraph (use .show() to show the graph)"
    assert not hasattr(graph, "_repr_mimebundle_")


def test_old_plotly_js_is_rejected() -> None:
    sg.common._check_plotly_js_version("4.1.1")  # pylint: disable=protected-access
    sg.common._check_plotly_js_version("3.1.0")  # pylint: disable=protected-access
    try:
        sg.common._check_plotly_js_version("3.0.2")  # pylint: disable=protected-access
        raise AssertionError("an old plotly.js was accepted")
    except ImportError as exception:
        assert "plotly.js 3.0.2" in str(exception)
        assert "at least 3.1.0" in str(exception)
