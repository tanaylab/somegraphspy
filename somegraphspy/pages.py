"""
Write a graph as an HTML page, by filling a page template of SomeGraphs.js (see "Pages" in its usage page).
``somegraphspy`` doesn't re-export these functions.
"""

import base64
import json
from typing import Any
from typing import Mapping
from typing import Sequence
from typing import Set
from typing import Tuple

from .export_driver import export_call
from .somegraphs_schema import FontConfiguration
from .somegraphs_schema import Graph
from .somegraphs_schema import HeatmapGraph
from .somegraphs_schema import SchemaStruct

__all__ = ["graph_placement_message", "page_html", "page_message"]

# The escapes of the characters which JavaScript's ``JSON.stringify`` writes by a short escape.
_JSON_ESCAPES = {
    '"': '\\"',
    "\\": "\\\\",
    "\b": "\\b",
    "\f": "\\f",
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
}


def page_message(wire: Tuple[str, Sequence[bytes | bytearray | memoryview]]) -> str:
    """
    The text of the page message of a value, from its ``wire`` form (see ``to_wire``): its JSON text, and its binary
    buffers in base64. Each ``<`` is written as its JSON escape, so the text can be in a script element.
    """
    message, buffers = wire
    buffers_json = ",".join('"' + base64.b64encode(buffer).decode("ascii") + '"' for buffer in buffers)
    return _script_text('{"message":' + message + ',"buffers":[' + buffers_json + "]}")


def graph_placement_message(graph: Graph, graph_message: str) -> str | None:
    """
    The page message of the placement of a heatmap ``graph`` of the schema, or ``None`` for a graph of another kind.
    The export page places the graph, by the export driver's ``place_heatmap`` call of its ``graph_message`` (see
    :py:func:`page_message`). The first call starts Chrome.
    """
    if not isinstance(graph, HeatmapGraph):
        return None
    reply = export_call("place_heatmap", [json.loads(graph_message)])
    return reply["placement"]


def page_html(
    template: str,
    graph: Graph,
    graph_message: str,
    *,
    placement_message: str | None = None,
    notebook_part: str | None = None,
    title: str | None = None,
    base_path: str | None = None,
    plotly: str | None = None,
    bundle: str | None = None,
    pdf: str | None = None,
    subset: str | None = None,
    fonts_bytes: Mapping[str, bytes] | None = None,
) -> str:
    """
    The text of a page of a ``graph`` of the schema, which fills the ``template``. Each placeholder is replaced by its
    value, as plain text. The page holds the ``graph_message`` (see :py:func:`page_message`), and the
    ``placement_message`` of a heatmap graph, if given. A page given the texts of ``plotly``, the ``bundle``, the
    ``pdf`` code and the ``subset`` code is standalone. It holds them, and the bytes of the fonts which the graph uses,
    from the ``fonts_bytes`` by their URLs. A page given only some of these texts is an error. The page of a notebook
    output holds the ``notebook_part`` at the start of its body, and a file holds nothing there.
    """
    replacements = [
        ("<!--SOMEGRAPHS_TITLE-->", "" if title is None else _html_text(title)),
        ("<!--SOMEGRAPHS_BASE_PATH-->", "null" if base_path is None else _script_text(_json_string(base_path))),
        ("<!--SOMEGRAPHS_GRAPH-->", graph_message),
        ("<!--SOMEGRAPHS_PLACEMENT-->", "null" if placement_message is None else placement_message),
        ("<!--SOMEGRAPHS_NOTEBOOK_PART-->", "" if notebook_part is None else notebook_part),
    ]
    scripts = (plotly, bundle, pdf, subset)
    if plotly is not None and bundle is not None and pdf is not None and subset is not None:
        replacements.append(("<!--SOMEGRAPHS_PLOTLY-->", plotly))
        replacements.append(("<!--SOMEGRAPHS_BUNDLE-->", bundle))
        replacements.append(("<!--SOMEGRAPHS_PDF-->", pdf))
        replacements.append(("<!--SOMEGRAPHS_SUBSET-->", subset))
        replacements.append(("<!--SOMEGRAPHS_FONTS-->", _fonts_text(graph, fonts_bytes or {})))
    elif any(script is not None for script in scripts):
        raise ValueError("a standalone page needs the texts of plotly, the bundle, the pdf code and the subset code")
    for placeholder, value in replacements:
        template = template.replace(placeholder, value)
    return template


# The fonts text of a standalone page: the bytes of each font which the ``graph`` bundles and its texts use, in base64,
# by the font's URL. The fonts are in the order the graph bundles them, each URL once. The texts use the regular face
# (the hover labels are in it), and the face of each ``FontConfiguration`` of the graph's configuration.
def _fonts_text(graph: Graph, fonts_bytes: Mapping[str, bytes]) -> str:
    faces: Set[Tuple[bool, bool]] = {(False, False)}
    _add_used_faces(faces, graph.configuration)
    urls: Set[str] = set()
    entries = []
    for font in graph.configuration.figure.fonts:
        if (font.is_bold, font.is_italic) in faces and font.url not in urls:
            urls.add(font.url)
            font_text = _json_string(base64.b64encode(fonts_bytes[font.url]).decode("ascii"))
            entries.append(f"{_json_string(font.url)}:{font_text}")
    return _script_text("{" + ",".join(entries) + "}")  # NOT F-STRING


# Add the face (whether it is bold, and whether it is italic) of each ``FontConfiguration`` in a ``value`` of the schema
# to the ``faces``.
def _add_used_faces(faces: Set[Tuple[bool, bool]], value: Any) -> None:
    if isinstance(value, FontConfiguration):
        faces.add((value.is_bold, value.is_italic))
    elif isinstance(value, (list, tuple)):
        for element in value:
            _add_used_faces(faces, element)
    elif isinstance(value, SchemaStruct):
        for name in value.__match_args__:
            _add_used_faces(faces, getattr(value, name))


# The JSON text of a string, as JavaScript's ``JSON.stringify`` writes it: ``"``, ``\`` and the control characters are
# escaped, and every other character is as it is.
def _json_string(text: str) -> str:
    parts = ['"']
    for character in text:
        escape = _JSON_ESCAPES.get(character)
        if escape is not None:
            parts.append(escape)
        elif character < " ":
            parts.append(f"\\u{ord(character):04x}")
        else:
            parts.append(character)
    parts.append('"')
    return "".join(parts)


# A JSON text which can be in a script element: each ``<`` is written as its JSON escape.
def _script_text(json_text: str) -> str:
    return json_text.replace("<", "\\u003c")


# A text which can be in an HTML element: ``&``, ``<`` and ``>`` are written as their entities.
def _html_text(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
