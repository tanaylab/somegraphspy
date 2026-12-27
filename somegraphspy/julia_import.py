"""
Import the Julia environment.

This imports the ``juliacall`` module to obtain a Julia run-time (as ``jl``), and uses it to import the
``SomeGraphs.jl`` Julia package.

How Julia is run, and which Julia is run, is left to ``juliacall``, and is configured by its own environment variables,
which must be set before importing anything that reaches Julia. This adds one thing to them: ``@default``.

By default ``juliacall`` has ``juliapkg`` install a Julia of its own, and an environment of its own, and populates that
environment with what each installed Python package declares in its ``juliapkg.json``. That is a reasonable default, and
it is not always what you want: if you use Julia yourself, it means a second copy of everything, which you cannot see
from a Julia prompt, and whose versions you do not choose.

``juliacall`` can be pointed at a Julia instead, through ``PYTHON_JULIACALL_EXE`` and ``PYTHON_JULIACALL_PROJECT``, but
it has no way to say "the Julia I already have": the first must be an executable and the second a directory which
exists. Setting either of them to ``@default`` here means exactly that - the ``julia`` in the path, and the environment
that Julia would use by itself, which it is asked for rather than being worked out from the depot and the version.
They are expanded before ``juliacall`` sees them, and are independent, so one may be ``@default`` while the other is
given explicitly.

Setting them is a deliberate act, so nothing is assumed if you do not. In particular ``PYTHON_JULIACALL_THREADS`` and
``PYTHON_JULIACALL_HANDLE_SIGNALS`` are left exactly as you set them: Julia runs on one thread unless you ask for more,
and asking for more without also setting the signal handling to ``yes`` is what makes it crash. ``juliacall`` warns
about that combination itself; this warns, once, about the single thread, which nothing else would tell you about.

Three packages provide this expansion: ``dafpy``, ``somegraphspy``, and ``metacellspy`` (transitively, through
``dafpy``). Importing any of them expands ``@default``, so the order does not matter. If ``juliacall`` is imported
before any of them, it sees ``@default`` itself, and rejects it as a path which does not exist, naming the variable it
could not use. That is why this is a value of a variable ``juliacall`` reads, rather than a variable of our own, which
it would silently ignore.

This code is based on the code from the ``pysr`` Python package, adapted to our needs. TODO: Much of this is replicated
in all our Python packages that invoke Julia.
"""

import builtins
import errno
import os
import shutil
import sys
import tomllib
import warnings
import weakref
from enum import Enum
from types import EllipsisType
from typing import Any
from typing import List
from typing import Mapping
from typing import MutableMapping
from typing import Sequence
from typing import Tuple
from typing import Type

import numpy as np

__all__ = ["jl", "jl_version", "DefaultValue", "DEFAULT", "JlEnum", "JlObject"]

# The value of ``PYTHON_JULIACALL_EXE`` or ``PYTHON_JULIACALL_PROJECT`` asking for the Julia you already have, rather
# than the one ``juliapkg`` would install for itself. Not exported: it has to be in the environment before anything
# which reaches Julia is imported, so by the time it could be read from here it would be too late to use.
_DEFAULT_JULIA = "@default"


def _default_julia_exe() -> str:
    """
    Return the path of the Julia which is in the path (for internal use).

    This is resolved to the real binary, because ``juliacall`` works out where Julia's system image is from the path of
    the executable it is given, and the directory holding ``juliaup``'s shim has no ``lib/julia`` beside it.
    """
    julia_exe = shutil.which("julia")
    if julia_exe is None:
        raise ValueError(f"PYTHON_JULIACALL_EXE={_DEFAULT_JULIA}: there is no julia in the path")
    return os.path.realpath(julia_exe)


def _default_julia_project(julia_exe: str) -> str:
    """
    Return the path of the default environment of some Julia (for internal use).

    Which environment that is depends on the depot, on the version, and on ``JULIA_PROJECT``, which conda sets to an
    environment named after the conda environment. It is therefore asked of that Julia rather than worked out here.
    """
    import subprocess  # pylint: disable=import-outside-toplevel

    try:
        return subprocess.run(
            [julia_exe, "-e", "print(dirname(Base.active_project()))"],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        ).stdout.strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exception:
        raise ValueError(
            f"PYTHON_JULIACALL_PROJECT={_DEFAULT_JULIA}: {julia_exe} did not report its default environment"
        ) from exception


def _blocking_standard_descriptors() -> List[int]:
    """
    Return those of the standard descriptors (input, output and error) which are blocking (for internal use).

    Starting Julia makes them non-blocking, since Julia does its input and output through ``libuv``. A Python write to a
    full pipe then fails with ``BlockingIOError`` instead of waiting. So the descriptors returned here are made blocking
    again once Julia started (see ``_make_blocking``). This applies only to POSIX systems. A closed descriptor is
    skipped.
    """
    if os.name != "posix":
        return []
    import fcntl  # pylint: disable=import-outside-toplevel

    descriptors = []
    for descriptor in (0, 1, 2):
        try:
            if not fcntl.fcntl(descriptor, fcntl.F_GETFL) & os.O_NONBLOCK:
                descriptors.append(descriptor)
        except OSError as error:
            if error.errno != errno.EBADF:
                raise
    return descriptors


def _make_blocking(descriptors: Sequence[int]) -> None:
    """
    Make the ``descriptors`` blocking (for internal use).
    """
    if len(descriptors) > 0:
        import fcntl  # pylint: disable=import-outside-toplevel

        for descriptor in descriptors:
            flags = fcntl.fcntl(descriptor, fcntl.F_GETFL)
            fcntl.fcntl(descriptor, fcntl.F_SETFL, flags & ~os.O_NONBLOCK)


def _real_depot_path(depot_path: str) -> str:
    """
    Return the ``depot_path`` (a value of ``JULIA_DEPOT_PATH``) with each of its directories spelled by its real path,
    and listed once (for internal use).

    Julia lists a depot twice when it reaches it by two spellings. For example, conda's activation names the
    environment's depot through a symbolic link, and Julia adds its own bundled depot, the same directory, by its real
    path. Julia then reads the header of every cache file twice whenever it loads a package. An empty entry (which asks
    for Julia's default depots) is kept, and so is an entry which isn't a directory.
    """
    entries: List[str] = []
    for entry in depot_path.split(os.pathsep):
        if entry != "" and os.path.isdir(entry):
            entry = os.path.realpath(entry)
        if entry == "" or entry not in entries:
            entries.append(entry)
    return os.pathsep.join(entries)


# Spell each depot by its real path (see ``_real_depot_path``). Julia reads the variable once, when it starts, so this
# is done only if ``juliacall`` has not been imported yet. It comes first, so the ``julia`` asked below for its default
# environment sees the same depots as the Julia ``juliacall`` starts.
if "juliacall" not in sys.modules and os.environ.get("JULIA_DEPOT_PATH"):
    os.environ["JULIA_DEPOT_PATH"] = _real_depot_path(os.environ["JULIA_DEPOT_PATH"])

# Expand the ``@default`` we accept in the two variables ``juliacall`` uses to locate Julia. It has no notion of "the
# Julia I already have": ``PYTHON_JULIACALL_EXE`` must be an executable and ``PYTHON_JULIACALL_PROJECT`` a directory
# which exists, and if neither is given then ``juliapkg`` installs a Julia and an environment of its own.
#
# This has to happen before ``juliacall`` is imported, since that is when it reads them. If something else imported it
# first, then it has already rejected ``@default`` as a path which does not exist - which is the point of using a value
# it cannot accept, rather than a variable of our own which it would silently ignore.
_IS_DEFAULT_JULIA = _DEFAULT_JULIA in (
    os.environ.get("PYTHON_JULIACALL_EXE"),
    os.environ.get("PYTHON_JULIACALL_PROJECT"),
)

if os.environ.get("PYTHON_JULIACALL_EXE") == _DEFAULT_JULIA:
    os.environ["PYTHON_JULIACALL_EXE"] = _default_julia_exe()

if os.environ.get("PYTHON_JULIACALL_PROJECT") == _DEFAULT_JULIA:
    os.environ["PYTHON_JULIACALL_PROJECT"] = _default_julia_project(
        os.environ.get("PYTHON_JULIACALL_EXE") or _default_julia_exe()
    )

# How Julia is run is left as you set it. ``juliacall`` warns by itself when signal handling is unset and Julia has more
# than one thread, which is the combination that crashes; there is nobody to warn you that leaving both unset gives you
# a single-threaded Julia, so we do.
#
# Only when ``juliacall`` has not been imported yet, so this is said once even when several of ``dafpy``,
# ``somegraphspy`` and ``metacellspy`` are imported: the first of them ends by importing ``juliacall``, so the rest stay
# quiet. Recording it in the variable instead would not work - ``juliacall`` reads an empty value as an empty value, and
# refuses it.
if "juliacall" not in sys.modules and "PYTHON_JULIACALL_THREADS" not in os.environ:
    warnings.warn(
        "PYTHON_JULIACALL_THREADS is not set, so Julia will use a single thread. Set it to 'auto' to use the whole "
        "machine, and set PYTHON_JULIACALL_HANDLE_SIGNALS to 'yes' along with it, or Julia and Python will fight over "
        "signals and the process will die with a segfault."
    )

# If ``METACELLS_TRACE_COMPILE`` is set, Julia is started writing its compile trace (see ``compile_tracing``). The
# module is imported only then, so ``python -m somegraphspy.compile_tracing`` does not find it imported already.
if os.environ.get("METACELLS_TRACE_COMPILE"):
    from .compile_tracing import configure_julia  # pylint: disable=import-outside-toplevel

    configure_julia()

# Starting Julia makes the standard descriptors non-blocking (see ``_blocking_standard_descriptors``), so those which
# were blocking are made blocking again.
_BLOCKING_STANDARD_DESCRIPTORS = _blocking_standard_descriptors()

from juliacall import AnyValue  # type: ignore # isort: skip
from juliacall import JuliaError  # type: ignore # isort: skip # pylint: disable=unused-import
from juliacall import Main  # type: ignore # isort: skip

from .somegraphs_schema import SchemaEnum  # isort: skip

_make_blocking(_BLOCKING_STANDARD_DESCRIPTORS)

# Julia locks a compile by a file whose name hashes the path of its binary. In this process that binary is Python's, so
# a ``julia`` process would compile the same package at the same time, rather than wait, and make a second build. With
# the Julia of ``@default``, this process names its binary as that ``julia`` does, so the two share the lock.
if _IS_DEFAULT_JULIA:
    Main.seval("""
        let index = findfirst(==(:julia_bin), fieldnames(Base.JLOptions))
            index === nothing && error("Base.JLOptions has no julia_bin")
            path = realpath(joinpath(Sys.BINDIR, Base.julia_exename()))
            field = Ptr{Ptr{UInt8}}(cglobal(:jl_options) + fieldoffset(Base.JLOptions, index))
            unsafe_store!(field, ccall(:strdup, Ptr{UInt8}, (Cstring,), path))
        end
        """)

# Our Julia code is the Julia package ``SomeGraphsPy``, in ``julia/SomeGraphsPy`` beside this file. It also caches the
# code our calls compile. Its ``Project.toml`` lists the Julia packages we use.
_GLUE_PROJECT_PATH = os.path.join(os.path.dirname(__file__), "julia", "SomeGraphsPy", "Project.toml")

# While ``SomeGraphsPy`` itself is precompiled, Julia may not import anything into ``Main``, so ``SomeGraphsPy`` hands
# itself over instead, and it binds the same names.
_SOMEGRAPHSPY_GLUE: Any = getattr(builtins, "_somegraphspy_glue", None)

#: The interface to the Julia run-time. This is Julia's ``Main``, except while ``SomeGraphsPy`` itself is precompiled.
jl = Main if _SOMEGRAPHSPY_GLUE is None else _SOMEGRAPHSPY_GLUE

if _SOMEGRAPHSPY_GLUE is None:
    with open(_GLUE_PROJECT_PATH, "rb") as glue_project_file:
        _GLUE_PACKAGES = tomllib.load(glue_project_file)["deps"]
    # Everything is imported rather than ``using``, so no package's exports leak into Julia's ``Main``. This keeps
    # ``Main`` clear for other Python packages that wrap Julia packages and are used in the same session. The packages
    # ``SomeGraphsPy`` uses are imported through it, since the Julia environment need not list them itself.
    jl.seval("import SomeGraphsPy")
    for package in sorted(_GLUE_PACKAGES):
        if package != "PrecompileTools":
            jl.seval("import SomeGraphsPy." + package)

#: The version of Julia being used.
jl_version = (jl.VERSION.major, jl.VERSION.minor, jl.VERSION.patch)


class JlEnum(Enum):
    """
    A Python base class for wrapping a Julia ``@enum`` type.

    The members are named exactly as the Julia values are, and their value is that name. Grouping them in a class (as
    opposed to listing them as separate constants) is what allows auto-completion to list the valid values of a field.
    """

    def __str__(self) -> str:
        return self.value


#: The type of :py:obj:`DEFAULT`, the value of a parameter that was not specified.
DefaultValue = EllipsisType

#: A Python value for a parameter that was not specified, so the Julia default should be used instead. We can't use
#: ``None`` for this because ``None`` is how one specifies Julia's ``nothing``, and not every parameter defaults to
#: ``nothing``. It is Python's ``...`` (``Ellipsis``), so it is the same object in every package.
DEFAULT = ...

#: The Python class wrapping each of the Julia types, filled in by ``register_jl_type`` as the modules are imported.
PYTHON_CLASS_OF_JULIA_TYPE: "MutableMapping[str, Type[JlObject] | Type[JlEnum]]" = {}


def _to_julia(value: Any) -> Any:  # pylint: disable=too-many-return-statements
    # Anything not handled here is left to PythonCall, which converts it as needed for the (typed) Julia field.
    if isinstance(value, JlObject):
        return value.jl_obj

    # An enum of the generated module has the same name in SomeGraphs.jl.
    if isinstance(value, (JlEnum, SchemaEnum)):
        return jl.getproperty(jl.SomeGraphs, jl.Symbol(value.value))

    value = _typed_array(value)

    if isinstance(value, np.ndarray):
        return _julia_array(value)

    # Strings have to go through ``numpy``; a plain Python list of them would arrive as a ``PyList{Any}``, which isn't
    # an ``AbstractVector{<:AbstractString}`` so Julia would reject it.
    if isinstance(value, (list, tuple)) and len(value) > 0 and all(isinstance(entry, str) for entry in value):
        return jl.Vector(np.array(value, dtype=str))

    # Ordered, since the order of a palette is the order of its legend.
    if isinstance(value, Mapping):
        return jl.SomeGraphsPy.OrderedDict(jl.Vector([jl.Pair(key, _to_julia(entry)) for key, entry in value.items()]))

    if isinstance(value, (list, tuple)) and len(value) > 0 and all(_is_pair(entry) for entry in value):
        return jl.SomeGraphsPy._tuples_vector(
            jl.Vector([entry[0] for entry in value]), jl.Vector([entry[1] for entry in value])
        )

    # A tuple of numbers is a Julia tuple (e.g., the limits of a selected box), while a list of numbers is a vector.
    if isinstance(value, tuple) and len(value) > 0 and all(isinstance(entry, (bool, int, float)) for entry in value):
        return jl.Tuple(np.array(value))

    if isinstance(value, (list, tuple)) and len(value) > 0:
        # A ``PyList{Any}`` is not an ``AbstractVector`` of anything specific, so Julia rejects it for a typed field.
        if all(isinstance(entry, (bool, int, float)) for entry in value):
            return np.array(value)
        return jl.SomeGraphsPy._typed_vector(jl.Vector([_to_julia(entry) for entry in value]))

    return value


# Julia cannot type the elements of a ``pandas`` ``Series``, ``Index`` or ``Categorical``, or of a ``numpy`` array of
# ``object`` or ``bytes``. Each would arrive as a ``PyIterable{Any}`` or a ``PyArray{Py}``, which a typed field rejects.
# So these are converted to a ``numpy`` array of strings or of numbers. An ``object`` array is converted only if all its
# elements are strings, or all are numbers. Anything else (e.g., a ``None`` or a ``NaN`` among strings) is an error,
# rather than silently becoming the string ``"None"`` or ``"nan"``. This does not depend on ``pandas``: if it was never
# imported, then the value can't be one of its types.
def _typed_array(value: Any) -> Any:
    pandas = sys.modules.get("pandas")
    if pandas is not None and isinstance(value, (pandas.Series, pandas.Index, pandas.Categorical)):
        value = np.asarray(value)

    if not isinstance(value, np.ndarray):
        return value

    if value.dtype.type == np.bytes_:
        return np.char.decode(value, "utf-8")

    if value.dtype != object:
        return value

    entries = value.ravel()
    if all(isinstance(entry, str) for entry in entries):
        return value.astype(str)

    if all(isinstance(entry, (bool, int, float, np.bool_, np.integer, np.floating)) for entry in entries):
        return np.array(value.tolist())

    first_type = type(entries[0])
    for index, entry in enumerate(entries):
        if type(entry) is not first_type:  # pylint: disable=unidiomatic-typecheck
            raise TypeError(
                f"can't pass to Julia an array whose entry 0 is a {first_type.__name__} "
                f"and whose entry {index} is a {type(entry).__name__}"
            )
    raise TypeError(f"can't pass to Julia an array of {first_type.__name__}")


# The Julia copy of each ``numpy`` array passed to Julia, by the ``id`` of the array. An entry is removed when its array
# is collected.
_JULIA_ARRAY_OF_ID: MutableMapping[int, Any] = {}


# The Julia copy of a ``numpy`` array. The same array always gives the same Julia array, so Julia can tell unchanged
# data by identity (``===``). Without the copy, each crossing into Julia makes a new ``PyArray`` wrapper. So a change
# made to the array in place after its first crossing isn't seen in Julia.
def _julia_array(value: np.ndarray) -> Any:
    key = id(value)
    julia_array = _JULIA_ARRAY_OF_ID.get(key)
    if julia_array is None:
        julia_array = jl.Matrix(value) if value.ndim == 2 else jl.Vector(value)
        _JULIA_ARRAY_OF_ID[key] = julia_array
        weakref.finalize(value, _JULIA_ARRAY_OF_ID.pop, key, None)
    return julia_array


def _is_pair(value: Any) -> bool:
    return isinstance(value, tuple) and len(value) == 2


def _julia_type_name(value: Any) -> str:
    # The name the type of a Julia value is registered under. Every graph is of the type ``Graph``, so a graph is named
    # by the type of its data instead (see ``_graph_type_name``).
    type_name = str(jl.nameof(jl.typeof(value)))
    if type_name == "Graph":
        type_name = _graph_type_name(str(jl.nameof(jl.typeof(value.data))))
    return type_name


def _graph_type_name(data_type_name: str) -> str:
    # The name a graph whose data is of the type ``data_type_name`` is registered under (e.g.
    # ``Graph{PointsGraphData}``).
    return f"Graph{{{data_type_name}}}"


def _from_julia(value: Any) -> Any:  # pylint: disable=too-many-return-statements
    if not isinstance(value, AnyValue):
        return value

    python_class = PYTHON_CLASS_OF_JULIA_TYPE.get(_julia_type_name(value))
    if python_class is not None:
        if issubclass(python_class, JlEnum):
            return python_class(str(jl.string(value)))
        return python_class.wrap_jl_object(value)

    # A tree is given to Python as the SciPy linkage matrix of it, which is what Python tools make and use.
    if bool(jl.isa(value, jl.SomeGraphsPy.Hclust)):
        return np.asarray(jl.SomeGraphsPy._linkage_from_hclust(value))

    plain_value = _plain_schema_value(value)
    if plain_value is not None:
        return plain_value

    if bool(jl.isa(value, jl.AbstractDict)):
        return {str(key): _from_julia(jl.getindex(value, key)) for key in jl.keys(value)}

    if bool(jl.isa(value, jl.AbstractArray)):
        return _from_julia_array(value)

    if bool(jl.isa(value, jl.Tuple)):
        return tuple(_from_julia(entry) for entry in value)

    return value


def _plain_schema_value(value: Any) -> Any:
    # The plain Python value of a struct of SomeGraphs.jl's schema which the wrappers give as one: a palette as a dict
    # of categories, a list of value and color pairs, or a name, and a box or a point as a tuple. ``None`` for any other
    # value.
    schema = jl.SomeGraphs.SomeGraphsSchema
    if bool(jl.isa(value, schema.CategoricalPalette)):
        return {str(category): str(color) for category, color in zip(value.categories, value.colors)}
    if bool(jl.isa(value, schema.ContinuousPalette)):
        return [(float(number), str(color)) for number, color in zip(value.values, value.colors)]
    if bool(jl.isa(value, schema.NamedPalette)):
        return str(value.name)
    if bool(jl.isa(value, schema.Box)):
        return (float(value.x0), float(value.x1), float(value.y0), float(value.y1))
    if bool(jl.isa(value, schema.Point)):
        return (float(value.x), float(value.y))
    return None


def _from_julia_array(julia_array: Any) -> Any:
    # Only arrays of numbers and of strings become ``numpy`` arrays; anything else (a vector of vectors, of tuples, or
    # of wrapped objects) becomes a list, whose entries are converted individually.
    kind = str(jl.SomeGraphsPy._array_kind(julia_array))

    if kind == "numbers":
        return np.asarray(julia_array)

    if kind == "strings":
        # Julia iterates a matrix column by column, so the entries are laid back out in that order.
        shape = tuple(int(size) for size in jl.size(julia_array))
        return np.array([str(entry) for entry in julia_array], dtype=str).reshape(shape, order="F")

    return [_from_julia(entry) for entry in julia_array]


def _tree_to_julia(tree: Any) -> Any:
    # A tree is given by Python as a SciPy linkage matrix. A numpy matrix doesn't say it is a tree, so this is called
    # where a tree is expected, rather than by ``_to_julia``.
    if tree is None or isinstance(tree, (DefaultValue, AnyValue)):
        return tree
    return jl.SomeGraphsPy._hclust_from_linkage(np.asarray(tree, dtype=np.float64))


def _given(**kwargs: Any) -> Mapping[str, Any]:
    """
    Collect the keyword arguments that were actually specified (for internal use).
    """
    return {name: _to_julia(value) for name, value in kwargs.items() if not isinstance(value, DefaultValue)}


def _optional_jl_obj(value: "JlObject | DefaultValue") -> Tuple[Any, ...]:
    """
    The positional arguments to pass for an optional Julia struct: none when it is ``DEFAULT``, so that Julia uses its
    default (for internal use).
    """
    return () if isinstance(value, DefaultValue) else (value.jl_obj,)


class JlObject:
    """
    A Python base class for wrapping a Julia object.

    Reading a field returns the matching Julia field, wrapping it in the Python class of its type (if there is one) and
    converting Julia arrays to ``numpy`` arrays. Writing a field writes through to the Julia object, so Julia validates
    the value immediately. Nested objects are shared rather than copied, exactly as they are in Julia; that is, after
    ``configuration.figure = other.figure`` both configurations refer to the same figure configuration. Use ``copy`` if
    you need an independent one.
    """

    def __init__(self, jl_obj: Any) -> None:
        object.__setattr__(self, "jl_obj", jl_obj)

    def __getattr__(self, name: str) -> Any:
        # Only called for names that aren't real Python attributes, that is, for the (annotated) Julia fields. No Julia
        # field starts with an underscore, and Python (and IPython, when deciding how to display something) probes for
        # such names all the time, expecting an ``AttributeError`` rather than an error from Julia.
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return _from_julia(jl.getproperty(self.jl_obj, jl.Symbol(name)))
        except Exception as exception:  # pylint: disable=broad-exception-caught
            raise AttributeError(str(exception)) from None

    def __setattr__(self, name: str, value: Any) -> None:
        if name == "jl_obj":
            object.__setattr__(self, name, value)
        else:
            # The Julia error is re-raised as a plain Python one holding just its text. Keeping the original would
            # keep the Julia exception object (and through it the Python value that caused it) alive in the traceback,
            # to be finalized only when the process exits, which crashes it.
            try:
                jl.setproperty_b(self.jl_obj, jl.Symbol(name), _to_julia(value))
            except Exception as exception:  # pylint: disable=broad-exception-caught
                raise RuntimeError(str(exception)) from None

    def __dir__(self) -> Sequence[str]:
        return sorted(set(super().__dir__()) | {str(field) for field in jl.fieldnames(jl.typeof(self.jl_obj))})

    def __str__(self) -> str:
        return str(jl.string(self.jl_obj))

    def __repr__(self) -> str:
        return str(self)

    def copy(self) -> Any:
        """
        Return an independent copy of the object, which shares nothing with the original.
        """
        return self.__class__.wrap_jl_object(jl.deepcopy(self.jl_obj))

    @classmethod
    def wrap_jl_object(cls, jl_obj: Any) -> Any:
        """
        Wrap a Julia object (for internal use).
        """
        instance = cls.__new__(cls)
        JlObject.__init__(instance, jl_obj)
        return instance


def register_jl_type(julia_type_name: str, python_class: Type[JlObject] | Type[JlEnum]) -> None:
    """
    Associate a Julia type with the Python class that wraps it (for internal use).

    This is what allows reading a field of a wrapped object to return a wrapped object of the right class.
    """
    PYTHON_CLASS_OF_JULIA_TYPE[julia_type_name] = python_class
