"""
The graph operations which draw a generated graph: ``compile``, ``render``, ``show`` and ``save``, and a heatmap
graph's ``data_size`` and ``cell_size``, which place it (for internal use).

The generated ``Graph`` calls them through ``GraphOperationsCode`` (see ``graph_operations``). A compile, and a render
of a PNG, an SVG or a PDF, are calls of the export page, through the export driver (see ``export_driver``). An HTML
render fills a page template (see ``pages``). ``data_size`` and ``cell_size`` add the gaps between the groups of the
shown entries, by the graph's placement, which the export page computes. A keyword which the caller leaves out arrives
as ``...``, and gets its default here: ``set_figure_defaults`` gives the format and the directory, and
``DEFAULT_BASE_PATHS`` the base path. A size which the graph can't take raises a ``ValueError``.
"""

import base64
import json
import math
from pathlib import Path
from types import EllipsisType
from typing import Any
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Sequence
from typing import Type
from typing import TypeVar

import numpy as np
from plotly.io import from_json  # type: ignore

from . import somegraphs_schema as schema
from .common import DEFAULT
from .common import Drawing
from .common import GraphFigure
from .common import _is_in_notebook
from .common import _notebook_template
from .common import default_figure_directory
from .common import default_figure_format
from .export_driver import export_call
from .pages import graph_placement_message
from .pages import page_html
from .pages import page_message
from .somegraphs_schema import DrawingFormat

__all__: List[str] = []

_StructT = TypeVar("_StructT", bound=schema.SchemaStruct)

# The directory of the files of somegraphsts which ``somegraphspy`` vendors.
_VENDORED_DIRECTORY = Path(__file__).parent / "vendored"

# The formats of an HTML drawing, which fills a page template instead of calling the export page.
_HTML_FORMATS = (DrawingFormat.HtmlFormat, DrawingFormat.StandaloneHtmlFormat)


def _compile(graph: schema.Graph, *, size: schema.MaybePixelSize | EllipsisType) -> GraphFigure:
    reply = export_call("compile", [_graph_message_value(graph), _size_value(size)])
    figure = from_json(reply["figure"])
    figure.layout.template = "none"
    sizes = _page_message_struct(reply["sizes"], schema.GraphSizes, "sizes")
    return GraphFigure(figure=figure, sizes=sizes, graph_kind=type(graph).__name__)


def _render(
    graph: schema.Graph,
    *,
    format: DrawingFormat,  # pylint: disable=redefined-builtin
    size: schema.MaybePixelSize | EllipsisType,
) -> Drawing:
    return _rendered(graph, format, size=size, base_path=None, is_shown=_is_in_notebook())


def _show(
    graph: schema.Graph,
    *,
    format: DrawingFormat | EllipsisType,  # pylint: disable=redefined-builtin
    directory: str | None | EllipsisType,
    base_path: str | EllipsisType,
    size: schema.MaybePixelSize | EllipsisType,
) -> Drawing:
    drawing_format = default_figure_format() if isinstance(format, EllipsisType) else format
    picked_base_path = _base_path(graph, base_path)
    drawing = _rendered(graph, drawing_format, size=size, base_path=picked_base_path, is_shown=_is_in_notebook())
    return drawing.show(
        directory=DEFAULT if isinstance(directory, EllipsisType) else directory, base_path=picked_base_path
    )


def _save(
    graph: schema.Graph,
    *,
    format: DrawingFormat | EllipsisType,  # pylint: disable=redefined-builtin
    directory: str | None | EllipsisType,
    base_path: str | EllipsisType,
    size: schema.MaybePixelSize | EllipsisType,
) -> None:
    drawing_format = default_figure_format() if isinstance(format, EllipsisType) else format
    picked_base_path = _base_path(graph, base_path)
    drawing = _rendered(graph, drawing_format, size=size, base_path=picked_base_path, is_shown=False)
    picked_directory = default_figure_directory() if isinstance(directory, EllipsisType) else directory
    drawing.save(directory="." if picked_directory is None else picked_directory, base_path=picked_base_path)


def _rendered(
    graph: schema.Graph,
    drawing_format: DrawingFormat,
    *,
    size: schema.MaybePixelSize | EllipsisType,
    base_path: str | None,
    is_shown: bool,
) -> Drawing:
    # The drawing of the ``graph`` in the ``drawing_format``, at the ``size``. An HTML page names the files of its
    # downloads by the ``base_path``, or by the graph's kind if it is ``None``. If the drawing ``is_shown`` in a
    # notebook, an HTML or a PDF drawing also holds the graph's PNG, and an HTML one its page for the notebook.
    if drawing_format in _HTML_FORMATS:
        return _html_drawing(graph, drawing_format, size=size, base_path=base_path, is_shown=is_shown)
    reply = export_call("render_graph", [_graph_message_value(graph), drawing_format.value, _size_value(size)])
    content = reply["content"]
    static_image = None
    if is_shown and drawing_format == DrawingFormat.PdfFormat:
        static_image = _rendered(graph, DrawingFormat.PngFormat, size=size, base_path=None, is_shown=False)
    return Drawing(
        format=drawing_format,
        content=content if drawing_format == DrawingFormat.SvgFormat else base64.b64decode(content),
        sizes=_page_message_struct(reply["sizes"], schema.GraphSizes, "sizes"),
        graph_kind=type(graph).__name__,
        _static_image=static_image,
    )


def _html_drawing(
    graph: schema.Graph,
    drawing_format: DrawingFormat,
    *,
    size: schema.MaybePixelSize | EllipsisType,
    base_path: str | None,
    is_shown: bool,
) -> Drawing:
    # The HTML drawing of the ``graph`` (see ``_rendered``). The page lays out the graph at each size it is shown at,
    # so a given length of the ``size`` is an error. A standalone page holds the scripts, and a small one loads them.
    size_value = _size_value(size)
    for dimension in ("width", "height"):
        given_length = size_value[dimension]
        if given_length is not None:
            raise ValueError(
                f"can't specify the {dimension} of the size of an HTML render: {given_length}\n"
                "(the page lays out the graph at each size it is shown at)"
            )
    graph_message = page_message(schema.to_wire(graph, name="graph"))
    placement_message = graph_placement_message(graph, graph_message)
    is_standalone = drawing_format == DrawingFormat.StandaloneHtmlFormat
    template = _vendored_text("somegraphs.standalone.html" if is_standalone else "somegraphs.small.html")
    plotly = _vendored_text("plotly.min.js") if is_standalone else None
    bundle = _vendored_text("somegraphs.iife.js") if is_standalone else None
    pdf = _vendored_text("somegraphs.pdf.js") if is_standalone else None
    subset = _vendored_text("somegraphs.subset.js") if is_standalone else None
    pages = [
        page_html(
            template,
            graph,
            graph_message,
            placement_message=placement_message,
            notebook_part=notebook_part,
            base_path=base_path,
            plotly=plotly,
            bundle=bundle,
            pdf=pdf,
            subset=subset,
        )
        for notebook_part in ([None, _notebook_template("part")] if is_shown else [None])
    ]
    content = pages[0]
    static_image = None
    notebook_page = None
    if is_shown:
        notebook_page = pages[1]
        static_image = _rendered(graph, DrawingFormat.PngFormat, size=size, base_path=None, is_shown=False)
    return Drawing(
        format=drawing_format,
        content=content,
        sizes=None,
        graph_kind=type(graph).__name__,
        _static_image=static_image,
        _notebook_page=notebook_page,
    )


def _data_size(graph: schema.HeatmapGraph, *, cell_size: schema.MaybeFloatSize) -> schema.MaybePixelSize:
    # The size of the data area of a heatmap ``graph`` whose cells are of the ``cell_size``: the cell's size times the
    # number of the side's shown entries, plus the gaps between its groups, rounded up. A ``None`` dimension stays
    # ``None``.
    columns, rows = _sides_extents(graph)
    return schema.MaybePixelSize(
        width=_side_data_pixels("width", cell_size.width, columns),
        height=_side_data_pixels("height", cell_size.height, rows),
    )


def _cell_size(graph: schema.HeatmapGraph, *, data_size: schema.PixelSize) -> schema.FloatSize:
    # The size of the cells of a heatmap ``graph`` whose data area is of the ``data_size``, the reverse of
    # ``_data_size``: what the gaps between the side's groups leave of the data area, divided by the number of the
    # side's shown entries. Its dimensions are 32-bit floats.
    columns, rows = _sides_extents(graph)
    _check_dimension_is_above("data_size", "width", data_size.width, columns.gap_pixels)
    _check_dimension_is_above("data_size", "height", data_size.height, rows.gap_pixels)
    return schema.FloatSize(
        width=float(np.float32((data_size.width - columns.gap_pixels) / columns.n_shown_entries)),
        height=float(np.float32((data_size.height - rows.gap_pixels) / rows.n_shown_entries)),
    )


class _SideExtent(NamedTuple):
    # The number of the shown entries of a side of a heatmap, and the pixels of the gaps between their groups.
    n_shown_entries: int
    gap_pixels: int


def _sides_extents(graph: schema.HeatmapGraph) -> tuple[_SideExtent, _SideExtent]:
    # The extents of the columns and of the rows of a heatmap ``graph``, which the export page places for them.
    return (_side_extent(graph, graph.columns_side(), 1), _side_extent(graph, graph.rows_side(), 0))


def _side_extent(graph: schema.HeatmapGraph, side: schema.HeatmapSide, axis: int) -> _SideExtent:
    # The extent of a ``side`` of a heatmap ``graph``, along the ``axis`` of its matrix. Placing the side validates the
    # graph, so its matrix is there.
    order = side.placement().order
    matrix = graph.data.entries.matrix
    assert matrix is not None
    n_entries = np.shape(matrix)[axis]
    side_data = side.data()
    side_configuration = side.configuration()
    mask = side_data.entities.mask
    shown_order = [index for index in order if mask is None or mask[index]]
    gap_pixels = _total_gap_pixels(
        shown_order,
        side_data.arrangement.groups.vector if side_configuration.groups_gap > 0 else None,
        side_configuration.groups_gap,
        side_data.arrangement.subgroups.vector if side_configuration.subgroups_gap > 0 else None,
        side_configuration.subgroups_gap,
    )
    return _SideExtent(n_shown_entries=n_entries if mask is None else int(np.sum(mask)), gap_pixels=gap_pixels)


def _total_gap_pixels(
    order: Sequence[int],
    groups: Any,
    groups_gap: int,
    subgroups: Any,
    subgroups_gap: int,
) -> int:
    # The pixels of the gaps between the shown entries of a side, in the ``order`` they are shown. The ``groups`` and
    # the ``subgroups`` are vectors, or ``None`` if their gap isn't counted. A boundary between the ``groups`` is also
    # a boundary between the ``subgroups``, and gets the groups' gap.
    total = 0
    for previous_index, entry_index in zip(order, order[1:]):
        if groups is not None and groups[entry_index] != groups[previous_index]:
            total += groups_gap
        elif subgroups is not None and subgroups[entry_index] != subgroups[previous_index]:
            total += subgroups_gap
    return total


def _side_data_pixels(dimension: str, cell_size: float | None, extent: _SideExtent) -> int | None:
    # The pixels of the data area along a ``dimension`` whose shown entries have the ``cell_size`` (if given). A cell
    # size computed by ``_cell_size`` is a 32-bit float, whose rounding error would make ``ceil`` add a whole pixel to
    # the data size it came from, so the pixels are rounded (half to even) to a hundredth first.
    if cell_size is None:
        return None
    _check_dimension_is_above("cell_size", dimension, cell_size, 0)
    return math.ceil(round((cell_size * extent.n_shown_entries + extent.gap_pixels) * 100) / 100)


def _check_dimension_is_above(option: str, dimension: str, value: float, minimum: float) -> None:
    # Raise a ``ValueError`` unless a ``dimension`` of a size ``option`` is above a ``minimum``, in the words of the
    # export page.
    if value <= minimum:
        raise ValueError(f"too low {option}.{dimension}: {_number_text(value)}\nis not above: {_number_text(minimum)}")


def _number_text(value: float) -> str:
    # A number as JavaScript's ``String`` writes it: an integral one without a fraction.
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def _base_path(graph: schema.Graph, base_path: str | EllipsisType) -> str:
    # The base path of the file of a drawing of the ``graph``, or else the default one of its kind.
    if isinstance(base_path, EllipsisType):
        return schema.DEFAULT_BASE_PATHS[type(graph).__name__]
    return base_path


def _graph_message_value(graph: schema.Graph) -> Any:
    # The parsed page message of the ``graph``, as a call of the export page takes it.
    return json.loads(page_message(schema.to_wire(graph, name="graph")))


def _size_value(size: schema.MaybePixelSize | EllipsisType) -> Dict[str, int | None]:
    # The JSON value of a generated ``MaybePixelSize``, or of ``...`` (each length ``None``), as a call of the export
    # page takes it.
    if isinstance(size, EllipsisType):
        return {"width": None, "height": None}
    return {"width": size.width, "height": size.height}


def _page_message_struct(text: str, struct_type: Type[_StructT], name: str) -> _StructT:
    # The struct of the ``struct_type`` of the page message ``text`` which the export page replied.
    message = json.loads(text)
    buffers = [base64.b64decode(buffer) for buffer in message["buffers"]]
    return schema.from_wire(struct_type, json.dumps(message["message"]), buffers, name=name)


def _vendored_text(name: str) -> str:
    # The text of a vendored file of somegraphsts.
    return (_VENDORED_DIRECTORY / name).read_text(encoding="utf8")
