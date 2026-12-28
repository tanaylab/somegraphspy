somegraphspy 0.2.0 - Generate graphs (using Plotly)
===================================================

SomeGraphs generates a specific set of graph types, using Plotly, with the same API in Python, Julia
(`SomeGraphs.jl <https://github.com/tanaylab/SomeGraphs.jl>`_) and TypeScript
(`somegraphsts <https://github.com/tanaylab/somegraphsts>`_). Graphs are specified using strongly typed data and
configuration structures, whose fields are as high-level as possible and as orthogonal to each other as possible. This
package (``somegraphspy``) is the Python package. It is pure Python: it needs no Julia.

Installation
------------

Just ``pip install somegraphspy``, like installing any other Python package.

Usage
-----

The Python package provides the same API as the Julia package, with the following modifications:

- Each data or configuration structure is a Python class generated from the schema of SomeGraphs, with the same name
  and fields as in Julia. The fields are declared with their types, so auto-completion in Jupyter notebook (or any IDE)
  will guide you through the nested structures.

- Constructor parameters default to ``DEFAULT`` rather than to ``None``, so that ``None`` can be passed to explicitly
  mean no value (Julia's ``nothing``). Some fields have a default which isn't ``None``, so this is the only way to
  clear them.

- Functions which take the graph as their 1st parameter are exposed as member functions (e.g., write
  ``graph.clone_sharing_data()`` in Python instead of ``clone_graph_sharing_data(graph)`` in Julia). There is no ``!``
  suffix for functions that modify the data (e.g., write ``graph.flip_axes_in_place()`` instead of
  ``flip_graph_axes!(graph)``).

- Matrices are passed as ``numpy`` arrays and need no transposing: ``matrix[row, column]`` in Python is the same entry
  as ``matrix[row, column]`` in Julia, whatever the memory layout of the array is.

- A graph is compiled and rendered by methods, not by Julia's format properties: ``graph.compile()`` gives a
  ``plotly.graph_objects.Figure`` with its sizes, and ``graph.render(format=...)`` a drawing in the format, a member
  of ``DrawingFormat`` (e.g. ``DrawingFormat.PngFormat``, as in Julia; a string is an error). Both hold the graph's
  kind (e.g.
  ``"HeatmapGraph"``).

- A graph is shown and saved in a format, rather than by Julia's ``save_graph(graph; output_file)``:
  ``graph.show(format=...)`` shows it in a notebook, and ``graph.save(format=...)`` writes it to a file, by default
  named by the graph's kind (e.g. ``heatmap.png``). A file written twice is an error. ``set_figure_defaults`` sets the
  default format and directory, and how long a draw may take per data entry. Their getters are
  ``default_figure_format()``, ``default_figure_directory()`` and ``default_draw_seconds_per_entry()``, as in Julia.
  Outside a notebook, ``graph.show()`` shows nothing, and saves a PNG in the working
  directory.

- The data source views are graph methods (Julia's ``x_axis_vector_fields(graph)`` is Python's
  ``graph.x_axis_vector_fields()``), and Julia's ``add_hovers!(entities, hovers; title)`` is Python's
  ``entities.add_hovers(hovers, title=...)``.

See the `Python v0.2.0 documentation <https://tanaylab.github.io/somegraphspy/v0.2.0/index.html>`_ and the
`Julia v0.2.0 documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/index.html>`_ for details.

Status
------

Version 0.2.0 is an alpha release, tracking version 0.2.0 of the Julia package. Everything is subject to change based
on user feedback (so don't be shy). Comments, bug reports and PRs are welcome!

License (MIT)
-------------

Copyright (c) 2025 Weizmann Institute of Science

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
