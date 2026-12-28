"""
Do the graph operations which the generated module of the schema writes by hand, and the bodies of its functions (see
its ``set_graph_operations`` and ``GraphOperations``). ``somegraphspy`` sets a :py:obj:`GraphOperationsCode` as their
code when it is imported, and doesn't re-export it.
"""

import json
from os import PathLike
from types import EllipsisType
from typing import TYPE_CHECKING
from typing import Any

import numpy as np
import numpy.typing as npt

from .export_driver import export_call
from .graph_drawings import _cell_size
from .graph_drawings import _compile
from .graph_drawings import _data_size
from .graph_drawings import _render
from .graph_drawings import _save
from .graph_drawings import _show
from .helper_bodies import HelperBodies
from .pages import page_message
from .somegraphs_schema import BandsConfiguration
from .somegraphs_schema import BandsData
from .somegraphs_schema import DrawingFormat
from .somegraphs_schema import FloatSize
from .somegraphs_schema import Graph
from .somegraphs_schema import HeatmapGraph
from .somegraphs_schema import LabelDirection
from .somegraphs_schema import LineGraph
from .somegraphs_schema import LinesGraph
from .somegraphs_schema import MatrixEntitiesData
from .somegraphs_schema import MatrixHoverTexts
from .somegraphs_schema import MatrixHoverValues
from .somegraphs_schema import MaybeFloatSize
from .somegraphs_schema import MaybePixelSize
from .somegraphs_schema import PixelSize
from .somegraphs_schema import PointsGraph
from .somegraphs_schema import SelectionData
from .somegraphs_schema import VectorEntitiesData
from .somegraphs_schema import VectorHoverTexts
from .somegraphs_schema import to_wire
from .sources import SchemaSourcesBodies
from .sources import _add_matrix_hover_line
from .sources import _add_vector_hover_line
from .sources import _clone_sharing_data

if TYPE_CHECKING:
    from .common import Drawing
    from .common import GraphFigure

__all__ = ["GraphOperationsCode"]


class GraphOperationsCode(SchemaSourcesBodies, HelperBodies):
    """
    The code of the graph operations which the generated module of the schema writes by hand, and of the bodies of its
    functions (see its ``GraphOperations``). The bodies of the puts, gets, copies and visits are those of
    :py:obj:`~somegraphspy.sources.SchemaSourcesBodies`, and those of the helpers are those of
    :py:obj:`~somegraphspy.helper_bodies.HelperBodies`. A computed default which the caller leaves out arrives as
    ``...``, and gets its default here.
    """

    def flip_axes(self, graph: Graph) -> Graph:
        """The body of ``Graph.flip_axes``: a new graph with the axes flipped, which shares the graph's data."""
        return _flip_axes_in_place(_clone_sharing_data(graph))

    def flip_axes_in_place(self, graph: Graph) -> Graph:
        """The body of ``Graph.flip_axes_in_place``."""
        return _flip_axes_in_place(graph)

    def clone_sharing_data(self, graph: Graph) -> Graph:
        """The body of ``Graph.clone_sharing_data``."""
        return _clone_sharing_data(graph)

    def validate(self, graph: Graph) -> None:
        """
        The body of ``Graph.validate``, by the ``validate`` call of the SomeGraphs page (through the export driver). An
        invalid graph raises a ``ValueError``.
        """
        export_call("validate", [json.loads(page_message(to_wire(graph, name="graph")))])

    def compile(self, graph: Graph, *, size: MaybePixelSize | tuple[Any, ...] | EllipsisType) -> "GraphFigure":
        """The body of ``Graph.compile``."""
        return _compile(graph, size=size)

    def render(
        self,
        graph: Graph,
        *,
        format: DrawingFormat,  # pylint: disable=redefined-builtin
        size: MaybePixelSize | tuple[Any, ...] | EllipsisType,
    ) -> "Drawing":
        """The body of ``Graph.render``."""
        return _render(graph, format=format, size=size)

    def show(
        self,
        graph: Graph,
        *,
        format: DrawingFormat | EllipsisType,  # pylint: disable=redefined-builtin
        directory: str | PathLike[str] | None | EllipsisType,
        base_path: str | PathLike[str] | EllipsisType,
        size: MaybePixelSize | tuple[Any, ...] | EllipsisType,
    ) -> "Drawing":
        """The body of ``Graph.show``."""
        return _show(graph, format=format, directory=directory, base_path=base_path, size=size)

    def save(
        self,
        graph: Graph,
        *,
        format: DrawingFormat | EllipsisType,  # pylint: disable=redefined-builtin
        directory: str | PathLike[str] | None | EllipsisType,
        base_path: str | PathLike[str] | EllipsisType,
        size: MaybePixelSize | tuple[Any, ...] | EllipsisType,
    ) -> None:
        """The body of ``Graph.save``."""
        _save(graph, format=format, directory=directory, base_path=base_path, size=size)

    def data_size(self, graph: HeatmapGraph, *, cell_size: MaybeFloatSize | tuple[Any, ...]) -> MaybePixelSize:
        """The body of ``HeatmapGraph.data_size``."""
        return _data_size(graph, cell_size=cell_size)

    def cell_size(self, graph: HeatmapGraph, *, data_size: PixelSize | tuple[Any, ...]) -> FloatSize:
        """The body of ``HeatmapGraph.cell_size``."""
        return _cell_size(graph, data_size=data_size)

    def add_hovers(
        self, entities: VectorEntitiesData | MatrixEntitiesData, hovers: npt.ArrayLike, *, title: str | None
    ) -> None:
        """
        The body of ``VectorEntitiesData.add_hovers`` and ``MatrixEntitiesData.add_hovers``: a line of the text of each
        entity, prefixed by the ``title`` (if any) as ``title: text``. The struct of the line converts and checks the
        texts: an array for the entities of a vector, and a matrix (or a sequence of rows) for the cells of a matrix.
        """
        if isinstance(entities, VectorEntitiesData):
            vector_line = VectorHoverTexts(texts=hovers)
            vector_line.texts = _titled_hovers(vector_line.texts, title)
            _add_vector_hover_line(entities, vector_line)
        elif isinstance(entities, MatrixEntitiesData):
            matrix_line = MatrixHoverTexts(texts=hovers)
            matrix_line.texts = _titled_hovers(matrix_line.texts, title)
            _add_matrix_hover_line(entities, matrix_line)
        else:
            raise ValueError(f"can't add hovers to a {type(entities).__name__}, which isn't entities")


# Each label direction mirrored across the rising diagonal, which is what swapping X and Y does to it. The directions
# which aren't listed stay as they are.
_FLIPPED_LABEL_DIRECTIONS = {
    LabelDirection.UpDirection: LabelDirection.RightDirection,
    LabelDirection.RightDirection: LabelDirection.UpDirection,
    LabelDirection.DownRightDirection: LabelDirection.UpLeftDirection,
    LabelDirection.UpLeftDirection: LabelDirection.DownRightDirection,
    LabelDirection.DownDirection: LabelDirection.LeftDirection,
    LabelDirection.LeftDirection: LabelDirection.DownDirection,
    LabelDirection.AwayFromTopLeftDirection: LabelDirection.AwayFromBottomRightDirection,
    LabelDirection.AwayFromBottomRightDirection: LabelDirection.AwayFromTopLeftDirection,
    LabelDirection.TowardsTopLeftDirection: LabelDirection.TowardsBottomRightDirection,
    LabelDirection.TowardsBottomRightDirection: LabelDirection.TowardsTopLeftDirection,
}


# Flip the axes of a graph in place: X and Y of a points, line or lines graph, or the rows and the columns of a heatmap
# graph. A flip changes the graph's own structs. It never changes an array in place, so a clone which shares the data
# may be flipped.
def _flip_axes_in_place(graph: Graph) -> Graph:
    if isinstance(graph, PointsGraph):
        _flip_points_graph(graph)
    elif isinstance(graph, LineGraph):
        _flip_line_graph(graph)
    elif isinstance(graph, LinesGraph):
        _flip_lines_graph(graph)
    elif isinstance(graph, HeatmapGraph):
        _flip_heatmap_graph(graph)
    else:
        raise ValueError(f"can't flip the axes of a {type(graph).__name__}, which has no axes to flip")
    return graph


# Flip X and Y of a points graph: its values, axes and bands, the directions of its labels, and its selection.
def _flip_points_graph(graph: PointsGraph) -> None:
    data = graph.data
    data.x, data.y = data.y, data.x
    _flip_selection(data.selection)
    directions = data.points.label_directions
    if directions is not None:
        data.points.label_directions = [
            None if direction is None else _FLIPPED_LABEL_DIRECTIONS.get(direction, direction)
            for direction in directions
        ]
    _flip_axes_and_bands(graph)


# Flip X and Y of a line graph: its values, axes and bands.
def _flip_line_graph(graph: LineGraph) -> None:
    data = graph.data
    data.x, data.y = data.y, data.x
    _flip_axes_and_bands(graph)


# Flip X and Y of a lines graph: the values of each line, its axes and its bands.
def _flip_lines_graph(graph: LinesGraph) -> None:
    for line in graph.data.lines:
        line.x, line.y = line.y, line.x
    _flip_axes_and_bands(graph)


# Flip the axes and the bands of a points, line or lines graph: its X and Y axes swap, its vertical and horizontal
# bands swap, and its diagonal bands flip across the X = Y line.
def _flip_axes_and_bands(graph: PointsGraph | LineGraph | LinesGraph) -> None:
    data = graph.data
    configuration = graph.configuration
    configuration.x_axis, configuration.y_axis = configuration.y_axis, configuration.x_axis
    data.vertical_bands, data.horizontal_bands = data.horizontal_bands, data.vertical_bands
    configuration.vertical_bands, configuration.horizontal_bands = (
        configuration.horizontal_bands,
        configuration.vertical_bands,
    )
    _flip_diagonal_bands(
        data.diagonal_bands,
        configuration.diagonal_bands,
        is_log=configuration.x_axis.scale.log_base is not None,
    )


# Flip diagonal bands across the X = Y line. A band's line is Y = X + offset. The low band is below its line, and the
# high band above it, so the two swap. Each offset is negated on a linear scale, and inverted on a log scale, where it
# is a fold. Both axes have the same scale.
def _flip_diagonal_bands(data: BandsData, configuration: BandsConfiguration, *, is_log: bool) -> None:
    def flipped(offset: float | None) -> float | None:
        if offset is None:
            return None
        if is_log:
            return 1 / offset
        # ``0 - offset`` rather than ``-offset``, so an offset of 0 stays 0 rather than -0.
        return 0 - offset

    data.low_offset, data.middle_offset, data.high_offset = (
        flipped(data.high_offset),
        flipped(data.middle_offset),
        flipped(data.low_offset),
    )
    configuration.low, configuration.high = configuration.high, configuration.low
    for band in (configuration.low, configuration.middle, configuration.high):
        band.offset = flipped(band.offset)


# Flip the rows and the columns of a heatmap graph: its sides, and the transpose of its entries, of the hover lines of
# its cells, and of the ``arrange_by`` of each side. A transpose shares the values of its matrix.
def _flip_heatmap_graph(graph: HeatmapGraph) -> None:
    data = graph.data
    configuration = graph.configuration
    entries = data.entries
    if entries.matrix is not None:
        entries.matrix = entries.matrix.T
    for line in data.cells.hover_lines:
        if isinstance(line, MatrixHoverTexts):
            line.texts = line.texts.T
        elif isinstance(line, MatrixHoverValues):
            line.values = line.values.T
    data.rows, data.columns = data.columns, data.rows
    for side in (data.rows, data.columns):
        arrangement = side.arrangement
        if arrangement.arrange_by is not None:
            arrangement.arrange_by = arrangement.arrange_by.T
    configuration.rows, configuration.columns = configuration.columns, configuration.rows


# Swap X and Y of a selection: of its box, or of each vertex of its polygon.
def _flip_selection(selection: SelectionData) -> None:
    box = selection.box
    if box is not None:
        box.x0, box.x1, box.y0, box.y1 = box.y0, box.y1, box.x0, box.x1
    polygon = selection.polygon
    if polygon is not None:
        for point in polygon:
            point.x, point.y = point.y, point.x


# The ``texts`` of a hover line, each prefixed by the ``title`` (if any) as ``title: text``.
def _titled_hovers(texts: npt.NDArray[Any], title: str | None) -> npt.NDArray[Any]:
    if title is None:
        return texts
    return np.strings.add(f"{title}: ", texts)
