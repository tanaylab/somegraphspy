"""
Draw static images (PNG, SVG and PDF) through the export page of SomeGraphs.js, in a headless Chrome (see "Static
exports" in its usage page). ``somegraphspy`` doesn't re-export these functions.

The driver starts Chrome on the first call, and keeps one Chrome, with one tab of the export page, until Python exits.
It drives Chrome through ``choreographer``, which runs the Chrome that ``choreo_get_chrome`` downloaded, or else the
system's Chrome. Two environment variables change the Chrome:

* ``SOMEGRAPHS_CHROME`` is the path of another Chrome to run.
* ``SOMEGRAPHS_CHROME_LIBRARY_PATH`` is a list of directories (``dir1:dir2:...``) holding system libraries which Chrome
  needs and the machine lacks (e.g. ``libgbm.so.1``). Chrome's ``LD_LIBRARY_PATH`` starts with it.

A call waits for its reply. This works in code which runs inside an asyncio loop (e.g. a notebook cell), since
``choreographer`` runs in a thread of its own, with a loop of its own.
"""

import asyncio
import atexit
import json
import logging
import os
import shutil
import subprocess
import threading
import time
import warnings
from pathlib import Path
from types import TracebackType
from typing import Any
from typing import Coroutine
from typing import MutableMapping
from typing import Sequence
from typing import TypeVar

import choreographer
from choreographer.browsers import BrowserFailedError
from choreographer.browsers import Chromium
from choreographer.protocol import BrowserResponse

__all__ = ["export_call", "start_export_driver", "stop_export_driver"]

# The directory of the export page, of SomeGraphs.js's 3 scripts which it loads (the PDF code among them), and of
# plotly.js.
EXPORT_FILES_DIRECTORY = Path(__file__).parent / "vendored"

# The page's global of the export calls.
EXPORT_GLOBAL = "SomeGraphsExport"

# The longest silence of a call, with no beat, in seconds.
SILENCE_SECONDS = 3.0

# The longer silence after a draw's beat, in seconds per data entry of the draw, until ``set_figure_defaults`` sets it
# (see ``default_draw_seconds_per_entry``).
DRAW_SECONDS_PER_ENTRY = 2.0 / 10**4

# The longer silence after a draw's beat, as ``set_figure_defaults`` set it.
_DRAW_SECONDS_PER_ENTRY = DRAW_SECONDS_PER_ENTRY


def default_draw_seconds_per_entry() -> float:
    """
    How long drawing a graph may take, in seconds per data entry, when rendering it (see ``Graph.render``). Drawing a
    graph may take this long for each of its data entries, on top of the 3 seconds any step of rendering may take. A
    longer draw fails the rendering. It is set by ``set_figure_defaults``. Until set, it is ``0.0002``.
    """
    return _DRAW_SECONDS_PER_ENTRY


def _set_draw_seconds_per_entry(draw_seconds_per_entry: Any) -> None:
    # Set the ``draw_seconds_per_entry`` (see ``default_draw_seconds_per_entry``), if it is a number which is at least
    # 0, else raise a ``ValueError``.
    global _DRAW_SECONDS_PER_ENTRY  # pylint: disable=global-statement
    if (
        isinstance(draw_seconds_per_entry, bool)
        or not isinstance(draw_seconds_per_entry, (int, float))
        or not draw_seconds_per_entry >= 0
    ):
        raise ValueError(f"invalid draw_seconds_per_entry: {draw_seconds_per_entry!r}\nis not at least 0")
    _DRAW_SECONDS_PER_ENTRY = float(draw_seconds_per_entry)


# How long the page may take to define its calls, in seconds.
PAGE_READY_SECONDS = 10.0

# How often a command checks for its reply, a failure or a silence, in seconds.
POLL_SECONDS = 0.01

# How long Chrome may take to close, in seconds, before it is killed.
CLOSE_SECONDS = 5.0

T = TypeVar("T")


class _ChromeFailure(Exception):
    # A failure of a call which the driver recovers from: the tab crashed, Chrome exited, or the page was silent too
    # long.
    pass


class _Chrome:
    # A Chrome with one tab of the page, and the state of the page's beats. Only the thread of the driver's loop uses
    # it.

    def __init__(self, browser: choreographer.Browser, tab: choreographer.Tab) -> None:
        self.browser = browser
        self.tab = tab
        self.last_beat_time = time.monotonic()
        self.silence_seconds = SILENCE_SECONDS
        self.failure: str | None = None


class _Driver:
    # The state of the driver. The ``lock`` makes one call at a time. The ``loop`` runs ``choreographer`` in a thread of
    # its own.

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.loop: asyncio.AbstractEventLoop | None = None
        self.chrome: _Chrome | None = None
        self.page_url: str | None = None

    def run(self, coroutine: Coroutine[Any, Any, T]) -> T:
        """
        Run the ``coroutine`` in the driver's loop, and wait for its result.
        """
        if self.loop is None:
            self.loop = asyncio.new_event_loop()
            threading.Thread(target=self.loop.run_forever, name="somegraphspy export driver", daemon=True).start()
        future = asyncio.run_coroutine_threadsafe(coroutine, self.loop)
        try:
            return future.result()
        except BaseException:
            future.cancel()
            raise


_DRIVER = _Driver()


def start_export_driver(*, page_url: str | None = None) -> None:
    """
    Start the driver's Chrome again, showing the page at the ``page_url`` (by default, the export page). The later calls
    are of this page. A call starts Chrome when it doesn't run, so this is needed only for another page (e.g. the test
    page of the reference test).
    """
    with _DRIVER.lock:
        _stop_chrome()
        _DRIVER.page_url = page_url
        _DRIVER.chrome = _DRIVER.run(_started_chrome(page_url))


def stop_export_driver() -> None:
    """
    Stop the driver's Chrome, if it runs. The next call starts it again.
    """
    with _DRIVER.lock:
        _stop_chrome()


def export_call(call_name: str, call_arguments: Sequence[Any], *, global_name: str = EXPORT_GLOBAL) -> Any:
    """
    Make a call of the page, and return its reply (a parsed JSON value). The ``call_arguments`` are JSON values.

    An error of the page of the kind ``invalid_graph`` raises a ``ValueError``, and of the kind ``font_load`` an
    ``OSError``. Any other error raises a ``RuntimeError``. If the tab crashes, Chrome exits, or the page is silent for
    too long, the driver warns, starts a new Chrome, and makes the call again, once.
    """
    with _DRIVER.lock:
        try:
            return _DRIVER.run(_call_in_chrome(call_name, call_arguments, global_name))
        except _ChromeFailure as failure:
            warnings.warn(f"the call {call_name} failed ({failure}), so it is made again in a new Chrome", stacklevel=2)
            _stop_chrome()
            try:
                return _DRIVER.run(_call_in_chrome(call_name, call_arguments, global_name))
            except _ChromeFailure as second_failure:
                _stop_chrome()
                raise RuntimeError(f"the call {call_name} failed twice: {second_failure}") from second_failure


async def _call_in_chrome(call_name: str, call_arguments: Sequence[Any], global_name: str) -> Any:
    if _DRIVER.chrome is None:
        _DRIVER.chrome = await _started_chrome(_DRIVER.page_url)
    expression = f"{global_name}.{call_name}(...{json.dumps(list(call_arguments))})"
    reply = await _evaluated(_DRIVER.chrome, expression)
    if isinstance(reply, dict) and "error" in reply:
        raise _page_exception(reply["error"]["kind"], reply["error"]["message"])
    return reply


def _page_exception(kind: str, message: str) -> Exception:
    if kind == "invalid_graph":
        return ValueError(message)
    if kind == "font_load":
        return OSError(message)
    return RuntimeError(message)


async def _evaluated(chrome: _Chrome, expression: str, *, silence_seconds: float = SILENCE_SECONDS) -> Any:
    # The value of an ``expression`` in the page, awaited if it is a promise, with no beat for at most
    # ``silence_seconds``.
    chrome.last_beat_time = time.monotonic()
    chrome.silence_seconds = silence_seconds
    parameters = {"expression": expression, "awaitPromise": True, "returnByValue": True}
    result = await _send_command(chrome, "Runtime.evaluate", parameters)
    exception = result.get("exceptionDetails")
    if exception is not None:
        raise RuntimeError(exception.get("exception", {}).get("description", exception["text"]))
    return result["result"].get("value")


async def _started_chrome(page_url: str | None) -> _Chrome:
    # Start Chrome, and open a tab of the page (by default, the export page).
    chrome_path = _chrome_executable()
    browser = choreographer.Browser(chrome_path, browser_cls=_LibraryChromium, headless=True)
    with _ChromeLog() as chrome_log:
        try:
            await browser.open()
        except BrowserFailedError as error:
            raise RuntimeError(_start_failure_message(chrome_path, chrome_log.text())) from error
    try:
        tab = browser.get_tab()
        if tab is None:
            tab = await browser.create_tab("about:blank")
        chrome = _Chrome(browser, tab)

        async def heard_message(message: BrowserResponse) -> None:
            if message["method"] == "Inspector.targetCrashed":
                chrome.failure = "the tab crashed"
            elif message["params"]["name"] == "somegraphs_beat":
                _heard_beat(chrome, message["params"]["payload"])

        tab.subscribe("Runtime.bindingCalled", heard_message)
        tab.subscribe("Inspector.targetCrashed", heard_message)
        await _open_page(chrome, page_url or (EXPORT_FILES_DIRECTORY / "somegraphs.export.html").as_uri())
    except BaseException:
        await _close_chrome(browser)
        raise
    return chrome


def _chrome_executable() -> str | None:
    path = os.environ.get("SOMEGRAPHS_CHROME", "")
    if not path:
        return Chromium.find_browser(skip_local=False)
    if not os.path.isfile(path):
        raise RuntimeError(f"SOMEGRAPHS_CHROME isn't the path of a file: {path}")
    return path


def _chrome_library_path() -> str | None:
    extra_path = os.environ.get("SOMEGRAPHS_CHROME_LIBRARY_PATH", "")
    if not extra_path:
        return None
    path = os.environ.get("LD_LIBRARY_PATH", "")
    return f"{extra_path}:{path}" if path else extra_path


class _LibraryChromium(Chromium):
    # ``choreographer``'s Chromium, whose ``LD_LIBRARY_PATH`` starts with ``SOMEGRAPHS_CHROME_LIBRARY_PATH``.

    def get_env(self) -> MutableMapping[str, str]:
        environment = super().get_env()
        library_path = _chrome_library_path()
        if library_path is not None:
            environment["LD_LIBRARY_PATH"] = library_path
        return environment


class _ChromeLog(logging.Handler):
    # Collects what Chrome writes to its standard error while it starts. ``choreographer`` logs it at the debug level,
    # as ``browser_proc``.

    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.lines: list[str] = []
        self.logger = logging.getLogger("browser_proc")
        self.logger_level = self.logger.level
        self.logger_propagate = self.logger.propagate

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())

    def text(self) -> str:
        """
        The collected lines, as one text.
        """
        return "\n".join(self.lines)

    def __enter__(self) -> "_ChromeLog":
        self.logger.setLevel(logging.DEBUG)
        self.logger.propagate = False
        self.logger.addHandler(self)
        return self

    def __exit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.logger.removeHandler(self)
        self.logger.setLevel(self.logger_level)
        self.logger.propagate = self.logger_propagate


def _start_failure_message(chrome_path: str | None, log_text: str) -> str:
    # Why Chrome exited before it opened the page. The loader names only the first library which Chrome lacks, so
    # ``ldd`` lists them all.
    ldd_output = ""
    if chrome_path is not None and shutil.which("ldd") is not None:
        environment = os.environ.copy()
        library_path = _chrome_library_path()
        if library_path is not None:
            environment["LD_LIBRARY_PATH"] = library_path
        ldd_output = subprocess.run(
            ["ldd", chrome_path], env=environment, capture_output=True, text=True, check=False
        ).stdout
    return _start_failure_text(chrome_path, _ldd_missing_libraries(ldd_output), log_text)


def _ldd_missing_libraries(ldd_output: str) -> list[str]:
    # The libraries which an ``ldd_output`` says are not found.
    return [line.split("=>")[0].strip() for line in ldd_output.split("\n") if "not found" in line]


def _start_failure_text(chrome_path: str | None, missing_libraries: list[str], log_text: str) -> str:
    # Why Chrome exited before it opened the page: the ``missing_libraries``, or else Chrome's own ``log_text``.
    if not missing_libraries:
        return f"Chrome exited as it started: {chrome_path}\n{log_text}"
    first_library = missing_libraries[0]
    return (
        "SomeGraphs can't start Chrome for static exports (PNG, SVG and PDF), "
        "since these system libraries are missing:\n"
        f"    {', '.join(missing_libraries)}\n"
        f"Chrome: {chrome_path}\n"
        f"Either install them (find their packages with `dnf provides '*/{first_library}'` on RHEL, "  # NOT BACKTICKS
        f"or `apt-file search {first_library}` on Debian),\n"  # NOT BACKTICKS
        "or set SOMEGRAPHS_CHROME_LIBRARY_PATH to a list of directories (dir1:dir2:...) which hold them.\n"
        "To run another Chrome, set SOMEGRAPHS_CHROME to its path."
    )


async def _open_page(chrome: _Chrome, page_url: str) -> None:
    # Open the page at the ``page_url``, with the beats' function defined before the page loads, and check the browser's
    # features.
    chrome.last_beat_time = time.monotonic()
    chrome.silence_seconds = PAGE_READY_SECONDS
    await _send_command(chrome, "Inspector.enable")
    await _send_command(chrome, "Runtime.enable")
    await _send_command(chrome, "Runtime.addBinding", {"name": "somegraphs_beat"})
    await _send_command(chrome, "Page.navigate", {"url": page_url})
    ready_time = time.monotonic() + PAGE_READY_SECONDS
    while await _evaluated(chrome, f"typeof {EXPORT_GLOBAL}", silence_seconds=PAGE_READY_SECONDS) != "object":
        if time.monotonic() > ready_time:
            raise RuntimeError(f"the export page didn't load: {page_url}")
        await asyncio.sleep(0.1)
    missing_features = await _evaluated(chrome, "somegraphs_missing_features")
    if missing_features:
        product = (await _send_command(chrome, "Browser.getVersion", is_in_page=False))["product"]
        version = product.split("/")[-1]
        raise RuntimeError(
            f"the browser ({version}) lacks features which the export page needs: {', '.join(missing_features)}"
        )


def _heard_beat(chrome: _Chrome, payload: str) -> None:
    # A beat starts the silence again. A draw's beat allows a longer silence, by the draw's entries.
    chrome.last_beat_time = time.monotonic()
    try:
        beat = json.loads(payload)
    except json.JSONDecodeError:
        beat = None
    if not isinstance(beat, dict):
        chrome.failure = f"a beat which isn't JSON: {payload}"
    elif beat.get("kind") == "draw":
        chrome.silence_seconds = SILENCE_SECONDS + _DRAW_SECONDS_PER_ENTRY * beat["n_entries"]
    else:
        chrome.silence_seconds = SILENCE_SECONDS


async def _send_command(
    chrome: _Chrome,
    method: str,
    parameters: dict[str, Any] | None = None,
    *,
    is_in_page: bool = True,
) -> Any:
    # Send a command to Chrome (to the tab, if ``is_in_page``), and return its result. Raise a ``_ChromeFailure`` if the
    # tab crashes, Chrome exits, or the page is silent for too long.
    target = chrome.tab if is_in_page else chrome.browser
    task = asyncio.ensure_future(target.send_command(method, params=parameters))
    while not task.done():
        if chrome.failure is None and chrome.browser.subprocess.poll() is not None:
            chrome.failure = "Chrome exited"
        if chrome.failure is not None:
            task.cancel()
            raise _ChromeFailure(chrome.failure)
        if time.monotonic() - chrome.last_beat_time > chrome.silence_seconds:
            task.cancel()
            raise _ChromeFailure(f"no beat for {chrome.silence_seconds:.1f} s")
        await asyncio.wait({task}, timeout=POLL_SECONDS)
    if chrome.failure is not None:
        raise _ChromeFailure(chrome.failure)
    if (task.cancelled() or task.exception() is not None) and chrome.browser.subprocess.poll() is not None:
        raise _ChromeFailure("Chrome exited")
    reply = task.result()
    if "error" in reply:
        raise RuntimeError(f"the DevTools command {method} failed: {reply['error']['message']}")
    return reply["result"]


def _stop_chrome() -> None:
    chrome = _DRIVER.chrome
    if chrome is not None:
        _DRIVER.chrome = None
        _DRIVER.run(_close_chrome(chrome.browser))


async def _close_chrome(browser: choreographer.Browser) -> None:
    try:
        await asyncio.wait_for(browser.close(), CLOSE_SECONDS)
    except TimeoutError:
        browser.subprocess.kill()


atexit.register(stop_export_driver)
