"""
Do the graph operations which the methods of the generated module of the schema call (see its
``set_graph_operations``). ``somegraphspy`` sets ``graph_operation`` as their code when it is imported, and doesn't
re-export it.
"""

from typing import Any
from typing import Callable
from typing import Mapping
from typing import TypeVar

import numpy as np
import numpy.typing as npt

from .graph_drawings import _cell_size
from .graph_drawings import _compile
from .graph_drawings import _data_size
from .graph_drawings import _render
from .graph_drawings import _save
from .graph_drawings import _show
from .somegraphs_schema import BandsConfiguration
from .somegraphs_schema import BandsData
from .somegraphs_schema import HeatmapGraph
from .somegraphs_schema import LabelDirection
from .somegraphs_schema import LineGraph
from .somegraphs_schema import LinesGraph
from .somegraphs_schema import MatrixEntitiesData
from .somegraphs_schema import MatrixHoverLine
from .somegraphs_schema import MatrixHoverTexts
from .somegraphs_schema import MatrixHoverValues
from .somegraphs_schema import PointsGraph
from .somegraphs_schema import SchemaStruct
from .somegraphs_schema import SelectionData
from .somegraphs_schema import VectorEntitiesData
from .somegraphs_schema import VectorHoverLine
from .somegraphs_schema import VectorHoverTexts
from .somegraphs_schema import VectorHoverValues

__all__ = ["graph_operation"]

# A struct of the schema, whose clone is of its own class.
_Struct = TypeVar("_Struct", bound=SchemaStruct)


def graph_operation(operation_name: str, value: SchemaStruct, arguments: Mapping[str, Any]) -> Any:
    """
    Do the graph operation of the method ``operation_name`` on the ``value``, with the method's keyword ``arguments``,
    and return its result. Raises a ``ValueError`` for an operation it doesn't do.
    """
    operation = _OPERATIONS.get(operation_name)
    if operation is None:
        raise ValueError(f"no graph operation {operation_name}")
    return operation(value, **arguments)


# A clone of a value of a struct of the schema, which shares its data. Every struct which it holds is a new value of its
# class, and so is every list of structs. Every other array, and every matrix, is the value's own. Each new struct
# checks its fields, as its constructor does.
def _clone_sharing_data(value: _Struct) -> _Struct:
    return type(value)(**{name: _cloned_field(getattr(value, name)) for name in value.__match_args__})


# The value of a field of a clone which shares the data (see ``_clone_sharing_data``).
def _cloned_field(value: Any) -> Any:
    if isinstance(value, SchemaStruct):
        return _clone_sharing_data(value)
    if isinstance(value, list):
        return [_cloned_field(element) for element in value]
    return value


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


# A new graph with the axes of a graph flipped, which shares the graph's data. The graph stays as it was.
def _flip_axes(graph: SchemaStruct) -> SchemaStruct:
    return _flip_axes_in_place(_clone_sharing_data(graph))


# Flip the axes of a graph in place: X and Y of a points, line or lines graph, or the rows and the columns of a heatmap
# graph. A flip changes the graph's own structs. It never changes an array in place, so a clone which shares the data
# may be flipped.
def _flip_axes_in_place(graph: SchemaStruct) -> SchemaStruct:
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


# Add a line to the hover of each of some ``entities``: the text of each, prefixed by the ``title`` (if any) as
# ``title: text``. The struct of the line converts and checks the texts: an array for the entities of a vector, and a
# matrix (or a sequence of rows) for the cells of a matrix.
def _add_hovers(entities: SchemaStruct, *, hovers: npt.ArrayLike, title: str | None) -> None:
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


# The ``texts`` of a hover line, each prefixed by the ``title`` (if any) as ``title: text``.
def _titled_hovers(texts: npt.NDArray[Any], title: str | None) -> npt.NDArray[Any]:
    if title is None:
        return texts
    return np.strings.add(f"{title}: ", texts)


# Add a hover ``line`` to vector ``entities``, after checking it has the size of their existing lines. The list of lines
# is a new one, since a list in a graph is never changed in place.
def _add_vector_hover_line(entities: VectorEntitiesData, line: VectorHoverLine) -> None:
    if len(entities.hover_lines) > 0:
        _check_hover_line_size(_vector_hover_line_size(entities.hover_lines[0]), _vector_hover_line_size(line))
    entities.hover_lines = [*entities.hover_lines, line]


# Add a hover ``line`` to the cells of a matrix, after checking it has the size of their existing lines.
def _add_matrix_hover_line(entities: MatrixEntitiesData, line: MatrixHoverLine) -> None:
    if len(entities.hover_lines) > 0:
        _check_hover_line_size(_matrix_hover_line_size(entities.hover_lines[0]), _matrix_hover_line_size(line))
    entities.hover_lines = [*entities.hover_lines, line]


# Fail unless the ``added_size`` of a hover line is the ``existing_size`` of the lines the entities already have.
def _check_hover_line_size(existing_size: int | str, added_size: int | str) -> None:
    if added_size != existing_size:
        raise ValueError(
            f"invalid size of added hovers: {added_size}\nis different from size of existing hovers: {existing_size}"
        )


# The number of entities of a vector hover line.
def _vector_hover_line_size(line: VectorHoverLine) -> int:
    if isinstance(line, VectorHoverTexts):
        return len(line.texts)
    assert isinstance(line, VectorHoverValues)
    return len(line.values)


# The size of a matrix hover line, as ``rows x columns``.
def _matrix_hover_line_size(line: MatrixHoverLine) -> str:
    if isinstance(line, MatrixHoverTexts):
        rows, columns = line.texts.shape
    else:
        assert isinstance(line, MatrixHoverValues)
        rows, columns = line.values.shape
    return f"{rows} x {columns}"


# The code of each graph operation, by the name of its method.
_OPERATIONS: dict[str, Callable[..., Any]] = {
    "add_hovers": _add_hovers,
    "cell_size": _cell_size,
    "clone_sharing_data": _clone_sharing_data,
    "compile": _compile,
    "data_size": _data_size,
    "flip_axes": _flip_axes,
    "flip_axes_in_place": _flip_axes_in_place,
    "render": _render,
    "save": _save,
    "show": _show,
}
