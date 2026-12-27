"""
Make the calls of a typical session (for internal use).

The Julia package ``SomeGraphsPy`` runs this while it is precompiled, so the code these calls compile is cached, and a
session does not compile it again. It is not part of the API, so the package does not import it.
"""

import numpy as np

from . import somegraphs_schema as schema
from .bars import SeriesData
from .bars import bars_graph
from .bars import series_bars_graph
from .common import ArrangementData
from .common import AxisConfiguration
from .common import MatrixTitledData
from .common import MaybeFloatSize
from .common import PixelSize
from .common import SizesConfiguration
from .common import VectorEntitiesData
from .common import VectorOnlyData
from .common import VectorTitledData
from .common import is_relevant_field
from .distributions import DistributionData
from .distributions import distribution_graph
from .distributions import distributions_graph
from .heatmaps import HeatmapGraphConfiguration
from .heatmaps import HeatmapSideConfiguration
from .heatmaps import HeatmapSideData
from .heatmaps import TicksSource
from .heatmaps import heatmap_graph
from .julia_bridge import _julia_call
from .julia_import import jl
from .scatters import LineData
from .scatters import line_graph
from .scatters import lines_graph
from .scatters import points_graph
from .somegraphs_schema import PointsGraph
from .sources import visit_graph_parts

__all__ = ["run_workload"]


def run_workload() -> None:
    """
    Make the calls of a typical session, building and showing a small graph of each kind (for internal use).
    """
    values = np.array([1.0, 2.0, 3.0], dtype="float32")
    graphs = [
        points_graph(x=VectorTitledData(vector=values), y=VectorTitledData(vector=[1.0, 4.0, 9.0])),
        line_graph(x=VectorTitledData(vector=[1.0, 2.0, 3.0]), y=VectorTitledData(vector=values)),
        lines_graph(
            lines=[
                LineData(x=VectorTitledData(vector=[1.0, 2.0]), y=VectorTitledData(vector=[1.0, 2.0])),
                LineData(x=VectorTitledData(vector=[1.0, 3.0]), y=VectorTitledData(vector=[2.0, 4.0])),
            ]
        ),
        bars_graph(values=VectorTitledData(vector=values), bars=VectorEntitiesData(names=["a", "b", "c"])),
        series_bars_graph(
            series=[
                SeriesData(values=VectorTitledData(vector=[1.0, 2.0])),
                SeriesData(values=VectorTitledData(vector=[3.0, 4.0])),
            ],
            bars=VectorEntitiesData(names=["a", "b"]),
        ),
        distribution_graph(distribution=DistributionData(values=VectorTitledData(vector=values))),
        distributions_graph(
            distributions=[
                DistributionData(values=VectorTitledData(vector=[0.0, 1.0, 1.0, 2.0])),
                DistributionData(values=VectorTitledData(vector=[1.0, 2.0, 2.0, 3.0])),
            ]
        ),
        heatmap_graph(entries=MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], dtype="float32"))),
        # The tick labels are the groups of the columns, given as Python strings.
        heatmap_graph(
            entries=MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], dtype="float32")),
            columns=HeatmapSideData(arrangement=ArrangementData(groups=VectorOnlyData(vector=["a", "a", "b"]))),
            configuration=HeatmapGraphConfiguration(
                columns=HeatmapSideConfiguration(ticks_source=TicksSource.GroupsTicks)
            ),
        ),
    ]
    for graph in graphs:
        # An editor reads a graph's data, and the entities of a points graph (to select points).
        _ = graph.data
        graph.validate()
        figure = graph.compile()
        _ = figure.to_json()
        # An editor reads the laid out sizes and the configured ones.
        _ = figure.sizes.figure
        _ = graph.configuration.figure.size
        _ = graph._compile_scripted()  # pylint: disable=protected-access
        for drawing_format in (schema.DrawingFormat.HtmlFormat, schema.DrawingFormat.StandaloneHtmlFormat):
            _ = graph.render(format=drawing_format)
        # A static image would start a headless Chrome while this is precompiled. So this makes only the graph's page
        # message, which an image is drawn from.
        _ = jl.SomeGraphs.Images.page_message(graph.jl_obj)
        # A tweak changes only the fields of the axes which the graph draws. An editor reads their flags.
        for name, annotation in type(graph.configuration).__annotations__.items():
            if annotation is AxisConfiguration:
                _ = getattr(graph.configuration, name).show_ticks
                for field in ("ticks_font.size", "title_font.size", "ticks_angle"):
                    _ = is_relevant_field(graph.configuration, path=f"{name}.{field}")
        # A tweak visits the parts of the graph (e.g., to hide its legends).
        visit_graph_parts(lambda _part: None, graph)
        jl.SomeGraphsPy._precompile_graph_parts(graph.jl_obj)  # pylint: disable=protected-access
    _ = graphs[0].data.points.entities
    _ = is_relevant_field(graphs[-1].configuration, path="columns.ticks_angle")

    # An editor converts between the sizes of a heatmap's data area and of its cells.
    heatmap = heatmap_graph(entries=MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]], dtype="float32")))
    copied_heatmap = heatmap.clone_sharing_data()
    data_size = heatmap.compile().sizes.data
    cell_size = heatmap.cell_size(data_size=PixelSize(data_size.width, data_size.height))
    _ = heatmap.data_size(cell_size=cell_size)
    for maybe_cell_size in (
        MaybeFloatSize(width=2.5, height=3.5),
        MaybeFloatSize(width=2.5),
        MaybeFloatSize(height=3.5),
    ):
        _ = heatmap.data_size(cell_size=maybe_cell_size)

    # An editor changes only the look of a copy of a heatmap, which reuses its placement.
    copied_heatmap.reuse_placement(heatmap)

    # metacellswidgets makes the default sizes configuration when it is imported.
    _ = SizesConfiguration()

    # metacellsgraphspy's puts fill the sinks of a generated graph through the bridge, and its builders return graphs.
    bridged_graph = PointsGraph()
    bridged_sinks = (bridged_graph.points_colors_vector_fields(), bridged_graph.points_sizes_vector_fields())
    _julia_call(jl.SomeGraphs.put_vector_data_b, bridged_sinks, [1.0, 2.0], title="Value")
    _ = _julia_call(jl.SomeGraphs.points_graph, figure_title="Title")

    # A generated graph compiles and renders by the graph operations which somegraphspy registers.
    generated_graph = PointsGraph(
        data=schema.PointsGraphData(x=schema.VectorTitledData(vector=values), y=schema.VectorTitledData(vector=values))
    )
    _ = generated_graph.compile(size=schema.MaybePixelSize(width=800))
    for generated_format in (schema.DrawingFormat.HtmlFormat, schema.DrawingFormat.StandaloneHtmlFormat):
        _ = generated_graph.render(format=generated_format)

    # A generated heatmap converts between the sizes of its data area and of its cells, by the graph operations.
    generated_heatmap = schema.HeatmapGraph(
        data=schema.HeatmapGraphData(
            entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]], dtype="float32"))
        )
    )
    generated_cell_size = generated_heatmap.cell_size(data_size=(100, 50))
    for generated_maybe_cell_size in ((generated_cell_size.width, generated_cell_size.height), (2.5, None)):
        _ = generated_heatmap.data_size(cell_size=generated_maybe_cell_size)
