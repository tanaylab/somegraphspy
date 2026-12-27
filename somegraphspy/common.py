"""
The common names of somegraphspy which aren't in the generated module: the aliases of argument arrays, the helpers of
the hover formats, the categorical palette of some values, and whether a field of a configuration is specified or
drawn, and the drawings of a graph.

The helpers are the port of the helpers of ``ts/src/render/number_texts.ts``, ``ts/src/render/common.ts`` and
``ts/src/render/graphs.ts`` of somegraphsts. The helpers' fixture checks they do the same. A palette is never looked
into here: SomeGraphs.js expands a ``ComputedCategoricalPalette`` when it draws the graph.
"""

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
from types import EllipsisType
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple
from typing import cast

import numpy as np
import numpy.typing as npt
import plotly  # type: ignore
from plotly.graph_objects import Figure  # type: ignore
from plotly.offline import get_plotlyjs_version  # type: ignore

from . import somegraphs_schema as schema
from .export_driver import _set_draw_seconds_per_entry
from .export_driver import default_draw_seconds_per_entry
from .julia_bridge import _python_struct
from .julia_import import DEFAULT
from .julia_import import DefaultValue
from .number_texts import _checked_at_least
from .number_texts import _checked_number_digits
from .somegraphs_schema import DEFAULT_BASE_PATHS
from .somegraphs_schema import FILE_SUFFIXES
from .somegraphs_schema import DrawingFormat
from .somegraphs_schema import GraphSizes
from .somegraphs_schema import _check_instance
from .somegraphs_schema import _type_error

__all__ = [
    "BoolsVector",
    "CategoricalColors",
    "ContinuousColors",
    "Drawing",
    "Drawings",
    "GraphFigure",
    "IntegersVector",
    "LinkageMatrix",
    "NumbersMatrix",
    "NumbersVector",
    "StringsMatrix",
    "StringsVector",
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

# The facts of an axis which may hide its fields (see ``_AXIS_FACTS`` of the generated module).
_AXIS_FACT_NAMES = ("no_title", "no_ticks", "not_numeric", "not_positioned")


def number_format(
    *, digits: int | None = None, sigdigits: int | None = None, separated: bool = True
) -> schema.NumberFormat:
    """
    A hover format showing each value as its ``number_text`` with these keywords. A fixed number of ``digits`` suits a
    linear scale, and ``sigdigits`` suits a log scale.

    Raises a ``ValueError`` if not exactly one of ``digits`` and ``sigdigits`` is given, or if it is too low.
    """
    digits, sigdigits = _checked_number_digits("number_format", digits, sigdigits)
    return schema.NumberFormat(digits=digits, sigdigits=sigdigits, separated=separated)


def percent_format(
    *, digits: int | None = None, sigdigits: int | None = None, separated: bool = True
) -> schema.PercentFormat:
    """
    A hover format showing each value (a fraction) as its ``percent_text`` with these keywords. This matches an axis
    whose ``scale.percent`` is set.

    Raises a ``ValueError`` if not exactly one of ``digits`` and ``sigdigits`` is given, or if it is too low.
    """
    digits, sigdigits = _checked_number_digits("percent_format", digits, sigdigits)
    return schema.PercentFormat(digits=digits, sigdigits=sigdigits, separated=separated)


def scientific_format(*, digits: int, separated: bool = True) -> schema.ScientificFormat:
    """
    A hover format showing each value as its ``scientific_text`` with these keywords.

    Raises a ``ValueError`` if the ``digits`` isn't an integer of at least 0.
    """
    return schema.ScientificFormat(digits=_checked_at_least("scientific_format.digits", digits, 0), separated=separated)


def log_hover_format(
    hover_format: schema.HoverFormat, *, log_base: schema.LogBase | None, percent: bool = False
) -> schema.HoverFormat:
    """
    A hover format showing each value by the ``hover_format``, followed by its exponent in the ``log_base``, marked as
    the ticks of a ``Log2Base`` axis are. This matches an axis or a color scale with this ``log_base``. If ``percent``,
    the exponent is of the percent, as for an axis whose ``scale.percent`` is set. The exponent has 2 digits after the
    decimal point. A value which isn't positive has no exponent. Without a ``log_base``, this is just the
    ``hover_format``, so it may wrap any hover format.

    Raises a ``ValueError`` if the ``hover_format`` has an exponent already, and there is a ``log_base``.
    """
    if log_base is None:
        return hover_format
    if not isinstance(hover_format, schema.BaseHoverFormat):
        raise ValueError("log_hover_format.hover_format: has an exponent already")
    return schema.LogFormat(format=hover_format, log_base=log_base, percent=percent)


def categorical_palette(
    values: npt.ArrayLike,
    *,
    palette: schema.NumericPalette | str | Sequence[tuple[Any, Any]] | EllipsisType = ...,
    empty_color: str | None | EllipsisType = ...,
) -> schema.ComputedCategoricalPalette:
    """
    A categorical palette of some ``values`` (in any order, possibly repeated), whose colors are taken from the
    ``palette`` (by default, the named palette ``HSV``) when the graph is drawn. The empty value gets the
    ``empty_color`` (by default, ``EMPTY_CATEGORY_COLOR``). It is only checked then.
    """
    return schema.ComputedCategoricalPalette(
        categories=values,
        palette=palette,
        empty_color=schema.EMPTY_CATEGORY_COLOR if isinstance(empty_color, EllipsisType) else empty_color,
    )


def is_specified_field(configuration: schema.AbstractGraphConfiguration, *, path: str) -> bool:
    """
    Whether the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of the ``configuration`` of a graph is
    specified. That is, whether it differs from the same field of the default configuration of the same kind of graph.

    Raises a ``ValueError`` if the configuration has no field at the ``path``.
    """
    return not _is_same(_field_value(configuration, path), _field_value(type(configuration)(), path))


def is_relevant_field(configuration: schema.AbstractGraphConfiguration, *, path: str) -> bool:
    """
    Whether a graph draws the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of its
    ``configuration``. Specifying a field which isn't relevant is an error. Only the leaf fields of the axes are
    checked; any other field is relevant.

    Each kind of graph says, for each of its axes, whether it has a title, whether it has ticks, whether it is numeric,
    and whether it is positioned. The ``scale`` fields are relevant for a numeric axis. So are its ``show_grid``, and
    its ``grid_color`` if the ``show_grid`` is set. The ``show_ticks`` is relevant for an axis with ticks. If it is set,
    so are the ``ticks_angle`` and the ``ticks_font``, and the ``scale.ticks_digits`` of a numeric axis. The
    ``position`` and ``position_value`` are relevant for a positioned axis. The ``title`` and ``title_font`` are
    relevant for an axis with a title.

    Raises a ``ValueError`` if the ``path`` is in an axis, but isn't a leaf field of the axis.
    """
    axis_field, *axis_path_fields = path.split(".")
    axis = getattr(configuration, axis_field) if axis_field in type(configuration).__match_args__ else None
    if len(axis_path_fields) == 0 or not isinstance(axis, schema.AxisConfiguration):
        return True
    axis_path = ".".join(axis_path_fields)
    hiders = dict(schema._AXIS_FIELD_HIDERS).get(axis_path)
    if hiders is None:
        raise ValueError(f"not a leaf field of an axis: {path}")
    facts = _axis_facts(configuration, axis_field)
    for hider in hiders:
        if hider in _AXIS_FACT_NAMES:
            if hider in facts:
                return False
        elif hider == "ticks_hidden":
            if not axis.show_ticks:
                return False
        else:
            assert hider == "grid_hidden", f"unknown hider of an axis field: {hider}"
            if not axis.show_grid:
                return False
    return True


def _axis_facts(configuration: schema.AbstractGraphConfiguration, axis_field: str) -> set[str]:
    # The facts which hold of an axis of a graph (see ``_AXIS_FACTS`` of the generated module).
    conditions = schema._AXIS_FACTS[type(configuration).__name__][axis_field]
    return {fact for fact, condition in conditions.items() if _is_axis_fact_condition(configuration, condition)}


def _is_axis_fact_condition(configuration: schema.AbstractGraphConfiguration, condition: str) -> bool:
    # Whether the condition of a fact of an axis holds for the configuration of a graph.
    if condition == "always":
        return True
    if condition == "separate":
        return _is_separate_distributions(configuration)
    if condition == "overlay":
        return not _is_separate_distributions(configuration)
    assert condition == "no_density_scale", f"unknown condition of an axis fact: {condition}"
    assert isinstance(
        configuration, (schema.DistributionGraphConfiguration, schema.DistributionsGraphConfiguration)
    ), f"no distribution style in {type(configuration).__name__}"
    return configuration.distribution.style not in schema._DENSITY_STYLES


def _is_separate_distributions(configuration: schema.AbstractGraphConfiguration) -> bool:
    # Whether the configuration is of distributions which are drawn separately.
    return isinstance(configuration, schema.DistributionsGraphConfiguration) and configuration.sub_graphs.separate


def _field_value(value: Any, path: str) -> Any:
    # The value of the field at the dotted ``path`` in a ``value``.
    for field_name in path.split("."):
        if not isinstance(value, schema.SchemaStruct) or field_name not in type(value).__match_args__:
            raise ValueError(f"not a field of the configuration: {path}")
        value = getattr(value, field_name)
    return value


def _is_same(left: Any, right: Any) -> bool:
    # Whether two values of a field are the same value, as JavaScript's ``Object.is`` says: a struct or an array is only
    # the same as itself, a ``NaN`` is the same as a ``NaN``, and ``0.0`` isn't the same as ``-0.0``.
    if _is_number(left) and _is_number(right):
        left_number = float(left)
        right_number = float(right)
        if math.isnan(left_number) or math.isnan(right_number):
            return math.isnan(left_number) and math.isnan(right_number)
        return left_number == right_number and math.copysign(1.0, left_number) == math.copysign(1.0, right_number)
    if isinstance(left, (bool, str)) or left is None:
        return type(left) is type(right) and left == right
    return left is right


def _is_number(value: Any) -> bool:
    # Whether a value of a field is a number (JavaScript has one kind of number, so an int is a float).
    return isinstance(value, (int, float)) and not isinstance(value, bool)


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
        sizes=None if drawing.sizes is None else _python_struct(drawing.sizes, GraphSizes),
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
