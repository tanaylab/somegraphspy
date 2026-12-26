"""
The wrapper shape's fixture of SomeGraphs.js (see "A1.5 (the cross-language test program)"): each case compiles,
renders or saves its generated graph, and expects the result's fields, the saved file's name, or an error.
"""

# pylint: disable=missing-function-docstring,protected-access

import json
from pathlib import Path
from typing import Any
from typing import Mapping

import pytest

from somegraphspy import common
from somegraphspy import graph_drawings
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
    assert function == "save"
    if "default_format" in inputs:
        set_figure_defaults(format=graph_drawings._FORMAT_OF_NAME[inputs["default_format"]])
    keywords: dict[str, Any] = {"directory": directory, "size": size}
    if "format" in inputs:
        keywords["format"] = schema.DrawingFormat(inputs["format"])
    if "base_path" in inputs:
        keywords["base_path"] = inputs["base_path"]
    for _ in range(2 if inputs.get("is_saved_twice", False) else 1):
        graph.save(**keywords)
    return None


def _figure_size(sizes: Any) -> Any:
    if sizes is None:
        return None
    return {"width": sizes.figure.width, "height": sizes.figure.height}


def test_wrapper_shape_fixture_has_cases() -> None:
    assert len(CASE_PATHS) > 0


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_wrapper_shape_fixture(path: Path, tmp_path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    inputs = case["inputs"]
    if "expected" not in case:
        assert case["error"] == "invalid"
        with pytest.raises((ValueError, RuntimeError)):
            _call(inputs, tmp_path)
        return
    expected = case["expected"]
    result = _call(inputs, tmp_path)
    function = inputs["function"]
    if function == "save":
        assert [file.name for file in tmp_path.iterdir()] == [expected["file_name"]]
        return
    assert result.graph_kind == expected["graph_kind"]
    assert _figure_size(result.sizes) == expected["figure_size"]
    if function == "render":
        assert common._JULIA_FORMAT_NAMES[result.format] == expected["format"]
        assert ("bytes" if isinstance(result.content, bytes) else "text") == expected["content_type"]


def test_show_returns_the_drawing_and_saves_nothing_without_a_directory(tmp_path: Path) -> None:
    drawing = schema.points_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0]), y=schema.VectorValuesData(vector=[3.0, 4.0])
    ).show(format=schema.DrawingFormat.SvgFormat, directory=None, base_path=str(tmp_path / "points"))
    assert isinstance(drawing, common.Drawing)
    assert drawing.format == "svg"
    assert not list(tmp_path.iterdir())


def test_show_saves_into_the_directory(tmp_path: Path) -> None:
    graph = schema.points_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0]), y=schema.VectorValuesData(vector=[3.0, 4.0])
    )
    drawing = graph.show(format=schema.DrawingFormat.SvgFormat, directory=tmp_path, base_path="umap")
    assert (tmp_path / "umap.svg").read_text(encoding="utf-8") == drawing.content


def test_save_writes_its_base_path_into_the_page(tmp_path: Path) -> None:
    graph = schema.points_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0]), y=schema.VectorValuesData(vector=[3.0, 4.0])
    )
    graph.save(format=schema.DrawingFormat.HtmlFormat, directory=tmp_path, base_path="umap_of_cells")
    assert "umap_of_cells" in (tmp_path / "umap_of_cells.html").read_text(encoding="utf-8")


def test_render_refuses_an_unknown_format() -> None:
    graph = schema.points_graph()
    with pytest.raises(ValueError, match="unknown drawing format: 'gif'"):
        graph.render(format="gif")  # type: ignore[arg-type]


def test_a_size_may_be_a_tuple_of_its_fields() -> None:
    graph = schema.points_graph(
        x=schema.VectorValuesData(vector=[1.0, 2.0]), y=schema.VectorValuesData(vector=[3.0, 4.0])
    )
    assert _figure_size(graph.compile(size=(400, None)).sizes)["width"] == 400


def test_a_size_refuses_a_tuple_of_another_length() -> None:
    graph = schema.points_graph()
    with pytest.raises(ValueError, match="size: expected a MaybePixelSize"):
        graph.compile(size=(400,))
