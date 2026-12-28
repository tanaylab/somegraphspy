"""
Test showing and saving the generated graphs, where neither the wrapper shape's fixture nor ``test_wrapper_shape``
holds the behavior (framework-S-PY-7d): the files' paths, the defaults, writing a file once, and what a notebook shows.
It also tests the drawings alone, which have no graph, and the figure defaults.
"""

# pylint: disable=missing-function-docstring,protected-access

import base64
import hashlib
import html
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List

import IPython.display
import pytest

import somegraphspy as sg
from somegraphspy import common
from somegraphspy import export_driver
from somegraphspy import graph_drawings
from somegraphspy import somegraphs_schema as schema

# Whether this runs in a notebook, before ``fresh_files`` says it doesn't.
_checked_is_in_notebook = common._is_in_notebook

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
    monkeypatch.setattr(export_driver, "_DRAW_SECONDS_PER_ENTRY", export_driver.DRAW_SECONDS_PER_ENTRY)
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
    with pytest.raises(ValueError, match="already saved by another call.*pass another base_path"):
        graph.save()
    with pytest.raises(ValueError, match="already saved by another call"):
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
    with pytest.raises(ValueError, match="already saved by another call"):
        graph.save(base_path="terminal")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 2)
    graph.save(base_path="terminal")
    monkeypatch.setattr(common, "_current_cell_id", lambda: "cell-1")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 1)
    graph.save(base_path="cell")
    with pytest.raises(ValueError, match="already saved by another call"):
        graph.save(base_path="cell")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 2)
    graph.save(base_path="cell")
    monkeypatch.setattr(common, "_current_cell_id", lambda: "cell-2")
    monkeypatch.setattr(common, "_current_cell_token", lambda: 3)
    with pytest.raises(ValueError, match="already saved by another call"):
        graph.save(base_path="cell")


def test_figure_defaults(tmp_path: Path) -> None:
    """
    A graph is saved in the default format and directory set by ``set_figure_defaults``, and a ``DEFAULT`` argument
    keeps its default.
    """
    (tmp_path / "figures").mkdir()
    sg.set_figure_defaults(format=_SVG, directory="figures")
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
        assert drawing._static_image is not None and drawing._static_image.format == _PNG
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
    assert static_image is not None and static_image.format == _PNG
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


def test_shows_as_plain_text_unless_rendered_in_a_notebook(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    An HTML or a PDF drawing which wasn't rendered in a notebook has no PNG, so it has no notebook output. A notebook
    shows it, alone or in some drawings, only as its plain text, with no error.
    """
    graph = _points_graph()
    html_drawing = graph.render(format=_HTML)
    pdf_drawing = graph.render(format=_PDF)
    displayed = _notebook_displays(monkeypatch)
    png_drawing = graph.render(format=_PNG)
    for drawing in (html_drawing, pdf_drawing):
        drawing._ipython_display_()
        drawings = sg.Drawings([png_drawing, drawing])
        drawings._ipython_display_()
        assert displayed[-2:] == [{"text/plain": repr(drawing)}, {"text/plain": repr(drawings)}]
    assert len(displayed) == 4


def test_figure_defaults_getters(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The getters of the figure defaults give each default, as Julia's do: until set, ``PngFormat`` and ``"."`` outside a
    notebook, ``HtmlFormat`` (or ``StandaloneHtmlFormat`` with a build between releases) and ``None`` in one, and a draw
    rate of ``0.0002`` seconds per entry. Once set, each gives the set value, in and out of a notebook.
    """
    formats = sg.DrawingFormat
    assert sg.default_figure_format() == formats.PngFormat and sg.default_figure_directory() == "."
    assert sg.default_draw_seconds_per_entry() == 0.0002
    monkeypatch.setattr(common, "_is_in_notebook", lambda: True)
    assert sg.default_figure_format() == formats.HtmlFormat and sg.default_figure_directory() is None
    monkeypatch.setattr(common, "_IS_DEVELOPMENT_BUNDLE", True)
    assert sg.default_figure_format() == formats.StandaloneHtmlFormat
    sg.set_figure_defaults(format=formats.SvgFormat, directory="figures", draw_seconds_per_entry=0.001)
    assert sg.default_figure_format() == formats.SvgFormat and sg.default_figure_directory() == "figures"
    assert sg.default_draw_seconds_per_entry() == 0.001
    monkeypatch.setattr(common, "_is_in_notebook", lambda: False)
    assert sg.default_figure_format() == formats.SvgFormat and sg.default_figure_directory() == "figures"
    sg.set_figure_defaults(directory=None)
    assert sg.default_figure_directory() is None and sg.default_figure_format() == formats.SvgFormat


def test_draw_seconds_per_entry() -> None:
    """
    The draw rate is a number which is at least 0 (an integer is taken as a float). Anything else is an error, as is
    any refused argument, and keeps every default as it is.
    """
    sg.set_figure_defaults(draw_seconds_per_entry=0)
    assert sg.default_draw_seconds_per_entry() == 0.0 and isinstance(sg.default_draw_seconds_per_entry(), float)
    sg.set_figure_defaults(draw_seconds_per_entry=0.5)
    for wrong in (-0.1, float("nan")):
        with pytest.raises(ValueError, match=f"^invalid draw_seconds_per_entry: {re.escape(repr(wrong))}\nis not at"):
            sg.set_figure_defaults(draw_seconds_per_entry=wrong)
    for not_float, type_name in (("1", "str"), (True, "bool"), (None, "NoneType")):
        with pytest.raises(
            ValueError, match=f"^set_figure_defaults.draw_seconds_per_entry: expected a float, got {type_name}: "
        ):
            sg.set_figure_defaults(draw_seconds_per_entry=not_float)  # type: ignore
    with pytest.raises(ValueError, match="^set_figure_defaults.format: expected a DrawingFormat"):
        sg.set_figure_defaults(format="svg", draw_seconds_per_entry=1.0)  # type: ignore
    with pytest.raises(ValueError, match="^invalid draw_seconds_per_entry"):
        sg.set_figure_defaults(format=sg.DrawingFormat.SvgFormat, draw_seconds_per_entry=-1.0)
    assert sg.default_draw_seconds_per_entry() == 0.5 and sg.default_figure_format() == sg.DrawingFormat.PngFormat


def test_paths_are_checked(tmp_path: Path) -> None:
    """
    A ``directory`` is a string, a path or ``None``, and a ``base_path`` a string or a path. Anything else is an error,
    also when nothing would be saved, and a refused default keeps every default as it is.
    """
    with pytest.raises(
        ValueError, match="^set_figure_defaults.directory: expected a str or an os.PathLike of a str, got int: 5$"
    ):
        sg.set_figure_defaults(format=sg.DrawingFormat.SvgFormat, directory=5)  # type: ignore
    assert sg.default_figure_format() == sg.DrawingFormat.PngFormat and sg.default_figure_directory() == "."
    drawing = sg.Drawing(format=sg.DrawingFormat.SvgFormat, content="<svg/>", sizes=None, graph_kind="PointsGraph")
    with pytest.raises(ValueError, match="^directory: expected a str or a path, got int: 5$"):
        drawing.show(directory=5)  # type: ignore
    with pytest.raises(ValueError, match="^base_path: expected a str or a path, got int: 5$"):
        drawing.show(directory=None, base_path=5)  # type: ignore
    with pytest.raises(ValueError, match="^base_path: expected a str or a path, got NoneType: None$"):
        drawing.save(base_path=None)  # type: ignore
    with pytest.raises(ValueError, match="^directory: expected a str or a path, got list: "):
        drawing.save(directory=["a"])  # type: ignore
    assert not list(tmp_path.iterdir())
    drawing.save(directory=tmp_path, base_path=Path("path"))
    assert (tmp_path / "path.svg").read_text(encoding="utf8") == "<svg/>"
    with pytest.raises(ValueError, match="^set_figure_defaults.directory: expected a str or an os.PathLike of a str"):
        sg.set_figure_defaults(directory=_BytesPath())  # type: ignore
    assert sg.default_figure_directory() == "."
    sg.set_figure_defaults(directory=tmp_path)
    assert sg.default_figure_directory() == str(tmp_path)


class _BytesPath:  # pylint: disable=too-few-public-methods
    # An ``os.PathLike`` of bytes, which isn't a directory.

    def __fspath__(self) -> bytes:
        return b"figures"


def test_draw_beat_allows_the_draw_rate() -> None:
    """
    A draw's beat allows a silence of 3 seconds, plus the draw rate per data entry of the draw. Another beat allows 3
    seconds.
    """
    chrome = SimpleNamespace(last_beat_time=0.0, failure=None, silence_seconds=0.0)
    export_driver._heard_beat(chrome, '{"kind": "draw", "n_entries": 1000}')  # type: ignore
    assert chrome.silence_seconds == pytest.approx(3.2) and chrome.failure is None
    sg.set_figure_defaults(draw_seconds_per_entry=0.01)
    export_driver._heard_beat(chrome, '{"kind": "draw", "n_entries": 1000}')  # type: ignore
    assert chrome.silence_seconds == pytest.approx(13.0)
    export_driver._heard_beat(chrome, '{"kind": "step"}')  # type: ignore
    assert chrome.silence_seconds == 3.0


def test_drawings_print_short() -> None:
    """
    A drawing prints as its format, its graph kind, and the size of its content in bytes. A text content counts its
    UTF-8 bytes. A ``Drawings`` prints as the list of these.
    """
    png_drawing = sg.Drawing(
        format=sg.DrawingFormat.PngFormat, content=b"\x89PNG", sizes=None, graph_kind="PointsGraph"
    )
    svg_drawing = sg.Drawing(
        format=sg.DrawingFormat.SvgFormat, content="<svg>" + chr(0xE9) + "</svg>", sizes=None, graph_kind="PointsGraph"
    )
    assert repr(png_drawing) == "Drawing(PngFormat, PointsGraph, 4 bytes)"
    assert repr(svg_drawing) == "Drawing(SvgFormat, PointsGraph, 13 bytes)"
    assert repr(sg.Drawings((png_drawing, svg_drawing))) == (
        "Drawings([Drawing(PngFormat, PointsGraph, 4 bytes), Drawing(SvgFormat, PointsGraph, 13 bytes)])"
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


def test_drawings_hold_a_vector() -> None:
    """
    A ``Drawings`` is made from a list or a tuple of drawings, and its ``vector`` holds a copy of them. It isn't a list,
    so it has no length, indexing or iteration of its own. Anything else is an error.
    """
    png_drawing = sg.Drawing(
        format=sg.DrawingFormat.PngFormat, content=b"\x89PNG", sizes=None, graph_kind="PointsGraph"
    )
    drawings_list = [png_drawing]
    drawings = sg.Drawings(drawings_list)
    assert drawings.vector == drawings_list and drawings.vector is not drawings_list
    assert sg.Drawings((png_drawing,)).vector == drawings_list
    assert not isinstance(drawings, list) and not hasattr(drawings, "__len__") and not hasattr(drawings, "__iter__")
    for wrong in (png_drawing, iter(drawings_list), [png_drawing, "png"]):
        with pytest.raises(ValueError, match="Drawings must be made from a list or a tuple of Drawing objects"):
            sg.Drawings(wrong)  # type: ignore
