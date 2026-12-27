"""
Test showing and saving the generated graphs, where neither the wrapper shape's fixture nor ``test_wrapper_shape``
holds the behavior (framework-S-PY-7d): the files' paths, the defaults, writing a file once, and what a notebook shows.
The tests of the drawings alone, which have no graph, are in ``test_files``.
"""

# The tests of the hand-written graphs (``test_files``) are the source of many of these tests, with the same checks.
# pylint: disable=duplicate-code
# pylint: disable=missing-function-docstring,protected-access

import base64
import hashlib
import html
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List

import IPython.display
import pytest

import somegraphspy as sg
from somegraphspy import common
from somegraphspy import graph_drawings
from somegraphspy import somegraphs_schema as schema

_PNG = schema.DrawingFormat.PngFormat
_SVG = schema.DrawingFormat.SvgFormat
_PDF = schema.DrawingFormat.PdfFormat
_HTML = schema.DrawingFormat.HtmlFormat
_STANDALONE_HTML = schema.DrawingFormat.StandaloneHtmlFormat


def _points_graph() -> schema.PointsGraph:
    return schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[1.0, 2.0])
    )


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
    monkeypatch.setattr(graph_drawings, "_is_in_notebook", lambda: False)


def _notebook_displays(monkeypatch: pytest.MonkeyPatch) -> List[Dict[str, Any]]:
    # Run as if in a notebook, and collect what it displays.
    displayed: List[Dict[str, Any]] = []
    monkeypatch.setattr(common, "_is_in_notebook", lambda: True)
    monkeypatch.setattr(graph_drawings, "_is_in_notebook", lambda: True)
    monkeypatch.setattr(IPython.display, "display", lambda data, **_options: displayed.append(data))
    return displayed


def test_saved_file_paths(tmp_path: Path) -> None:
    """
    A relative base path, and a relative directory, are in the working directory. The small page loads plotly.js from
    jsDelivr, at an exact version (framework-SG-F4 of the mined fixes).
    """
    (tmp_path / "pages").mkdir()
    graph = _points_graph()
    graph.save(format=_HTML, directory="pages")
    graph.save(format=_PDF, base_path="document")
    small_page = (tmp_path / "pages" / "points.html").read_text(encoding="utf8")
    assert 'src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@4.3.1/plotly.min.js"' in small_page
    assert (tmp_path / "document.pdf").read_bytes()[:5] == b"%PDF-"


def test_saved_drawing_paths(tmp_path: Path) -> None:
    """
    A drawing is saved as its graph is: by default, its base path is its graph's kind.
    """
    drawing = _points_graph().render(format=_SVG)
    assert drawing.graph_kind == "PointsGraph"
    drawing.save()
    drawing.save(base_path="other")
    assert (tmp_path / "points.svg").read_text(encoding="utf8").startswith("<svg")
    assert (tmp_path / "other.svg").read_text(encoding="utf8").startswith("<svg")


def test_file_is_saved_once(tmp_path: Path) -> None:
    """
    Outside IPython, saving a file which was already saved, by the graph or by its drawing, is an error, which says to
    pass another base path.
    """
    graph = _points_graph()
    graph.save()
    with pytest.raises(RuntimeError, match="already saved by another call.*pass another base_path"):
        graph.save()
    with pytest.raises(RuntimeError, match="already saved by another call"):
        graph.render(format=_PNG).save()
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


def test_figure_defaults(tmp_path: Path) -> None:
    """
    A graph is saved in the default format and directory set by ``set_figure_defaults``, and a ``DEFAULT`` argument
    keeps its default.
    """
    (tmp_path / "figures").mkdir()
    sg.set_figure_defaults(format="svg", directory="figures")
    _points_graph().save()
    assert (tmp_path / "figures" / "points.svg").exists()
    sg.set_figure_defaults(directory=sg.DEFAULT)
    _points_graph().save(base_path="here")
    assert (tmp_path / "figures" / "here.svg").exists()


def test_show_outside_a_notebook(tmp_path: Path) -> None:
    """
    Outside a notebook (e.g. in a script), showing a graph shows nothing. It saves the graph as a PNG in the working
    directory, unless the directory is ``None``.
    """
    graph = _points_graph()
    graph.show()
    assert [path.name for path in tmp_path.iterdir()] == ["points.png"]
    graph.show(format=_SVG, directory=None)
    assert len(list(tmp_path.iterdir())) == 1


def test_show_in_a_notebook(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    In a notebook, showing a graph returns its drawing, which the notebook displays, and saves no file by default. A
    PNG goes in as base64 text, an SVG as its text, and a PDF as HTML (see ``test_show_pdf_in_a_notebook``).
    """
    displayed = _notebook_displays(monkeypatch)
    graph = _points_graph()
    graph.show(format=_PNG)._ipython_display_()
    graph.show(format=_SVG)._ipython_display_()
    graph.show(format=_PDF)._ipython_display_()
    assert not list(tmp_path.iterdir())
    assert displayed[0]["image/png"].startswith("iVBORw0KGgo")
    assert displayed[1]["image/svg+xml"].startswith("<svg")
    assert "JVBERi0" in displayed[2]["text/html"]


def test_show_saves_in_a_directory(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    In a notebook, showing a graph in a directory both saves it and returns its drawing, which displays only when the
    notebook displays it.
    """
    displayed = _notebook_displays(monkeypatch)
    drawing = _points_graph().show(format=_SVG, directory=".")
    assert not displayed
    drawing._ipython_display_()
    assert len(displayed) == 1
    assert [path.name for path in tmp_path.iterdir()] == ["points.svg"]


def test_html_holds_a_png_only_in_a_notebook(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """
    Rendering an HTML drawing in a notebook also renders the graph's PNG, and its page for the notebook, which the
    drawing holds. Only that page holds the notebook part. Elsewhere, and when saving a graph, the drawing holds
    neither.
    """
    graph = _points_graph()
    drawing = graph.render(format=_HTML)
    assert drawing._static_image is None and drawing._notebook_page is None
    _notebook_displays(monkeypatch)
    for drawing_format in (_HTML, _STANDALONE_HTML):
        drawing = graph.render(format=drawing_format)
        assert drawing._static_image is not None and drawing._static_image.format == "png"
        assert drawing._notebook_page is not None and 'class="somegraphs-notebook-image"' in drawing._notebook_page
        assert isinstance(drawing.content, str) and "somegraphs-notebook-image" not in drawing.content
    rendered: List[bool] = []
    original_rendered = graph_drawings._rendered

    def spied_rendered(*arguments: Any, is_shown: bool, **keywords: Any) -> sg.Drawing:
        rendered.append(is_shown)
        return original_rendered(*arguments, is_shown=is_shown, **keywords)

    monkeypatch.setattr(graph_drawings, "_rendered", spied_rendered)
    graph.save(format=_HTML)
    assert rendered == [False]
    assert (tmp_path / "points.html").exists()


def test_show_html_in_a_notebook(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    In a notebook, an HTML drawing shows as one output, which fills the template of the notebook page: the graph's PNG,
    and its page for the notebook in an iframe, as big as the PNG. The output's id is the first 32 hex digits of the
    SHA-256 of the PNG followed by the page, so the same drawing always shows the same output.
    """
    displayed = _notebook_displays(monkeypatch)
    _points_graph().show(format=_HTML)._ipython_display_()
    assert len(displayed) == 1
    drawing = _points_graph().render(format=_HTML)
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
    assert graph.render(format=_PDF)._static_image is None
    displayed = _notebook_displays(monkeypatch)
    drawing = graph.render(format=_PDF)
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
    png_drawing = graph.render(format=_PNG)
    svg_drawing = graph.render(format=_SVG)
    pdf_drawing = graph.render(format=_PDF)
    html_drawing = graph.render(format=_HTML)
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


def test_shows_only_if_rendered_in_a_notebook(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    An HTML or a PDF drawing which wasn't rendered in a notebook has no PNG, so it can't display in one, alone or in
    some drawings.
    """
    graph = _points_graph()
    html_drawing = graph.render(format=_HTML)
    pdf_drawing = graph.render(format=_PDF)
    displayed = _notebook_displays(monkeypatch)
    png_drawing = graph.render(format=_PNG)
    for kind, drawing in (("an HTML", html_drawing), ("a PDF", pdf_drawing)):
        message = f"{kind} drawing shows in a notebook only if it was rendered in the notebook"
        with pytest.raises(ValueError, match=message):
            drawing._ipython_display_()
        with pytest.raises(ValueError, match=message):
            sg.Drawings([png_drawing, drawing])._ipython_display_()
    assert not displayed
