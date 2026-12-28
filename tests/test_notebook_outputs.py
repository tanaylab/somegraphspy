"""
The notebook outputs' fixture of SomeGraphs.js (see "A1.5 (the cross-language test program)"): each case displays a
drawing or a ``Drawings`` as the value of a notebook cell, and expects its one output, or only its plain text.
"""

# pylint: disable=missing-function-docstring

import base64
import json
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping

import IPython.display
import pytest

import somegraphspy as sg

# The cases of the fixture, one JSON file each.
CASE_PATHS = sorted((Path(__file__).parent / "fixtures" / "notebook_outputs").glob("*.json"))

# The formats whose content a case gives as base64 bytes.
BINARY_FORMATS = (sg.DrawingFormat.PngFormat, sg.DrawingFormat.PdfFormat)


def _sizes(figure_size: Mapping[str, int] | None) -> sg.GraphSizes | None:
    # Sizes of a figure of the ``figure_size``. A display reads only the figure's size, so the rest is empty.
    if figure_size is None:
        return None
    empty = sg.PixelRectangle(left=0, top=0, width=0, height=0)
    return sg.GraphSizes(
        figure=sg.PixelSize(width=figure_size["width"], height=figure_size["height"]),
        plot=empty,
        data=empty,
        used_data=empty,
        net_data=sg.PixelSize(width=0, height=0),
        minimal=sg.PixelSize(width=0, height=0),
    )


def _drawing(case_drawing: Mapping[str, Any]) -> sg.Drawing:
    # The drawing of a case's ``case_drawing``.
    drawing_format = sg.DrawingFormat[case_drawing["format"]]
    content = case_drawing["content"]
    notebook_png = case_drawing["notebook_png"]
    static_image = None
    if notebook_png is not None:
        static_image = sg.Drawing(
            format=sg.DrawingFormat.PngFormat,
            content=base64.b64decode(notebook_png["content"]),
            sizes=_sizes(notebook_png["figure_size"]),
            graph_kind="PointsGraph",
        )
    return sg.Drawing(
        format=drawing_format,
        content=base64.b64decode(content) if drawing_format in BINARY_FORMATS else content,
        sizes=_sizes(case_drawing["figure_size"]),
        graph_kind="PointsGraph",
        _static_image=static_image,
        _notebook_page=case_drawing["notebook_page"],
    )


def _value(inputs: Mapping[str, Any]) -> sg.Drawing | sg.Drawings:
    # The value of the cell of a case's ``inputs``: a single drawing, or the drawings of a ``Drawings``.
    if "drawing" in inputs:
        return _drawing(inputs["drawing"])
    return sg.Drawings([_drawing(case_drawing) for case_drawing in inputs["drawings"]])


def _displayed_output(value: sg.Drawing | sg.Drawings, monkeypatch: pytest.MonkeyPatch) -> Dict[str, str] | None:
    # The one output which the notebook displays for the ``value`` of a cell, as its MIME type and its text, or
    # ``None`` if it displays only the plain text.
    bundles: List[Mapping[str, str]] = []
    monkeypatch.setattr(IPython.display, "display", lambda bundle, raw: bundles.append(bundle))
    value._ipython_display_()  # pylint: disable=protected-access
    assert len(bundles) == 1
    outputs = [(mime_type, text) for mime_type, text in bundles[0].items() if mime_type != "text/plain"]
    if not outputs:
        assert bundles[0]["text/plain"] == repr(value)
        return None
    assert len(outputs) == 1
    assert bundles[0]["text/plain"] == ""
    mime_type, text = outputs[0]
    return {"mime_type": mime_type, "text": text}


def test_has_cases() -> None:
    assert len(CASE_PATHS) == 13


@pytest.mark.parametrize("case_path", CASE_PATHS, ids=[path.stem for path in CASE_PATHS])
def test_notebook_output(case_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    case = json.loads(case_path.read_text())
    assert _displayed_output(_value(case["inputs"]), monkeypatch) == case["expected"]["output"]
