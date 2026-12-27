"""
Make the calls of a typical session (for internal use).

The Julia package ``SomeGraphsPy`` runs this while it is precompiled, so the code these calls compile is cached, and a
session does not compile it again. It is not part of the API, so the package does not import it.
"""

import numpy as np

from . import somegraphs_schema as schema
from .julia_bridge import _julia_call
from .julia_bridge import _julia_graph
from .julia_import import jl

__all__ = ["run_workload"]


def run_workload() -> None:
    """
    Make the calls of a typical session, building and showing a small graph of each kind (for internal use).
    """
    values = np.array([1.0, 2.0, 3.0], dtype="float32")
    graphs = [
        schema.points_graph(
            x=schema.VectorTitledData(vector=values), y=schema.VectorTitledData(vector=[1.0, 4.0, 9.0])
        ),
        schema.line_graph(x=schema.VectorTitledData(vector=[1.0, 2.0, 3.0]), y=schema.VectorTitledData(vector=values)),
        schema.lines_graph(
            lines=[
                schema.LineData(
                    x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[1.0, 2.0])
                ),
                schema.LineData(
                    x=schema.VectorTitledData(vector=[1.0, 3.0]), y=schema.VectorTitledData(vector=[2.0, 4.0])
                ),
            ]
        ),
        schema.bars_graph(
            values=schema.VectorTitledData(vector=values), bars=schema.VectorEntitiesData(names=["a", "b", "c"])
        ),
        schema.series_bars_graph(
            series=[
                schema.SeriesData(values=schema.VectorTitledData(vector=[1.0, 2.0])),
                schema.SeriesData(values=schema.VectorTitledData(vector=[3.0, 4.0])),
            ],
            bars=schema.VectorEntitiesData(names=["a", "b"]),
        ),
        schema.distribution_graph(distribution=schema.DistributionData(values=schema.VectorTitledData(vector=values))),
        schema.distributions_graph(
            distributions=[
                schema.DistributionData(values=schema.VectorTitledData(vector=[0.0, 1.0, 1.0, 2.0])),
                schema.DistributionData(values=schema.VectorTitledData(vector=[1.0, 2.0, 2.0, 3.0])),
            ]
        ),
        schema.heatmap_graph(
            entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], dtype="float32"))
        ),
        # The tick labels are the groups of the columns, given as Python strings.
        schema.heatmap_graph(
            entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], dtype="float32")),
            columns=schema.HeatmapSideData(
                arrangement=schema.ArrangementData(groups=schema.VectorOnlyData(vector=["a", "a", "b"]))
            ),
            configuration=schema.HeatmapGraphConfiguration(
                columns=schema.HeatmapSideConfiguration(ticks_source=schema.TicksSource.GroupsTicks)
            ),
        ),
    ]
    for graph in graphs:
        figure = graph.compile()
        _ = figure.to_json()
        for drawing_format in (schema.DrawingFormat.HtmlFormat, schema.DrawingFormat.StandaloneHtmlFormat):
            _ = graph.render(format=drawing_format)
        # A static image would start a headless Chrome while this is precompiled. So this makes only the graph's page
        # message, which an image is drawn from.
        _ = jl.SomeGraphs.Images.page_message(_julia_graph(graph))

    # A heatmap converts between the sizes of its data area and of its cells, by the graph operations.
    heatmap = schema.HeatmapGraph(
        data=schema.HeatmapGraphData(
            entries=schema.MatrixTitledData(matrix=np.array([[1.0, 2.0], [3.0, 4.0]], dtype="float32"))
        )
    )
    data_size = heatmap.compile().sizes.data
    cell_size = heatmap.cell_size(data_size=(data_size.width, data_size.height))
    for maybe_cell_size in ((cell_size.width, cell_size.height), (2.5, None), (None, 3.5)):
        _ = heatmap.data_size(cell_size=maybe_cell_size)

    # metacellsgraphspy's puts fill the sinks of a generated graph through the bridge, and its builders return graphs.
    bridged_graph = schema.PointsGraph()
    bridged_sinks = (bridged_graph.points_colors_vector_fields(), bridged_graph.points_sizes_vector_fields())
    _julia_call(jl.SomeGraphs.put_vector_data_b, bridged_sinks, [1.0, 2.0], title="Value")
    _ = _julia_call(jl.SomeGraphs.points_graph, figure_title="Title")

    # A graph compiles at a given size.
    _ = graphs[0].compile(size=schema.MaybePixelSize(width=800))
