"""
Test the generated graphs against the juliacall graphs of ``test_graphs`` (framework-S-PY-7, parity with the juliacall
somegraphspy).

Each graph of ``test_graphs.GRAPHS`` has a twin here, built by the generated builders with the same values. The twin's
figure (compiled through Julia, by the graph operations which somegraphspy registers) must be the juliacall graph's.
"""

# pylint: disable=missing-function-docstring

import json
from typing import Any
from typing import Dict

import numpy as np
import pytest

import somegraphspy.somegraphs_schema as schema

from .test_graphs import GRAPHS

#: The generated twin of each graph of ``test_graphs.GRAPHS``.
TWINS = {
    "points": schema.points_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorValuesData(vector=[1.0, 4.0, 9.0]),
        figure_title="t",
    ),
    "points_box": schema.points_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorValuesData(vector=[1.0, 4.0, 9.0]),
        selection=schema.SelectionData(box=(1.5, 3.0, 2.0, 9.0)),
    ),
    "points_polygon": schema.points_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0, 3.0]),
        y=schema.VectorValuesData(vector=[1.0, 4.0, 9.0]),
        selection=schema.SelectionData(polygon=[(1.0, 0.0), (3.0, 5.0), (2.0, 10.0)]),
    ),
    "line": schema.line_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0, 3.0]), y=schema.VectorValuesData(vector=[1.0, 4.0, 9.0])
    ),
    "lines": schema.lines_graph(
        lines=[
            schema.LineData(x=schema.VectorValuesData(vector=[1.0, 2.0]), y=schema.VectorValuesData(vector=[1.0, 2.0])),
            schema.LineData(x=schema.VectorValuesData(vector=[1.0, 3.0]), y=schema.VectorValuesData(vector=[2.0, 4.0])),
        ]
    ),
    "bars": schema.bars_graph(
        values=schema.VectorValuesData(vector=[1.0, 2.0, 3.0]), bars=schema.VectorEntitiesData(names=["a", "b", "c"])
    ),
    "series_bars": schema.series_bars_graph(
        series=[
            schema.SeriesData(values=schema.VectorValuesData(vector=[1.0, 2.0])),
            schema.SeriesData(values=schema.VectorValuesData(vector=[3.0, 4.0])),
        ],
        bars=schema.VectorEntitiesData(names=["a", "b"]),
    ),
    "series_bars_hovers": schema.series_bars_graph(
        series=[
            schema.SeriesData(
                values=schema.VectorValuesData(vector=[1.0, 2.0]),
                bars=schema.VectorEntitiesData(hover_lines=[["a1", "b1"]]),
            ),
            schema.SeriesData(
                values=schema.VectorValuesData(vector=[3.0, 4.0]),
                bars=schema.VectorEntitiesData(hover_lines=[["a2", "b2"]]),
            ),
        ],
        bars=schema.VectorEntitiesData(names=["a", "b"]),
    ),
    "distribution": schema.distribution_graph(
        distribution=schema.DistributionData(values=schema.VectorValuesData(vector=[0.0, 0.0, 1.0, 1.0, 1.0, 3.0]))
    ),
    "distributions": schema.distributions_graph(
        distributions=[
            schema.DistributionData(values=schema.VectorValuesData(vector=[0.0, 1.0, 1.0, 2.0])),
            schema.DistributionData(values=schema.VectorValuesData(vector=[1.0, 2.0, 2.0, 3.0])),
        ]
    ),
    "heatmap": schema.heatmap_graph(
        entries=schema.MatrixValuesData(matrix=np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]))
    ),
    "heatmap_groups_ticks": schema.heatmap_graph(
        entries=schema.MatrixValuesData(matrix=np.array([[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]])),
        columns=schema.HeatmapSideData(
            arrangement=schema.ArrangementData(groups=schema.VectorValuesData(vector=[1, 1, 2, 2]))
        ),
        configuration=schema.HeatmapGraphConfiguration(
            columns=schema.HeatmapSideConfiguration(ticks_source=schema.TicksSource.GroupsTicks)
        ),
    ),
}


def test_every_graph_has_a_twin() -> None:
    assert sorted(TWINS) == sorted(GRAPHS)


def _drawn_figure(figure_json: str) -> Dict[str, Any]:
    # The figure of the JSON text, less its layout's ``uirevision``. The revision hashes the bytes of the data arrays,
    # and the schema sends a list of floats as ``float32`` and of ints as ``int32``, where juliacall sends ``Float64``
    # and ``Int64``. The revision only tells one figure of a graph from the next, so it isn't part of what is drawn.
    figure = json.loads(figure_json)
    revision = figure["layout"].pop("uirevision")
    assert isinstance(revision, str) and len(revision) == 16
    return figure


@pytest.mark.parametrize("name", sorted(GRAPHS.keys()))
def test_twin_matches_the_juliacall_graph(name: str) -> None:
    graph, _julia_code = GRAPHS[name]
    assert _drawn_figure(TWINS[name].compile().to_json()) == _drawn_figure(graph.compile().to_json())
