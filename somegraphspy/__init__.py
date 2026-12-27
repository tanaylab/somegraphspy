"""
Generate graphs (using Plotly).

This is a thin wrapper for the ``SomeGraphs.jl`` Julia package, with the following adaptations:

* Each Julia data or configuration structure is wrapped by a Python class of the same name, whose fields are the same
  as the Julia fields. Since the fields are declared (with their types), auto-completion in Jupyter notebook (or any
  IDE) will guide you through the nested structures, which is the point of the strongly typed API.

* The Python classes hold no data of their own; they delegate to the Julia object. Reading a field returns the current
  Julia value and writing a field writes through to Julia, which validates it immediately. In particular, nested
  objects are shared rather than copied, exactly as they are in Julia; use ``copy`` if you need an independent one.

* Constructor parameters default to ``DEFAULT`` rather than to ``None``, so that ``None`` can be passed to explicitly
  mean Julia's ``nothing``. This matters because some fields have a default which isn't ``nothing`` (e.g., the
  ``style`` of ``LineConfiguration`` is ``SolidLine``), so ``style = None`` is the only way to ask for no line at all.

* In Julia, the API is defined as a set of functions which take the graph as the 1st parameter. In Python, these are
  member functions of the graph classes (e.g., Julia's ``clone_graph_sharing_data(graph)`` becomes Python's
  ``graph.clone_sharing_data()``).
  Python doesn't support the ``!`` trailing character in function names (to indicate
  modifying the object), so Julia's ``flip_graph_axes!(graph)`` becomes Python's ``graph.flip_axes_in_place()``.

* Matrices are passed as ``numpy`` arrays, and need no transposing: ``matrix[row, column]`` in Python is the same entry
  as ``matrix[row, column]`` in Julia, whatever the memory layout of the array is. The layout only affects efficiency,
  never the results.

* A graph is compiled and rendered by methods, not by Julia's format properties (``graph.fig``, ``graph.png``, ...).
  ``graph.compile()`` returns a :py:obj:`GraphFigure`: a ``plotly.graph_objects.Figure`` and its sizes.
  ``graph.render(format=...)`` returns a :py:obj:`Drawing` in the format, a member of :py:obj:`DrawingFormat`:
  ``PngFormat``, ``SvgFormat`` or ``PdfFormat`` (a static image), ``HtmlFormat`` (a page which loads plotly.js from the
  internet) or ``StandaloneHtmlFormat`` (a page which includes it). Both hold the graph's kind (e.g.
  ``"HeatmapGraph"``).

* A graph is shown and saved in a format, rather than by Julia's ``save_graph(graph; output_file)``.
  ``graph.show(format=...)`` shows it in a notebook, and ``graph.save(format=...)`` writes it to a file, by default
  named by the graph's kind (e.g. ``heatmap.png``). A file written twice is an error. :py:func:`set_figure_defaults`
  sets the default format and directory, and how long a draw may take per data entry. Their getters are
  :py:func:`default_figure_format`, :py:func:`default_figure_directory` and :py:func:`default_draw_seconds_per_entry`,
  as in Julia. Outside a notebook, ``graph.show()`` shows nothing, and saves a PNG in the working directory. A bare
  graph shows only its type.

* The data source views of the Julia ``Sources`` module are graph methods (Julia's ``x_axis_vector_fields(graph)``
  becomes Python's ``graph.x_axis_vector_fields()``), and Julia's ``add_hovers!(entities, hovers; title)`` becomes
  Python's ``entities.add_hovers(hovers, title=...)``. A Python function writing into such a view is a data source, just
  as in Julia.

Otherwise, the API works "just the same" :-) The documentation therefore mostly just links to the relevant entry in the
Julia :jl:`documentation <index.html>`.
"""

__author__ = "Oren Ben-Kiki"
__email__ = "oren@ben-kiki.org"
__version__ = "0.2.0"

# pylint: disable=wildcard-import,unused-wildcard-import

import os as _os  # isort: skip

from .julia_import import *  # isort: skip
from .number_texts import *  # isort: skip
from .templates import *  # isort: skip
from .common import *  # isort: skip
from .sources import *  # isort: skip
from .distributions import *  # isort: skip
from .scatters import *  # isort: skip
from .bars import *  # isort: skip
from .heatmaps import *  # isort: skip
from . import enums  # isort: skip
from .enums import *  # isort: skip
from .export_driver import export_call as _export_call  # isort: skip
from .graph_operations import GraphOperationsCode as _GraphOperationsCode  # isort: skip
from .somegraphs_schema import set_driver as _set_driver  # isort: skip
from .somegraphs_schema import set_graph_operations as _set_graph_operations  # isort: skip

# The generated module of the schema makes the calls of the SomeGraphs page through the export driver.
_set_driver(_export_call)

# The generated module of the schema does its graph operations, and the bodies of its functions, by
# ``graph_operations``.
_set_graph_operations(_GraphOperationsCode())

# If ``METACELLS_TRACE_COMPILE`` is set, each public function records what Julia compiles while it runs (see
# ``compile_tracing``). The module is imported only then, so ``python -m somegraphspy.compile_tracing`` does not find it
# imported already.
if _os.environ.get("METACELLS_TRACE_COMPILE"):
    from .compile_tracing import wrap_package as _wrap_package  # isort: skip

    _wrap_package(__name__)
