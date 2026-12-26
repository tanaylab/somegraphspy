"""
The graph operations which draw a generated graph: ``compile``, ``render``, ``show`` and ``save``, and a heatmap
graph's ``data_size`` and ``cell_size``, which place it (for internal use).

The generated ``Graph`` calls them by their names (see ``graph_operations``). Each sends the graph to Julia by its wire
message (see ``julia_bridge``), and calls SomeGraphs.jl's ``compile_graph``, ``rendered_drawing``,
``heatmap_data_size`` or ``heatmap_cell_size``. A keyword which the
caller leaves out arrives as ``...``, and gets its default here: ``set_figure_defaults`` gives the format and the
directory, and ``DEFAULT_BASE_PATHS`` the base path. A size which the graph can't take raises a ``ValueError``.
"""

import os
from typing import Any
from typing import Callable
from typing import List
from typing import Mapping
from typing import cast

from juliacall import JuliaError  # type: ignore
from plotly.io import from_json  # type: ignore

from . import somegraphs_schema as schema
from .common import _JULIA_FORMAT_NAMES
from .common import DEFAULT
from .common import Drawing
from .common import DrawingFormat
from .common import GraphFigure
from .common import _drawing_from_julia
from .common import _is_in_notebook
from .common import _picked_directory
from .common import _picked_format
from .julia_bridge import _julia_graph
from .julia_import import _from_julia
from .julia_import import jl
from .somegraphs_schema import _to_struct

__all__: List[str] = []

# The format of a drawing of each name of a generated ``DrawingFormat`` value.
_FORMAT_OF_NAME: Mapping[str, DrawingFormat] = {
    format_name: cast(DrawingFormat, drawing_format) for drawing_format, format_name in _JULIA_FORMAT_NAMES.items()
}


def _compile(graph: schema.Graph, *, size: Any) -> GraphFigure:
    compiled = _sized_call(jl.SomeGraphs.compile_graph, _julia_graph(graph), size=_julia_size(size))
    figure = from_json(str(jl.SomeGraphs.figure_to_json(compiled)))
    figure.layout.template = "none"
    return GraphFigure(figure=figure, sizes=_from_julia(compiled.sizes), graph_kind=type(graph).__name__)


def _render(graph: schema.Graph, *, format: Any, size: Any) -> Drawing:  # pylint: disable=redefined-builtin
    return _rendered(graph, _drawing_format(format), size=size, base_path=None, is_shown=_is_in_notebook())


def _show(
    graph: schema.Graph,
    *,
    format: Any,  # pylint: disable=redefined-builtin
    directory: Any,
    base_path: Any,
    size: Any,
) -> Drawing:
    drawing_format = _picked_format(DEFAULT if format is ... else _drawing_format(format))
    picked_base_path = _base_path(graph, base_path)
    drawing = _rendered(graph, drawing_format, size=size, base_path=picked_base_path, is_shown=_is_in_notebook())
    return drawing.show(directory=DEFAULT if directory is ... else directory, base_path=picked_base_path)


def _save(
    graph: schema.Graph,
    *,
    format: Any,  # pylint: disable=redefined-builtin
    directory: Any,
    base_path: Any,
    size: Any,
) -> None:
    drawing_format = _picked_format(DEFAULT if format is ... else _drawing_format(format))
    picked_base_path = _base_path(graph, base_path)
    drawing = _rendered(graph, drawing_format, size=size, base_path=picked_base_path, is_shown=False)
    picked_directory = _picked_directory(DEFAULT if directory is ... else directory)
    drawing.save(directory="." if picked_directory is None else picked_directory, base_path=picked_base_path)


def _rendered(
    graph: schema.Graph,
    drawing_format: DrawingFormat,
    *,
    size: Any,
    base_path: str | None,
    is_shown: bool,
) -> Drawing:
    # The drawing of the ``graph`` in the ``drawing_format``, at the ``size``. An HTML page names the files of its
    # downloads by the ``base_path``, or by the graph's kind if it is ``None``. If the drawing ``is_shown`` in a
    # notebook, an HTML or a PDF drawing also holds the graph's PNG, and an HTML one its page for the notebook.
    drawing = _sized_call(
        jl.SomeGraphs.Common.rendered_drawing,
        _julia_graph(graph),
        getattr(jl.SomeGraphs, _JULIA_FORMAT_NAMES[drawing_format]),
        _julia_size(size),
        base_path,
        is_shown,
    )
    return _drawing_from_julia(drawing, drawing_format, type(graph).__name__)


def _data_size(graph: schema.HeatmapGraph, *, cell_size: Any) -> schema.MaybePixelSize:
    # The size of the data area of a heatmap ``graph`` whose cells are of the ``cell_size``, by SomeGraphs.jl's
    # ``heatmap_data_size``, which places the graph for the gaps between its groups.
    cell_size = _to_struct(cell_size, "cell_size", schema.MaybeFloatSize)
    julia_cell_size = jl.SomeGraphs.GenericSize[jl.Union[jl.Nothing, jl.Float64]](
        width=cell_size.width, height=cell_size.height
    )
    data_size = _sized_call(jl.SomeGraphs.heatmap_data_size, _julia_graph(graph), cell_size=julia_cell_size)
    return schema.MaybePixelSize(width=_from_julia(data_size.width), height=_from_julia(data_size.height))


def _cell_size(graph: schema.HeatmapGraph, *, data_size: Any) -> schema.FloatSize:
    # The size of the cells of a heatmap ``graph`` whose data area is of the ``data_size``, by SomeGraphs.jl's
    # ``heatmap_cell_size``, the reverse of ``_data_size``. Its dimensions are 32-bit floats.
    data_size = _to_struct(data_size, "data_size", schema.PixelSize)
    julia_data_size = jl.SomeGraphs.PixelSize(width=data_size.width, height=data_size.height)
    cell_size = _sized_call(jl.SomeGraphs.heatmap_cell_size, _julia_graph(graph), data_size=julia_data_size)
    return schema.FloatSize(width=float(cell_size.width), height=float(cell_size.height))


def _drawing_format(format: Any) -> DrawingFormat:  # pylint: disable=redefined-builtin
    # The format of a drawing of a generated ``DrawingFormat`` value, or of its name.
    format_name = format.value if isinstance(format, schema.DrawingFormat) else format
    drawing_format = _FORMAT_OF_NAME.get(format_name) if isinstance(format_name, str) else None
    if drawing_format is None:
        raise ValueError(f"unknown drawing format: {format!r} (the formats are: {', '.join(_FORMAT_OF_NAME)})")
    return drawing_format


def _base_path(graph: schema.Graph, base_path: Any) -> str:
    # The base path of the file of a drawing of the ``graph``, or else the default one of its kind.
    if base_path is ...:
        return schema.DEFAULT_BASE_PATHS[type(graph).__name__]
    return os.fspath(base_path)


def _julia_size(size: Any) -> Any:
    # The Julia ``MaybePixelSize`` of a generated ``MaybePixelSize``, or of a tuple of its fields, or of ``...``.
    if size is ...:
        return jl.SomeGraphs.MaybePixelSize()
    size = _to_struct(size, "size", schema.MaybePixelSize)
    return jl.SomeGraphs.MaybePixelSize(width=size.width, height=size.height)


def _sized_call(function: Callable[..., Any], *arguments: Any, **keywords: Any) -> Any:
    # Call the Julia ``function``. Julia refuses a call by an ``ArgumentError`` (e.g. for a size which the graph can't
    # take), which this raises as a ``ValueError``, as the generated ``Graph`` says.
    try:
        return function(*arguments, **keywords)
    except JuliaError as error:
        if bool(jl.isa(error.exception, jl.ArgumentError)):
            raise ValueError(str(error.exception.msg)) from error
        raise
