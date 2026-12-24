"""
Test showing and saving graphs and drawings: the files' paths, the defaults, writing a file once, and what a notebook
shows.
"""

# pylint: disable=missing-function-docstring,protected-access

import base64
import hashlib
import html
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List

import IPython.display
import pytest

import somegraphspy as sg
from somegraphspy import common

# The notebook check itself, which the tests replace by a constant one unless they check it.
_checked_is_in_notebook = common._is_in_notebook


def _points_graph() -> sg.PointsGraph:
    return sg.points_graph(x=sg.VectorValuesData(vector=[1.0, 2.0]), y=sg.VectorValuesData(vector=[1.0, 2.0]))


@pytest.fixture(name="fresh_files", autouse=True)
def fresh_files_fixture(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    Run in the empty ``tmp_path``, outside a notebook, with no saved files, the figure defaults unset, and a released
    somegraphsts (all as before, after the test).
    """
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(common, "_IS_DEVELOPMENT_BUNDLE", False)
    monkeypatch.setattr(common, "_SAVED_FILES", {})
    monkeypatch.setattr(common, "_FIGURE_FORMAT", sg.DEFAULT)
    monkeypatch.setattr(common, "_FIGURE_DIRECTORY", sg.DEFAULT)
    monkeypatch.setattr(common, "_IS_NOTEBOOK_KERNEL", False)
    monkeypatch.setattr(common, "_is_in_notebook", lambda: False)


def _notebook_displays(monkeypatch: pytest.MonkeyPatch) -> List[Dict[str, Any]]:
    # Run as if in a notebook, and collect what it displays.
    displayed: List[Dict[str, Any]] = []
    monkeypatch.setattr(common, "_is_in_notebook", lambda: True)
    monkeypatch.setattr(IPython.display, "display", lambda data, **_options: displayed.append(data))
    return displayed


def test_default_base_path() -> None:
    assert common._default_base_path("PointsGraph") == "points"
    assert common._default_base_path("SeriesBarsGraph") == "series_bars"


def test_saved_file_paths(tmp_path: Path) -> None:
    """
    A saved file's path is its base path (by default, the graph's kind), plus the suffix of its format. A relative base
    path is in the directory (by default, the working directory). A base path which ends with the suffix of a format is
    an error.
    """
    (tmp_path / "pages").mkdir()
    graph = _points_graph()
    graph.save()
    graph.save(format="html", directory="pages")
    graph.save(format="standalone_html", directory="pages", base_path=tmp_path / "standalone")
    graph.save(format="pdf", base_path="document")
    assert (tmp_path / "points.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    small_page = (tmp_path / "pages" / "points.html").read_text(encoding="utf8")
    assert 'src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@4.3.1/plotly.min.js"' in small_page
    assert "plotly.js v4.3.1" in (tmp_path / "standalone.standalone.html").read_text(encoding="utf8")
    assert (tmp_path / "document.pdf").read_bytes()[:5] == b"%PDF-"
    for base_path in ("graph.png", "graph.svg", "graph.pdf", "graph.html", "graph.standalone.html"):
        with pytest.raises(ValueError, match="the base path ends with the suffix of a format"):
            graph.save(base_path=base_path)
    with pytest.raises(ValueError, match="unknown drawing format: 'jpeg'"):
        graph.save(format="jpeg")


def test_saved_drawing_paths(tmp_path: Path) -> None:
    """
    A drawing is saved as its graph is: by default, its base path is its graph's kind.
    """
    drawing = _points_graph().render(format="svg")
    assert drawing.graph_kind == "PointsGraph"
    drawing.save()
    drawing.save(base_path="other")
    assert (tmp_path / "points.svg").read_text(encoding="utf8").startswith("<svg")
    assert (tmp_path / "other.svg").read_text(encoding="utf8").startswith("<svg")


def test_file_is_saved_once(tmp_path: Path) -> None:
    """
    Outside IPython, saving a file which was already saved is an error, which says to pass another base path.
    """
    graph = _points_graph()
    graph.save()
    with pytest.raises(RuntimeError, match="already saved by another call.*pass another base_path"):
        graph.save()
    with pytest.raises(RuntimeError, match="already saved by another call"):
        graph.render(format="png").save()
    graph.save(base_path="second")
    assert sorted(path.name for path in tmp_path.iterdir()) == ["points.png", "second.png"]


def test_file_is_saved_once_per_cell_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    In IPython, only the notebook cell which saved a file may save it again, in a later run. Saving it twice in the
    same run is an error. If the front end gives no cell ids, any later run may save it again.
    """
    graph = _points_graph()
    monkeypatch.setattr(common, "_ipython", object)
    monkeypatch.setattr(common, "_current_cell_id", lambda: None)
    monkeypatch.setattr(common, "_current_cell_token", lambda: 1)
    graph.save(base_path="terminal")
    with pytest.raises(RuntimeError, match="already saved by another call"):
        graph.save(base_path="terminal")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 2)
    graph.save(base_path="terminal")
    monkeypatch.setattr(common, "_current_cell_id", lambda: "cell-1")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 1)
    graph.save(base_path="cell")
    with pytest.raises(RuntimeError, match="already saved by another call"):
        graph.save(base_path="cell")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 2)
    graph.save(base_path="cell")
    monkeypatch.setattr(common, "_current_cell_id", lambda: "cell-2")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 3)
    with pytest.raises(RuntimeError, match="already saved by another call"):
        graph.save(base_path="cell")


def test_figure_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    The default format and directory are those set by ``set_figure_defaults``, and a ``DEFAULT`` argument keeps its
    default. Until set, they are ``"html"`` and ``None`` in a notebook, and ``"png"`` and ``"."`` elsewhere. With a
    build of somegraphsts between releases, the default format in a notebook is ``"standalone_html"``. An unknown format
    is an error, and keeps the default.
    """
    assert common._picked_format(sg.DEFAULT) == "png" and common._picked_directory(sg.DEFAULT) == "."
    monkeypatch.setattr(common, "_is_in_notebook", lambda: True)
    assert common._picked_format(sg.DEFAULT) == "html" and common._picked_directory(sg.DEFAULT) is None
    monkeypatch.setattr(common, "_IS_DEVELOPMENT_BUNDLE", True)
    assert common._picked_format(sg.DEFAULT) == "standalone_html"
    monkeypatch.setattr(common, "_is_in_notebook", lambda: False)
    assert common._picked_format(sg.DEFAULT) == "png"
    monkeypatch.setattr(common, "_IS_DEVELOPMENT_BUNDLE", False)
    (tmp_path / "figures").mkdir()
    sg.set_figure_defaults(format="svg", directory="figures")
    _points_graph().save()
    assert (tmp_path / "figures" / "points.svg").exists()
    sg.set_figure_defaults(directory=sg.DEFAULT)
    _points_graph().save(base_path="here")
    assert (tmp_path / "figures" / "here.svg").exists()
    with pytest.raises(ValueError, match="unknown drawing format: 'jpeg'"):
        sg.set_figure_defaults(format="jpeg")
    assert common._picked_format(sg.DEFAULT) == "svg"


def test_show_outside_a_notebook(tmp_path: Path) -> None:
    """
    Outside a notebook (e.g. in a script), showing a graph shows nothing. It saves the graph as a PNG in the working
    directory, unless the directory is ``None``.
    """
    graph = _points_graph()
    graph.show()
    assert [path.name for path in tmp_path.iterdir()] == ["points.png"]
    graph.show(format="svg", directory=None)
    assert len(list(tmp_path.iterdir())) == 1


def test_show_in_a_notebook(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    In a notebook, showing a graph displays its drawing, and saves no file by default. A PNG goes in as base64 text,
    an SVG as its text, and a PDF as HTML (see ``test_show_pdf_in_a_notebook``).
    """
    displayed = _notebook_displays(monkeypatch)
    graph = _points_graph()
    graph.show(format="png")
    graph.show(format="svg")
    graph.show(format="pdf")
    assert not list(tmp_path.iterdir())
    assert displayed[0]["image/png"].startswith("iVBORw0KGgo")
    assert displayed[1]["image/svg+xml"].startswith("<svg")
    assert "JVBERi0" in displayed[2]["text/html"]


def test_show_saves_in_a_directory(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    In a notebook, showing a graph in a directory both displays it and saves it.
    """
    displayed = _notebook_displays(monkeypatch)
    _points_graph().show(format="svg", directory=".")
    assert len(displayed) == 1
    assert [path.name for path in tmp_path.iterdir()] == ["points.svg"]


def test_drawings_print_short() -> None:
    """
    A drawing prints as its format, its graph kind, and the size of its content in bytes. A text content counts its
    UTF-8 bytes. A ``Drawings`` prints as the list of these.
    """
    png_drawing = sg.Drawing(format="png", content=b"\x89PNG", sizes=None, graph_kind="PointsGraph")
    svg_drawing = sg.Drawing(format="svg", content="<svg>" + chr(0xE9) + "</svg>", sizes=None, graph_kind="PointsGraph")
    assert repr(png_drawing) == "Drawing(png, PointsGraph, 4 bytes)"
    assert repr(svg_drawing) == "Drawing(svg, PointsGraph, 13 bytes)"
    assert repr(sg.Drawings((png_drawing, svg_drawing))) == (
        "Drawings([Drawing(png, PointsGraph, 4 bytes), Drawing(svg, PointsGraph, 13 bytes)])"
    )


def _request(msg_type: str, metadata: Dict[str, Any], content: Dict[str, Any]) -> Dict[str, Any]:
    # A message to the kernel.
    return {"header": {"msg_type": msg_type}, "metadata": metadata, "content": content}


# A console's request to run code: no cell id, and it can ask for input.
_CONSOLE_REQUEST = _request("execute_request", {}, {"allow_stdin": True})

# A widget's message, which has neither.
_WIDGET_MESSAGE = _request("comm_msg", {}, {})


@pytest.mark.parametrize(
    "notebook_request",
    [
        _request("execute_request", {"cellId": "cell-1"}, {"allow_stdin": True}),
        _request("execute_request", {}, {"allow_stdin": False}),
    ],
)
def test_notebook_is_known_by_its_requests(monkeypatch: pytest.MonkeyPatch, notebook_request: Dict[str, Any]) -> None:
    """
    A kernel is a notebook's once a request to run code had a cell id, or couldn't ask for input. It stays one while it
    handles another message. A kernel whose requests have no cell ids and can ask for input (a console's) isn't one.
    """
    requests = [_CONSOLE_REQUEST]
    kernel = SimpleNamespace(get_parent=lambda: requests[0])
    monkeypatch.setattr(common, "_ipython", lambda: SimpleNamespace(kernel=kernel))
    assert not _checked_is_in_notebook()
    requests[0] = _WIDGET_MESSAGE
    assert not _checked_is_in_notebook()
    requests[0] = notebook_request
    assert _checked_is_in_notebook()
    requests[0] = _WIDGET_MESSAGE
    assert _checked_is_in_notebook()


def test_html_holds_a_png_only_in_a_notebook(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    Rendering an HTML drawing in a notebook also renders the graph's PNG, and its page for the notebook, which the
    drawing holds. Only that page holds the notebook part. Elsewhere, and when saving a graph, the drawing holds
    neither.
    """
    graph = _points_graph()
    drawing = graph.render(format="html")
    assert drawing._static_image is None and drawing._notebook_page is None
    _notebook_displays(monkeypatch)
    for drawing_format in ("html", "standalone_html"):
        drawing = graph.render(format=drawing_format)
        assert drawing._static_image is not None and drawing._static_image.format == "png"
        assert drawing._notebook_page is not None and 'class="somegraphs-notebook-image"' in drawing._notebook_page
        assert isinstance(drawing.content, str) and "somegraphs-notebook-image" not in drawing.content
    rendered: List[bool] = []
    original_render = common.Graph._render

    def spied_render(self: common.Graph, drawing_format: sg.DrawingFormat, *, is_shown: bool) -> sg.Drawing:
        rendered.append(is_shown)
        return original_render(self, drawing_format, is_shown=is_shown)

    monkeypatch.setattr(common.Graph, "_render", spied_render)
    graph.save(format="html")
    assert rendered == [False]
    assert (tmp_path / "points.html").exists()


def test_show_html_in_a_notebook(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    In a notebook, an HTML drawing shows as one output, which fills the template of the notebook page: the graph's PNG,
    and its page for the notebook in an iframe, as big as the PNG. The output's id is the first 32 hex digits of the
    SHA-256 of the PNG followed by the page, so the same drawing always shows the same output.
    """
    displayed = _notebook_displays(monkeypatch)
    _points_graph().show(format="html")
    assert len(displayed) == 1
    drawing = _points_graph().render(format="html")
    drawing._ipython_display_()
    drawing._ipython_display_()
    assert len(displayed) == 3 and displayed[1] == displayed[2]
    output = displayed[1]["text/html"]
    assert "<!--SOMEGRAPHS_" not in output
    assert drawing._static_image is not None and drawing._notebook_page is not None
    png_bytes = drawing._static_image.content
    assert isinstance(png_bytes, bytes)
    output_id = hashlib.sha256(png_bytes + drawing._notebook_page.encode("utf-8")).hexdigest()[:32]
    assert output.count(f'"{output_id}"') == 4  # NOT F-STRING
    image = base64.b64encode(png_bytes).decode("ascii")
    assert f'<img src="data:image/png;base64,{image}" width="700" height="450" />' in output  # NOT F-STRING
    assert f'srcdoc="{html.escape(drawing._notebook_page, quote=True)}"' in output  # NOT F-STRING
    assert output.count('width="700"') == 2 and output.count('height="450"') == 2


def test_show_pdf_in_a_notebook(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    In a notebook, a PDF drawing shows as one output, which fills the template of the notebook PDF: the graph's PNG,
    and the PDF in an iframe. The PNG is as big as the PDF's figure. Elsewhere, the drawing holds no PNG.
    """
    graph = _points_graph()
    assert graph.render(format="pdf")._static_image is None
    displayed = _notebook_displays(monkeypatch)
    drawing = graph.render(format="pdf")
    drawing._ipython_display_()
    assert len(displayed) == 1 and list(displayed[0]) == ["text/html", "text/plain"]
    output = displayed[0]["text/html"]
    assert "<!--SOMEGRAPHS_" not in output
    static_image = drawing._static_image
    assert static_image is not None and static_image.format == "png"
    assert static_image.sizes is not None and drawing.sizes is not None
    assert static_image.sizes.figure.width == drawing.sizes.figure.width
    assert static_image.sizes.figure.height == drawing.sizes.figure.height
    assert isinstance(static_image.content, bytes) and isinstance(drawing.content, bytes)
    image = base64.b64encode(static_image.content).decode("ascii")
    assert f'<img src="data:image/png;base64,{image}" width="700" height="450" />' in output  # NOT F-STRING
    pdf_text = base64.b64encode(drawing.content).decode("ascii")
    assert f'atob("{pdf_text}")' in output  # NOT F-STRING
    assert "width: calc(700px + 100px)" in output and "height: calc(450px + 150px)" in output


def test_drawings_show_as_one_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Some drawings show as one output: the output of each drawing, in order. A PNG or an SVG drawing is an image of a
    data URI, as big as its figure. A PDF or an HTML drawing is its own output.
    """
    displayed = _notebook_displays(monkeypatch)
    graph = _points_graph()
    png_drawing = graph.render(format="png")
    svg_drawing = graph.render(format="svg")
    pdf_drawing = graph.render(format="pdf")
    html_drawing = graph.render(format="html")
    pdf_drawing._ipython_display_()
    html_drawing._ipython_display_()
    sg.Drawings([png_drawing, svg_drawing, pdf_drawing, html_drawing])._ipython_display_()
    assert len(displayed) == 3 and list(displayed[2]) == ["text/html", "text/plain"]
    output = displayed[2]["text/html"]
    assert "<!--SOMEGRAPHS_" not in output
    assert isinstance(png_drawing.content, bytes) and isinstance(svg_drawing.content, str)
    png_image = base64.b64encode(png_drawing.content).decode("ascii")
    png_output = f'<img src="data:image/png;base64,{png_image}" width="700" height="450" />'  # NOT F-STRING
    svg_image = base64.b64encode(svg_drawing.content.encode("utf-8")).decode("ascii")
    svg_output = f'<img src="data:image/svg+xml;base64,{svg_image}" width="700" height="450" />'  # NOT F-STRING
    pdf_output = displayed[0]["text/html"]
    html_output = displayed[1]["text/html"]
    assert output.index(png_output) < output.index(svg_output) < output.index(pdf_output) < output.index(html_output)
    assert output.endswith(html_output)
    sg.Drawings(())._ipython_display_()
    assert displayed[3] == {"text/html": "", "text/plain": ""}


def test_drawings_hold_a_vector() -> None:
    """
    A ``Drawings`` is made from a list or a tuple of drawings, and its ``vector`` holds a copy of them. It isn't a list,
    so it has no length, indexing or iteration of its own. Anything else is an error.
    """
    png_drawing = sg.Drawing(format="png", content=b"\x89PNG", sizes=None, graph_kind="PointsGraph")
    drawings_list = [png_drawing]
    drawings = sg.Drawings(drawings_list)
    assert drawings.vector == drawings_list and drawings.vector is not drawings_list
    assert sg.Drawings((png_drawing,)).vector == drawings_list
    assert not isinstance(drawings, list) and not hasattr(drawings, "__len__") and not hasattr(drawings, "__iter__")
    for wrong in (png_drawing, iter(drawings_list), [png_drawing, "png"]):
        with pytest.raises(TypeError, match="Drawings must be made from a list or a tuple of Drawing objects"):
            sg.Drawings(wrong)  # type: ignore


def test_shows_only_if_rendered_in_a_notebook(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    An HTML or a PDF drawing which wasn't rendered in a notebook has no PNG, so it can't display in one, alone or in
    some drawings.
    """
    graph = _points_graph()
    html_drawing = graph.render(format="html")
    pdf_drawing = graph.render(format="pdf")
    displayed = _notebook_displays(monkeypatch)
    png_drawing = graph.render(format="png")
    for kind, drawing in (("an HTML", html_drawing), ("a PDF", pdf_drawing)):
        message = f"{kind} drawing shows in a notebook only if it was rendered in the notebook"
        with pytest.raises(ValueError, match=message):
            drawing._ipython_display_()
        with pytest.raises(ValueError, match=message):
            sg.Drawings([png_drawing, drawing])._ipython_display_()
    assert not displayed
