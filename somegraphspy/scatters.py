"""
Scatter graphs: points and lines. See the Julia
`documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html>`__ for details.
"""

# The enum values are named exactly as they are in Julia, so they are not UPPER_CASE.
# pylint: disable=invalid-name

# This mirrors the Julia ``Scatters`` module, so it is one module.
# pylint: disable=too-many-lines

# The generated module of the schema (``somegraphs_schema``) has types of the same names, with the same fields.
# pylint: disable=duplicate-code

from typing import Sequence
from typing import Tuple

from .common import AbstractGraphConfiguration
from .common import AbstractGraphData
from .common import AxisConfiguration
from .common import BandsConfiguration
from .common import BandsData
from .common import BoolsVector
from .common import ColorsConfiguration
from .common import FigureConfiguration
from .common import FontConfiguration
from .common import Graph
from .common import IntegersVector
from .common import LegendConfiguration
from .common import LineConfiguration
from .common import LineStyle
from .common import NumbersVector
from .common import SizesConfiguration
from .common import Stacking
from .common import Validated
from .common import VectorEntitiesData
from .common import VectorValuesData
from .julia_import import DEFAULT
from .julia_import import DefaultValue
from .julia_import import JlEnum
from .julia_import import JlObject
from .julia_import import _from_julia
from .julia_import import _given
from .julia_import import _graph_type_name
from .julia_import import _optional_jl_obj
from .julia_import import jl
from .julia_import import register_jl_type
from .sources import AxisVectorFields
from .sources import ColorsVectorFields
from .sources import PartFields
from .sources import SizesVectorFields

__all__ = [
    "BordersData",
    "EdgesData",
    "LabelDirection",
    "LabelsConfiguration",
    "LineData",
    "LineGraph",
    "LineGraphConfiguration",
    "LineGraphData",
    "LinesGraph",
    "LinesGraphConfiguration",
    "LinesGraphData",
    "PointsData",
    "PointsGraph",
    "PointsGraphConfiguration",
    "PointsGraphData",
    "ScattersConfiguration",
    "SelectionData",
    "line_graph",
    "lines_graph",
    "points_density",
    "points_graph",
]

#: The pairs of point indices to draw edges between. These are 1-based, as in Julia.
EdgesVector = Sequence[Tuple[int, int]]

#: A selected box: the minimal X, maximal X, minimal Y and maximal Y.
SelectionBox = Tuple[float, float, float, float]

#: A selected polygon: the X and Y of each of its vertices.
SelectionPolygon = Sequence[Tuple[float, float]]


class ScattersConfiguration(AbstractGraphConfiguration):
    """
    Configure points, borders or edges in a scatter graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.ScattersConfiguration>`__
    for details.
    """

    #: How to color the entities.
    colors: ColorsConfiguration
    #: How to size the entities.
    sizes: SizesConfiguration
    #: The width (in pixels) of the outline of each entity, 0 for none.
    outline_width: float
    #: The color of the outline of each entity.
    outline_color: str

    def __init__(
        self,
        *,
        colors: ColorsConfiguration | DefaultValue = DEFAULT,
        sizes: SizesConfiguration | DefaultValue = DEFAULT,
        outline_width: float | DefaultValue = DEFAULT,
        outline_color: str | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.ScattersConfiguration(
                **_given(colors=colors, sizes=sizes, outline_width=outline_width, outline_color=outline_color)
            )
        )


register_jl_type("ScattersConfiguration", ScattersConfiguration)


class LabelDirection(JlEnum):
    """
    The general direction of a point's label from the point, on the screen (see :py:obj:`LabelsConfiguration`). See the
    Julia `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LabelDirection>`__
    for details.

    The up, down, left and right directions are the same for every point. The others depend on where the point is in
    the rectangle of the shown values: its center, its rising diagonal (from its bottom left corner to its top right
    corner), its falling diagonal (from its top left corner to its bottom right corner), or one of its corners. A point exactly at the center, on the diagonal, or at the corner, has its label above
    it.
    """

    #: Wherever the label fits best, preferring places closer to above the point.
    AnyDirection = "AnyDirection"
    #: Above the point.
    UpDirection = "UpDirection"
    #: Above and right of the point.
    UpRightDirection = "UpRightDirection"
    #: Right of the point.
    RightDirection = "RightDirection"
    #: Below and right of the point.
    DownRightDirection = "DownRightDirection"
    #: Below the point.
    DownDirection = "DownDirection"
    #: Below and left of the point.
    DownLeftDirection = "DownLeftDirection"
    #: Left of the point.
    LeftDirection = "LeftDirection"
    #: Above and left of the point.
    UpLeftDirection = "UpLeftDirection"
    #: Away from the center of the shown values.
    AwayFromCenterDirection = "AwayFromCenterDirection"
    #: Towards the center of the shown values.
    TowardsCenterDirection = "TowardsCenterDirection"
    #: Perpendicular to the rising diagonal, away from it.
    AwayFromRisingDiagonalDirection = "AwayFromRisingDiagonalDirection"
    #: Perpendicular to the rising diagonal, towards it.
    TowardsRisingDiagonalDirection = "TowardsRisingDiagonalDirection"
    #: Perpendicular to the falling diagonal, away from it.
    AwayFromFallingDiagonalDirection = "AwayFromFallingDiagonalDirection"
    #: Perpendicular to the falling diagonal, towards it.
    TowardsFallingDiagonalDirection = "TowardsFallingDiagonalDirection"
    #: Away from the top left corner.
    AwayFromTopLeftDirection = "AwayFromTopLeftDirection"
    #: Towards the top left corner.
    TowardsTopLeftDirection = "TowardsTopLeftDirection"
    #: Away from the top right corner.
    AwayFromTopRightDirection = "AwayFromTopRightDirection"
    #: Towards the top right corner.
    TowardsTopRightDirection = "TowardsTopRightDirection"
    #: Away from the bottom left corner.
    AwayFromBottomLeftDirection = "AwayFromBottomLeftDirection"
    #: Towards the bottom left corner.
    TowardsBottomLeftDirection = "TowardsBottomLeftDirection"
    #: Away from the bottom right corner.
    AwayFromBottomRightDirection = "AwayFromBottomRightDirection"
    #: Towards the bottom right corner.
    TowardsBottomRightDirection = "TowardsBottomRightDirection"


register_jl_type("LabelDirection", LabelDirection)


class LabelsConfiguration(Validated):
    """
    Configure the labels of the points which have a direction in the ``label_directions`` of their
    :py:obj:`PointsData`. Each label is the name of its point, placed near its direction, and connected to it by a
    ``line``. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LabelsConfiguration>`__
    for details.
    """

    #: The font of the text.
    font: FontConfiguration
    #: The color of the text; ``None`` is the color of each label's point.
    color: str | None
    #: The color filling the box of each label; ``None`` is no background.
    background_color: str | None
    #: The border around the box of each label; a ``style`` of ``None`` is no border.
    border: LineConfiguration
    #: The line from each label to its point; a ``color`` of ``None`` is the point's color, and a ``style`` of ``None``
    #: is no line.
    line: LineConfiguration

    def __init__(
        self,
        *,
        font: FontConfiguration | DefaultValue = DEFAULT,
        color: str | None | DefaultValue = DEFAULT,
        background_color: str | None | DefaultValue = DEFAULT,
        border: LineConfiguration | DefaultValue = DEFAULT,
        line: LineConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LabelsConfiguration(
                **_given(font=font, color=color, background_color=background_color, border=border, line=line)
            )
        )


register_jl_type("LabelsConfiguration", LabelsConfiguration)


class PointsGraphConfiguration(AbstractGraphConfiguration):
    """
    Configure a graph showing a scatter of points and/or edges. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.PointsGraphConfiguration>`__
    for details.
    """

    #: How to size the overall figure.
    figure: FigureConfiguration
    #: The horizontal axis.
    x_axis: AxisConfiguration
    #: The vertical axis.
    y_axis: AxisConfiguration
    #: Give one unit the same length on both axes.
    same_scale: bool
    #: How to show the points.
    points: ScattersConfiguration
    #: The title of the names of the points in their hovers, as ``title: name``.
    points_title: str | None
    #: How to show the labels of the points.
    labels: LabelsConfiguration
    #: How to show the borders drawn under the points.
    borders: ScattersConfiguration
    #: How to show the edges between points.
    edges: ScattersConfiguration
    #: The style of the edges.
    edges_style: LineStyle
    #: Draw the edges above the points.
    edges_over_points: bool
    #: Bands partitioning the graph by the horizontal axis.
    vertical_bands: BandsConfiguration
    #: Bands partitioning the graph by the vertical axis.
    horizontal_bands: BandsConfiguration
    #: Bands partitioning the graph parallel to the X = Y line.
    diagonal_bands: BandsConfiguration

    def __init__(
        self,
        *,
        figure: FigureConfiguration | DefaultValue = DEFAULT,
        x_axis: AxisConfiguration | DefaultValue = DEFAULT,
        y_axis: AxisConfiguration | DefaultValue = DEFAULT,
        same_scale: bool | DefaultValue = DEFAULT,
        points: ScattersConfiguration | DefaultValue = DEFAULT,
        points_title: str | None | DefaultValue = DEFAULT,
        labels: LabelsConfiguration | DefaultValue = DEFAULT,
        borders: ScattersConfiguration | DefaultValue = DEFAULT,
        edges: ScattersConfiguration | DefaultValue = DEFAULT,
        edges_style: LineStyle | DefaultValue = DEFAULT,
        edges_over_points: bool | DefaultValue = DEFAULT,
        vertical_bands: BandsConfiguration | DefaultValue = DEFAULT,
        horizontal_bands: BandsConfiguration | DefaultValue = DEFAULT,
        diagonal_bands: BandsConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.PointsGraphConfiguration(
                **_given(
                    figure=figure,
                    x_axis=x_axis,
                    y_axis=y_axis,
                    same_scale=same_scale,
                    points=points,
                    points_title=points_title,
                    labels=labels,
                    borders=borders,
                    edges=edges,
                    edges_style=edges_style,
                    edges_over_points=edges_over_points,
                    vertical_bands=vertical_bands,
                    horizontal_bands=horizontal_bands,
                    diagonal_bands=diagonal_bands,
                )
            )
        )


register_jl_type("PointsGraphConfiguration", PointsGraphConfiguration)


class PointsData(JlObject):
    """
    The per-point data of a :py:obj:`PointsGraphData`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.PointsData>`__
    for details.
    """

    #: The color of each point; their title is the legend title.
    colors: VectorValuesData
    #: The size of each point; their title is the sizes legend title.
    sizes: VectorValuesData
    #: The names, hovers, mask and draw order of the points.
    entities: VectorEntitiesData
    #: The direction of the label of each point, or ``None`` for no label; the label is the point's name.
    label_directions: Sequence[LabelDirection | None] | None

    def __init__(
        self,
        *,
        colors: VectorValuesData | DefaultValue = DEFAULT,
        sizes: VectorValuesData | DefaultValue = DEFAULT,
        entities: VectorEntitiesData | DefaultValue = DEFAULT,
        label_directions: Sequence[LabelDirection | None] | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.PointsData(
                **_given(colors=colors, sizes=sizes, entities=entities, label_directions=label_directions)
            )
        )


register_jl_type("PointsData", PointsData)


class BordersData(JlObject):
    """
    The per-point data of the borders of a :py:obj:`PointsGraphData`. The borders share the hovers and order of the
    points. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.BordersData>`__
    for details.
    """

    #: The color of the border of each point; their title is the legend title.
    colors: VectorValuesData
    #: The size added to each point for its border; their title is the sizes legend title.
    sizes: VectorValuesData
    #: Which borders to show.
    mask: BoolsVector | None

    def __init__(
        self,
        *,
        colors: VectorValuesData | DefaultValue = DEFAULT,
        sizes: VectorValuesData | DefaultValue = DEFAULT,
        mask: BoolsVector | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.BordersData(**_given(colors=colors, sizes=sizes, mask=mask)))


register_jl_type("BordersData", BordersData)


class EdgesData(JlObject):
    """
    The per-edge data of a :py:obj:`PointsGraphData`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.EdgesData>`__
    for details.
    """

    #: The pairs of (1-based) point indices to draw edges between.
    points: EdgesVector | None
    #: The color of each edge; their title is the legend title.
    colors: VectorValuesData
    #: The width of each edge; their title is the sizes legend title.
    sizes: VectorValuesData
    #: The style of each edge.
    styles: Sequence[LineStyle] | None
    #: The names, mask and draw order of the edges. Their hovers are ignored.
    entities: VectorEntitiesData

    def __init__(
        self,
        *,
        points: EdgesVector | None | DefaultValue = DEFAULT,
        colors: VectorValuesData | DefaultValue = DEFAULT,
        sizes: VectorValuesData | DefaultValue = DEFAULT,
        styles: Sequence[LineStyle] | None | DefaultValue = DEFAULT,
        entities: VectorEntitiesData | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.EdgesData(
                **_given(points=points, colors=colors, sizes=sizes, styles=styles, entities=entities)
            )
        )


register_jl_type("EdgesData", EdgesData)


class SelectionData(JlObject):
    """
    The selection of a :py:obj:`PointsGraphData`: an area of the graph, which Plotly shows as selected. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.SelectionData>`__
    for details.
    """

    #: A selected box, in the units of the ``x`` and ``y`` data.
    box: SelectionBox | None
    #: A selected polygon, in the units of the ``x`` and ``y`` data.
    polygon: SelectionPolygon | None

    def __init__(
        self,
        *,
        box: SelectionBox | None | DefaultValue = DEFAULT,
        polygon: SelectionPolygon | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.SelectionData(**_given(box=box, polygon=polygon)))


register_jl_type("SelectionData", SelectionData)


class PointsGraphData(AbstractGraphData):
    """
    The data of a scatter graph of points. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.PointsGraphData>`__
    for details.
    """

    #: The title of the figure.
    figure_title: str | None
    #: The horizontal coordinate of each point; their title is the horizontal axis title.
    x: VectorValuesData
    #: The vertical coordinate of each point; their title is the vertical axis title.
    y: VectorValuesData
    #: The colors, sizes, hovers, mask and order of the points.
    points: PointsData
    #: The colors, sizes and mask of the borders of the points.
    borders: BordersData
    #: The edges between the points.
    edges: EdgesData
    #: Override the offsets of the vertical bands.
    vertical_bands: BandsData
    #: Override the offsets of the horizontal bands.
    horizontal_bands: BandsData
    #: Override the offsets of the diagonal bands.
    diagonal_bands: BandsData
    #: The selected area, which Plotly shows as selected.
    selection: SelectionData

    def __init__(
        self,
        *,
        figure_title: str | None | DefaultValue = DEFAULT,
        x: VectorValuesData | DefaultValue = DEFAULT,
        y: VectorValuesData | DefaultValue = DEFAULT,
        points: PointsData | DefaultValue = DEFAULT,
        borders: BordersData | DefaultValue = DEFAULT,
        edges: EdgesData | DefaultValue = DEFAULT,
        vertical_bands: BandsData | DefaultValue = DEFAULT,
        horizontal_bands: BandsData | DefaultValue = DEFAULT,
        diagonal_bands: BandsData | DefaultValue = DEFAULT,
        selection: SelectionData | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.PointsGraphData(
                **_given(
                    figure_title=figure_title,
                    x=x,
                    y=y,
                    points=points,
                    borders=borders,
                    edges=edges,
                    vertical_bands=vertical_bands,
                    horizontal_bands=horizontal_bands,
                    diagonal_bands=diagonal_bands,
                    selection=selection,
                )
            )
        )


register_jl_type("PointsGraphData", PointsGraphData)


class PointsGraph(Graph):
    """
    A graph visualizing scattered points (possibly with edges between them). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.PointsGraph>`__
    for details.
    """

    #: What to display.
    data: PointsGraphData
    #: How to display it.
    configuration: PointsGraphConfiguration

    def __init__(
        self,
        *,
        data: PointsGraphData | DefaultValue = DEFAULT,
        configuration: PointsGraphConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.PointsGraph(**_given(data=data, configuration=configuration)))

    def x_axis_vector_fields(self) -> AxisVectorFields:
        """
        The data source view of the X coordinates of the points, along the ``x_axis``.
        """
        return _from_julia(jl.SomeGraphs.x_axis_vector_fields(self.jl_obj))

    def y_axis_vector_fields(self) -> AxisVectorFields:
        """
        The data source view of the Y coordinates of the points, along the ``y_axis``.
        """
        return _from_julia(jl.SomeGraphs.y_axis_vector_fields(self.jl_obj))

    def points_colors_vector_fields(self) -> ColorsVectorFields:
        """
        The data source view of the colors of the points.
        """
        return _from_julia(jl.SomeGraphs.points_colors_vector_fields(self.jl_obj))

    def points_sizes_vector_fields(self) -> SizesVectorFields:
        """
        The data source view of the sizes of the points.
        """
        return _from_julia(jl.SomeGraphs.points_sizes_vector_fields(self.jl_obj))

    def borders_colors_vector_fields(self) -> ColorsVectorFields:
        """
        The data source view of the colors of the borders of the points, which share the entities of the points.
        """
        return _from_julia(jl.SomeGraphs.borders_colors_vector_fields(self.jl_obj))

    def borders_sizes_vector_fields(self) -> SizesVectorFields:
        """
        The data source view of the sizes of the borders of the points, which share the entities of the points.
        """
        return _from_julia(jl.SomeGraphs.borders_sizes_vector_fields(self.jl_obj))

    def edges_colors_vector_fields(self) -> ColorsVectorFields:
        """
        The data source view of the colors of the edges.
        """
        return _from_julia(jl.SomeGraphs.edges_colors_vector_fields(self.jl_obj))

    def edges_sizes_vector_fields(self) -> SizesVectorFields:
        """
        The data source view of the sizes (widths) of the edges.
        """
        return _from_julia(jl.SomeGraphs.edges_sizes_vector_fields(self.jl_obj))

    def points_entities(self) -> VectorEntitiesData:
        """
        The entities of the points, shared by all their roles.
        """
        return _from_julia(jl.SomeGraphs.points_entities(self.jl_obj))

    def edges_entities(self) -> VectorEntitiesData:
        """
        The entities of the edges, shared by all their roles.
        """
        return _from_julia(jl.SomeGraphs.edges_entities(self.jl_obj))


register_jl_type(_graph_type_name("PointsGraphData"), PointsGraph)


def points_graph(
    *,
    figure_title: str | None | DefaultValue = DEFAULT,
    x: VectorValuesData | DefaultValue = DEFAULT,
    y: VectorValuesData | DefaultValue = DEFAULT,
    points: PointsData | DefaultValue = DEFAULT,
    borders: BordersData | DefaultValue = DEFAULT,
    edges: EdgesData | DefaultValue = DEFAULT,
    vertical_bands: BandsData | DefaultValue = DEFAULT,
    horizontal_bands: BandsData | DefaultValue = DEFAULT,
    diagonal_bands: BandsData | DefaultValue = DEFAULT,
    selection: SelectionData | DefaultValue = DEFAULT,
    configuration: PointsGraphConfiguration | DefaultValue = DEFAULT,
) -> PointsGraph:
    """
    Create a :py:obj:`PointsGraph` by specifying only the :py:obj:`PointsGraphData` fields (with an optional
    :py:obj:`PointsGraphConfiguration`). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.points_graph>`__
    for details.
    """
    return PointsGraph(
        data=PointsGraphData(
            figure_title=figure_title,
            x=x,
            y=y,
            points=points,
            borders=borders,
            edges=edges,
            vertical_bands=vertical_bands,
            horizontal_bands=horizontal_bands,
            diagonal_bands=diagonal_bands,
            selection=selection,
        ),
        configuration=configuration,
    )


def points_density(*, points_xs: NumbersVector, points_ys: NumbersVector) -> NumbersVector:
    """
    Compute the density of the points, for coloring them. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.points_density>`__
    for details.
    """
    return _from_julia(jl.SomeGraphs.points_density(**_given(points_xs=points_xs, points_ys=points_ys)))


class LineGraphConfiguration(AbstractGraphConfiguration):
    """
    Configure a graph showing a single line. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LineGraphConfiguration>`__
    for details.
    """

    #: How to size the overall figure.
    figure: FigureConfiguration
    #: The horizontal axis.
    x_axis: AxisConfiguration
    #: The vertical axis.
    y_axis: AxisConfiguration
    #: Give one unit the same length on both axes.
    same_scale: bool
    #: How to show the line.
    line: LineConfiguration
    #: Show a point at each of the line's coordinates.
    show_points: bool
    #: The diameter of the points, in pixels.
    points_size: float | None
    #: The color of the points.
    points_color: str | None
    #: The title of the names of the points in their hovers, as ``title: name``.
    points_title: str | None
    #: Bands partitioning the graph by the horizontal axis.
    vertical_bands: BandsConfiguration
    #: Bands partitioning the graph by the vertical axis.
    horizontal_bands: BandsConfiguration
    #: Bands partitioning the graph parallel to the X = Y line.
    diagonal_bands: BandsConfiguration

    def __init__(
        self,
        *,
        figure: FigureConfiguration | DefaultValue = DEFAULT,
        x_axis: AxisConfiguration | DefaultValue = DEFAULT,
        y_axis: AxisConfiguration | DefaultValue = DEFAULT,
        same_scale: bool | DefaultValue = DEFAULT,
        line: LineConfiguration | DefaultValue = DEFAULT,
        show_points: bool | DefaultValue = DEFAULT,
        points_size: float | None | DefaultValue = DEFAULT,
        points_color: str | None | DefaultValue = DEFAULT,
        points_title: str | None | DefaultValue = DEFAULT,
        vertical_bands: BandsConfiguration | DefaultValue = DEFAULT,
        horizontal_bands: BandsConfiguration | DefaultValue = DEFAULT,
        diagonal_bands: BandsConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LineGraphConfiguration(
                **_given(
                    figure=figure,
                    x_axis=x_axis,
                    y_axis=y_axis,
                    same_scale=same_scale,
                    line=line,
                    show_points=show_points,
                    points_size=points_size,
                    points_color=points_color,
                    points_title=points_title,
                    vertical_bands=vertical_bands,
                    horizontal_bands=horizontal_bands,
                    diagonal_bands=diagonal_bands,
                )
            )
        )


register_jl_type("LineGraphConfiguration", LineGraphConfiguration)


class LineGraphData(AbstractGraphData):
    """
    The data of a graph showing a single line. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LineGraphData>`__
    for details.
    """

    #: The title of the figure.
    figure_title: str | None
    #: The horizontal coordinate of each point of the line; their title is the horizontal axis title.
    x: VectorValuesData
    #: The vertical coordinate of each point of the line; their title is the vertical axis title.
    y: VectorValuesData
    #: The names, hovers and mask of the points of the line.
    points: VectorEntitiesData
    #: Override the offsets of the vertical bands.
    vertical_bands: BandsData
    #: Override the offsets of the horizontal bands.
    horizontal_bands: BandsData
    #: Override the offsets of the diagonal bands.
    diagonal_bands: BandsData

    def __init__(
        self,
        *,
        figure_title: str | None | DefaultValue = DEFAULT,
        x: VectorValuesData | DefaultValue = DEFAULT,
        y: VectorValuesData | DefaultValue = DEFAULT,
        points: VectorEntitiesData | DefaultValue = DEFAULT,
        vertical_bands: BandsData | DefaultValue = DEFAULT,
        horizontal_bands: BandsData | DefaultValue = DEFAULT,
        diagonal_bands: BandsData | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LineGraphData(
                **_given(
                    figure_title=figure_title,
                    x=x,
                    y=y,
                    points=points,
                    vertical_bands=vertical_bands,
                    horizontal_bands=horizontal_bands,
                    diagonal_bands=diagonal_bands,
                )
            )
        )


register_jl_type("LineGraphData", LineGraphData)


class LineGraph(Graph):
    """
    A graph visualizing a single line. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LineGraph>`__
    for details.
    """

    #: What to display.
    data: LineGraphData
    #: How to display it.
    configuration: LineGraphConfiguration

    def __init__(
        self,
        *,
        data: LineGraphData | DefaultValue = DEFAULT,
        configuration: LineGraphConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.LineGraph(**_given(data=data, configuration=configuration)))

    def x_axis_vector_fields(self) -> AxisVectorFields:
        """
        The data source view of the X coordinates of the points of the line, along the ``x_axis``.
        """
        return _from_julia(jl.SomeGraphs.x_axis_vector_fields(self.jl_obj))

    def y_axis_vector_fields(self) -> AxisVectorFields:
        """
        The data source view of the Y coordinates of the points of the line, along the ``y_axis``.
        """
        return _from_julia(jl.SomeGraphs.y_axis_vector_fields(self.jl_obj))

    def points_entities(self) -> VectorEntitiesData:
        """
        The entities of the points of the line, shared by all their roles.
        """
        return _from_julia(jl.SomeGraphs.points_entities(self.jl_obj))


register_jl_type(_graph_type_name("LineGraphData"), LineGraph)


def line_graph(
    *,
    figure_title: str | None | DefaultValue = DEFAULT,
    x: VectorValuesData | DefaultValue = DEFAULT,
    y: VectorValuesData | DefaultValue = DEFAULT,
    points: VectorEntitiesData | DefaultValue = DEFAULT,
    vertical_bands: BandsData | DefaultValue = DEFAULT,
    horizontal_bands: BandsData | DefaultValue = DEFAULT,
    diagonal_bands: BandsData | DefaultValue = DEFAULT,
    configuration: LineGraphConfiguration | DefaultValue = DEFAULT,
) -> LineGraph:
    """
    Create a :py:obj:`LineGraph` by specifying only the :py:obj:`LineGraphData` fields (with an optional
    :py:obj:`LineGraphConfiguration`). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.line_graph>`__
    for details.
    """
    return LineGraph(
        data=LineGraphData(
            figure_title=figure_title,
            x=x,
            y=y,
            points=points,
            vertical_bands=vertical_bands,
            horizontal_bands=horizontal_bands,
            diagonal_bands=diagonal_bands,
        ),
        configuration=configuration,
    )


class LinesGraphConfiguration(AbstractGraphConfiguration):
    """
    Configure a graph showing multiple lines. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LinesGraphConfiguration>`__
    for details.
    """

    #: How to size the overall figure.
    figure: FigureConfiguration
    #: The horizontal axis.
    x_axis: AxisConfiguration
    #: The vertical axis.
    y_axis: AxisConfiguration
    #: Give one unit the same length on both axes.
    same_scale: bool
    #: How to show the lines.
    line: LineConfiguration
    #: Show a point at each of the lines' coordinates.
    show_points: bool
    #: The diameter of the points, in pixels.
    points_size: float | None
    #: The color of the points.
    points_color: str | None
    #: The title of the names of the points in their hovers, as ``title: name``.
    points_title: str | None
    #: Bands partitioning the graph by the horizontal axis.
    vertical_bands: BandsConfiguration
    #: Bands partitioning the graph by the vertical axis.
    horizontal_bands: BandsConfiguration
    #: Bands partitioning the graph parallel to the X = Y line.
    diagonal_bands: BandsConfiguration
    #: The legend of the lines.
    legend: LegendConfiguration
    #: Stack the lines on top of each other.
    stacking: Stacking | None

    def __init__(
        self,
        *,
        figure: FigureConfiguration | DefaultValue = DEFAULT,
        x_axis: AxisConfiguration | DefaultValue = DEFAULT,
        y_axis: AxisConfiguration | DefaultValue = DEFAULT,
        same_scale: bool | DefaultValue = DEFAULT,
        line: LineConfiguration | DefaultValue = DEFAULT,
        show_points: bool | DefaultValue = DEFAULT,
        points_size: float | None | DefaultValue = DEFAULT,
        points_color: str | None | DefaultValue = DEFAULT,
        points_title: str | None | DefaultValue = DEFAULT,
        vertical_bands: BandsConfiguration | DefaultValue = DEFAULT,
        horizontal_bands: BandsConfiguration | DefaultValue = DEFAULT,
        diagonal_bands: BandsConfiguration | DefaultValue = DEFAULT,
        legend: LegendConfiguration | DefaultValue = DEFAULT,
        stacking: Stacking | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LinesGraphConfiguration(
                **_given(
                    figure=figure,
                    x_axis=x_axis,
                    y_axis=y_axis,
                    same_scale=same_scale,
                    line=line,
                    show_points=show_points,
                    points_size=points_size,
                    points_color=points_color,
                    points_title=points_title,
                    vertical_bands=vertical_bands,
                    horizontal_bands=horizontal_bands,
                    diagonal_bands=diagonal_bands,
                    legend=legend,
                    stacking=stacking,
                )
            )
        )


register_jl_type("LinesGraphConfiguration", LinesGraphConfiguration)


class LineData(JlObject):
    """
    One line of a :py:obj:`LinesGraphData`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LineData>`__
    for details.
    """

    #: The horizontal coordinate of each point of the line; their title is the horizontal axis title.
    x: VectorValuesData
    #: The vertical coordinate of each point of the line; their title is the vertical axis title.
    y: VectorValuesData
    #: The names, hovers and mask of the points of the line.
    points: VectorEntitiesData
    #: The name of the line, shown in the legend.
    name: str | None
    #: Prefixed to the hover of each point of the line.
    hover: str | None
    #: Whether to show the line at all.
    is_shown: bool
    #: The color of the line.
    color: str | None
    #: The width of the line, in pixels.
    width: float | None
    #: The style of the line.
    style: LineStyle | None
    #: The diameter of the points of the line, in pixels.
    points_size: float | None
    #: The color of the points of the line.
    points_color: str | None

    def __init__(
        self,
        *,
        x: VectorValuesData | DefaultValue = DEFAULT,
        y: VectorValuesData | DefaultValue = DEFAULT,
        points: VectorEntitiesData | DefaultValue = DEFAULT,
        name: str | None | DefaultValue = DEFAULT,
        hover: str | None | DefaultValue = DEFAULT,
        is_shown: bool | DefaultValue = DEFAULT,
        color: str | None | DefaultValue = DEFAULT,
        width: float | None | DefaultValue = DEFAULT,
        style: LineStyle | None | DefaultValue = DEFAULT,
        points_size: float | None | DefaultValue = DEFAULT,
        points_color: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LineData(
                **_given(
                    x=x,
                    y=y,
                    points=points,
                    name=name,
                    hover=hover,
                    is_shown=is_shown,
                    color=color,
                    width=width,
                    style=style,
                    points_size=points_size,
                    points_color=points_color,
                )
            )
        )


register_jl_type("LineData", LineData)


class LinesGraphData(AbstractGraphData):
    """
    The data of a graph showing multiple lines. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LinesGraphData>`__
    for details.
    """

    #: The title of the figure.
    figure_title: str | None
    #: The lines to show.
    lines: Sequence[LineData]
    #: The (1-based) order to draw the lines in, controlling which are on top.
    order: IntegersVector | None
    #: Override the offsets of the vertical bands.
    vertical_bands: BandsData
    #: Override the offsets of the horizontal bands.
    horizontal_bands: BandsData
    #: Override the offsets of the diagonal bands.
    diagonal_bands: BandsData

    def __init__(
        self,
        *,
        figure_title: str | None | DefaultValue = DEFAULT,
        lines: Sequence[LineData] | DefaultValue = DEFAULT,
        order: IntegersVector | None | DefaultValue = DEFAULT,
        vertical_bands: BandsData | DefaultValue = DEFAULT,
        horizontal_bands: BandsData | DefaultValue = DEFAULT,
        diagonal_bands: BandsData | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LinesGraphData(
                **_given(
                    figure_title=figure_title,
                    lines=lines,
                    order=order,
                    vertical_bands=vertical_bands,
                    horizontal_bands=horizontal_bands,
                    diagonal_bands=diagonal_bands,
                )
            )
        )


register_jl_type("LinesGraphData", LinesGraphData)


class LinesGraph(Graph):
    """
    A graph visualizing multiple lines. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.LinesGraph>`__
    for details.
    """

    #: What to display.
    data: LinesGraphData
    #: How to display it.
    configuration: LinesGraphConfiguration

    def __init__(
        self,
        *,
        data: LinesGraphData | DefaultValue = DEFAULT,
        configuration: LinesGraphConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.LinesGraph(**_given(data=data, configuration=configuration)))

    def line_part_fields(self, index: int) -> PartFields:
        """
        The data source view of the (1-based) ``index`` line. Its ``x`` and ``y`` are along the (shared) ``x_axis`` and
        ``y_axis``.
        """
        return _from_julia(jl.SomeGraphs.line_part_fields(self.jl_obj, index=index))

    def add_line(self, line: LineData | DefaultValue = DEFAULT) -> PartFields:
        """
        Append a ``line`` (by default, an empty one) and return its view. Whatever the line leaves at its defaults can
        be set later, through the view or directly.
        """
        return _from_julia(jl.SomeGraphs.add_line_b(self.jl_obj, *_optional_jl_obj(line)))


register_jl_type(_graph_type_name("LinesGraphData"), LinesGraph)


def lines_graph(
    *,
    figure_title: str | None | DefaultValue = DEFAULT,
    lines: Sequence[LineData] | DefaultValue = DEFAULT,
    order: IntegersVector | None | DefaultValue = DEFAULT,
    vertical_bands: BandsData | DefaultValue = DEFAULT,
    horizontal_bands: BandsData | DefaultValue = DEFAULT,
    diagonal_bands: BandsData | DefaultValue = DEFAULT,
    configuration: LinesGraphConfiguration | DefaultValue = DEFAULT,
) -> LinesGraph:
    """
    Create a :py:obj:`LinesGraph` by specifying only the :py:obj:`LinesGraphData` fields (with an optional
    :py:obj:`LinesGraphConfiguration`). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/scatters.html#SomeGraphs.Scatters.lines_graph>`__
    for details.
    """
    return LinesGraph(
        data=LinesGraphData(
            figure_title=figure_title,
            lines=lines,
            order=order,
            vertical_bands=vertical_bands,
            horizontal_bands=horizontal_bands,
            diagonal_bands=diagonal_bands,
        ),
        configuration=configuration,
    )
