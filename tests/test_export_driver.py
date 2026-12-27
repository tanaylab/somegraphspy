"""
The reference test of the export drivers (see "The reference test" in SomeGraphs.js's usage page). The test page is
beside the export page, and a local HTTP server serves its font.
"""

import asyncio
import functools
import http.server
import shutil
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any
from typing import Iterator

import pytest

from somegraphspy import export_driver
from somegraphspy.export_driver import export_call
from somegraphspy.export_driver import start_export_driver
from somegraphspy.export_driver import stop_export_driver

# The test page's global of its calls.
TEST_GLOBAL = "SomeGraphsExportTest"

# How long a recovery call takes, in seconds: longer than the driver waits for a beat.
RECOVERY_SECONDS = 10


class _FontHandler(http.server.SimpleHTTPRequestHandler):
    # Serves the files of a directory. Each reply (a 404 too) allows any origin, since the page is a ``file:`` page.

    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def log_message(self, format: str, *args: Any) -> None:  # pylint: disable=redefined-builtin
        pass


@pytest.fixture(name="page_url", scope="module")
def fixture_page_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """
    The URL of the test page, in a directory with the export page, and with the URL of its font.
    """
    page_directory = tmp_path_factory.mktemp("export_test")
    for directory in (export_driver.EXPORT_FILES_DIRECTORY, Path(__file__).parent / "export"):
        for path in directory.iterdir():
            shutil.copy(path, page_directory / path.name)
    handler = functools.partial(_FontHandler, directory=str(page_directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    font_url = urllib.parse.quote(f"http://127.0.0.1:{server.server_address[1]}/somegraphs.export_test.woff2", safe="")
    try:
        yield f"{(page_directory / 'somegraphs.export_test.html').as_uri()}#font_url={font_url}"
    finally:
        stop_export_driver()
        # A later test of the same process starts Chrome on the export page.
        export_driver._DRIVER.page_url = None  # pylint: disable=protected-access
        server.shutdown()


def _case_reply(case: dict[str, Any]) -> Any:
    # The reply of a case, as the test passes it to ``check``: the call's reply, or the error which the driver raised.
    try:
        return export_call(case["call"], case["arguments"])
    except ValueError as error:
        return {"error": {"kind": "invalid_graph", "message": str(error)}}
    except OSError as error:
        return {"error": {"kind": "font_load", "message": str(error)}}


def _check_recovery(call_name: str, cause: str, *, is_crashing: bool = False) -> None:
    # Make a recovery call of the test page, which must warn once and then raise, leaving no process of its Chromes. If
    # ``is_crashing``, crash the tab of each Chrome as its call runs.
    driver = export_driver._DRIVER  # pylint: disable=protected-access
    browsers: list[Any] = []
    is_done = threading.Event()

    def watch() -> None:
        while not is_done.is_set():
            chrome = driver.chrome
            if chrome is not None and not any(browser is chrome.browser for browser in browsers):
                browsers.append(chrome.browser)
                if is_crashing:
                    time.sleep(0.5)
                    assert driver.loop is not None
                    asyncio.run_coroutine_threadsafe(chrome.tab.send_command("Page.crash"), driver.loop)
            time.sleep(0.01)

    watcher = threading.Thread(target=watch)
    watcher.start()
    try:
        with pytest.warns(UserWarning) as warnings_record:
            with pytest.raises(RuntimeError) as failure:
                export_call(call_name, [RECOVERY_SECONDS], global_name=TEST_GLOBAL)
    finally:
        is_done.set()
        watcher.join()
    assert [str(warning.message) for warning in warnings_record] == [
        f"the call {call_name} failed ({cause}), so it is made again in a new Chrome"
    ]
    assert str(failure.value) == f"the call {call_name} failed twice: {cause}"
    assert len(browsers) == 2
    time.sleep(1)
    assert all(browser.subprocess.poll() is not None for browser in browsers)
    assert export_call("cases", [], global_name=TEST_GLOBAL)


def test_cases(page_url: str) -> None:
    """
    Each reference case passes the test page's ``check``.
    """
    start_export_driver(page_url=page_url)
    cases = export_call("cases", [], global_name=TEST_GLOBAL)
    assert [case["name"] for case in cases] == [
        "compile",
        "render_graph_png",
        "render_graph_svg",
        "render_graph_pdf",
        "render_heatmap_png",
        "place_heatmap",
        "render_figure_png",
        "invalid_graph",
        "missing_font",
        "validate",
        "validate_invalid",
    ]
    for case in cases:
        assert export_call("check", [case["name"], _case_reply(case)], global_name=TEST_GLOBAL) == []


def test_recovery_hang(page_url: str) -> None:
    """
    A call which never beats is made again in a new Chrome, once.
    """
    start_export_driver(page_url=page_url)
    _check_recovery("hang", "no beat for 3.0 s")


def test_recovery_draw_past_limit(page_url: str) -> None:
    """
    A draw which takes longer than its entries allow is made again in a new Chrome, once.
    """
    start_export_driver(page_url=page_url)
    _check_recovery("draw_past_limit", "no beat for 3.0 s")


def test_recovery_crash(page_url: str) -> None:
    """
    A call whose tab crashes is made again in a new Chrome, once.
    """
    start_export_driver(page_url=page_url)
    _check_recovery("slow", "the tab crashed", is_crashing=True)


def test_errors_page(page_url: str) -> None:
    """
    An ``internal`` error of the page raises a ``RuntimeError`` with its message.
    """
    start_export_driver(page_url=page_url)
    with pytest.raises(RuntimeError, match="^oops$"):
        export_call("eval", ["({error: {kind: 'internal', message: 'oops'}})"], global_name="window")  # NOT F-STRING


def test_errors_script(page_url: str) -> None:
    """
    A JavaScript exception raises a ``RuntimeError`` with its description.
    """
    start_export_driver(page_url=page_url)
    with pytest.raises(RuntimeError, match="no_such_call is not a function"):
        export_call("no_such_call", [], global_name=TEST_GLOBAL)


def test_errors_devtools(page_url: str) -> None:
    """
    A failed DevTools command raises a ``RuntimeError`` naming it.
    """
    start_export_driver(page_url=page_url)
    driver = export_driver._DRIVER  # pylint: disable=protected-access
    assert driver.chrome is not None
    with pytest.raises(RuntimeError, match="^the DevTools command No.such_command failed: "):
        driver.run(export_driver._send_command(driver.chrome, "No.such_command"))  # pylint: disable=protected-access


def test_start_no_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A ``SOMEGRAPHS_CHROME`` which isn't a file is an error.
    """
    chrome_path = str(tmp_path / "no_such_chrome")
    monkeypatch.setenv("SOMEGRAPHS_CHROME", chrome_path)
    with pytest.raises(RuntimeError, match=f"^SOMEGRAPHS_CHROME isn't the path of a file: {chrome_path}$"):
        start_export_driver()


@pytest.mark.parametrize("library_path", [None, "/no/such/directory"])
def test_start_exits(library_path: str | None, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A Chrome which exits as it starts is an error, which names it.
    """
    chrome_path = shutil.which("false")
    assert chrome_path is not None
    monkeypatch.setenv("SOMEGRAPHS_CHROME", chrome_path)
    if library_path is None:
        monkeypatch.delenv("SOMEGRAPHS_CHROME_LIBRARY_PATH", raising=False)
    else:
        monkeypatch.setenv("SOMEGRAPHS_CHROME_LIBRARY_PATH", library_path)
    with pytest.raises(RuntimeError, match=f"^Chrome exited as it started: {chrome_path}\n"):
        start_export_driver()


def test_start_missing_libraries() -> None:
    """
    The error of a Chrome which lacks system libraries names them, with the ways to fix it.
    """
    ldd_output = (
        "\tlinux-vdso.so.1 (0x00007ffd)\n"
        "\tlibgbm.so.1 => not found\n"
        "\tlibdrm.so.2 => /lib64/libdrm.so.2 (0x00007f00)\n"
        "\tlibatspi.so.0 => not found\n"
    )
    missing_libraries = export_driver._ldd_missing_libraries(ldd_output)  # pylint: disable=protected-access
    assert missing_libraries == ["libgbm.so.1", "libatspi.so.0"]
    assert export_driver._start_failure_text("/chrome", missing_libraries, "") == (  # pylint: disable=protected-access
        "SomeGraphs can't start Chrome for static exports (PNG, SVG and PDF), "
        "since these system libraries are missing:\n"
        "    libgbm.so.1, libatspi.so.0\n"
        "Chrome: /chrome\n"
        "Either install them (find their packages with `dnf provides '*/libgbm.so.1'` on RHEL, "  # NOT BACKTICKS
        "or `apt-file search libgbm.so.1` on Debian),\n"  # NOT BACKTICKS
        "or set SOMEGRAPHS_CHROME_LIBRARY_PATH to a list of directories (dir1:dir2:...) which hold them.\n"
        "To run another Chrome, set SOMEGRAPHS_CHROME to its path."
    )


def test_missing_feature(page_url: str) -> None:
    """
    A browser which lacks a feature of the page is an error, which names its version and the feature.
    """
    expected_message = r"^the browser \(\d+(\.\d+)+\) .*a feature which the test page fakes as missing"
    with pytest.raises(RuntimeError, match=expected_message):
        start_export_driver(page_url=f"{page_url}&missing_feature")
