"""
The bridge through which a Julia call fills the sinks of generated Python graphs (for internal use).

A Julia put (e.g. one of ``MetacellsGraphs``) fills its sinks in place. A sink of a generated Python graph is a view of
it (e.g. a ``VectorFields``), a leaf struct of it (e.g. a ``VectorValuesData``), or a tuple or list of these. So
``_julia_call`` sends each leaf struct to Julia once, by its wire message, and builds each view there as the
SomeGraphs.jl struct of the same name. After the call, it writes each leaf back into the same Python leaf, so every
view of the graph sees what the call put. A SomeGraphs.jl graph which the call returns comes back whole, as a generated
Python graph.
"""

from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

import numpy as np

from . import somegraphs_schema as schema
from .julia_import import _to_julia
from .julia_import import jl

__all__: List[str] = []

# Each Python leaf struct sent to Julia, with the Julia leaf it became, by the Python leaf's ``id``.
_Sent = Dict[int, Tuple[schema.SchemaStruct, Any]]


def _julia_call(function: Any, *arguments: Any, **keywords: Any) -> Any:
    """
    Call the Julia ``function``, sending each sink among the ``arguments`` and ``keywords`` by its leaf structs, and
    writing each leaf back after it. Any other argument is converted as the wrappers convert theirs. A SomeGraphs.jl
    graph which the call returns comes back as a generated Python graph. Anything else it returns is returned as is.
    """
    sent: _Sent = {}
    julia_arguments = [_julia_argument(argument, sent) for argument in arguments]
    julia_keywords = {name: _julia_argument(value, sent) for name, value in keywords.items()}
    result = function(*julia_arguments, **julia_keywords)
    for python_leaf, julia_leaf in sent.values():
        message, buffers = jl.SomeGraphsPy._bridge_to_wire(julia_leaf)
        returned = schema.from_wire(type(python_leaf), str(message), _python_buffers(buffers))
        for name in python_leaf.__match_args__:
            setattr(python_leaf, name, getattr(returned, name))
    if jl.SomeGraphsPy._bridge_is_graph(result):
        type_name, message, buffers = jl.SomeGraphsPy._bridge_graph_to_wire(result)
        return schema.from_wire(getattr(schema, str(type_name)), str(message), _python_buffers(buffers), name="graph")
    return result


def _julia_graph(graph: schema.Graph) -> Any:
    """
    The SomeGraphs.jl graph of a generated ``graph``, by its wire message, for the graph operations which draw it (see
    ``graph_drawings``). Nothing comes back into the ``graph``.
    """
    message, buffers = schema.to_wire(graph, name="graph")
    julia_buffers = [np.frombuffer(buffer, dtype=np.uint8) for buffer in buffers]
    return jl.SomeGraphsPy._bridge_graph_from_wire(type(graph).__name__, message, julia_buffers)


def _julia_argument(value: Any, sent: _Sent) -> Any:
    if _is_sink(value):
        return _julia_sink(value, sent)
    return _to_julia(value)


def _is_sink(value: Any) -> bool:
    if isinstance(value, (tuple, list)):
        return len(value) > 0 and all(_is_sink(entry) for entry in value)
    return isinstance(value, (schema.SchemaStruct, schema._ReadOnly))  # pylint: disable=protected-access


def _julia_sink(value: Any, sent: _Sent) -> Any:
    if isinstance(value, schema.Graph):
        raise TypeError(f"a {type(value).__name__} goes to Julia only by its sinks (its views or leaves)")
    if isinstance(value, tuple):
        return jl.SomeGraphsPy._bridge_tuple(jl.Vector([_julia_sink(entry, sent) for entry in value]))
    if isinstance(value, list):
        return jl.SomeGraphsPy._typed_vector(jl.Vector([_julia_sink(entry, sent) for entry in value]))
    if isinstance(value, schema.SchemaStruct):
        if id(value) not in sent:
            type_name = type(value).__name__
            message, buffers = schema.to_wire(value, name=type_name)
            julia_buffers = [np.frombuffer(buffer, dtype=np.uint8) for buffer in buffers]
            sent[id(value)] = (value, jl.SomeGraphsPy._bridge_from_wire(type_name, message, julia_buffers))
        return sent[id(value)][1]
    if isinstance(value, (schema.PartShape, schema.PartFields, schema.HeatmapSide)):
        raise TypeError(f"a {type(value).__name__} doesn't go to Julia by its leaves, since it holds its whole graph")
    fields = [_julia_field(value, name, sent) for name in type(value).__slots__]
    return getattr(jl.SomeGraphs, type(value).__name__)(*fields)


def _julia_field(view: Any, name: str, sent: _Sent) -> Any:
    value = getattr(view, name)
    if value is None:
        return None
    if not _is_sink(value):
        raise TypeError(f"the field {name} of a {type(view).__name__} is not a sink: {type(value).__name__}")
    return _julia_sink(value, sent)


def _python_buffers(buffers: Any) -> List[memoryview]:
    return [memoryview(np.asarray(buffer)) for buffer in buffers]
