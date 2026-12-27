"""
Common data types for specifying graphs. See the Julia
:jl:`documentation <common.html>` for details.
"""

# The enum values are named exactly as they are in Julia, so they are not UPPER_CASE.
# pylint: disable=invalid-name

# This mirrors the Julia ``Common`` module, so it is one module.
# pylint: disable=too-many-lines

# The generated module of the schema (``somegraphs_schema``) has types of the same names, with the same fields.
# pylint: disable=duplicate-code

import base64
import hashlib
import html
import json
import math
import os
import re
import sys
from dataclasses import dataclass
from dataclasses import field
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import NewType
from typing import Sequence
from typing import Tuple
from typing import cast

import numpy as np
import plotly  # type: ignore
from plotly.graph_objects import Figure  # type: ignore
from plotly.io import from_json  # type: ignore
from plotly.offline import get_plotlyjs_version  # type: ignore

from .export_driver import _set_draw_seconds_per_entry
from .export_driver import default_draw_seconds_per_entry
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
from .schema_common import categorical_palette as _schema_categorical_palette
from .somegraphs_schema import DEFAULT_BASE_PATHS
from .somegraphs_schema import FILE_SUFFIXES
from .somegraphs_schema import ComputedCategoricalPalette
from .somegraphs_schema import DrawingFormat
from .somegraphs_schema import _check_instance
from .somegraphs_schema import _type_error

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
    "Drawing",
    "DrawingFormat",
    "Drawings",
    "EMPTY_CATEGORY_COLOR",
    "FigureConfiguration",
    "FontConfiguration",
    "GenericSize",
    "Graph",
    "GraphFigure",
    "GraphSizes",
    "HoverFormat",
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
    "MatrixTitledData",
    "MaybeFloatSize",
    "MaybePixelSize",
    "NAMED_COLOR_SCALES",
    "NumbersMatrix",
    "NumbersVector",
    "Palette",
    "PixelRectangle",
    "PixelSize",
    "ScaleConfiguration",
    "SidePlacement",
    "SizesConfiguration",
    "Stacking",
    "StringsMatrix",
    "StringsVector",
    "SubGraphsConfiguration",
    "Validated",
    "ValuesOrientation",
    "VectorEntitiesData",
    "VectorHoverLine",
    "VectorHoverValues",
    "VectorOnlyData",
    "VectorTitledData",
    "categorical_palette",
    "default_draw_seconds_per_entry",
    "default_figure_directory",
    "default_figure_format",
    "is_relevant_field",
    "is_specified_field",
    "log_hover_format",
    "number_format",
    "percent_format",
    "scientific_format",
    "set_figure_defaults",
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
#: :jl:`documentation <common.html#SomeGraphs.Common.ContinuousColors>`
#: for details.
ContinuousColors = Sequence[Tuple[float, str]]

#: A categorical colors palette, mapping string values to colors. An empty color means the entity will not be shown.
#: See the Julia
#: :jl:`documentation <common.html#SomeGraphs.Common.CategoricalColors>`
#: for details.
CategoricalColors = Mapping[str, str]

#: The names of the standard Plotly color scales that can be used as a ``palette``. See the Julia
#: :jl:`documentation <common.html#SomeGraphs.Common.NAMED_COLOR_SCALES>`
#: for details.
NAMED_COLOR_SCALES = sorted(str(name) for name in jl.keys(jl.SomeGraphs.NAMED_COLOR_SCALES))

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
    :jl:`documentation <validations.html#SomeGraphs.Validations.Validated>`
    for details.
    """

    def validate(self, *, name: str = "value") -> None:
        """
        Validate the object, raising an exception describing the problem if it isn't valid.

        The ``name`` is used as the prefix of the path reported in the error message.
        """
        jl.SomeGraphs.Validations.validate(jl.SomeGraphs.Validations.ValidationContext(jl.Vector([name])), self.jl_obj)


class ValuesOrientation(JlEnum):
    """
    The orientation of the values axis. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.ValuesOrientation>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.LogBase>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.LineStyle>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.Stacking>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.AxisPosition>`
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
#: :jl:`documentation <common.html#SomeGraphs.Common.EMPTY_CATEGORY_COLOR>`
#: for details.
EMPTY_CATEGORY_COLOR = str(jl.SomeGraphs.EMPTY_CATEGORY_COLOR)


class AutomaticColors(JlObject):
    """
    A marker for the ``palette`` of a :py:obj:`ColorsConfiguration`, specifying that string color values are
    categorical keys whose colors are picked automatically. The entities whose value is empty are drawn in the
    ``empty_color`` instead. If it is ``None``, the value of a shown entity can't be empty. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.AutomaticColors>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.MarginsConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.FontConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.GenericSize>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.PixelSize>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.MaybePixelSize>`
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
    ``MaybeFloatSize``. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.GenericSize>`
    for details.
    """

    #: The width in pixels, if given.
    width: float | None
    #: The height in pixels, if given.
    height: float | None

    def __init__(self, *, width: float | None = None, height: float | None = None) -> None:
        super().__init__(jl.SomeGraphs.MaybeFloatSize(width=width, height=height))


# SomeGraphs.jl's sizes are the generated types, so each is read as the class of the same name. A ``FloatSize`` (the
# size of the cells of a heatmap) is read as a ``MaybeFloatSize``.
register_jl_type("PixelSize", PixelSize)
register_jl_type("MaybePixelSize", MaybePixelSize)
register_jl_type("MaybeFloatSize", MaybeFloatSize)
register_jl_type("FloatSize", MaybeFloatSize)


class PixelRectangle(JlObject):
    """
    A rectangle in a figure, in whole pixels. Its ``left`` and ``top`` are measured from the figure's top-left corner.
    See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.PixelRectangle>`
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
    The sizes of the figure of a graph, in pixels, as a compile or a render laid it out (the ``sizes`` of a
    :py:obj:`GraphFigure` or of a :py:obj:`Drawing`). Along each axis the figure holds the margins, the plot's area they
    leave, and within it the data area, beside the annotations and the dendogram (if any). See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.GraphSizes>`
    for details.
    """

    #: The size of the whole figure.
    figure: GenericSize
    #: The plot's area, which the margins leave in the figure. Its ``left`` and ``top`` are the left and top margins.
    plot: PixelRectangle
    #: The data area: the plot's area less the annotations and dendograms beside it. It includes the gaps between groups
    #: of entries or between sub-graphs. A configured ``data_size`` is the size of this area.
    data: PixelRectangle
    #: The part of the data area which the data is drawn in. Usually this is all of it. With the ``same_scale``,
    #: explicit ranges on both axes and a known figure size, it is the part which keeps a unit the same length on both
    #: axes. SVG and PNG images and HTML pages hold it.
    used_data: PixelRectangle
    #: The size of the net data area: the data area less these gaps.
    net_data: GenericSize
    #: The size of the smallest figure whose net data area is large enough.
    minimal: GenericSize


register_jl_type("GraphSizes", GraphSizes)


class FigureConfiguration(Validated):
    """
    Configure the overall figure. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.FigureConfiguration>`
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
                )
            )
        )


register_jl_type("FigureConfiguration", FigureConfiguration)


class ScaleConfiguration(Validated):
    """
    Configure how to scale data values (of an axis, of colors, of sizes). See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.ScaleConfiguration>`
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
    #: The digits after the decimal point of the tick labels (on a log10 scale, only of its powers of 10; on a log2
    #: scale, of the exponents).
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
    :jl:`documentation <common.html#SomeGraphs.Common.LegendConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.SizesConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.AxisConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.LineConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.BandConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.BandsConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.BandsData>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.ColorsConfiguration>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.AnnotationSize>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.SubGraphsConfiguration>`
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


class VectorTitledData(JlObject):
    """
    A value per entity for one role of a graph (the X coordinates of points, the heights of bars, ...), and the title of
    these values (which becomes the axis title, the colors title, ...). See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.VectorTitledData>`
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
        super().__init__(jl.SomeGraphs.VectorTitledData(**_given(vector=vector, title=title)))


register_jl_type("VectorTitledData", VectorTitledData)


class VectorOnlyData(JlObject):
    """
    A value per entity for the groups, subgroups or order of a heatmap's side, with no title of its own. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.VectorOnlyData>`
    for details.
    """

    #: The values, one per entity; either numbers or strings, depending on the role.
    vector: NumbersVector | StringsVector | None

    def __init__(
        self,
        *,
        vector: NumbersVector | StringsVector | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.VectorOnlyData(**_given(vector=vector)))


register_jl_type("VectorOnlyData", VectorOnlyData)


#: How a put shows each value in a hover line. This is a Julia object, opaque to Python. Make one by
#: :py:func:`number_format`, :py:func:`percent_format` or :py:func:`scientific_format`, and add a log exponent by
#: :py:func:`log_hover_format`. See the Julia
#: :jl:`documentation <sources.html#SomeGraphs.Common.HoverFormat>`
#: for details.
HoverFormat = NewType("HoverFormat", object)


def number_format(*, digits: int | None = None, sigdigits: int | None = None, separated: bool = True) -> HoverFormat:
    """
    A ``hover_format`` showing each value as a number, with either a fixed number of ``digits`` after the decimal point,
    or ``sigdigits`` significant digits (keeping trailing zeros, and never in scientific notation). Exactly one of them
    must be given. If ``separated``, the digits are grouped by 3 with a narrow no-break space. See the Julia
    :jl:`documentation <sources.html#SomeGraphs.Common.number_format>`
    for details.
    """
    return HoverFormat(jl.SomeGraphs.number_format(digits=digits, sigdigits=sigdigits, separated=separated))


def percent_format(*, digits: int | None = None, sigdigits: int | None = None, separated: bool = True) -> HoverFormat:
    """
    A ``hover_format`` showing each value (a fraction) as a percent, by :py:func:`number_format` of the percent with
    the same keywords. See the Julia
    :jl:`documentation <sources.html#SomeGraphs.Common.percent_format>`
    for details.
    """
    return HoverFormat(jl.SomeGraphs.percent_format(digits=digits, sigdigits=sigdigits, separated=separated))


def log_hover_format(hover_format: HoverFormat, *, log_base: LogBase | None, percent: bool = False) -> HoverFormat:
    """
    A ``hover_format`` showing each value by the ``hover_format``, followed by its exponent in the ``log_base``, marked
    as the ticks of a log2 axis are. If ``percent``, the exponent is of the percent. A value which isn't positive has no
    exponent, and with no ``log_base`` this is the ``hover_format`` itself. See the Julia
    :jl:`documentation <sources.html#SomeGraphs.Common.log_hover_format>`
    for details.
    """
    return HoverFormat(jl.SomeGraphs.log_hover_format(hover_format, log_base=_to_julia(log_base), percent=percent))


def scientific_format(*, digits: int, separated: bool = True) -> HoverFormat:
    """
    A ``hover_format`` showing each value in scientific notation, with ``digits`` digits after the decimal point. The
    ``separated`` is as in :py:func:`number_format`. See the Julia
    :jl:`documentation <sources.html#SomeGraphs.Common.scientific_format>`
    for details.
    """
    return HoverFormat(jl.SomeGraphs.scientific_format(digits=digits, separated=separated))


#: The ``hover_format`` of a value when none is given: a float has 3 significant digits, and anything else is as Julia
#: prints it. See the Julia
#: :jl:`documentation <sources.html#SomeGraphs.Common.DEFAULT_HOVER_FORMAT>`
#: for details.
DEFAULT_HOVER_FORMAT = HoverFormat(jl.SomeGraphs.DEFAULT_HOVER_FORMAT)


class VectorHoverValues(JlObject):
    """
    A line of the hover of each of some :py:obj:`VectorEntitiesData`: its entry of the ``values`` as text, by the
    ``hover_format`` (if any), prefixed by the ``title`` (if any). See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.VectorHoverValues>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.MatrixHoverValues>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.VectorEntitiesData>`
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

    def add_hovers(self, hovers: StringsVector, *, title: str | None | DefaultValue = DEFAULT) -> None:
        """
        Add a line to the hover of each entity: its entry of ``hovers``, prefixed by the ``title`` (if any) as
        ``title: hover``. See the Julia
        :jl:`documentation <sources.html#SomeGraphs.Sources.add_hovers!>`
        for details.
        """
        _add_hovers(self, hovers, title)


register_jl_type("VectorEntitiesData", VectorEntitiesData)


class ArrangementData(JlObject):
    """
    The inputs to arranging the entries of one side of a heatmap, other than the ``order`` of its entities. See the
    Julia
    :jl:`documentation <common.html#SomeGraphs.Common.ArrangementData>`
    for details.
    """

    #: A clustering tree of the entries (for example, from the ``SidePlacement`` of a previously generated graph, or
    #: made by SciPy).
    hclust: LinkageMatrix | None
    #: The group of each entry, either numbers or names. The groups have no title.
    groups: VectorOnlyData
    #: The subgroup of each entry, nested in its group. A subgroup of one group is unrelated to the same subgroup of
    #: another group, so the subgroups need not be unique. The subgroups have no title.
    subgroups: VectorOnlyData
    #: The numbers to order the entries by, in ascending order, instead of the ``order`` of the entities. Entries with
    #: the same number keep their order. The values have no title.
    order_by: VectorOnlyData
    #: The features to cluster the entries by, instead of the entries values.
    arrange_by: NumbersMatrix | None

    def __init__(
        self,
        *,
        hclust: LinkageMatrix | None | DefaultValue = DEFAULT,
        groups: VectorOnlyData | DefaultValue = DEFAULT,
        subgroups: VectorOnlyData | DefaultValue = DEFAULT,
        order_by: VectorOnlyData | DefaultValue = DEFAULT,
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
    :jl:`documentation <common.html#SomeGraphs.Common.SidePlacement>`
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


class MatrixTitledData(JlObject):
    """
    A value per row per column of a graph (the entries of a heatmap), and the title of these values. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.MatrixTitledData>`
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
        super().__init__(jl.SomeGraphs.MatrixTitledData(**_given(matrix=matrix, title=title)))


register_jl_type("MatrixTitledData", MatrixTitledData)


class MatrixEntitiesData(JlObject):
    """
    The hovers of the entities of a graph which are arranged in rows and columns (the cells of a heatmap). See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.MatrixEntitiesData>`
    for details.
    """

    #: The lines of the hover of each entity, joined when the figure is built.
    hover_lines: list[MatrixHoverLine]

    def __init__(self, *, hover_lines: Sequence[MatrixHoverLine] | DefaultValue = DEFAULT) -> None:
        super().__init__(jl.SomeGraphs.MatrixEntitiesData(**_given(hover_lines=hover_lines)))

    def add_hovers(self, hovers: StringsMatrix, *, title: str | None | DefaultValue = DEFAULT) -> None:
        """
        Add a line to the hover of each entity: its entry of ``hovers``, prefixed by the ``title`` (if any) as
        ``title: hover``. See the Julia
        :jl:`documentation <sources.html#SomeGraphs.Sources.add_hovers!>`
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
    :jl:`documentation <common.html#SomeGraphs.Common.AnnotationData>`
    for details.
    """

    #: A value per annotated entity, either numbers or category names; their title is the title of the annotation.
    values: VectorTitledData
    #: How to color the annotation values.
    colors: ColorsConfiguration
    #: Whether to show the annotation.
    is_shown: bool

    def __init__(
        self,
        *,
        values: VectorTitledData | DefaultValue = DEFAULT,
        colors: ColorsConfiguration | DefaultValue = DEFAULT,
        is_shown: bool | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.AnnotationData(**_given(values=values, colors=colors, is_shown=is_shown)))


register_jl_type("AnnotationData", AnnotationData)


class AbstractGraphConfiguration(Validated):
    """
    Specify how to display a graph, as much as possible independently of the data itself. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.AbstractGraphConfiguration>`
    for details.
    """

    #: The configuration of the whole figure, which every graph has.
    figure: FigureConfiguration


class AbstractGraphData(Validated):
    """
    Specify what to display in a graph, as much as possible independently of how to display it. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.AbstractGraphData>`
    for details.
    """

    #: The title of the whole figure, which every graph has.
    figure_title: str | None


# The suffix of the file of each format of a drawing, from the generated ``FILE_SUFFIXES``. metacellswidgets' forms name
# their files by it, until framework-E-PY-5 (retire metacellswidgets).
_FILE_SUFFIXES: Mapping[DrawingFormat, str] = {
    drawing_format: FILE_SUFFIXES[drawing_format.value] for drawing_format in DrawingFormat
}

# The MIME type of each image format of a drawing, which a notebook shows as it is.
_IMAGE_MIME_TYPES: Mapping[DrawingFormat, str] = {
    DrawingFormat.PngFormat: "image/png",
    DrawingFormat.SvgFormat: "image/svg+xml",
}

# The MIME type of each static format of a drawing. metacellswidgets' forms show a static drawing by it, until
# framework-E-PY-5 (retire metacellswidgets).
_NOTEBOOK_MIME_TYPES: Mapping[DrawingFormat, str] = {**_IMAGE_MIME_TYPES, DrawingFormat.PdfFormat: "application/pdf"}

# Checks that a format is a member of ``DrawingFormat``, as the generated module checks a field of an enum.
_check_drawing_format = _check_instance(DrawingFormat)


def _check_path(value: Any, path: str) -> str | os.PathLike:
    # The ``value``, if it is a path (a string or an ``os.PathLike``), else a ``ValueError`` in the words of the
    # generated module's checks, at the ``path``.
    if not isinstance(value, (str, os.PathLike)):
        raise _type_error(path, "a str or a path", value)
    return value


def _check_given_path(value: Any, path: str) -> None:
    # Check a ``value`` which may be a path, ``None`` or ``DEFAULT`` (see ``_check_path``).
    if value is not None and not isinstance(value, DefaultValue):
        _check_path(value, path)


def _check_base_path(base_path: Any) -> None:
    # Check a ``base_path`` which may be a path or ``DEFAULT`` (see ``_check_path``).
    if not isinstance(base_path, DefaultValue):
        _check_path(base_path, "base_path")


def _notebook_template(name: str) -> str:
    # The text of the template of a notebook output of the ``name`` (see "The notebook templates" in the usage page of
    # SomeGraphs.js).
    return (Path(__file__).parent / "vendored" / f"somegraphs.notebook_{name}.html").read_text(encoding="utf8")


# The template of the notebook output of a PNG or an SVG drawing: an image of a data URI.
_NOTEBOOK_IMAGE_TEMPLATE = _notebook_template("image")

# The template of the notebook output of an HTML drawing: its PNG, and its page in an iframe.
_NOTEBOOK_PAGE_TEMPLATE = _notebook_template("page")

# The template of the notebook output of a PDF drawing: its PNG, and the PDF in an iframe.
_NOTEBOOK_PDF_TEMPLATE = _notebook_template("pdf")


def _checked_format(format: Any) -> DrawingFormat:  # pylint: disable=redefined-builtin
    # The ``format``, if it is a member of ``DrawingFormat``. Anything else, a string included, is a ``ValueError``.
    return _check_drawing_format(format, "format")


def _ipython() -> Any:
    # The running IPython shell, or ``None`` if there is none. IPython isn't a dependency, and a script doesn't import
    # it. A running shell has imported it, so if it isn't imported, there is no shell.
    ipython_module = sys.modules.get("IPython")
    if ipython_module is None:
        return None
    return ipython_module.get_ipython()


# Whether a request to run code in this kernel was a notebook's (see ``_is_in_notebook``).
_IS_NOTEBOOK_KERNEL = False


def _is_in_notebook() -> bool:
    # Whether this runs in a notebook's kernel, rather than, e.g., a script, IPython's terminal, or a console (e.g.
    # jupyter console or qtconsole). A notebook's request to run a cell either has the cell's id (e.g. in JupyterLab or
    # VS Code), or can't ask for input (e.g. nbconvert's ``--execute``, which runs the notebook unattended). A console's
    # request has no cell id, and can ask for input. Once a request was a notebook's, the kernel stays a notebook's,
    # also while it handles another message (e.g. a widget's click).
    global _IS_NOTEBOOK_KERNEL  # pylint: disable=global-statement
    kernel = getattr(_ipython(), "kernel", None)
    if not _IS_NOTEBOOK_KERNEL and kernel is not None:
        request = kernel.get_parent()
        _IS_NOTEBOOK_KERNEL = request.get("header", {}).get("msg_type") == "execute_request" and (
            request.get("metadata", {}).get("cellId") is not None
            or request.get("content", {}).get("allow_stdin") is False
        )
    return _IS_NOTEBOOK_KERNEL


def _current_cell_token() -> int:
    # Identifies the running cell. This is the length of IPython's input history, which grows by one for each cell run.
    return len(_ipython().user_ns["In"])


def _current_cell_id() -> str | None:
    # The notebook's id of the running cell, which a notebook (e.g. in JupyterLab or VS Code) gives in the metadata of
    # the request to run it (``None`` if it isn't given, e.g. in a console or outside a kernel).
    kernel = getattr(_ipython(), "kernel", None)
    if kernel is None:
        return None
    return kernel.get_parent().get("metadata", {}).get("cellId")


# Whether the vendored somegraphsts is a build between releases, whose version ends in ``-dev``. The small page of such
# a build can't load its scripts from jsDelivr.
_IS_DEVELOPMENT_BUNDLE = json.loads((Path(__file__).parent / "vendored" / "package.json").read_text(encoding="utf8"))[
    "version"
].endswith("-dev")

# The default format and directory of a shown or saved graph, as set by ``set_figure_defaults`` (``DEFAULT`` until set).
_FIGURE_FORMAT: DrawingFormat | DefaultValue = DEFAULT
_FIGURE_DIRECTORY: str | Path | None | DefaultValue = DEFAULT


def set_figure_defaults(
    *,
    format: DrawingFormat | DefaultValue = DEFAULT,  # pylint: disable=redefined-builtin
    directory: str | Path | None | DefaultValue = DEFAULT,
    draw_seconds_per_entry: float | DefaultValue = DEFAULT,
) -> None:
    """
    Set the default ``format`` and the default ``directory`` of showing and saving a graph (see :py:meth:`Graph.show`
    and :py:meth:`Graph.save`), and how long drawing a graph may take when rendering it (see
    :py:func:`default_draw_seconds_per_entry`). A ``DEFAULT`` argument keeps that default as it is. Each getter gives
    its default (see :py:func:`default_figure_format`, :py:func:`default_figure_directory` and
    :py:func:`default_draw_seconds_per_entry`).

    The ``format`` is a member of :py:obj:`DrawingFormat` (e.g. ``DrawingFormat.PngFormat``). Anything else, a string
    included, is a ``ValueError``. The ``draw_seconds_per_entry`` is a number which is at least 0. Anything else is a
    ``ValueError``. The ``directory`` is a string, an ``os.PathLike`` or ``None``. Anything else is a ``ValueError``. A
    refused argument keeps every default as it is.
    """
    global _FIGURE_FORMAT, _FIGURE_DIRECTORY  # pylint: disable=global-statement
    checked_format = _FIGURE_FORMAT if isinstance(format, DefaultValue) else _checked_format(format)
    _check_given_path(directory, "directory")
    if not isinstance(draw_seconds_per_entry, DefaultValue):
        _set_draw_seconds_per_entry(draw_seconds_per_entry)
    _FIGURE_FORMAT = checked_format
    if not isinstance(directory, DefaultValue):
        _FIGURE_DIRECTORY = directory


def default_figure_format() -> DrawingFormat:
    """
    The default format of showing and saving a graph (see :py:meth:`Graph.show` and :py:meth:`Graph.save`), as set by
    :py:func:`set_figure_defaults`. Until set, it is ``PngFormat`` outside a notebook (e.g. in a script), and
    ``HtmlFormat`` in a notebook. With a build of somegraphsts between releases (whose version ends in ``-dev``), it is
    ``StandaloneHtmlFormat`` in a notebook instead. The small ``HtmlFormat`` page loads its scripts from jsDelivr, which
    has no such build. A standalone page holds its scripts, so it draws offline too, but it is about 8 MB per graph.
    """
    if not isinstance(_FIGURE_FORMAT, DefaultValue):
        return _FIGURE_FORMAT
    if not _is_in_notebook():
        return DrawingFormat.PngFormat
    if _IS_DEVELOPMENT_BUNDLE:
        return DrawingFormat.StandaloneHtmlFormat
    return DrawingFormat.HtmlFormat


def default_figure_directory() -> str | Path | None:
    """
    The default directory of showing and saving a graph (see :py:meth:`Graph.show` and :py:meth:`Graph.save`), as set
    by :py:func:`set_figure_defaults`. Until set, it is ``None`` in a notebook, so :py:meth:`Graph.show` saves no file
    there, and ``"."`` elsewhere (e.g. in a script).
    """
    if not isinstance(_FIGURE_DIRECTORY, DefaultValue):
        return _FIGURE_DIRECTORY
    return None if _is_in_notebook() else "."


def _picked_format(format: Any) -> DrawingFormat:  # pylint: disable=redefined-builtin
    # The ``format`` of a shown or saved graph, or else the default one (see ``default_figure_format``).
    if isinstance(format, DefaultValue):
        return default_figure_format()
    return _checked_format(format)


def _picked_directory(directory: str | Path | None | DefaultValue) -> str | Path | None:
    # The ``directory`` of a shown or saved graph, or else the default one (see ``default_figure_directory``). A
    # ``directory`` which isn't a path, ``None`` or ``DEFAULT`` is a ``ValueError``.
    _check_given_path(directory, "directory")
    if isinstance(directory, DefaultValue):
        directory = default_figure_directory()
    return directory


def _file_path(
    base_path: str | Path, format: DrawingFormat, directory: str | Path  # pylint: disable=redefined-builtin
) -> Path:
    # The path of the file of a drawing in the ``format``: the ``base_path`` plus the format's suffix, in the
    # ``directory`` if the base path is relative.
    base = str(base_path)
    for suffix in _FILE_SUFFIXES.values():
        if base.endswith(suffix):
            raise ValueError(f"the base path ends with the suffix of a format ({suffix}): {base}")
    return Path(directory) / (base + _FILE_SUFFIXES[format])


# The files saved by this Python process, each with the run of IPython which saved it: the id of the notebook cell
# (``None`` if the front end gives none), and the run (see ``_current_cell_token``). It is ``None`` if it wasn't saved
# in IPython (e.g. by a script).
_SAVED_FILES: Dict[Path, Tuple[str | None, int] | None] = {}


def _save_file(path: Path, drawing: "Drawing") -> None:
    # Write the ``drawing`` to the file at the ``path``, unless this process already saved it. A notebook cell may
    # save again the file it saved in an earlier run, but not one it saved in the same run. If the front end gives no
    # cell ids (e.g. IPython's terminal), any later run may save it again.
    resolved = path.resolve()
    cell_run = None if _ipython() is None else (_current_cell_id(), _current_cell_token())
    if resolved in _SAVED_FILES:
        saved_run = _SAVED_FILES[resolved]
        if cell_run is None or saved_run is None or saved_run[0] != cell_run[0] or saved_run[1] == cell_run[1]:
            raise ValueError(
                f"the file was already saved by another call: {path} "
                "(saving it again would overwrite it; pass another base_path to save another file)"
            )
    path.write_bytes(_file_bytes(drawing))
    _SAVED_FILES[resolved] = cell_run


def _file_bytes(drawing: "Drawing") -> bytes:
    # The bytes of a file holding the ``drawing``.
    return drawing.content if isinstance(drawing.content, bytes) else drawing.content.encode("utf-8")


@dataclass(frozen=True, kw_only=True)
class Drawing:
    """
    A graph rendered in some format, as :py:meth:`Graph.render` returns it. It prints short, as its format, its graph
    kind, and the size of its content in bytes, e.g. ``Drawing(PngFormat, PointsGraph, 51234 bytes)``.
    """

    #: The format of the drawing.
    format: DrawingFormat
    #: What a file of the format holds: bytes for ``PngFormat`` and ``PdfFormat``, and text for the other formats.
    content: bytes | str
    #: The sizes of the drawn figure. An HTML page has none, since it lays out the graph at the size it is shown at.
    sizes: GraphSizes | None
    #: The kind of the drawn graph: the name of its class, e.g. ``"HeatmapGraph"``.
    graph_kind: str
    # The PNG of the graph of an HTML or a PDF drawing rendered in a notebook, which shows where the page or the PDF
    # doesn't (see ``_ipython_display_``).
    _static_image: "Drawing | None" = field(default=None, repr=False, compare=False)
    # The page of an HTML drawing rendered in a notebook, which holds the notebook part of SomeGraphs.js (see
    # ``_ipython_display_``).
    _notebook_page: str | None = field(default=None, repr=False, compare=False)

    def __repr__(self) -> str:
        # The format, the graph kind, and the size in bytes of the file which ``save`` writes.
        size = len(self.content) if isinstance(self.content, bytes) else len(self.content.encode("utf-8"))
        return f"Drawing({self.format}, {self.graph_kind}, {size} bytes)"

    def show(
        self,
        *,
        directory: str | Path | None | DefaultValue = DEFAULT,
        base_path: str | Path | DefaultValue = DEFAULT,
    ) -> "Drawing":
        """
        Save the drawing to a file in the ``directory`` (see :py:meth:`save`) if it isn't ``None``, and return it. The
        default ``directory`` is set by :py:func:`set_figure_defaults`. This displays nothing. A notebook displays a
        drawing when it is the value of a cell, as the file would show it. So a ``show`` which isn't the last value of
        its cell displays nothing. To display several drawings in one cell, make its value a :py:obj:`Drawings`.

        A PNG or an SVG drawing displays as its image. An HTML or a PDF drawing displays only if it was rendered in the
        notebook. An HTML drawing then displays as its page. A PDF drawing then displays in the browser's PDF viewer.
        Each also holds a PNG of the graph. The notebook shows the PNG wherever the page or the PDF doesn't show (e.g.
        in an untrusted notebook).

        .. warning::

           If the ``directory`` is ``None``, nothing is saved, even if a ``base_path`` is given. In a notebook, the
           default directory is ``None``. To save the file, give a ``directory`` (e.g. ``"."``), or use :py:meth:`save`.
        """
        _check_base_path(base_path)
        picked_directory = _picked_directory(directory)
        if picked_directory is not None:
            _save_file(self._file_path(picked_directory, base_path), self)
        return self

    def save(
        self,
        *,
        directory: str | Path | None | DefaultValue = DEFAULT,
        base_path: str | Path | DefaultValue = DEFAULT,
    ) -> None:
        """
        Save the drawing to a file, and show nothing. The default ``directory`` is set by
        :py:func:`set_figure_defaults`. If the ``directory`` is ``None``, the file is in the working directory.

        The file's path is the ``base_path``, plus the suffix of the format (``.png``, ``.svg``, ``.pdf``, ``.html`` or
        ``.standalone.html``). By default, the base path is the :py:attr:`graph_kind` in snake case, without ``Graph``
        (e.g. ``heatmap``). A relative base path is in the ``directory``. A base path which already ends with one of
        these suffixes is an error.

        Writing the same file twice in one Python process is an error, since the second write would overwrite the first.
        Pass another ``base_path`` to write another file. The exception is a notebook cell which runs again, and writes
        the file it wrote in its earlier run. Writing it twice in the same run of a cell is still an error. If the front
        end doesn't identify its cells (e.g. IPython's terminal), any later run may write the file again.
        """
        _check_base_path(base_path)
        picked_directory = _picked_directory(directory)
        _save_file(self._file_path("." if picked_directory is None else picked_directory, base_path), self)

    def _file_path(self, directory: str | Path, base_path: str | Path | DefaultValue) -> Path:
        # The path of the drawing's file in the ``directory`` (see ``save``).
        base = DEFAULT_BASE_PATHS[self.graph_kind] if isinstance(base_path, DefaultValue) else base_path
        return _file_path(base, self.format, directory)

    def _ipython_display_(self) -> None:
        # Display the drawing in the running notebook, when it is the value of a cell. Binary content goes in as base64
        # text, as a notebook's output holds it.
        from IPython.display import display  # pylint: disable=import-outside-toplevel

        mime_type = _IMAGE_MIME_TYPES.get(self.format)
        if mime_type is not None:
            content = self.content
            value = base64.b64encode(content).decode("ascii") if isinstance(content, bytes) else content
            display({mime_type: value, "text/plain": ""}, raw=True)
            return
        output = _notebook_output(self)
        if output is None:
            display({"text/plain": repr(self)}, raw=True)
        else:
            display({"text/html": output, "text/plain": ""}, raw=True)


def _notebook_output(drawing: Drawing) -> str | None:
    # The notebook output of a ``drawing`` (see "The notebook templates" in the usage page of SomeGraphs.js). A PNG or
    # an SVG drawing is an image. A PDF drawing is its PNG, and the PDF in an iframe. An HTML drawing is its PNG, and
    # its page in an iframe, which keeps the page's styles out of the notebook. A notebook without scripts (e.g. an
    # untrusted one) removes the iframe, and shows the PNG. An HTML or a PDF drawing which wasn't rendered in a notebook
    # has no PNG, and so no output (``None``): a value which holds one shows only as its plain text.
    if drawing.format in _IMAGE_MIME_TYPES:
        return _notebook_image_output(drawing)
    static_image = drawing._static_image  # pylint: disable=protected-access
    if static_image is None:
        return None
    if drawing.format == DrawingFormat.PdfFormat:
        return _notebook_pdf_output(drawing, static_image)
    notebook_page = drawing._notebook_page  # pylint: disable=protected-access
    assert notebook_page is not None
    return _notebook_page_output(static_image, notebook_page)


def _data_uri(mime_type: str, content: bytes | str) -> str:
    # The base64 data URI of a ``content`` of the ``mime_type``.
    content_bytes = content if isinstance(content, bytes) else content.encode("utf-8")
    return f"data:{mime_type};base64,{base64.b64encode(content_bytes).decode('ascii')}"


def _filled_template(template: str, replacements: Sequence[Tuple[str, str]]) -> str:
    # The ``template`` with each placeholder replaced by its value, in the order of the ``replacements``.
    for placeholder, value in replacements:
        template = template.replace(placeholder, value)
    return template


def _size_replacements(sizes: GraphSizes | None) -> List[Tuple[str, str]]:
    # The replacements of the width and the height of a figure of the ``sizes``, rounded up to integers.
    assert sizes is not None
    return [
        ("<!--SOMEGRAPHS_WIDTH-->", str(math.ceil(sizes.figure.width))),
        ("<!--SOMEGRAPHS_HEIGHT-->", str(math.ceil(sizes.figure.height))),
    ]


def _notebook_image_output(drawing: Drawing) -> str:
    # The notebook output of a PNG or an SVG ``drawing``, as an image of a data URI.
    image = _data_uri(_IMAGE_MIME_TYPES[drawing.format], drawing.content)
    return _filled_template(
        _NOTEBOOK_IMAGE_TEMPLATE, [("<!--SOMEGRAPHS_IMAGE-->", image), *_size_replacements(drawing.sizes)]
    )


def _notebook_pdf_output(drawing: Drawing, static_image: Drawing) -> str:
    # The notebook output of a PDF ``drawing`` rendered in a notebook, from its ``static_image``: the PNG, and the PDF
    # in an iframe.
    pdf_bytes = drawing.content
    assert isinstance(pdf_bytes, bytes)
    replacements = [
        ("<!--SOMEGRAPHS_IMAGE-->", _data_uri("image/png", static_image.content)),
        ("<!--SOMEGRAPHS_BASE64-->", base64.b64encode(pdf_bytes).decode("ascii")),
        *_size_replacements(drawing.sizes),
    ]
    return _filled_template(_NOTEBOOK_PDF_TEMPLATE, replacements)


def _notebook_page_output(static_image: Drawing, notebook_page: str) -> str:
    # The notebook output of an HTML drawing rendered in a notebook, from its ``static_image`` and its
    # ``notebook_page``. The id which pairs the PNG with the iframe is a hash of the PNG and the page, so the same
    # drawing always writes the same output. The page is replaced last, and escaped, so its text holds no placeholder.
    png_bytes = static_image.content
    assert isinstance(png_bytes, bytes)
    output_id = hashlib.sha256(png_bytes + notebook_page.encode("utf-8")).hexdigest()[:32]
    replacements = [
        ("<!--SOMEGRAPHS_ID-->", output_id),
        ("<!--SOMEGRAPHS_IMAGE-->", _data_uri("image/png", png_bytes)),
        *_size_replacements(static_image.sizes),
        ("<!--SOMEGRAPHS_PAGE-->", html.escape(notebook_page, quote=True)),
    ]
    return _filled_template(_NOTEBOOK_PAGE_TEMPLATE, replacements)


def _drawing_from_julia(drawing: Any, drawing_format: DrawingFormat, graph_kind: str) -> Drawing:
    # The drawing of a Julia ``drawing`` in the ``drawing_format``, of a graph of the ``graph_kind``. An HTML or a PDF
    # drawing rendered in a notebook also holds the graph's PNG, and an HTML one its page for the notebook.
    content: bytes | str
    if drawing_format in (DrawingFormat.PngFormat, DrawingFormat.PdfFormat):
        content = np.asarray(drawing.content, dtype=np.uint8).tobytes()
    else:
        content = str(drawing.content)
    static_image = None
    if drawing._notebook_png is not None:
        static_image = _drawing_from_julia(drawing._notebook_png, DrawingFormat.PngFormat, graph_kind)
    notebook_page = None
    if drawing._notebook_page is not None:
        notebook_page = str(drawing._notebook_page)
    return Drawing(
        format=drawing_format,
        content=content,
        sizes=None if drawing.sizes is None else _from_julia(drawing.sizes),
        graph_kind=graph_kind,
        _static_image=static_image,
        _notebook_page=notebook_page,
    )


@dataclass(frozen=True, init=False, eq=False)
class Drawings:
    """
    Some :py:obj:`Drawing` objects, in order. It is made from any list or tuple of drawings, and its :py:attr:`vector`
    holds a copy of them. A notebook displays the drawings one after another, in one output, when this is the value of
    a cell. If an HTML or a PDF drawing among them wasn't rendered in the notebook (see :py:meth:`Drawing.show`), it
    has no PNG, so the notebook shows only their plain text. It prints as its drawings, e.g.
    ``Drawings([Drawing(PngFormat, PointsGraph, 51234 bytes)])``. Anything but a list or a tuple of drawings is a
    ``ValueError``.
    """

    #: The drawings, in order.
    vector: List[Drawing]

    def __init__(self, drawings: List[Drawing] | Tuple[Drawing, ...]) -> None:
        if not isinstance(drawings, (list, tuple)) or not all(isinstance(drawing, Drawing) for drawing in drawings):
            raise ValueError(f"Drawings must be made from a list or a tuple of Drawing objects, not: {drawings!r}")
        object.__setattr__(self, "vector", list(drawings))

    def __repr__(self) -> str:
        return f"Drawings({self.vector!r})"

    def _ipython_display_(self) -> None:
        # Display the drawings in the running notebook, in one output, when this is the value of a cell.
        from IPython.display import display  # pylint: disable=import-outside-toplevel

        outputs = [_notebook_output(drawing) for drawing in self.vector]
        if None in outputs:
            display({"text/plain": repr(self)}, raw=True)
        else:
            display({"text/html": "".join(cast(List[str], outputs)), "text/plain": ""}, raw=True)


@dataclass(frozen=True, kw_only=True)
class GraphFigure:
    """
    A graph compiled to a ``plotly`` figure, as :py:meth:`Graph.compile` returns it.
    """

    #: The figure, which can be displayed and further manipulated using the normal ``plotly`` API. It has no template
    #: (``plotly``'s ``"none"``), so it looks as the graph's drawings do, rather than taking ``plotly``'s default
    #: template (which, e.g., outlines bars).
    figure: Figure
    #: The sizes of the figure.
    sizes: GraphSizes
    #: The kind of the compiled graph: the name of its class, e.g. ``"HeatmapGraph"``.
    graph_kind: str

    def to_json(self) -> str:
        """
        The figure as the JSON text which ``plotly`` reads.
        """
        return self.figure.to_json()


class Graph(JlObject):
    """
    A combination of some :py:obj:`AbstractGraphData` and some :py:obj:`AbstractGraphConfiguration`. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.Graph>`
    for details.
    """

    #: What to display.
    data: AbstractGraphData
    #: How to display it.
    configuration: AbstractGraphConfiguration

    def __str__(self) -> str:
        return f"{jl.string(jl.typeof(self.jl_obj))} (use .show() to show the graph)"

    def compile(self) -> GraphFigure:
        """
        Compile the graph to a ``plotly`` figure, with its sizes. See the Julia
        :jl:`documentation <common.html#SomeGraphs.Common.compile_graph>`
        for details.
        """
        compiled = jl.SomeGraphs.compile_graph(self.jl_obj)
        figure = from_json(str(jl.SomeGraphs.figure_to_json(compiled)))
        figure.layout.template = "none"
        return GraphFigure(figure=figure, sizes=_from_julia(compiled.sizes), graph_kind=type(self).__name__)

    def render(self, *, format: DrawingFormat) -> Drawing:  # pylint: disable=redefined-builtin
        """
        Render the graph as a drawing in the ``format``, a member of :py:obj:`DrawingFormat`. Anything else, a string
        included, is a ``ValueError``.

        A static image obeys the ``width`` and ``height`` of the figure configuration. A PNG or an SVG image also holds
        where the graph's data is drawn in it. Rendering a static image starts a headless Chrome, which is slow the
        first time. An HTML page shows the interactive figure. See the Julia
        :jl:`documentation <common.html#SomeGraphs.Common.render_graph>`
        for details. In a notebook, rendering an HTML page or a PDF also renders the graph's PNG, which the notebook
        shows where the page or the PDF doesn't show (see :py:meth:`Drawing.show`).
        """
        return self._render(_checked_format(format), is_shown=_is_in_notebook())

    def _render(self, drawing_format: DrawingFormat, *, is_shown: bool) -> Drawing:
        # Render the graph in the ``drawing_format`` (see ``render``). If the drawing ``is_shown`` in a notebook, an
        # HTML or a PDF drawing also holds the graph's PNG, and an HTML one its page for the notebook. Julia's
        # ``rendered_drawing`` renders as ``render_graph`` does, and is told whether the drawing is shown.
        drawing = jl.SomeGraphs.Common.rendered_drawing(
            self.jl_obj,
            getattr(jl.SomeGraphs, drawing_format.value),
            jl.SomeGraphs.MaybePixelSize(),
            None,
            is_shown,
        )
        return _drawing_from_julia(drawing, drawing_format, type(self).__name__)

    def _compile_scripted(self) -> Tuple[str, GraphSizes]:
        # The JSON of the graph's scripted figure, and its sizes. The figure is for a front end which runs
        # SomeGraphs.jl's ``SOME_GRAPHS_SCRIPT`` where it draws it. It leaves out what the script builds in the browser
        # (the hover of each cell of a heatmap), so it may be much smaller.
        figure_json = str(jl.SomeGraphs.graph_to_json(self.jl_obj, kind=jl.SomeGraphs.ScriptedFigure))
        return figure_json, _from_julia(jl.getproperty(self.jl_obj, jl.Symbol("sizes")))

    def show(
        self,
        *,
        format: DrawingFormat | DefaultValue = DEFAULT,  # pylint: disable=redefined-builtin
        directory: str | Path | None | DefaultValue = DEFAULT,
        base_path: str | Path | DefaultValue = DEFAULT,
    ) -> None:
        """
        Render the graph in the ``format`` (see :py:meth:`render`), then show the drawing in a notebook, and save it to
        a file in the ``directory`` if it isn't ``None`` (see :py:meth:`Drawing.show`). The default ``format`` and
        ``directory`` are set by :py:func:`set_figure_defaults`. Outside a notebook (e.g. in a script), nothing is
        shown, so by default the graph is saved as a PNG in the working directory.
        """
        drawing_format = _picked_format(format)
        picked_directory = _picked_directory(directory)
        if picked_directory is not None or _is_in_notebook():
            drawing = self.render(format=drawing_format).show(directory=picked_directory, base_path=base_path)
            if _is_in_notebook():
                drawing._ipython_display_()

    def save(
        self,
        *,
        format: DrawingFormat | DefaultValue = DEFAULT,  # pylint: disable=redefined-builtin
        directory: str | Path | None | DefaultValue = DEFAULT,
        base_path: str | Path | DefaultValue = DEFAULT,
    ) -> None:
        """
        Render the graph in the ``format`` (see :py:meth:`render`), then save the drawing to a file, and show nothing
        (see :py:meth:`Drawing.save`). The default ``format`` and ``directory`` are set by
        :py:func:`set_figure_defaults`. By default, the base path is the graph's kind in snake case, without ``Graph``
        (e.g. ``heatmap``).
        """
        self._render(_picked_format(format), is_shown=False).save(directory=directory, base_path=base_path)

    def flip_axes(self) -> "Graph":
        """
        Return a new graph with the axes flipped. See the Julia
        :jl:`documentation <common.html#SomeGraphs.Common.flip_graph_axes>`
        for details.

        The returned graph shares storage with the original where possible.
        """
        return self.__class__.wrap_jl_object(jl.SomeGraphs.flip_graph_axes(self.jl_obj))

    def flip_axes_in_place(self) -> "Graph":
        """
        Flip the axes of the graph in-place and return it. See the Julia
        :jl:`documentation <common.html#SomeGraphs.Common.flip_graph_axes!>`
        for details.
        """
        return self.__class__.wrap_jl_object(jl.SomeGraphs.flip_graph_axes_b(self.jl_obj))

    def clone_sharing_data(self) -> "Graph":
        """
        Return a copy of the graph which shares its data values (its vectors, matrices, trees, ...) and nothing else.
        Any field of the copy can be set without changing this graph, but changing a data value in place changes both.
        See the Julia
        :jl:`documentation <common.html#SomeGraphs.Common.clone_graph_sharing_data>`
        for details.
        """
        return self.__class__.wrap_jl_object(jl.SomeGraphs.clone_graph_sharing_data(self.jl_obj))

    def validate(self) -> None:
        """
        Validate the graph, raising an exception describing the problem if it isn't valid. The path reported in the
        error message starts with ``graph``.
        """
        context = jl.SomeGraphs.Validations.ValidationContext(jl.Vector(["graph"]))
        jl.SomeGraphs.Validations.validate(context, self.jl_obj)


def categorical_palette(
    values: StringsVector | Any,
    *,
    palette: str | DefaultValue = DEFAULT,
    empty_color: str | None | DefaultValue = DEFAULT,
) -> ComputedCategoricalPalette:
    """
    Create a categorical colors palette assigning a distinct color to each of the non-empty ``values``. An empty value
    gets the ``empty_color``, after the others. If it is ``None``, the ``values`` can't be empty. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.categorical_palette>`
    for details.
    """
    # SomeGraphs.jl's ``categorical_palette`` gives the generated ``ComputedCategoricalPalette``, which TS expands when
    # it draws. This gives the same, by the port of the same function.
    return _schema_categorical_palette(
        [str(value) for value in values],
        palette=... if isinstance(palette, DefaultValue) else palette,
        empty_color=... if isinstance(empty_color, DefaultValue) else empty_color,
    )


def is_specified_field(configuration: AbstractGraphConfiguration, *, path: str) -> bool:
    """
    Whether the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of a graph's ``configuration`` is
    specified, that is, differs from the same field of the default configuration of the same kind of graph. See the
    Julia
    :jl:`documentation <common.html#SomeGraphs.Common.is_specified_field>`
    for details.
    """
    return bool(jl.SomeGraphs.is_specified_field(configuration.jl_obj, path=path))


def is_relevant_field(configuration: AbstractGraphConfiguration, *, path: str) -> bool:
    """
    Whether the graph draws the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of its
    ``configuration``. Specifying a field which isn't relevant is an error. Only the leaf fields of the axes are
    checked. Any other field is relevant. See the Julia
    :jl:`documentation <common.html#SomeGraphs.Common.is_relevant_field>`
    for details.
    """
    return bool(jl.SomeGraphs.is_relevant_field(configuration.jl_obj, path=path))
