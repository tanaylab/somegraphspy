"""
Common data types for specifying graphs. See the Julia
`documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html>`__ for details.
"""

# The enum values are named exactly as they are in Julia, so they are not UPPER_CASE.
# pylint: disable=invalid-name

# This mirrors the Julia ``Common`` module, so it is one module.
# pylint: disable=too-many-lines

import re
from typing import Any
from typing import Mapping
from typing import NewType
from typing import Sequence
from typing import Tuple

import numpy as np
import plotly  # type: ignore
from plotly.graph_objects import Figure  # type: ignore
from plotly.io import from_json  # type: ignore
from plotly.offline import get_plotlyjs_version  # type: ignore

from .julia_import import DEFAULT
from .julia_import import DefaultValue
from .julia_import import JlEnum
from .julia_import import JlObject
from .julia_import import _from_julia
from .julia_import import _given
from .julia_import import _to_julia
from .julia_import import _tree_to_julia
from .julia_import import jl
from .julia_import import register_jl_type

__all__ = [
    "AbstractGraphConfiguration",
    "AbstractGraphData",
    "AnnotationData",
    "AnnotationSize",
    "ArrangementData",
    "AutomaticColors",
    "AxisConfiguration",
    "AxisPosition",
    "BandConfiguration",
    "BandsConfiguration",
    "BandsData",
    "BoolsVector",
    "CategoricalColors",
    "ColorsConfiguration",
    "ContinuousColors",
    "DEFAULT_HOVER_FORMAT",
    "EMPTY_CATEGORY_COLOR",
    "FigureConfiguration",
    "FontConfiguration",
    "GenericSize",
    "Graph",
    "GraphSizes",
    "HoverFormat",
    "HtmlText",
    "IntegersVector",
    "LegendConfiguration",
    "LineConfiguration",
    "LineStyle",
    "LinkageMatrix",
    "LogBase",
    "MarginsConfiguration",
    "MatrixEntitiesData",
    "MatrixHoverLine",
    "MatrixHoverValues",
    "MatrixValuesData",
    "MaybeFloatSize",
    "MaybePixelSize",
    "NAMED_COLOR_SCALES",
    "NumbersMatrix",
    "NumbersVector",
    "Palette",
    "PixelRectangle",
    "PixelSize",
    "PngImage",
    "SOME_GRAPHS_SCRIPT",
    "ScaleConfiguration",
    "SidePlacement",
    "SizesConfiguration",
    "Stacking",
    "StringsMatrix",
    "StringsVector",
    "SubGraphsConfiguration",
    "SvgImage",
    "Validated",
    "ValuesOrientation",
    "VectorEntitiesData",
    "VectorHoverLine",
    "VectorHoverValues",
    "VectorValuesData",
    "categorical_palette",
    "is_relevant_field",
    "is_specified_field",
    "log_hover_format",
    "number_format",
    "percent_format",
    "scientific_format",
]

#: A vector of numbers.
NumbersVector = np.ndarray | Sequence[float]

#: A vector of integers.
IntegersVector = np.ndarray | Sequence[int]

#: A vector of strings.
StringsVector = np.ndarray | Sequence[str]

#: A vector of booleans, used as a mask.
BoolsVector = np.ndarray | Sequence[bool]

#: A matrix of numbers. Entry ``matrix[row, column]`` is the same entry in Python and in Julia, whatever the memory
#: layout of the array is.
NumbersMatrix = np.ndarray

#: A matrix of strings. Entry ``matrix[row, column]`` is the same entry in Python and in Julia, whatever the memory
#: layout of the array is.
StringsMatrix = np.ndarray

#: A clustering tree, as the SciPy linkage matrix of it (as made by ``scipy.cluster.hierarchy.linkage`` or by
#: ``fastcluster``). Each row is a merge, ``[left, right, height, count]``, whose node indices are 0-based, with the
#: leaves first and each merge numbered after them. In Julia this is a ``Hclust``. The matrix does not say which linkage
#: built the tree, so a tree given by Python has an ``:unknown`` linkage there.
LinkageMatrix = np.ndarray

#: A continuous colors palette, mapping numbers to colors. See the Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.ContinuousColors>`__
#: for details.
ContinuousColors = Sequence[Tuple[float, str]]

#: A categorical colors palette, mapping string values to colors. An empty color means the entity will not be shown.
#: See the Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.CategoricalColors>`__
#: for details.
CategoricalColors = Mapping[str, str]

#: The names of the standard Plotly color scales that can be used as a ``palette``. See the Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.NAMED_COLOR_SCALES>`__
#: for details.
NAMED_COLOR_SCALES = sorted(str(name) for name in jl.keys(jl.SomeGraphs.NAMED_COLOR_SCALES))

#: The JavaScript which completes a scripted figure (see ``Graph.scripted_json``) once a browser draws it: it fits the
#: plot area of a same scale graph to the width it is drawn at, and builds the hovers of a heatmap's cells. It defines
#: ``some_graphs_attach(graph, plotly)``, for front ends showing the figure (e.g. a notebook widget). See the Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/utilities.html#SomeGraphs.Common.SOME_GRAPHS_SCRIPT>`__
#: for details.
SOME_GRAPHS_SCRIPT = str(jl.SomeGraphs.SOME_GRAPHS_SCRIPT)

# The oldest plotly.js which shows SomeGraphs' figures correctly. A notebook shows a figure with the plotly.js which
# plotly.py bundles.
_MIN_PLOTLY_JS_VERSION = (3, 1, 0)


# Raise an error if the ``plotly_js_version`` bundled by plotly.py is older than ``_MIN_PLOTLY_JS_VERSION``.
def _check_plotly_js_version(plotly_js_version: str) -> None:
    if tuple(int(number) for number in re.findall(r"\d+", plotly_js_version)[:3]) < _MIN_PLOTLY_JS_VERSION:
        minimal_version = ".".join(str(number) for number in _MIN_PLOTLY_JS_VERSION)
        raise ImportError(
            f"plotly {plotly.__version__} bundles plotly.js {plotly_js_version}, "
            f"but somegraphspy needs at least {minimal_version}; upgrade plotly"
        )


_check_plotly_js_version(get_plotlyjs_version())


class Validated(JlObject):
    """
    A common type for objects that support validation. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/validations.html#SomeGraphs.Validations.Validated>`__
    for details.
    """

    def validate(self, name: str = "value") -> None:
        """
        Validate the object, raising an exception describing the problem if it isn't valid.

        The ``name`` is used as the prefix of the path reported in the error message.
        """
        jl.SomeGraphs.validate(jl.SomeGraphs.ValidationContext(jl.Vector([name])), self.jl_obj)


class ValuesOrientation(JlEnum):
    """
    The orientation of the values axis. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.ValuesOrientation>`__
    for details.
    """

    #: Show the values in the horizontal (X) axis.
    HorizontalValues = "HorizontalValues"
    #: Show the values in the vertical (Y) axis.
    VerticalValues = "VerticalValues"


register_jl_type("ValuesOrientation", ValuesOrientation)


class LogBase(JlEnum):
    """
    The base of the logarithm used to scale values. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.LogBase>`__
    for details.
    """

    #: Scale the values using a base 10 logarithm.
    Log10Base = "Log10Base"
    #: Scale the values using a base 2 logarithm.
    Log2Base = "Log2Base"


register_jl_type("LogBase", LogBase)


class LineStyle(JlEnum):
    """
    The style of a line. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.LineStyle>`__
    for details.
    """

    #: Draw a solid line.
    SolidLine = "SolidLine"
    #: Draw a dashed line.
    DashLine = "DashLine"
    #: Draw a dotted line.
    DotLine = "DotLine"
    #: Draw a dash-dotted line.
    DashDotLine = "DashDotLine"


register_jl_type("LineStyle", LineStyle)


class Stacking(JlEnum):
    """
    How to stack multiple series on top of each other. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.Stacking>`__
    for details.
    """

    #: Stack the actual values.
    StackValues = "StackValues"
    #: Stack the fractions of the values out of the total.
    StackFractions = "StackFractions"


register_jl_type("Stacking", Stacking)


class AxisPosition(JlEnum):
    """
    Where the line of an axis is drawn, with its ticks and their labels, across the other axis. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.AxisPosition>`__
    for details.
    """

    #: No line. The ticks and labels are at the edge of the plot.
    EdgePosition = "EdgePosition"
    #: At the minimum of the other axis' values.
    MinimumPosition = "MinimumPosition"
    #: At the other axis' 0, which is forced into its range (if it can't be shown, at the minimum).
    ZeroPosition = "ZeroPosition"
    #: At the ``position_value`` of the other axis, which must be in its range.
    ValuePosition = "ValuePosition"


register_jl_type("AxisPosition", AxisPosition)


#: The color of the entities whose categorical value is empty, by default (see :py:obj:`AutomaticColors` and
#: :py:func:`categorical_palette`). See the Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.EMPTY_CATEGORY_COLOR>`__
#: for details.
EMPTY_CATEGORY_COLOR = str(jl.SomeGraphs.EMPTY_CATEGORY_COLOR)


class AutomaticColors(JlObject):
    """
    A marker for the ``palette`` of a :py:obj:`ColorsConfiguration`, specifying that string color values are
    categorical keys whose colors are picked automatically. The entities whose value is empty are drawn in the
    ``empty_color`` instead. If it is ``None``, the value of a shown entity can't be empty. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.AutomaticColors>`__
    for details.
    """

    #: The color of the entities whose value is empty, or ``None``.
    empty_color: str | None

    def __init__(self, *, empty_color: str | None | DefaultValue = DEFAULT) -> None:
        super().__init__(jl.SomeGraphs.AutomaticColors(**_given(empty_color=empty_color)))


register_jl_type("AutomaticColors", AutomaticColors)

#: The ways to specify how to color data: a named Plotly color scale, an explicit continuous or categorical palette, or
#: :py:obj:`AutomaticColors`.
Palette = str | ContinuousColors | CategoricalColors | AutomaticColors


class MarginsConfiguration(Validated):
    """
    Configure the margins of the graph, in pixels. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.MarginsConfiguration>`__
    for details.
    """

    #: The left margin.
    left: int
    #: The bottom margin.
    bottom: int
    #: The right margin.
    right: int
    #: The top margin.
    top: int

    def __init__(
        self,
        *,
        left: int | DefaultValue = DEFAULT,
        bottom: int | DefaultValue = DEFAULT,
        right: int | DefaultValue = DEFAULT,
        top: int | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.MarginsConfiguration(**_given(left=left, bottom=bottom, right=right, top=top)))


register_jl_type("MarginsConfiguration", MarginsConfiguration)


class FontConfiguration(Validated):
    """
    Configure the font of some text of the graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.FontConfiguration>`__
    for details.
    """

    #: The size of the text, in pixels.
    size: int
    #: Whether the text is bold.
    is_bold: bool
    #: Whether the text is italic.
    is_italic: bool

    def __init__(
        self,
        *,
        size: int | DefaultValue = DEFAULT,
        is_bold: bool | DefaultValue = DEFAULT,
        is_italic: bool | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.FontConfiguration(**_given(size=size, is_bold=is_bold, is_italic=is_italic)))


register_jl_type("FontConfiguration", FontConfiguration)


class GenericSize(JlObject):
    """
    A width and a height. Every size read from a graph is one of these. Make one by :py:obj:`PixelSize`,
    :py:obj:`MaybePixelSize` or :py:obj:`MaybeFloatSize`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.GenericSize>`__
    for details.
    """

    #: The width.
    width: Any
    #: The height.
    height: Any


register_jl_type("GenericSize", GenericSize)


class PixelSize(GenericSize):
    """
    A :py:obj:`GenericSize` in whole pixels, which are 1/96 of an inch. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.PixelSize>`__
    for details.
    """

    #: The width in pixels.
    width: int
    #: The height in pixels.
    height: int

    def __init__(self, width: int, height: int) -> None:
        super().__init__(jl.SomeGraphs.PixelSize(width, height))


class MaybePixelSize(GenericSize):
    """
    A :py:obj:`GenericSize` in whole pixels, which may give either or both of the ``width`` and ``height``. A dimension
    which is ``None`` isn't given. By default, neither is given. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.MaybePixelSize>`__
    for details.
    """

    #: The width in pixels, if given.
    width: int | None
    #: The height in pixels, if given.
    height: int | None

    def __init__(self, *, width: int | None = None, height: int | None = None) -> None:
        super().__init__(jl.SomeGraphs.MaybePixelSize(width=width, height=height))


class MaybeFloatSize(GenericSize):
    """
    A :py:obj:`GenericSize` in pixels, which may be fractions of a pixel. It may give either or both of the ``width``
    and ``height``. A dimension which is ``None`` isn't given. By default, neither is given. In Julia, this is a
    ``GenericSize{Maybe{Float32}}``. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.GenericSize>`__
    for details.
    """

    #: The width in pixels, if given.
    width: float | None
    #: The height in pixels, if given.
    height: float | None

    def __init__(self, *, width: float | None = None, height: float | None = None) -> None:
        super().__init__(jl.SomeGraphs.GenericSize[jl.Union[jl.Nothing, jl.Float32]](width, height))


class PixelRectangle(JlObject):
    """
    A rectangle in a figure, in whole pixels. Its ``left`` and ``top`` are measured from the figure's top-left corner.
    See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.PixelRectangle>`__
    for details.
    """

    #: The left edge, from the figure's left edge.
    left: int
    #: The top edge, from the figure's top edge.
    top: int
    #: The width.
    width: int
    #: The height.
    height: int

    def __init__(self, *, left: int, top: int, width: int, height: int) -> None:
        super().__init__(jl.SomeGraphs.PixelRectangle(left=left, top=top, width=width, height=height))


register_jl_type("PixelRectangle", PixelRectangle)


class GraphSizes(JlObject):
    """
    The sizes of the figure of a graph, in pixels, as its last figure was laid out, as returned by the graph's
    ``sizes``. Along each axis the figure holds the margins, the plot's area they leave, and within it the data area,
    beside the annotations and the dendogram (if any). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.GraphSizes>`__
    for details.
    """

    #: The size of the whole figure.
    figure: GenericSize
    #: The plot's area, which the margins leave in the figure. Its ``left`` and ``top`` are the left and top margins.
    plot: PixelRectangle
    #: The data area: the plot's area less the annotations and dendograms beside it. It includes the gaps between groups
    #: of entries or between sub-graphs. A configured ``data_size`` is the size of this area.
    data: PixelRectangle
    #: The part of the data area which the data is drawn in. Usually this is all of it. With the ``same_scale``, explicit
    #: ranges on both axes and a known figure size, it is the part which keeps a unit the same length on both axes. SVG
    #: and PNG images and HTML pages hold it.
    used_data: PixelRectangle
    #: The size of the net data area: the data area less these gaps.
    net_data: GenericSize
    #: The size of the smallest figure whose net data area is large enough.
    minimal: GenericSize


register_jl_type("GraphSizes", GraphSizes)


class FigureConfiguration(Validated):
    """
    Configure the overall figure. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.FigureConfiguration>`__
    for details.

    A size too small for the graph's content is an error. Instead of the figure's ``size``, the ``data_size`` may be
    given, and the figure's size is then whatever holds it.
    """

    #: The margins around the graph.
    margins: MarginsConfiguration
    #: The size of the figure in pixels (either dimension may be ``None``).
    size: GenericSize
    #: The size of the data area in pixels, from which the figure's size is derived (either dimension may be ``None``).
    data_size: GenericSize
    #: The least size of the net data area in pixels.
    minimal_net_data_size: GenericSize
    #: The color of the area behind the graph itself.
    background_color: str
    #: The color of the area around the graph.
    paper_color: str
    #: The font of the figure's title.
    title_font: FontConfiguration
    #: The gap in pixels between the graph and the side panel of legends, between its columns, and between the legends
    #: of a column.
    legends_gap: int
    #: The sizes of the graph's last figure; every figure refreshes it, and the graph's ``sizes`` reads it.
    final_sizes: GraphSizes | None

    def __init__(
        self,
        *,
        margins: MarginsConfiguration | DefaultValue = DEFAULT,
        size: MaybePixelSize | DefaultValue = DEFAULT,
        data_size: MaybePixelSize | DefaultValue = DEFAULT,
        minimal_net_data_size: PixelSize | DefaultValue = DEFAULT,
        background_color: str | DefaultValue = DEFAULT,
        paper_color: str | DefaultValue = DEFAULT,
        title_font: FontConfiguration | DefaultValue = DEFAULT,
        legends_gap: int | DefaultValue = DEFAULT,
        final_sizes: GraphSizes | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.FigureConfiguration(
                **_given(
                    margins=margins,
                    size=size,
                    data_size=data_size,
                    minimal_net_data_size=minimal_net_data_size,
                    background_color=background_color,
                    paper_color=paper_color,
                    title_font=title_font,
                    legends_gap=legends_gap,
                    final_sizes=final_sizes,
                )
            )
        )


register_jl_type("FigureConfiguration", FigureConfiguration)


class ScaleConfiguration(Validated):
    """
    Configure how to scale data values (of an axis, of colors, of sizes). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.ScaleConfiguration>`__
    for details.
    """

    #: The minimal value shown.
    minimum: float | None
    #: The maximal value shown.
    maximum: float | None
    #: Whether entities hidden by a mask still take part in the automatic range.
    include_hidden: bool
    #: Scale the values by a logarithm of this base.
    log_base: LogBase | None
    #: Added to the values before taking their logarithm.
    log_regularization: float
    #: Show the values as percents.
    percent: bool
    #: The digits after the decimal point of the tick labels (on a log10 scale, only of its powers of 10; on a log2 scale,
    #: of the exponents).
    ticks_digits: int | None

    def __init__(
        self,
        *,
        minimum: float | None | DefaultValue = DEFAULT,
        maximum: float | None | DefaultValue = DEFAULT,
        include_hidden: bool | DefaultValue = DEFAULT,
        log_base: LogBase | None | DefaultValue = DEFAULT,
        log_regularization: float | DefaultValue = DEFAULT,
        percent: bool | DefaultValue = DEFAULT,
        ticks_digits: int | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.ScaleConfiguration(
                **_given(
                    minimum=minimum,
                    maximum=maximum,
                    include_hidden=include_hidden,
                    log_base=log_base,
                    log_regularization=log_regularization,
                    percent=percent,
                    ticks_digits=ticks_digits,
                )
            )
        )


register_jl_type("ScaleConfiguration", ScaleConfiguration)


class LegendConfiguration(Validated):
    """
    Configure the legend (or color scale) of something shown in a graph, and its place in the side panel. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.LegendConfiguration>`__
    for details.
    """

    #: Show the legend.
    show: bool
    #: The width of the legend in pixels (computed from its content by default).
    width: int | None
    #: The height of the legend as a fraction of the plot's height.
    height: float | None
    #: The (1-based) column of the side panel the legend is in.
    column: int | None
    #: The order of the legend in its column.
    order: float | None
    #: The font of the entries (or of a color scale's tick labels).
    font: FontConfiguration
    #: The font of the title.
    title_font: FontConfiguration

    def __init__(
        self,
        *,
        show: bool | DefaultValue = DEFAULT,
        width: int | None | DefaultValue = DEFAULT,
        height: float | None | DefaultValue = DEFAULT,
        column: int | None | DefaultValue = DEFAULT,
        order: float | None | DefaultValue = DEFAULT,
        font: FontConfiguration | DefaultValue = DEFAULT,
        title_font: FontConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LegendConfiguration(
                **_given(
                    show=show,
                    width=width,
                    height=height,
                    column=column,
                    order=order,
                    font=font,
                    title_font=title_font,
                )
            )
        )


register_jl_type("LegendConfiguration", LegendConfiguration)


class SizesConfiguration(Validated):
    """
    Configure how to scale data values into sizes (in pixels). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.SizesConfiguration>`__
    for details.
    """

    #: Use this fixed size for everything, instead of scaling the data.
    fixed: float | None
    #: How to scale the data values.
    scale: ScaleConfiguration
    #: The size of the smallest data value.
    smallest: float
    #: Added to the ``smallest`` size for the largest data value.
    span: float
    #: The legend of the sizes.
    legend: LegendConfiguration
    #: The title to use when showing the legend.
    title: str | None

    def __init__(
        self,
        *,
        fixed: float | None | DefaultValue = DEFAULT,
        scale: ScaleConfiguration | DefaultValue = DEFAULT,
        smallest: float | DefaultValue = DEFAULT,
        span: float | DefaultValue = DEFAULT,
        legend: LegendConfiguration | DefaultValue = DEFAULT,
        title: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.SizesConfiguration(
                **_given(fixed=fixed, scale=scale, smallest=smallest, span=span, legend=legend, title=title)
            )
        )


register_jl_type("SizesConfiguration", SizesConfiguration)


class AxisConfiguration(Validated):
    """
    Configure an axis of a graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.AxisConfiguration>`__
    for details.
    """

    #: How to scale the values shown in the axis.
    scale: ScaleConfiguration
    #: Where the line of the axis is drawn, with its ticks and their labels, across the other axis.
    position: AxisPosition
    #: The value of the other axis the line is drawn at, given only with ``ValuePosition``.
    position_value: float | None
    #: Show the tick labels.
    show_ticks: bool
    #: Rotate the tick labels by this angle, in degrees.
    ticks_angle: float | None
    #: The font of the tick labels.
    ticks_font: FontConfiguration
    #: Show the grid lines (across the plot at the ticks).
    show_grid: bool
    #: The color of the grid lines.
    grid_color: str
    #: The title of the axis.
    title: str | None
    #: The font of the title.
    title_font: FontConfiguration

    def __init__(
        self,
        *,
        scale: ScaleConfiguration | DefaultValue = DEFAULT,
        position: AxisPosition | DefaultValue = DEFAULT,
        position_value: float | None | DefaultValue = DEFAULT,
        show_ticks: bool | DefaultValue = DEFAULT,
        ticks_angle: float | None | DefaultValue = DEFAULT,
        ticks_font: FontConfiguration | DefaultValue = DEFAULT,
        show_grid: bool | DefaultValue = DEFAULT,
        grid_color: str | DefaultValue = DEFAULT,
        title: str | None | DefaultValue = DEFAULT,
        title_font: FontConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.AxisConfiguration(
                **_given(
                    scale=scale,
                    position=position,
                    position_value=position_value,
                    show_ticks=show_ticks,
                    ticks_angle=ticks_angle,
                    ticks_font=ticks_font,
                    show_grid=show_grid,
                    grid_color=grid_color,
                    title=title,
                    title_font=title_font,
                )
            )
        )


register_jl_type("AxisConfiguration", AxisConfiguration)


class LineConfiguration(Validated):
    """
    Configure a line in a graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.LineConfiguration>`__
    for details.
    """

    #: The width of the line in pixels.
    width: float | None
    #: The style of the line, or ``None`` not to show it at all.
    style: LineStyle | None
    #: Fill the area below (or to the left of) the line.
    is_filled: bool
    #: The color of the line.
    color: str | None

    def __init__(
        self,
        *,
        width: float | None | DefaultValue = DEFAULT,
        style: LineStyle | None | DefaultValue = DEFAULT,
        is_filled: bool | DefaultValue = DEFAULT,
        color: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.LineConfiguration(**_given(width=width, style=style, is_filled=is_filled, color=color))
        )


register_jl_type("LineConfiguration", LineConfiguration)


class BandConfiguration(Validated):
    """
    Configure a single band in a graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.BandConfiguration>`__
    for details.
    """

    #: The offset of the band, or ``None`` not to show it at all.
    offset: float | None
    #: How to draw the boundary line of the band.
    line: LineConfiguration

    def __init__(
        self,
        *,
        offset: float | None | DefaultValue = DEFAULT,
        line: LineConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.BandConfiguration(**_given(offset=offset, line=line)))


register_jl_type("BandConfiguration", BandConfiguration)


class BandsConfiguration(Validated):
    """
    Configure the partition of a graph into low, middle and high regions. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.BandsConfiguration>`__
    for details.
    """

    #: The band separating the low region.
    low: BandConfiguration
    #: The band in the middle region.
    middle: BandConfiguration
    #: The band separating the high region.
    high: BandConfiguration

    def __init__(
        self,
        *,
        low: BandConfiguration | DefaultValue = DEFAULT,
        middle: BandConfiguration | DefaultValue = DEFAULT,
        high: BandConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.BandsConfiguration(**_given(low=low, middle=middle, high=high)))


register_jl_type("BandsConfiguration", BandsConfiguration)


class BandsData(JlObject):
    """
    Override the band offsets specified in the configuration, when they depend on the data. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.BandsData>`__
    for details.
    """

    #: The offset of the band separating the low region.
    low_offset: float | None
    #: The offset of the band in the middle region.
    middle_offset: float | None
    #: The offset of the band separating the high region.
    high_offset: float | None

    def __init__(
        self,
        *,
        low_offset: float | None | DefaultValue = DEFAULT,
        middle_offset: float | None | DefaultValue = DEFAULT,
        high_offset: float | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.BandsData(
                **_given(low_offset=low_offset, middle_offset=middle_offset, high_offset=high_offset)
            )
        )


register_jl_type("BandsData", BandsData)


class ColorsConfiguration(Validated):
    """
    Configure how to color some data. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.ColorsConfiguration>`__
    for the (many) supported combinations of configuration and data.
    """

    #: How to map the colors data to actual colors.
    palette: Palette | None
    #: Give all the entities this same color.
    fixed: str | None
    #: How to scale the (numeric) colors data.
    scale: ScaleConfiguration
    #: The legend (or color scale) of the colors.
    legend: LegendConfiguration
    #: The title to use when showing the legend.
    title: str | None

    def __init__(
        self,
        *,
        palette: Palette | None | DefaultValue = DEFAULT,
        fixed: str | None | DefaultValue = DEFAULT,
        scale: ScaleConfiguration | DefaultValue = DEFAULT,
        legend: LegendConfiguration | DefaultValue = DEFAULT,
        title: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.ColorsConfiguration(
                **_given(palette=palette, fixed=fixed, scale=scale, legend=legend, title=title)
            )
        )


register_jl_type("ColorsConfiguration", ColorsConfiguration)


class AnnotationSize(Validated):
    """
    Configure the size of the annotations shown next to a graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.AnnotationSize>`__
    for details.
    """

    #: The size of each annotation, in pixels.
    size: int
    #: The gap between annotations, in pixels.
    gap: int

    def __init__(
        self,
        *,
        size: int | DefaultValue = DEFAULT,
        gap: int | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.AnnotationSize(**_given(size=size, gap=gap)))


register_jl_type("AnnotationSize", AnnotationSize)


class SubGraphsConfiguration(Validated):
    """
    Configure whether the parts of a graph (e.g., its series or distributions) are shown in separate sub-graphs, the gap
    between them, and the minimal size of each. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.SubGraphsConfiguration>`__
    for details.
    """

    #: Whether each part is shown in its own sub-graph.
    separate: bool
    #: The gap between the sub-graphs, in pixels.
    gap: int
    #: The least size of each sub-graph, in pixels, along the axis the sub-graphs are placed along.
    minimal_size: int

    def __init__(
        self,
        *,
        separate: bool | DefaultValue = DEFAULT,
        gap: int | DefaultValue = DEFAULT,
        minimal_size: int | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.SubGraphsConfiguration(**_given(separate=separate, gap=gap, minimal_size=minimal_size))
        )


register_jl_type("SubGraphsConfiguration", SubGraphsConfiguration)


class VectorValuesData(JlObject):
    """
    A value per entity for one role of a graph (the X coordinates of points, the heights of bars, ...), and the title of
    these values (which becomes the axis title, the colors title, ...). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.VectorValuesData>`__
    for details.
    """

    #: The values, one per entity; either numbers or strings, depending on the role.
    vector: NumbersVector | StringsVector | None
    #: The title of the values.
    title: str | None

    def __init__(
        self,
        *,
        vector: NumbersVector | StringsVector | None | DefaultValue = DEFAULT,
        title: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.VectorValuesData(**_given(vector=vector, title=title)))


register_jl_type("VectorValuesData", VectorValuesData)


#: How a put shows each value in a hover line. This is a Julia object, opaque to Python. Make one by
#: :py:func:`number_format`, :py:func:`percent_format` or :py:func:`scientific_format`, and add a log exponent by
#: :py:func:`log_hover_format`. See the Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Common.HoverFormat>`__
#: for details.
HoverFormat = NewType("HoverFormat", object)


def number_format(*, digits: int | None = None, sigdigits: int | None = None, separated: bool = True) -> HoverFormat:
    """
    A ``hover_format`` showing each value as a number, with either a fixed number of ``digits`` after the decimal point,
    or ``sigdigits`` significant digits (keeping trailing zeros, and never in scientific notation). Exactly one of them
    must be given. If ``separated``, the digits are grouped by 3 with a narrow no-break space. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Common.number_format>`__
    for details.
    """
    return HoverFormat(jl.SomeGraphs.number_format(digits=digits, sigdigits=sigdigits, separated=separated))


def percent_format(*, digits: int | None = None, sigdigits: int | None = None, separated: bool = True) -> HoverFormat:
    """
    A ``hover_format`` showing each value (a fraction) as a percent, by :py:func:`number_format` of the percent with
    the same keywords. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Common.percent_format>`__
    for details.
    """
    return HoverFormat(jl.SomeGraphs.percent_format(digits=digits, sigdigits=sigdigits, separated=separated))


def log_hover_format(hover_format: HoverFormat, *, log_base: LogBase | None, percent: bool = False) -> HoverFormat:
    """
    A ``hover_format`` showing each value by the ``hover_format``, followed by its exponent in the ``log_base``, marked
    as the ticks of a log2 axis are. If ``percent``, the exponent is of the percent. A value which isn't positive has no
    exponent, and with no ``log_base`` this is the ``hover_format`` itself. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Common.log_hover_format>`__
    for details.
    """
    return HoverFormat(jl.SomeGraphs.log_hover_format(hover_format, log_base=_to_julia(log_base), percent=percent))


def scientific_format(*, digits: int, separated: bool = True) -> HoverFormat:
    """
    A ``hover_format`` showing each value in scientific notation, with ``digits`` digits after the decimal point. The
    ``separated`` is as in :py:func:`number_format`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Common.scientific_format>`__
    for details.
    """
    return HoverFormat(jl.SomeGraphs.scientific_format(digits=digits, separated=separated))


#: The ``hover_format`` of a value when none is given: a float has 3 significant digits, and anything else is as Julia
#: prints it. See the Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Common.DEFAULT_HOVER_FORMAT>`__
#: for details.
DEFAULT_HOVER_FORMAT = HoverFormat(jl.SomeGraphs.DEFAULT_HOVER_FORMAT)


class VectorHoverValues(JlObject):
    """
    A line of the hover of each of some :py:obj:`VectorEntitiesData`: its entry of the ``values`` as text, by the
    ``hover_format`` (if any), prefixed by the ``title`` (if any). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.VectorHoverValues>`__
    for details.
    """

    #: The value of each entity.
    values: NumbersVector | StringsVector
    #: The title of the line.
    title: str | None
    #: How to show each value.
    hover_format: HoverFormat | None

    def __init__(
        self,
        values: NumbersVector | StringsVector,
        *,
        title: str | None | DefaultValue = DEFAULT,
        hover_format: HoverFormat | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.VectorHoverValues(**_given(values=values, title=title, hover_format=hover_format))
        )


register_jl_type("VectorHoverValues", VectorHoverValues)

#: A line of the hover of each of some :py:obj:`VectorEntitiesData`: either the text of each entity, or
#: :py:obj:`VectorHoverValues` to show as text.
VectorHoverLine = StringsVector | VectorHoverValues


class MatrixHoverValues(JlObject):
    """
    The :py:obj:`VectorHoverValues` of a matrix, a line of the hover of each of the cells of
    :py:obj:`MatrixEntitiesData`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.MatrixHoverValues>`__
    for details.
    """

    #: The value of each cell.
    values: NumbersMatrix | StringsMatrix
    #: The title of the line.
    title: str | None
    #: How to show each value.
    hover_format: HoverFormat | None

    def __init__(
        self,
        values: NumbersMatrix | StringsMatrix,
        *,
        title: str | None | DefaultValue = DEFAULT,
        hover_format: HoverFormat | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.MatrixHoverValues(**_given(values=values, title=title, hover_format=hover_format))
        )


register_jl_type("MatrixHoverValues", MatrixHoverValues)

#: A line of the hover of each of the cells of :py:obj:`MatrixEntitiesData`: either the text of each cell, or
#: :py:obj:`MatrixHoverValues` to show as text.
MatrixHoverLine = StringsMatrix | MatrixHoverValues


class VectorEntitiesData(JlObject):
    """
    The names, hovers and mask of one set of entities of a graph (the points, the bars, ...), shared by all the roles of
    these entities. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.VectorEntitiesData>`__
    for details.
    """

    #: The name of each entity.
    names: StringsVector | None
    #: The lines of the hover of each entity, joined when the figure is built.
    hover_lines: list[VectorHoverLine]
    #: Which entities to show.
    mask: BoolsVector | None
    #: The (1-based) order of the entities. What it means depends on the graph: the draw order of points and edges,
    #: the order of bars along the bar axis, the layout of a heatmap axis. It is rejected where it has no meaning.
    order: IntegersVector | None

    def __init__(
        self,
        *,
        names: StringsVector | None | DefaultValue = DEFAULT,
        hover_lines: Sequence[VectorHoverLine] | DefaultValue = DEFAULT,
        mask: BoolsVector | None | DefaultValue = DEFAULT,
        order: IntegersVector | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.VectorEntitiesData(**_given(names=names, hover_lines=hover_lines, mask=mask, order=order))
        )

    def add_hovers(self, hovers: StringsVector, title: str | None | DefaultValue = DEFAULT) -> None:
        """
        Add a line to the hover of each entity: its entry of ``hovers``, prefixed by the ``title`` (if any) as
        ``title: hover``. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Sources.add_hovers!>`__
        for details.
        """
        _add_hovers(self, hovers, title)


register_jl_type("VectorEntitiesData", VectorEntitiesData)


class ArrangementData(JlObject):
    """
    The inputs to arranging the entries of one side of a heatmap, other than the ``order`` of its entities. See the
    Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.ArrangementData>`__
    for details.
    """

    #: A clustering tree of the entries (for example, from the ``SidePlacement`` of a previously generated graph, or
    #: made by SciPy).
    hclust: LinkageMatrix | None
    #: The group of each entry, either numbers or names. The groups have no title.
    groups: VectorValuesData
    #: The subgroup of each entry, nested in its group. A subgroup of one group is unrelated to the same subgroup of
    #: another group, so the subgroups need not be unique. The subgroups have no title.
    subgroups: VectorValuesData
    #: The numbers to order the entries by, in ascending order, instead of the ``order`` of the entities. Entries with
    #: the same number keep their order. The values have no title.
    order_by: VectorValuesData
    #: The features to cluster the entries by, instead of the entries values.
    arrange_by: NumbersMatrix | None

    def __init__(
        self,
        *,
        hclust: LinkageMatrix | None | DefaultValue = DEFAULT,
        groups: VectorValuesData | DefaultValue = DEFAULT,
        subgroups: VectorValuesData | DefaultValue = DEFAULT,
        order_by: VectorValuesData | DefaultValue = DEFAULT,
        arrange_by: NumbersMatrix | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.ArrangementData(
                **_given(
                    hclust=_tree_to_julia(hclust),
                    groups=groups,
                    subgroups=subgroups,
                    order_by=order_by,
                    arrange_by=arrange_by,
                )
            )
        )

    def __setattr__(self, name: str, value: Any) -> None:
        # The tree is the one field whose Python value (a linkage matrix) doesn't say what it is.
        if name == "hclust":
            value = _tree_to_julia(value)
        super().__setattr__(name, value)


register_jl_type("ArrangementData", ArrangementData)


class SidePlacement(JlObject):
    """
    Where the entries of one side of a heatmap were put: their final order, and the tree they were put by, if one was
    needed. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.SidePlacement>`__
    for details.

    The order is always a permutation of all the entries (hidden ones included). The ``hclust`` is a
    :py:obj:`LinkageMatrix`, so it can also be used by SciPy (e.g., cut into clusters by
    ``scipy.cluster.hierarchy.fcluster``). Either can be given to another graph, to show it in the same order (see
    ``fill_placement``).

    These describe the order of the data, not the order it is displayed in; applying the ``origin`` and skipping the
    hidden entries is up to whoever shows the graph.
    """

    #: The final (1-based) order of the entries; the identity if they weren't reordered at all.
    order: IntegersVector
    #: The tree of the entries, if one was needed.
    hclust: LinkageMatrix | None


register_jl_type("SidePlacement", SidePlacement)


class MatrixValuesData(JlObject):
    """
    A value per row per column of a graph (the entries of a heatmap), and the title of these values. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.MatrixValuesData>`__
    for details.
    """

    #: The values, a row per row and a column per column.
    matrix: NumbersMatrix | None
    #: The title of the values.
    title: str | None

    def __init__(
        self,
        *,
        matrix: NumbersMatrix | None | DefaultValue = DEFAULT,
        title: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.MatrixValuesData(**_given(matrix=matrix, title=title)))


register_jl_type("MatrixValuesData", MatrixValuesData)


class MatrixEntitiesData(JlObject):
    """
    The hovers of the entities of a graph which are arranged in rows and columns (the cells of a heatmap). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.MatrixEntitiesData>`__
    for details.
    """

    #: The lines of the hover of each entity, joined when the figure is built.
    hover_lines: list[MatrixHoverLine]

    def __init__(self, *, hover_lines: Sequence[MatrixHoverLine] | DefaultValue = DEFAULT) -> None:
        super().__init__(jl.SomeGraphs.MatrixEntitiesData(**_given(hover_lines=hover_lines)))

    def add_hovers(self, hovers: StringsMatrix, title: str | None | DefaultValue = DEFAULT) -> None:
        """
        Add a line to the hover of each entity: its entry of ``hovers``, prefixed by the ``title`` (if any) as
        ``title: hover``. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/sources.html#SomeGraphs.Sources.add_hovers!>`__
        for details.
        """
        _add_hovers(self, hovers, title)


register_jl_type("MatrixEntitiesData", MatrixEntitiesData)


def _add_hovers(entities: JlObject, hovers: Any, title: str | None | DefaultValue) -> None:
    # The Julia error is re-raised as a plain Python one, for the same reason as in ``JlObject.__setattr__``.
    try:
        jl.SomeGraphs.add_hovers_b(entities.jl_obj, _to_julia(hovers), **_given(title=title))
    except Exception as exception:  # pylint: disable=broad-exception-caught
        raise RuntimeError(str(exception)) from None


class AnnotationData(Validated):
    """
    The data of a single annotation shown next to a graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.AnnotationData>`__
    for details.
    """

    #: A value per annotated entity, either numbers or category names; their title is the title of the annotation.
    values: VectorValuesData
    #: How to color the annotation values.
    colors: ColorsConfiguration
    #: Whether to show the annotation.
    is_shown: bool

    def __init__(
        self,
        *,
        values: VectorValuesData | DefaultValue = DEFAULT,
        colors: ColorsConfiguration | DefaultValue = DEFAULT,
        is_shown: bool | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.AnnotationData(**_given(values=values, colors=colors, is_shown=is_shown)))


register_jl_type("AnnotationData", AnnotationData)


class AbstractGraphConfiguration(Validated):
    """
    Specify how to display a graph, as much as possible independently of the data itself. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.AbstractGraphConfiguration>`__
    for details.
    """

    #: The configuration of the whole figure, which every graph has.
    figure: FigureConfiguration


class AbstractGraphData(Validated):
    """
    Specify what to display in a graph, as much as possible independently of how to display it. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.AbstractGraphData>`__
    for details.
    """

    #: The title of the whole figure, which every graph has.
    figure_title: str | None


class SvgImage(str):
    """
    The text of an SVG image. It is a plain ``str``, so it can be written to a file as is. A Jupyter notebook shows it
    as the image when it is the value of a cell.
    """

    def _repr_svg_(self) -> str:
        return str(self)


class PngImage(bytes):
    """
    The bytes of a PNG image. It is a plain ``bytes``, so it can be written to a file as is. A Jupyter notebook shows it
    as the image when it is the value of a cell.
    """

    def _repr_png_(self) -> bytes:
        return bytes(self)


class HtmlText(str):
    """
    The text of an HTML page. It is a plain ``str``, so it can be written to a file as is. A Jupyter notebook shows it
    as the page when it is the value of a cell.
    """

    def _repr_html_(self) -> str:
        return str(self)


class Graph(Validated):
    """
    A combination of some :py:obj:`AbstractGraphData` and some :py:obj:`AbstractGraphConfiguration`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.Graph>`__
    for details.
    """

    #: What to display.
    data: AbstractGraphData
    #: How to display it.
    configuration: AbstractGraphConfiguration

    @property
    def json(self) -> str:
        """
        Render the graph as a JSON string describing the Plotly figure. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/utilities.html#SomeGraphs.Common.graph_to_json>`__
        for details.
        """
        return str(jl.SomeGraphs.graph_to_json(self.jl_obj))

    @property
    def scripted_json(self) -> str:
        """
        Render the graph as a JSON string describing a scripted Plotly figure, for a front end which runs
        :py:obj:`SOME_GRAPHS_SCRIPT` where it draws the figure. It leaves out what the script builds in the browser (the
        hover of each cell of a heatmap), so it may be much smaller. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/utilities.html#SomeGraphs.Common.FigureKind>`__
        for details.
        """
        return str(jl.SomeGraphs.graph_to_json(self.jl_obj, kind=jl.SomeGraphs.ScriptedFigure))

    @property
    def svg(self) -> SvgImage:
        """
        Render the graph as a static SVG image, which obeys the ``width`` and ``height`` of the figure configuration.
        See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/utilities.html#SomeGraphs.Common.graph_to_image>`__
        for details.
        """
        return SvgImage(str(self._image("svg").data, "utf-8"))

    @property
    def png(self) -> PngImage:
        """
        Render the graph as a static PNG image, which obeys the ``width`` and ``height`` of the figure configuration.
        See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/utilities.html#SomeGraphs.Common.graph_to_image>`__
        for details.
        """
        return PngImage(self._image("png").tobytes())

    def _image(self, image_format: str) -> np.ndarray:
        # The bytes of the graph rendered as an image in the ``image_format``. They share the memory of the Julia vector,
        # so each property copies them only once.
        return np.asarray(jl.SomeGraphs.graph_to_image(self.jl_obj, image_format), dtype=np.uint8)

    @property
    def html(self) -> HtmlText:
        """
        Render the graph as an HTML page, which shows the interactive Plotly figure. The page loads plotly.js from the
        internet. This is what :py:obj:`save` writes to an ``html`` file. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/utilities.html#SomeGraphs.Common.graph_to_html>`__
        for details.
        """
        return HtmlText(jl.SomeGraphs.graph_to_html(self.jl_obj))

    @property
    def standalone_html(self) -> HtmlText:
        """
        Render the graph as a standalone HTML page, which shows the interactive Plotly figure. The page includes
        plotly.js (a few megabytes), so it works offline. This is what :py:obj:`save` writes to an ``html`` file if
        ``standalone``. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/utilities.html#SomeGraphs.Common.graph_to_html>`__
        for details.
        """
        return HtmlText(jl.SomeGraphs.graph_to_html(self.jl_obj, standalone=True))

    @property
    def sizes(self) -> GraphSizes:
        """
        The sizes of the graph's figure in pixels, including the smallest figure it fits in. Asking for them makes the
        figure if there is none yet. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.GraphSizes>`__
        for details.
        """
        return _from_julia(jl.getproperty(self.jl_obj, jl.Symbol("sizes")))

    @property
    def fig(self) -> Figure:
        """
        Render the graph as a ``plotly`` figure, which can be displayed and further manipulated using the normal
        ``plotly`` API. A Jupyter notebook shows it as the interactive figure when it is the value of a cell. It has no
        template (``plotly``'s ``"none"``), so it looks as the graph's ``svg``, ``png`` and ``html`` do, rather than
        taking ``plotly``'s default template (which, e.g., outlines bars).
        """
        figure = from_json(self.json)
        figure.layout.template = "none"
        return figure

    def show(self) -> None:
        """
        Display the graph, opening it in a browser when not running in a notebook.
        """
        self.fig.show()

    def save(self, output_file: str, *, standalone: bool | DefaultValue = DEFAULT) -> None:
        """
        Save the graph to a file. The format is deduced from the suffix of the file name. An ``html`` file is the
        :py:obj:`html` page, or the :py:obj:`standalone_html` page if ``standalone``. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.save_graph>`__
        for details.

        Unlike the Plotly ``savefig`` function, this obeys the ``width`` and ``height`` of the figure configuration.
        Writing anything other than an ``html`` file starts a Kaleido process, which is slow the first time.
        """
        jl.SomeGraphs.save_graph(self.jl_obj, output_file, **_given(standalone=standalone))

    def flip_axes(self) -> "Graph":
        """
        Return a new graph with the axes flipped. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.flip_axes>`__
        for details.

        The returned graph shares storage with the original where possible.
        """
        return self.__class__.wrap_jl_object(jl.SomeGraphs.flip_axes(self.jl_obj))

    def flip_axes_in_place(self) -> "Graph":
        """
        Flip the axes of the graph in-place and return it. See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.flip_axes!>`__
        for details.
        """
        return self.__class__.wrap_jl_object(jl.SomeGraphs.flip_axes_b(self.jl_obj))

    def clone_sharing_data(self) -> "Graph":
        """
        Return a copy of the graph which shares its data values (its vectors, matrices, trees, ...) and nothing else.
        Any field of the copy can be set without changing this graph, but changing a data value in place changes both.
        See the Julia
        `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.clone_sharing_data>`__
        for details.
        """
        return self.__class__.wrap_jl_object(jl.SomeGraphs.clone_sharing_data(self.jl_obj))

    def validate(self, name: str = "graph") -> None:
        """
        Validate the graph, raising an exception describing the problem if it isn't valid.

        The ``name`` is used as the prefix of the path reported in the error message.
        """
        super().validate(name)


def categorical_palette(
    values: StringsVector | Any,
    palette: str | DefaultValue = DEFAULT,
    *,
    empty_color: str | None | DefaultValue = DEFAULT,
) -> CategoricalColors:
    """
    Create a categorical colors palette assigning a distinct color to each of the non-empty ``values``. An empty value
    gets the ``empty_color``, after the others. If it is ``None``, the ``values`` can't be empty. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.categorical_palette>`__
    for details.
    """
    jl_values = jl.Vector(np.array([str(value) for value in values], dtype=str))
    if isinstance(palette, DefaultValue):
        jl_palette = jl.SomeGraphs.categorical_palette(jl_values, **_given(empty_color=empty_color))
    else:
        jl_palette = jl.SomeGraphs.categorical_palette(jl_values, palette, **_given(empty_color=empty_color))
    return {str(key): str(jl.getindex(jl_palette, key)) for key in jl.keys(jl_palette)}


def is_specified_field(configuration: AbstractGraphConfiguration, path: str) -> bool:
    """
    Whether the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of a graph's ``configuration`` is
    specified, that is, differs from the same field of the default configuration of the same kind of graph. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.is_specified_field>`__
    for details.
    """
    return bool(jl.SomeGraphs.is_specified_field(configuration.jl_obj, path))


def is_relevant_field(configuration: AbstractGraphConfiguration, path: str) -> bool:
    """
    Whether the graph draws the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of its
    ``configuration``. Specifying a field which isn't relevant is an error. Only the leaf fields of the axes are checked.
    Any other field is relevant. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/common.html#SomeGraphs.Common.is_relevant_field>`__
    for details.
    """
    return bool(jl.SomeGraphs.is_relevant_field(configuration.jl_obj, path))
