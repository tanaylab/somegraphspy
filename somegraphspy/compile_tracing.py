"""
Record what Julia compiles while our public functions run (for internal use).

Set ``METACELLS_TRACE_COMPILE`` to a base name ``P`` before importing any of our packages to enable this (``1`` means
``metacells_compiles`` in the working directory). Its parent directories are made as needed. Each process then writes
files named after ``P`` and its process id. ``P.<pid>.jl`` is Julia's own compile trace. ``P.<pid>.jsonl`` holds one
JSON line per outermost call of a public function which compiled something. Each line says which function was called,
with what kind of arguments, from where, and what Julia compiled for it. Calls which compiled nothing are not written.
What happens at a call which compiled is up to the compile handler (see ``dafpy.compile_handler``): by default, a
warning. ``P.<pid>.txt`` is the report of our Julia packages, which ``TanayLabUtilities`` writes when Julia exits.

When the process exits, ``P.<pid>.py.txt`` gets the report of its records, even when nothing compiled. It lists what the
precompiled workloads of our Python packages, in their ``workloads.py``, do not cover yet. Its last line names the
report of our Julia packages. ``dafpy.compile_report()`` prints the report of this process so far.
``python -m dafpy.compile_tracing P.<pid>.jsonl`` prints the report of a process
(``python -m somegraphspy.compile_tracing`` where only ``somegraphspy`` is installed).

``dafpy`` and ``somegraphspy`` each hold an identical copy of this module, since neither depends on the other. The state
both copies use is shared, in the one namespace Python holds for what our sibling packages share (``SHARED``).
"""

import atexit
import builtins
import functools
import importlib.metadata
import inspect
import json
import os
import platform
import re
import sys
import threading
import types
import warnings
from collections import defaultdict
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Tuple

__all__ = ["configure_julia", "wrap_package", "report", "set_handler"]

#: The environment variable which enables this, giving the base name of the files to write.
SWITCH = "METACELLS_TRACE_COMPILE"

# The value of the ``SWITCH`` which means the base name ``DEFAULT_BASE_NAME`` in the working directory.
ENABLED = "1"

# The base name used when the ``SWITCH`` is ``ENABLED``.
DEFAULT_BASE_NAME = "metacells_compiles"

# What our sibling packages share: Python holds ``builtins`` once, so every copy of this line finds the same namespace.
SHARED = builtins.__dict__.setdefault("_metacells_shared", types.SimpleNamespace())

# The state of compile tracing, which both copies of this module share. It holds 3 things:
# - ``thread``: whether a call of a wrapped function is in progress in each thread. So only the outermost call is
#   recorded, through whichever copy wrapped it.
# - ``compile_seconds``: the Julia function which returns the total compile time so far. It's created when the first
#   package is wrapped.
# - ``handler``: the name of the compile handler.
if not hasattr(SHARED, "compile_tracing"):
    SHARED.compile_tracing = types.SimpleNamespace(
        thread=threading.local(), compile_seconds=None, handler="WarnHandler"
    )
STATE = SHARED.compile_tracing

# The names of the compile handlers (as ``dafpy.AbnormalHandler`` names them).
HANDLERS = ("IgnoreHandler", "WarnHandler", "ErrorHandler")

# Our packages. A call site is the first frame of the stack which is outside all of them.
OUR_PACKAGES = ("dafpy", "somegraphspy", "metacellspy", "metacellsgraphspy", "metacellswidgets")

# The methods of a class which are wrapped beside its public ones, since some of our API goes through them (e.g.,
# ``daf["@ cell : age"]``, or constructing a wrapper of a Julia value).
WRAPPED_DUNDERS = ("__init__", "__getitem__", "__setitem__", "__contains__", "__call__")

# The public functions which are not wrapped, since they are about compile tracing itself.
UNWRAPPED = ("compile_handler", "compile_report")

# A call which compiled for less than this, and wrote no trace lines, is taken to have compiled nothing.
MIN_COMPILE_SECONDS = 0.001

# A line of Julia's compile trace, when it is written with its timing.
TRACE_LINE = re.compile(r"^#=\s*([0-9.]+) ms =# (precompile\(.*\))( # recompile)?$")


def trace_base_name() -> str | None:
    """
    The base name of the files to write, if tracing is enabled (for internal use).
    """
    base_name = os.environ.get(SWITCH) or None
    if base_name == ENABLED:
        base_name = os.path.abspath(DEFAULT_BASE_NAME)
    return base_name


def set_handler(handler: str) -> str:
    """
    Set the compile handler by its name (one of ``HANDLERS``), and return the previous one (for internal use).
    """
    if handler not in HANDLERS:
        raise ValueError(f"invalid compile handler: {handler}")
    previous = STATE.handler
    STATE.handler = handler
    return previous


def trace_path(base_name: str) -> str:
    """
    The path of Julia's compile trace of this process (for internal use).
    """
    return f"{base_name}.{os.getpid()}.jl"


def records_path(base_name: str) -> str:
    """
    The path of the records of this process (for internal use).
    """
    return f"{base_name}.{os.getpid()}.jsonl"


def report_path(base_name: str) -> str:
    """
    The path of the report of this process, which is written when it exits (for internal use).
    """
    return f"{base_name}.{os.getpid()}.py.txt"


def write_report(base_name: str) -> None:
    """
    Write the report of this process (for internal use). This runs when the process exits.
    """
    with open(report_path(base_name), "w", encoding="utf8") as file:
        file.write(report(records_path(base_name)) + "\n")


def configure_julia() -> None:
    """
    If tracing is enabled, make Julia write its compile trace (for internal use).

    This must be called before ``juliacall`` is imported, since that is when it reads how to start Julia.
    """
    base_name = trace_base_name()
    if base_name is None:
        return

    if "juliacall" in sys.modules:
        if os.environ.get("PYTHON_JULIACALL_TRACE_COMPILE") != trace_path(base_name):
            warnings.warn(
                f"{SWITCH} is set, but Julia was started before any of our packages was imported, so nothing is traced"
            )
        return

    # The working directory may change later, so the switch keeps the path it means now.
    base_name = os.path.abspath(base_name)
    os.environ[SWITCH] = base_name
    os.makedirs(os.path.dirname(base_name), exist_ok=True)
    os.environ["PYTHON_JULIACALL_TRACE_COMPILE"] = trace_path(base_name)
    # The records hold the milliseconds of each method, and TanayLabUtilities writes its report only for a trace with
    # timing.
    os.environ["PYTHON_JULIACALL_TRACE_COMPILE_TIMING"] = "yes"


def is_tracing() -> bool:
    """
    Whether Julia writes the compile trace this records from (for internal use).
    """
    base_name = trace_base_name()
    return base_name is not None and os.environ.get("PYTHON_JULIACALL_TRACE_COMPILE") == trace_path(base_name)


def wrap_package(package_name: str) -> None:
    """
    If tracing is enabled, wrap the public functions of a package so each records what Julia compiles while it runs
    (for internal use).

    This wraps the functions each module of the package lists in its ``__all__``, and the public methods of the classes
    it lists there. A wrapped function replaces the original everywhere in the package that names it.
    """
    if not is_tracing():
        return

    if STATE.compile_seconds is None:
        from juliacall import Main  # type: ignore # pylint: disable=import-outside-toplevel

        Main.seval("Base.cumulative_compile_timing(true)")
        STATE.compile_seconds = Main.seval("() -> sum(Base.cumulative_compile_time_ns()) / 1e9")
        STATE.compile_seconds()
        base_name = trace_base_name()
        assert base_name is not None
        atexit.register(write_report, base_name)

    modules = [
        module
        for name, module in list(sys.modules.items())
        if (name == package_name or name.startswith(package_name + ".")) and name != __name__
    ]

    wrapper_of_function: Dict[int, Callable] = {}
    for module in modules:
        for name in getattr(module, "__all__", []):
            value = getattr(module, name, None)
            if inspect.isfunction(value) and name not in UNWRAPPED and id(value) not in wrapper_of_function:
                wrapper_of_function[id(value)] = wrapped(value)
            elif inspect.isclass(value) and value.__module__.startswith(package_name):
                wrap_class(value)

    for module in modules:
        for name, value in list(vars(module).items()):
            wrapper = wrapper_of_function.get(id(value))
            if wrapper is not None:
                setattr(module, name, wrapper)


def wrap_class(cls: type) -> None:
    """
    Wrap the public methods and properties of a class in place (for internal use).
    """
    for name, value in list(vars(cls).items()):
        if name.startswith("_") and name not in WRAPPED_DUNDERS:
            continue
        if isinstance(value, staticmethod):
            setattr(cls, name, staticmethod(wrapped(value.__func__)))
        elif isinstance(value, classmethod):
            setattr(cls, name, classmethod(wrapped(value.__func__)))
        elif isinstance(value, property):
            # Some of our API is properties (e.g., a graph's ``svg``), so their getters are wrapped too.
            if value.fget is not None and not getattr(value.fget, "__wrapped_for_tracing__", False):
                setattr(cls, name, property(wrapped(value.fget), value.fset, value.fdel, value.__doc__))
        elif inspect.isfunction(value) and not getattr(value, "__wrapped_for_tracing__", False):
            setattr(cls, name, wrapped(value))


def wrapped(function: Callable) -> Callable:
    """
    A wrapper of a function which records what Julia compiles while it runs, if it is the outermost wrapped call
    (for internal use).
    """

    @functools.wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if getattr(STATE.thread, "is_in_call", False):
            return function(*args, **kwargs)

        base_name = trace_base_name()
        assert base_name is not None
        STATE.thread.is_in_call = True
        offset = trace_size(base_name)
        compile_seconds = STATE.compile_seconds()
        try:
            result = function(*args, **kwargs)
        except BaseException:
            # The call's own exception is what matters, so what it compiled is only recorded.
            STATE.thread.is_in_call = False
            record(
                base_name,
                function,
                args=args,
                kwargs=kwargs,
                offset=offset,
                compile_seconds=float(STATE.compile_seconds() - compile_seconds),
            )
            raise
        STATE.thread.is_in_call = False
        entry = record(
            base_name,
            function,
            args=args,
            kwargs=kwargs,
            offset=offset,
            compile_seconds=float(STATE.compile_seconds() - compile_seconds),
        )
        if entry is not None:
            handle_compile(entry)
        return result

    setattr(wrapper, "__wrapped_for_tracing__", True)
    return wrapper


def handle_compile(entry: Dict[str, Any]) -> None:
    """
    Act on a call which compiled, as the compile handler says: nothing, a warning, or an error (for internal use).
    """
    if STATE.handler == "IgnoreHandler":
        return
    message = (
        f"{entry['callable']} compiled Julia code for {entry['compile_seconds']:.2f} s "
        "(see dafpy.compile_report(), or the report written when this process exits)"
    )
    if STATE.handler == "WarnHandler":
        warnings.warn(message, stacklevel=3)
        return
    assert STATE.handler == "ErrorHandler"
    raise RuntimeError(message)


def trace_size(base_name: str) -> int:
    """
    The size of Julia's compile trace so far (for internal use).
    """
    path = trace_path(base_name)
    return os.path.getsize(path) if os.path.exists(path) else 0


def record(
    base_name: str,
    function: Callable,
    *,
    args: Tuple[Any, ...],
    kwargs: Dict[str, Any],
    offset: int,
    compile_seconds: float,
) -> Dict[str, Any] | None:
    """
    Write the record of a call, if it compiled anything, and return it (for internal use).
    """
    path = trace_path(base_name)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf8") as file:
        file.seek(offset)
        trace = file.read()

    compiled = []
    for line in trace.splitlines():
        match = TRACE_LINE.match(line)
        if match is not None:
            compiled.append(
                {
                    "milliseconds": float(match.group(1)),
                    "statement": match.group(2),
                    "is_recompile": match.group(3) is not None,
                }
            )
    if not compiled and compile_seconds < MIN_COMPILE_SECONDS:
        return None

    entry = {
        "callable": f"{function.__module__}.{function.__qualname__}",
        "arguments": arguments_summary(function, args, kwargs),
        "call_site": call_site(),
        "compile_seconds": round(compile_seconds, 4),
        "compiled": compiled,
    }
    with open(records_path(base_name), "a", encoding="utf8") as file:
        file.write(json.dumps(entry) + "\n")
    return entry


def arguments_summary(function: Callable, args: Tuple[Any, ...], kwargs: Dict[str, Any]) -> Dict[str, str]:
    """
    A short description of the kind of each argument of a call (for internal use).
    """
    try:
        bound = inspect.signature(function).bind_partial(*args, **kwargs)
    except (TypeError, ValueError):
        return {"*args": ", ".join(value_summary(value) for value in args)}
    return {name: value_summary(value) for name, value in bound.arguments.items()}


def value_summary(value: Any) -> str:
    """
    A short description of the kind of a value, which says what Julia compiles for (for internal use).
    """
    type_name = type(value).__name__
    if hasattr(value, "jl_obj"):
        from juliacall import Main  # type: ignore # pylint: disable=import-outside-toplevel

        return f"{type_name}({Main.nameof(Main.typeof(value.jl_obj))})"
    if hasattr(value, "dtypes") and hasattr(value, "shape") and not hasattr(value, "dtype"):
        return f"{type_name}[{value.shape}]"
    if hasattr(value, "dtype") and hasattr(value, "shape"):
        return f"{type_name}[{value.dtype}, {value.shape}]"
    if isinstance(value, (list, tuple, set)):
        element_types = sorted({type(element).__name__ for element in value})
        return f"{type_name}[{', '.join(element_types)}, {len(value)}]"
    if isinstance(value, dict):
        return f"dict[{len(value)}]"
    return type_name


def call_site() -> str:
    """
    The file and line of the first frame of the stack which is outside our packages (for internal use).
    """
    our_directories = [
        os.path.dirname(module.__file__)
        for name in OUR_PACKAGES
        if (module := sys.modules.get(name)) is not None and module.__file__ is not None
    ]
    frame = sys._getframe(1)  # pylint: disable=protected-access
    while frame is not None:
        filename = frame.f_code.co_filename
        if not any(filename.startswith(directory) for directory in our_directories):
            return f"{filename}:{frame.f_lineno}"
        frame = frame.f_back  # type: ignore
    return "?"


def report(path: str) -> str:
    """
    Summarize the records of one process (``<base name>.<pid>.jsonl``), per called function, most compile time first
    (for internal use).
    """
    calls: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    if os.path.exists(path):
        with open(path, encoding="utf8") as file:
            for line in file:
                entry = json.loads(line)
                calls[entry["callable"]].append(entry)

    lines = versions_report() + [""]
    if calls:
        lines.append("What compiled in each call of our Python packages (for their workloads.py):")
        for callable_name, entries in sorted(calls.items(), key=lambda item: -total_compile_seconds(item[1])):
            lines += callable_report(callable_name, entries)
    else:
        lines.append("Nothing compiled.")
    julia_report_path = path.removesuffix(".jsonl") + ".txt"
    lines += ["", f"The report of our Julia packages, written when Julia exits: {julia_report_path}"]
    return "\n".join(lines)


def versions_report() -> List[str]:
    """
    The lines of the report saying the versions of Python, Julia and our packages (for internal use).
    """
    julia_version = "(not started)"
    if "juliacall" in sys.modules:
        from juliacall import Main  # type: ignore # pylint: disable=import-outside-toplevel

        julia_version = str(Main.string(Main.VERSION))
    lines = [f"Python: {platform.python_version()}", f"Julia: {julia_version}"]
    for package in OUR_PACKAGES:
        try:
            lines.append(f"{package}: {importlib.metadata.version(package)}")
        except importlib.metadata.PackageNotFoundError:
            pass
    return lines


def total_compile_seconds(entries: List[Dict[str, Any]]) -> float:
    """
    The total compile time of some records (for internal use).
    """
    return sum(entry["compile_seconds"] for entry in entries)


def callable_report(callable_name: str, entries: List[Dict[str, Any]]) -> List[str]:
    """
    The lines of the report about the records of one called function (for internal use).
    """
    lines = [f"{callable_name}: {len(entries)} calls compiled {total_compile_seconds(entries):.2f} s"]
    for arguments in sorted({json.dumps(entry["arguments"], sort_keys=True) for entry in entries}):
        lines.append(f"    arguments: {arguments}")
    for site in sorted({entry["call_site"] for entry in entries}):
        lines.append(f"    called from: {site}")
    milliseconds_of_statement: Dict[str, float] = defaultdict(float)
    recompiled_statements = set()
    for entry in entries:
        for compiled in entry["compiled"]:
            milliseconds_of_statement[compiled["statement"]] += compiled["milliseconds"]
            if compiled["is_recompile"]:
                recompiled_statements.add(compiled["statement"])
    for statement, milliseconds in sorted(milliseconds_of_statement.items(), key=lambda item: -item[1]):
        # A recompile was cached, but a package this session loaded made it invalid. So it needs a workload of a package
        # built with that package loaded too, rather than one more call where it was cached.
        recompile = " # recompile" if statement in recompiled_statements else ""
        lines.append(f"    {milliseconds:8.1f} ms {statement}{recompile}")
    return lines


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(f"Usage: python -m {__package__}.compile_tracing <base name>.<pid>.jsonl")
    print(report(sys.argv[1]))
