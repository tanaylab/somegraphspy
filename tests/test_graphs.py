"""
Test creating each of the graph kinds.

Each graph is built twice, once through the Python wrappers and once directly in Julia, and the resulting figures are
compared. This verifies the wrappers pass every value through unchanged, without restating what the Julia tests already
cover.
"""

# pylint: disable=wildcard-import,unused-wildcard-import,missing-function-docstring
# flake8: noqa: F403,F405

# The tests of the generated graphs (``test_schema_graphs``) carry over many of these tests, with the same checks.
# pylint: disable=duplicate-code

from typing import Any
from typing import List

import numpy as np
import plotly.graph_objects as go  # type: ignore
import pytest
import scipy.cluster.hierarchy as sch  # type: ignore
from plotly.io import from_json  # type: ignore

import somegraphspy as sg
from somegraphspy import somegraphs_schema as schema
from somegraphspy.julia_import import jl

#: A Julia module for evaluating the Julia code with the ``SomeGraphs`` names in scope, without leaking them into
#: ``Main``.
_JULIA_TESTS = jl.seval("module SomeGraphsPyTests; using SomeGraphs; end")

#: A Python graph and the Julia code building the identical graph.
GRAPHS = {
    "points": (
        sg.points_graph(
            x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
            y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
            figure_title="t",
        ),
        "points_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        "y = VectorTitledData(; vector = [1.0, 4.0, 9.0]), "
        'figure_title = "t")',
    ),
    "points_box": (
        sg.points_graph(
            x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
            y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
            selection=sg.SelectionData(box=(1.5, 3.0, 2.0, 9.0)),
        ),
        "points_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        "y = VectorTitledData(; vector = [1.0, 4.0, 9.0]), "
        "selection = SelectionData(; box = (1.5, 3.0, 2.0, 9.0)))",
    ),
    "points_polygon": (
        sg.points_graph(
            x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
            y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
            selection=sg.SelectionData(polygon=[(1.0, 0.0), (3.0, 5.0), (2.0, 10.0)]),
        ),
        "points_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        "y = VectorTitledData(; vector = [1.0, 4.0, 9.0]), "
        "selection = SelectionData(; polygon = [(1.0, 0.0), (3.0, 5.0), (2.0, 10.0)]))",
    ),
    "line": (
        sg.line_graph(x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]), y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0])),
        "line_graph(; x = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        "y = VectorTitledData(; vector = [1.0, 4.0, 9.0]))",
    ),
    "lines": (
        sg.lines_graph(
            lines=[
                sg.LineData(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0])),
                sg.LineData(x=sg.VectorTitledData(vector=[1.0, 3.0]), y=sg.VectorTitledData(vector=[2.0, 4.0])),
            ]
        ),
        "lines_graph(; lines = [LineData(; x = VectorTitledData(; vector = [1.0, 2.0]), "
        "y = VectorTitledData(; vector = [1.0, 2.0])), "
        "LineData(; x = VectorTitledData(; vector = [1.0, 3.0]), y = VectorTitledData(; vector = [2.0, 4.0]))])",
    ),
    "bars": (
        sg.bars_graph(
            values=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]), bars=sg.VectorEntitiesData(names=["a", "b", "c"])
        ),
        "bars_graph(; values = VectorTitledData(; vector = [1.0, 2.0, 3.0]), "
        'bars = VectorEntitiesData(; names = ["a", "b", "c"]))',
    ),
    "series_bars": (
        sg.series_bars_graph(
            series=[
                sg.SeriesData(values=sg.VectorTitledData(vector=[1.0, 2.0])),
                sg.SeriesData(values=sg.VectorTitledData(vector=[3.0, 4.0])),
            ],
            bars=sg.VectorEntitiesData(names=["a", "b"]),
        ),
        "series_bars_graph(; series = [SeriesData(; values = VectorTitledData(; vector = [1.0, 2.0])), "
        "SeriesData(; values = VectorTitledData(; vector = [3.0, 4.0]))], "
        'bars = VectorEntitiesData(; names = ["a", "b"]))',
    ),
    "series_bars_hovers": (
        sg.series_bars_graph(
            series=[
                sg.SeriesData(
                    values=sg.VectorTitledData(vector=[1.0, 2.0]),
                    bars=sg.VectorEntitiesData(hover_lines=[["a1", "b1"]]),
                ),
                sg.SeriesData(
                    values=sg.VectorTitledData(vector=[3.0, 4.0]),
                    bars=sg.VectorEntitiesData(hover_lines=[["a2", "b2"]]),
                ),
            ],
            bars=sg.VectorEntitiesData(names=["a", "b"]),
        ),
        "series_bars_graph(; series = ["
        "SeriesData(; values = VectorTitledData(; vector = [1.0, 2.0]), "
        'bars = VectorEntitiesData(; hover_lines = [["a1", "b1"]])), '
        "SeriesData(; values = VectorTitledData(; vector = [3.0, 4.0]), "
        'bars = VectorEntitiesData(; hover_lines = [["a2", "b2"]]))], '
        'bars = VectorEntitiesData(; names = ["a", "b"]))',
    ),
    "distribution": (
        sg.distribution_graph(
            distribution=sg.DistributionData(values=sg.VectorTitledData(vector=[0.0, 0.0, 1.0, 1.0, 1.0, 3.0]))
        ),
        "distribution_graph(; "
        "distribution = DistributionData(; values = VectorTitledData(; vector = [0.0, 0.0, 1.0, 1.0, 1.0, 3.0])))",
    ),
    "distributions": (
        sg.distributions_graph(
            distributions=[
                sg.DistributionData(values=sg.VectorTitledData(vector=[0.0, 1.0, 1.0, 2.0])),
                sg.DistributionData(values=sg.VectorTitledData(vector=[1.0, 2.0, 2.0, 3.0])),
            ]
        ),
        "distributions_graph(; distributions = ["
        "DistributionData(; values = VectorTitledData(; vector = [0.0, 1.0, 1.0, 2.0])), "
        "DistributionData(; values = VectorTitledData(; vector = [1.0, 2.0, 2.0, 3.0]))])",
    ),
    "heatmap": (
        sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]))),
        "heatmap_graph(; entries = MatrixTitledData(; matrix = [1.0 2.0 3.0; 4.0 5.0 6.0]))",
    ),
    "heatmap_groups_ticks": (
        sg.heatmap_graph(
            entries=sg.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]])),
            columns=sg.HeatmapSideData(arrangement=sg.ArrangementData(groups=sg.VectorOnlyData(vector=[1, 1, 2, 2]))),
            configuration=sg.HeatmapGraphConfiguration(
                columns=sg.HeatmapSideConfiguration(ticks_source=sg.TicksSource.GroupsTicks)
            ),
        ),
        "heatmap_graph(; entries = MatrixTitledData(; matrix = [1.0 2.0 3.0 4.0; 5.0 6.0 7.0 8.0]), "
        "columns = HeatmapSideData(; arrangement = ArrangementData(; "
        "groups = VectorOnlyData(; vector = [1, 1, 2, 2]))), "
        "configuration = HeatmapGraphConfiguration(; "
        "columns = HeatmapSideConfiguration(; ticks_source = GroupsTicks)))",
    ),
}


def _julia_figure_json(julia_code: str) -> str:
    # The JSON text of the figure of the graph built by the Julia code, as ``GraphFigure.to_json`` writes it.
    figure = from_json(str(_JULIA_TESTS.seval("graph_to_json(" + julia_code + ")")))
    figure.layout.template = "none"
    return figure.to_json()


def _values(values_data: sg.VectorTitledData) -> List[Any]:
    values = values_data.vector
    assert values is not None
    return list(values)


@pytest.mark.parametrize("name", sorted(GRAPHS.keys()))
def test_graph_matches_julia(name: str) -> None:
    graph, julia_code = GRAPHS[name]
    graph.validate()
    assert graph.compile().to_json() == _julia_figure_json(julia_code)


def test_heatmap_matrix_is_not_transposed() -> None:
    values = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    graph = sg.heatmap_graph(
        entries=sg.MatrixTitledData(matrix=values),
        rows=sg.HeatmapSideData(entities=sg.VectorEntitiesData(names=["r1", "r2"])),
        columns=sg.HeatmapSideData(entities=sg.VectorEntitiesData(names=["c1", "c2", "c3"])),
    )
    graph.validate()

    read_back = graph.data.entries.matrix
    assert read_back is not None
    assert read_back.shape == values.shape
    assert read_back[0, 2] == values[0, 2]


def test_configuration_is_shared_with_the_graph() -> None:
    configuration = sg.PointsGraphConfiguration()
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]), configuration=configuration
    )

    configuration.figure.size.width = 700
    assert graph.configuration.figure.size.width == 700


def test_legend_configuration() -> None:
    legend = sg.LegendConfiguration(show=True, width=100, height=0.5, column=2, order=0.5)
    assert (legend.show, legend.width, legend.height, legend.column, legend.order) == (True, 100, 0.5, 2, 0.5)
    configuration = sg.PointsGraphConfiguration(figure=sg.FigureConfiguration(legends_gap=20))
    configuration.points.colors.legend = legend
    assert configuration.points.colors.legend.column == 2
    assert configuration.figure.legends_gap == 20


def test_same_scale() -> None:
    assert not sg.PointsGraphConfiguration().same_scale
    assert sg.LineGraphConfiguration(same_scale=True).same_scale
    assert sg.LinesGraphConfiguration(same_scale=True).same_scale
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0]),
        configuration=sg.PointsGraphConfiguration(same_scale=True),
    )
    assert graph.compile().figure.layout.yaxis.scaleanchor == "x"


def test_ticks_digits() -> None:
    assert sg.ScaleConfiguration().ticks_digits is None
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0]),
        configuration=sg.PointsGraphConfiguration(
            x_axis=sg.AxisConfiguration(scale=sg.ScaleConfiguration(ticks_digits=2))
        ),
    )
    assert graph.configuration.x_axis.scale.ticks_digits == 2
    assert graph.compile().figure.layout.xaxis.tickformat == ".2f"


def test_outline() -> None:
    assert sg.ScattersConfiguration().outline_width == 1
    assert sg.ScattersConfiguration().outline_color == "white"
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0]),
        configuration=sg.PointsGraphConfiguration(
            points=sg.ScattersConfiguration(outline_width=2, outline_color="black")
        ),
    )
    assert graph.compile().figure.data[0].marker.line.width == 2
    assert graph.compile().figure.data[0].marker.line.color == "black"


def test_flip_axes() -> None:
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]), y=sg.VectorTitledData(vector=[4.0, 5.0, 6.0])
    )

    flipped = graph.flip_axes()
    assert _values(flipped.data.x) == [4.0, 5.0, 6.0]
    assert _values(graph.data.x) == [1.0, 2.0, 3.0]

    graph.flip_axes_in_place()
    assert _values(graph.data.x) == [4.0, 5.0, 6.0]


def test_enums_round_trip() -> None:
    configuration = sg.PointsGraphConfiguration(edges_style=sg.LineStyle.DashLine)
    assert configuration.edges_style == sg.LineStyle.DashLine
    assert configuration.edges_style != sg.LineStyle.SolidLine

    configuration.x_axis.scale.log_base = sg.LogBase.Log2Base
    assert configuration.x_axis.scale.log_base == sg.LogBase.Log2Base

    assert [member.name for member in sg.LineStyle] == ["SolidLine", "DashLine", "DotLine", "DashDotLine"]
    assert str(sg.LineStyle.DashLine) == "DashLine"


def test_none_clears_a_non_nothing_default() -> None:
    assert sg.LineConfiguration().style == sg.LineStyle.SolidLine
    assert sg.LineConfiguration(style=None).style is None


def test_sub_graphs() -> None:
    assert not sg.SeriesBarsGraphConfiguration().sub_graphs.separate
    sub_graphs = sg.DistributionsGraphConfiguration().sub_graphs
    assert sub_graphs.separate
    assert sub_graphs.gap == 10
    assert sub_graphs.minimal_size == 10
    configuration = sg.SeriesBarsGraphConfiguration(
        sub_graphs=sg.SubGraphsConfiguration(separate=True, gap=20, minimal_size=30)
    )
    assert configuration.sub_graphs.separate
    assert configuration.sub_graphs.gap == 20
    assert configuration.sub_graphs.minimal_size == 30


def test_axis_position() -> None:
    assert sg.AxisConfiguration().position == sg.AxisPosition.EdgePosition
    assert sg.PointsGraphConfiguration().x_axis.position == sg.AxisPosition.MinimumPosition
    assert sg.enums.AxisPosition.ValuePosition == sg.AxisPosition.ValuePosition
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        configuration=sg.PointsGraphConfiguration(
            y_axis=sg.AxisConfiguration(position=sg.AxisPosition.ValuePosition, position_value=2.0)
        ),
    )
    assert graph.configuration.y_axis.position == sg.AxisPosition.ValuePosition
    assert graph.configuration.y_axis.position_value == 2.0
    assert graph.compile().figure.layout.yaxis.anchor == "free"


def test_fonts() -> None:
    font = sg.FontConfiguration()
    assert (font.size, font.is_bold, font.is_italic) == (12, False, False)
    axis = sg.AxisConfiguration()
    assert (axis.ticks_font.size, axis.ticks_font.is_bold, axis.title_font.size, axis.title_font.is_bold) == (
        12,
        False,
        14,
        True,
    )
    assert (sg.FigureConfiguration().title_font.size, sg.FigureConfiguration().title_font.is_bold) == (17, True)
    legend = sg.LegendConfiguration()
    assert (legend.font.size, legend.font.is_bold, legend.title_font.size, legend.title_font.is_bold) == (
        12,
        False,
        14,
        True,
    )
    assert (
        sg.BarsGraphConfiguration().annotations_font.size,
        sg.BarsGraphConfiguration().annotations_font.is_bold,
    ) == (
        12,
        True,
    )
    assert sg.SeriesBarsGraphConfiguration().annotations_font.is_bold
    side = sg.HeatmapSideConfiguration(
        ticks_font=sg.FontConfiguration(size=8),
        title_font=sg.FontConfiguration(size=10),
        annotations_font=sg.FontConfiguration(size=9, is_italic=True),
    )
    assert (side.ticks_font.size, side.title_font.size, side.title_font.is_bold) == (8, 10, False)
    assert (side.annotations_font.size, side.annotations_font.is_bold, side.annotations_font.is_italic) == (
        9,
        False,
        True,
    )
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0]),
        configuration=sg.PointsGraphConfiguration(
            x_axis=sg.AxisConfiguration(ticks_font=sg.FontConfiguration(size=20, is_italic=True))
        ),
    )
    tick_font = graph.compile().figure.layout.xaxis.tickfont
    assert (tick_font.size, tick_font.weight, tick_font.style) == (20, "normal", "italic")


def test_relevant_fields() -> None:
    configuration = sg.PointsGraphConfiguration(x_axis=sg.AxisConfiguration(show_ticks=False))
    assert sg.is_specified_field(configuration, path="x_axis.show_ticks")
    assert not sg.is_specified_field(configuration, path="y_axis.show_ticks")
    assert not sg.is_relevant_field(configuration, path="x_axis.ticks_font.size")
    assert sg.is_relevant_field(configuration, path="x_axis.title_font.size")
    assert sg.is_relevant_field(configuration, path="y_axis.ticks_font.size")


def test_alternate_names() -> None:
    assert not sg.HeatmapSideConfiguration().alternate_names
    graph = sg.heatmap_graph(
        entries=sg.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])),
        rows=sg.HeatmapSideData(entities=sg.VectorEntitiesData(names=["R1", "R2"])),
        columns=sg.HeatmapSideData(entities=sg.VectorEntitiesData(names=["C1", "C2", "C3"])),
        configuration=sg.HeatmapGraphConfiguration(columns=sg.HeatmapSideConfiguration(alternate_names=True)),
    )
    assert graph.configuration.columns.alternate_names
    assert list(graph.compile().figure.layout.xaxis.ticktext) == ["C1", "C3"]


def test_bars_gap() -> None:
    assert sg.BarsConfiguration().gap == 2
    assert sg.BarsConfiguration(gap=5).gap == 5


def test_point_labels() -> None:
    assert [member.name for member in sg.LabelDirection][:2] == ["AnyDirection", "UpDirection"]
    labels = sg.PointsGraphConfiguration().labels
    assert (labels.font.size, labels.color, labels.background_color) == (12, "black", None)
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        points=sg.PointsData(
            entities=sg.VectorEntitiesData(names=["A", "B", "C"]),
            label_directions=[sg.LabelDirection.UpDirection, None, sg.LabelDirection.AnyDirection],
        ),
        configuration=sg.PointsGraphConfiguration(
            labels=sg.LabelsConfiguration(font=sg.FontConfiguration(size=10, is_bold=True))
        ),
    )
    label_directions = graph.data.points.label_directions
    assert label_directions is not None
    assert list(label_directions) == [sg.LabelDirection.UpDirection, None, sg.LabelDirection.AnyDirection]
    assert sorted(annotation.text for annotation in graph.compile().figure.layout.annotations) == ["A", "C"]
    assert (
        graph.compile().figure.layout.annotations[0].font.size,
        graph.compile().figure.layout.annotations[0].font.weight,
    ) == (10, "bold")


def test_annotations() -> None:
    graph = sg.heatmap_graph(
        entries=sg.MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]])),
        rows=sg.HeatmapSideData(
            annotations=[
                sg.AnnotationData(
                    values=sg.VectorTitledData(vector=["x", "y"], title="kind"),
                    colors=sg.ColorsConfiguration(palette={"x": "red", "y": "green"}),
                )
            ]
        ),
    )
    graph.validate()
    assert len(graph.data.rows.annotations) == 1
    assert graph.data.rows.annotations[0].values.title == "kind"
    assert _values(graph.data.rows.annotations[0].values) == ["x", "y"]


def test_heatmap_layout() -> None:
    # Columns 1 and 3 are close, as are 2 and 4, so a clustering pairs them and puts the close 2 and 3 side by side.
    values = np.array([[0.0, 5.0, 1.0, 6.0], [0.0, 5.0, 1.0, 6.0]])
    graph = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    assert graph.configuration.columns.tree_source is None
    assert graph.configuration.columns.order_source is None

    graph.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    assert graph.configuration.columns.order_source == sg.OrderSource.GruvaeusWainerTreeReorder
    clustered_order = list(graph.placement().columns.order)
    assert clustered_order in ([1, 3, 2, 4], [4, 2, 3, 1])
    tree = graph.placement().columns.hclust
    assert tree is not None

    # The order and the tree of one graph lay out another.
    other_graph = sg.heatmap_graph(
        entries=sg.MatrixTitledData(matrix=values),
        columns=sg.HeatmapSideData(
            entities=sg.VectorEntitiesData(order=clustered_order), arrangement=sg.ArrangementData(hclust=tree)
        ),
    )
    other_graph.validate()
    other_order = other_graph.data.columns.entities.order
    assert other_order is not None
    assert list(other_order) == clustered_order
    assert other_graph.data.columns.arrangement.hclust is not None
    assert list(other_graph.placement().columns.order) == clustered_order

    other_graph.configuration.columns.tree_source = sg.TreeSource.ClusteredTree
    other_graph.reset_placement()
    try:
        other_graph.validate()
        raise AssertionError("an invalid graph was accepted")
    except Exception as exception:  # pylint: disable=broad-exception-caught
        assert "arrangement.hclust" in str(exception)

    # Values order the columns by ascending value, and entries with the same value keep their order.
    ordered_graph = sg.heatmap_graph(
        entries=sg.MatrixTitledData(matrix=values),
        columns=sg.HeatmapSideData(arrangement=sg.ArrangementData(order_by=sg.VectorOnlyData(vector=[3, 1, 2, 1]))),
    )
    assert list(ordered_graph.placement().columns.order) == [2, 4, 3, 1]


def test_heatmap_banded_anti_robinson_order() -> None:
    # Columns 1 and 3 are close, as are 2 and 4, so the reordered tree puts the close 2 and 3 side by side.
    values = np.array([[0.0, 5.0, 1.0, 6.0], [0.0, 5.0, 1.0, 6.0]])
    graph = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    graph.configuration.columns.order_source = sg.OrderSource.BandedAntiRobinsonTreeReorder
    assert graph.configuration.columns.order_source == sg.OrderSource.BandedAntiRobinsonTreeReorder
    assert list(graph.placement().columns.order) in ([1, 3, 2, 4], [4, 2, 3, 1])
    assert graph.placement().columns.hclust is not None


def test_reuse_placement() -> None:
    entries = sg.MatrixTitledData(matrix=np.array([[0.0, 5.0, 1.0, 6.0], [0.0, 5.0, 1.0, 6.0]]))
    graph = sg.heatmap_graph(entries=entries)
    graph.configuration.rows.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    graph.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    clustered_order = list(graph.placement().columns.order)

    # Only the look changed, so the graph gets the same placement.
    new_graph = sg.heatmap_graph(entries=entries)
    new_graph.configuration.rows.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    new_graph.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    new_graph.configuration.columns.ticks_angle = 45
    new_graph.reuse_placement(graph)
    assert list(new_graph.placement().columns.order) == clustered_order

    # Other data, even with equal values, is placed again when needed. Both sides are clustered by it.
    other_graph = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=np.array(entries.matrix)))
    other_graph.configuration.rows.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    other_graph.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    other_graph.reuse_placement(graph)
    assert list(other_graph.placement().columns.order) == clustered_order


def test_clone_sharing_data() -> None:
    graph = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=np.array([[0.0, 5.0, 1.0, 6.0], [1.0, 6.0, 0.0, 5.0]])))
    graph.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    copied_graph = graph.clone_sharing_data()
    assert isinstance(copied_graph, sg.HeatmapGraph)
    clustered_order = list(graph.placement().columns.order)

    # The look of the copy changes alone, and the copy reuses the placement.
    copied_graph.configuration.columns.ticks_angle = 45
    assert graph.configuration.columns.ticks_angle is None
    copied_graph.reuse_placement(graph)
    assert list(copied_graph.placement().columns.order) == clustered_order


def test_heatmap_cell_size() -> None:
    # The two groups of columns are separated by a gap of 5 pixels.
    graph = sg.heatmap_graph(
        entries=sg.MatrixTitledData(matrix=np.zeros((3, 4))),
        columns=sg.HeatmapSideData(arrangement=sg.ArrangementData(groups=sg.VectorOnlyData(vector=[1, 1, 2, 2]))),
    )

    data_size = graph.data_size(cell_size=sg.MaybeFloatSize(width=2.5, height=3.3))
    assert (data_size.width, data_size.height) == (15, 10)

    cell_size = graph.cell_size(data_size=sg.PixelSize(15, 10))
    assert (cell_size.width, cell_size.height) == (2.5, float(np.float32(10.0 / 3)))

    data_size = graph.data_size(cell_size=cell_size)
    assert (data_size.width, data_size.height) == (15, 10)

    data_size = graph.data_size(cell_size=sg.MaybeFloatSize(width=50.0))
    assert (data_size.width, data_size.height) == (205, None)

    graph.configuration.figure.data_size = data_size
    assert graph.compile().sizes.data.width == 205


def test_linkage_matrix() -> None:
    values = np.array([[0.0, 5.0, 1.0, 6.0, 2.0], [0.0, 5.0, 1.0, 6.0, 3.0]])

    # A tree computed by Julia is a valid SciPy tree, whose leaves are the order the graph is shown in.
    graph = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    graph.configuration.columns.order_source = sg.OrderSource.GruvaeusWainerTreeReorder
    julia_tree = graph.placement().columns.hclust
    assert isinstance(julia_tree, np.ndarray)
    assert julia_tree.shape == (4, 4)
    assert sch.is_valid_linkage(julia_tree)
    assert list(sch.leaves_list(julia_tree) + 1) == list(graph.placement().columns.order)

    # A tree computed by SciPy lays out a graph in the order of its leaves, and comes back as it was given.
    scipy_tree = sch.linkage(values.T, method="average")
    expected_order = list(sch.leaves_list(scipy_tree) + 1)

    other = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    other.data.columns.arrangement.hclust = scipy_tree
    assert list(other.placement().columns.order) == expected_order
    assert np.array_equal(other.data.columns.arrangement.hclust, scipy_tree)

    arranged = sg.heatmap_graph(
        entries=sg.MatrixTitledData(matrix=values),
        columns=sg.HeatmapSideData(arrangement=sg.ArrangementData(hclust=scipy_tree)),
    )
    assert list(arranged.placement().columns.order) == expected_order

    put = sg.heatmap_graph(entries=sg.MatrixTitledData(matrix=values))
    sg.put_vector_tree_data(put.columns_side(), scipy_tree)
    assert list(put.placement().columns.order) == expected_order

    # A tree which crosses back and forth is the same tree.
    other.data.columns.arrangement.hclust = julia_tree
    assert np.array_equal(other.data.columns.arrangement.hclust, julia_tree)

    other.data.columns.arrangement.hclust = None
    assert other.data.columns.arrangement.hclust is None


def test_points_order() -> None:
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0]),
        y=sg.VectorTitledData(vector=[1.0, 2.0]),
        points=sg.PointsData(entities=sg.VectorEntitiesData(order=[2, 1])),
    )
    graph.validate()
    order = graph.data.points.entities.order
    assert order is not None
    assert list(order) == [2, 1]


def test_selection_round_trip() -> None:
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]))
    graph.data.selection.box = (0.5, 1.5, 0.5, 1.5)
    graph.validate()
    assert graph.data.selection.box == (0.5, 1.5, 0.5, 1.5)
    graph.data.selection.box = None
    graph.data.selection.polygon = [(0.0, 0.0), (2.0, 0.0), (1.0, 2.0)]
    graph.validate()
    assert graph.data.selection.polygon == [(0.0, 0.0), (2.0, 0.0), (1.0, 2.0)]


def test_invalid_graph_is_rejected() -> None:
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0]))
    try:
        graph.validate()
        raise AssertionError("an invalid graph was accepted")
    except Exception as exception:  # pylint: disable=broad-exception-caught
        assert "graph.data.y.vector" in str(exception)


def test_sizes() -> None:
    """
    The sizes of a compiled figure and of a drawing, and a figure too small for the graph is an error.
    """
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]))
    sizes = graph.compile().sizes
    assert isinstance(sizes, sg.GraphSizes)
    assert (sizes.figure.width, sizes.figure.height) == (700, 450)
    plot = sizes.plot
    assert isinstance(plot, sg.PixelRectangle)
    assert 0 < plot.left and plot.left + plot.width < 700 and 0 < plot.top and plot.top + plot.height < 450
    data = sizes.data
    assert (data.left, data.top, data.width, data.height) == (plot.left, plot.top, plot.width, plot.height)
    used_data = sizes.used_data
    assert isinstance(used_data, sg.PixelRectangle)
    assert (used_data.left, used_data.top, used_data.width, used_data.height) == (
        data.left,
        data.top,
        data.width,
        data.height,
    )
    assert sizes.net_data.width == plot.width
    assert sizes.minimal.width == 700 - plot.width + graph.configuration.figure.minimal_net_data_size.width
    rectangle = sg.PixelRectangle(left=1, top=2, width=3, height=4)
    assert (rectangle.left, rectangle.top, rectangle.width, rectangle.height) == (1, 2, 3, 4)
    graph.configuration.figure.size.width = sizes.minimal.width - 1
    with pytest.raises(Exception, match="too low graph.configuration.figure.size.width"):
        graph.compile()

    # The size of the data area may be given instead of the figure's.
    graph.configuration.figure.size = sg.MaybePixelSize()
    graph.configuration.figure.data_size = sg.MaybePixelSize(width=300)
    assert graph.compile().sizes.data.width == 300
    drawing_sizes = graph.render(format=sg.DrawingFormat.PngFormat).sizes
    assert drawing_sizes is not None and drawing_sizes.data.width == 300
    assert graph.render(format=sg.DrawingFormat.HtmlFormat).sizes is None


def test_standalone_html() -> None:
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]))
    drawing = graph.render(format=sg.DrawingFormat.StandaloneHtmlFormat)
    assert drawing.format == sg.DrawingFormat.StandaloneHtmlFormat
    html = drawing.content
    assert isinstance(html, str)
    assert "plotly.js v4.3.1" in html
    assert 'src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min' not in html


def test_fig_has_no_template() -> None:
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]))
    template = graph.compile().figure.layout.template
    assert not template.data.bar
    assert not template.layout.plot_bgcolor


def test_scripted_json() -> None:
    graph = sg.heatmap_graph()
    sg.put_matrix_data(graph.entries_matrix_fields(), np.array([[1.0, 2.0], [3.0, 4.0]]), title="V")
    assert '"text"' in graph.compile().to_json()
    scripted_json, sizes = graph._compile_scripted()  # pylint: disable=protected-access
    assert '"text"' not in scripted_json
    assert "some_graphs_hovers" in scripted_json
    assert (sizes.figure.width, sizes.figure.height) == (700, 450)


def test_old_plotly_js_is_rejected() -> None:
    sg.common._check_plotly_js_version("4.1.1")  # pylint: disable=protected-access
    sg.common._check_plotly_js_version("3.1.0")  # pylint: disable=protected-access
    try:
        sg.common._check_plotly_js_version("3.0.2")  # pylint: disable=protected-access
        raise AssertionError("an old plotly.js was accepted")
    except ImportError as exception:
        assert "plotly.js 3.0.2" in str(exception)
        assert "at least 3.1.0" in str(exception)


def test_images() -> None:
    configuration = sg.PointsGraphConfiguration(
        figure=sg.FigureConfiguration(size=sg.MaybePixelSize(width=300, height=200))
    )
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]), configuration=configuration
    )
    svg = graph.render(format=sg.DrawingFormat.SvgFormat).content
    assert isinstance(svg, str)
    assert svg.startswith("<svg")
    assert 'width="300"' in svg
    png = graph.render(format=sg.DrawingFormat.PngFormat).content
    assert isinstance(png, bytes)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_drawings() -> None:
    # Each format's content is what a file of the format holds.
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]))
    starts = {
        sg.DrawingFormat.PngFormat: b"\x89PNG",
        sg.DrawingFormat.SvgFormat: "<svg",
        sg.DrawingFormat.PdfFormat: b"%PDF",
        sg.DrawingFormat.HtmlFormat: "<!doctype html>",
        sg.DrawingFormat.StandaloneHtmlFormat: "<!doctype html>",
    }
    for drawing_format, start in starts.items():
        drawing = graph.render(format=drawing_format)
        assert drawing.format == drawing_format
        assert isinstance(drawing.content, type(start))
        assert drawing.content.lstrip().startswith(start)  # type: ignore
        assert (drawing.sizes is None) == drawing_format.value.endswith("HtmlFormat")
        assert drawing.graph_kind == "PointsGraph"
    assert graph.compile().graph_kind == "PointsGraph"
    for wrong_format in ("png", "jpg"):
        with pytest.raises(ValueError, match=f"^format: expected a DrawingFormat, got str: '{wrong_format}'$"):
            graph.render(format=wrong_format)  # type: ignore


def test_figure_is_a_plotly_figure() -> None:
    configuration = sg.PointsGraphConfiguration(figure=sg.FigureConfiguration(size=sg.MaybePixelSize(width=800)))
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        figure_title="t",
        configuration=configuration,
    )

    graph_figure = graph.compile()
    assert isinstance(graph_figure, sg.GraphFigure)
    figure = graph_figure.figure
    assert isinstance(figure, go.Figure)
    assert graph_figure.sizes.figure.width == 800
    assert from_json(graph_figure.to_json()).layout.width == 800
    assert len(figure.data) == 1
    assert len(figure.data[0].x) == 3
    assert figure.layout.width == 800
    assert figure.layout.title.text == "t"


def test_palette_order_is_legend_order() -> None:
    configuration = sg.PointsGraphConfiguration()
    configuration.points.colors.palette = {"c": "red", "a": "green", "b": "blue"}
    configuration.points.colors.legend.show = True
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        points=sg.PointsData(colors=sg.VectorTitledData(vector=["a", "b", "c"])),
        configuration=configuration,
    )
    assert [trace.name for trace in graph.compile().figure.data if trace.name in ("a", "b", "c")] == ["c", "a", "b"]


def test_automatic_colors_empty_color() -> None:
    assert sg.EMPTY_CATEGORY_COLOR == "grey"
    assert sg.AutomaticColors().empty_color == sg.EMPTY_CATEGORY_COLOR
    assert sg.AutomaticColors(empty_color=None).empty_color is None
    configuration = sg.PointsGraphConfiguration()
    configuration.points.colors.palette = sg.AutomaticColors(empty_color="black")
    graph = sg.points_graph(
        x=sg.VectorTitledData(vector=[1.0, 2.0, 3.0]),
        y=sg.VectorTitledData(vector=[1.0, 4.0, 9.0]),
        points=sg.PointsData(colors=sg.VectorTitledData(vector=["a", "", "b"])),
        configuration=configuration,
    )
    # The empty value's trace takes no default color, so the trace after it gets Plotly's second default color.
    assert [trace.marker.color for trace in graph.compile().figure.data] == [None, "black", "#ff7f0e"]


def test_categorical_palette() -> None:
    # The helpers' fixture checks the palette itself. This checks the wrapper gives the generated palette.
    palette = sg.categorical_palette(["c", "", "a"], palette="Viridis", empty_color="black")
    assert isinstance(palette, schema.ComputedCategoricalPalette)
    assert palette.empty_color == "black"


def test_bare_graph_shows_its_type() -> None:
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]))
    assert repr(graph).endswith("PointsGraph (use .show() to show the graph)")
    assert not hasattr(graph, "_repr_mimebundle_")


def test_missing_attributes_raise_attribute_error() -> None:
    graph = sg.points_graph(x=sg.VectorTitledData(vector=[1.0, 2.0]), y=sg.VectorTitledData(vector=[1.0, 2.0]))
    # IPython probes for such names to decide how to display a value, and expects an ``AttributeError``.
    for name in ("_ipython_canary_method_should_not_exist_", "_repr_html_", "no_such_field"):
        try:
            getattr(graph, name)
            raise AssertionError(f"accessing {name} did not raise")
        except AttributeError:
            pass
