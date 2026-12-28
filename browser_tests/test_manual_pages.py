"""
The built manual's pages show each example of the cross-language reference set. The examples' code is checked by the
doctests (each builds the stored graph), and their drawing by somegraphsts' own browser test of its pages, so what this
checks is what Sphinx adds: each example's element is in the page it belongs to, the page loads plotly.js and the
bundle from ``_static/`` (and the bundle loads its PDF code and its subsetter code from beside its file), and the
loader draws every example, with no error.

These run after the docs build (``make browser-tests``), on the pages it wrote. They need Playwright's Chromium, as
metacellswidgets' browser tests do: ``playwright install chromium``, with the system libraries it lacks in the active
conda environment's ``lib``, which the browser is given.
"""

import os
import re
import sys
from pathlib import Path
from typing import Dict
from typing import Iterator
from typing import List

import pytest
from playwright.sync_api import Browser  # type: ignore
from playwright.sync_api import Page
from playwright.sync_api import sync_playwright

# The checkout, whose ``docs/`` holds the example pages and the manual the docs build wrote.
_CHECKOUT = Path(__file__).parent.parent

# The manual the docs build wrote.
_HTML = _CHECKOUT / "docs" / "v0.2.0" / "html"

# The example pages fetched from somegraphsts.
_EXAMPLES = _CHECKOUT / "docs" / "examples"

# The fragments of the graph kinds' examples, which ``somegraphs_schema.rst`` includes after each builder.
_FRAGMENTS = ["points", "line", "lines", "bars", "series_bars", "distribution", "distributions", "heatmap"]

# The whole pages of the examples which all the graph kinds share.
_WHOLE_PAGES = ["examples_common", "examples_colors_and_sizes", "examples_hovers_and_entities"]

# The element of an example, whose id is the first group. In the built pages too, since the docs build puts a line break
# before each ``<`` only.
_EXAMPLE_ELEMENT = re.compile('<div id="(somegraphs-example-[^"]+)">')

# The first line of the box a graph shows when it can't be drawn.
_ERROR_BOX_TITLE = "This graph can't be drawn"

# The files each page loads from ``_static/``: plotly.js and the bundle, and the PDF code and subsetter code which the
# bundle loads from beside its file.
_ASSETS = ["plotly.min.js", "somegraphs.iife.js", "somegraphs.pdf.js", "somegraphs.subset.js"]

# How long to wait for a page to draw all its examples, in milliseconds.
_TIMEOUT = 60_000

# Whether every example's element holds a drawn graph or an error box.
_ALL_SHOWN = """([element_ids, title]) => element_ids.every((id) => {
    const element = document.getElementById(id)
    return element !== null && (
        element.querySelector("svg.main-svg") !== null
        || [...element.querySelectorAll("div")].some((node) => node.firstElementChild?.textContent === title)
    )
})"""

# The ids of the examples' elements which hold an error box.
_NOT_DRAWN = """([element_ids, title]) => element_ids.filter((id) =>
    [...document.getElementById(id).querySelectorAll("div")].some(
        (node) => node.firstElementChild?.textContent === title
    )
)"""

# Each built page, and the ids of the elements of the examples it shows, in order.
_PAGES: Dict[str, List[str]] = {
    "somegraphs_schema.html": [
        element_id
        for fragment in _FRAGMENTS
        for element_id in _EXAMPLE_ELEMENT.findall((_EXAMPLES / f"{fragment}.rst").read_text())
    ],
    **{
        f"examples/{page}.html": _EXAMPLE_ELEMENT.findall((_EXAMPLES / f"{page}.rst").read_text())
        for page in _WHOLE_PAGES
    },
}


@pytest.fixture(name="browser", scope="session")
def browser_fixture() -> Iterator[Browser]:
    """
    A headless browser, given the ``lib`` of the active environment (see above).
    """
    library_path = os.pathsep.join([str(Path(sys.prefix) / "lib"), os.environ.get("LD_LIBRARY_PATH", "")])
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(env=dict(os.environ, LD_LIBRARY_PATH=library_path))
        yield browser
        browser.close()


def test_every_example_has_a_page() -> None:
    """
    Each example is shown in one page, and each page shows some.
    """
    element_ids = [element_id for page_ids in _PAGES.values() for element_id in page_ids]
    assert len(element_ids) == len(set(element_ids))
    assert all(len(page_ids) > 0 for page_ids in _PAGES.values())


@pytest.mark.parametrize("page_name", list(_PAGES))
def test_the_page_shows_each_example(browser: Browser, page_name: str) -> None:
    """
    The built page holds the elements of its examples and the loader once, loads the assets from ``_static/``, and
    draws each example, with no error.
    """
    page_file = _HTML / page_name
    html = page_file.read_text()
    assert _EXAMPLE_ELEMENT.findall(html) == _PAGES[page_name]
    assert html.count("SomeGraphs.show_examples()") == 1

    page: Page = browser.new_page()
    errors: List[str] = []
    page.on("pageerror", lambda error: errors.append(f"page error: {error}"))
    page.on("console", lambda message: errors.append(f"console: {message.text}") if message.type == "error" else None)
    page.on("requestfailed", lambda request: errors.append(f"request failed: {request.url}"))
    requested: List[str] = []
    page.on("request", lambda request: requested.append(request.url))
    try:
        page.goto(page_file.as_uri())
        page.wait_for_function(_ALL_SHOWN, arg=[_PAGES[page_name], _ERROR_BOX_TITLE], timeout=_TIMEOUT)
        not_drawn = page.evaluate(_NOT_DRAWN, [_PAGES[page_name], _ERROR_BOX_TITLE])
    finally:
        page.close()

    assert not not_drawn
    assert not errors
    static_root = (_HTML / "_static").as_uri() + "/"
    requested_static = {url.removeprefix(static_root) for url in requested if url.startswith(static_root)}
    assert not set(_ASSETS) - requested_static
