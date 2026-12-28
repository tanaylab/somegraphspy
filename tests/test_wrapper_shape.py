"""
The wrapper shape's fixture of SomeGraphs.js (see "A1.5 (the cross-language test program)"): each case compiles,
renders, saves or shows its generated graph, and expects the result's fields, the saved file's name, or an error.
"""

# pylint: disable=missing-function-docstring,protected-access

import json
from pathlib import Path
from typing import Any
from typing import Mapping

import pytest

from somegraphspy import common
from somegraphspy import set_figure_defaults
from somegraphspy import somegraphs_schema as schema

from .utilities import read_graph

# The cases of the fixture, one JSON file each.
CASE_PATHS = sorted((Path(__file__).parent / "fixtures" / "wrapper_shape").glob("*.json"))


@pytest.fixture(autouse=True)
def _kept_figure_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    # A case may set the figure defaults, which no other test should see.
    monkeypatch.setattr(common, "_FIGURE_FORMAT", common._FIGURE_FORMAT)
    monkeypatch.setattr(common, "_FIGURE_DIRECTORY", common._FIGURE_DIRECTORY)


def _size(size: Mapping[str, Any] | None) -> Any:
    if size is None:
        return ...
    return schema.MaybePixelSize(width=size.get("width"), height=size.get("height"))


def _call(inputs: Mapping[str, Any], directory: Path) -> Any:
    graph = read_graph(inputs["graph"])
    size = _size(inputs.get("size"))
    function = inputs["function"]
    if function == "compile":
        return graph.compile(size=size)
    if function == "render":
        return graph.render(format=schema.DrawingFormat(inputs["format"]), size=size)
    assert function in ("save", "show")
    if "default_format" in inputs:
        set_figure_defaults(format=schema.DrawingFormat(inputs["default_format"]))
    if "default_directory" in inputs:
        set_figure_defaults(directory=inputs["default_directory"])
    keywords: dict[str, Any] = {"size": size}
    if function == "save":
        keywords["directory"] = directory
    elif "directory" in inputs:
        # A show's directory is as the case gives it, relative to the current directory, which is ``directory``.
        keywords["directory"] = inputs["directory"]
    if "format" in inputs:
        keywords["format"] = schema.DrawingFormat(inputs["format"])
    if "base_path" in inputs:
        keywords["base_path"] = inputs["base_path"]
    drawing = None
    for _ in range(2 if inputs.get("is_saved_twice", False) else 1):
        if function == "save":
            graph.save(**keywords)
        else:
            drawing = graph.show(**keywords)
    return drawing


def _figure_size(sizes: Any) -> Any:
    if sizes is None:
        return None
    return {"width": sizes.figure.width, "height": sizes.figure.height}


def test_wrapper_shape_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_wrapper_shape_fixture(path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    inputs = case["inputs"]
    monkeypatch.chdir(tmp_path)
    if "expected" not in case:
        assert case["error"] == "invalid"
        with pytest.raises(ValueError):
            _call(inputs, tmp_path)
        return
    expected = case["expected"]
    result = _call(inputs, tmp_path)
    function = inputs["function"]
    if function in ("save", "show"):
        file_name = expected["file_name"]
        assert [file.name for file in tmp_path.iterdir()] == ([] if file_name is None else [file_name])
    if function == "save":
        return
    assert result.graph_kind == expected["graph_kind"]
    assert _figure_size(result.sizes) == expected["figure_size"]
    if function in ("render", "show"):
        assert result.format == schema.DrawingFormat(expected["format"])
        assert ("bytes" if isinstance(result.content, bytes) else "text") == expected["content_type"]


def test_show_returns_the_drawing_and_saves_nothing_without_a_directory(tmp_path: Path) -> None:
    drawing = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[3.0, 4.0])
    ).show(format=schema.DrawingFormat.SvgFormat, directory=None, base_path=str(tmp_path / "points"))
    assert isinstance(drawing, common.Drawing)
    assert drawing.format == schema.DrawingFormat.SvgFormat
    assert not list(tmp_path.iterdir())


def test_show_saves_into_the_directory(tmp_path: Path) -> None:
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[3.0, 4.0])
    )
    drawing = graph.show(format=schema.DrawingFormat.SvgFormat, directory=tmp_path, base_path="umap")
    assert (tmp_path / "umap.svg").read_text(encoding="utf-8") == drawing.content


def test_save_writes_its_base_path_into_the_page(tmp_path: Path) -> None:
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[3.0, 4.0])
    )
    graph.save(format=schema.DrawingFormat.HtmlFormat, directory=tmp_path, base_path="umap_of_cells")
    assert "umap_of_cells" in (tmp_path / "umap_of_cells.html").read_text(encoding="utf-8")


def test_render_show_and_save_refuse_a_format_which_is_not_a_drawing_format() -> None:
    graph = schema.points_graph()
    for wrong_format in ("SvgFormat", "svg", "gif"):
        message = f"format: expected a DrawingFormat, got str: '{wrong_format}'$"
        with pytest.raises(ValueError, match=f"^render.{message}"):
            graph.render(format=wrong_format)  # type: ignore[arg-type]
        with pytest.raises(ValueError, match=f"^show.{message}"):
            graph.show(format=wrong_format, directory=None)  # type: ignore[arg-type]
        with pytest.raises(ValueError, match=f"^save.{message}"):
            graph.save(format=wrong_format)  # type: ignore[arg-type]


def test_show_and_save_refuse_a_path_which_is_not_a_path(tmp_path: Path) -> None:
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[3.0, 4.0])
    )
    path_words = "expected a str or an os.PathLike of a str, got int: 5$"
    with pytest.raises(ValueError, match=f"^show.directory: {path_words}"):
        graph.show(format=schema.DrawingFormat.SvgFormat, directory=5)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match=f"^save.directory: {path_words}"):
        graph.save(format=schema.DrawingFormat.SvgFormat, directory=5)  # type: ignore[arg-type]
    for name, function in (("show", graph.show), ("save", graph.save)):
        with pytest.raises(ValueError, match=f"^{name}.base_path: {path_words}"):
            function(format=schema.DrawingFormat.SvgFormat, directory=tmp_path, base_path=5)  # type: ignore
    assert not list(tmp_path.iterdir())


def test_a_size_may_be_a_tuple_of_its_fields() -> None:
    graph = schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[3.0, 4.0])
    )
    assert _figure_size(graph.compile(size=(400, None)).sizes)["width"] == 400


def test_a_size_refuses_a_tuple_of_another_length() -> None:
    graph = schema.points_graph()
    with pytest.raises(ValueError, match="size: expected a MaybePixelSize"):
        graph.compile(size=(400,))
