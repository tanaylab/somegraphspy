"""
Do the graph operations which the methods of the generated module of the schema call (see its
``set_graph_operations``). ``somegraphspy`` sets ``graph_operation`` as their code when it is imported, and doesn't
re-export it.
"""

from typing import Any
from typing import Callable
from typing import Mapping

from .somegraphs_schema import SchemaStruct

__all__ = ["graph_operation"]


def graph_operation(operation_name: str, value: SchemaStruct, arguments: Mapping[str, Any]) -> Any:
    """
    Do the graph operation of the method ``operation_name`` on the ``value``, with the method's keyword ``arguments``,
    and return its result. Raises a ``ValueError`` for an operation it doesn't do.
    """
    operation = _OPERATIONS.get(operation_name)
    if operation is None:
        raise ValueError(f"no graph operation {operation_name}")
    return operation(value, **arguments)


# A clone of a value of a struct of the schema, which shares its data. Every struct which it holds is a new value of its
# class, and so is every list of structs. Every other array, and every matrix, is the value's own. Each new struct
# checks its fields, as its constructor does.
def _clone_sharing_data(value: SchemaStruct) -> SchemaStruct:
    return type(value)(**{name: _cloned_field(getattr(value, name)) for name in value.__match_args__})


# The value of a field of a clone which shares the data (see ``_clone_sharing_data``).
def _cloned_field(value: Any) -> Any:
    if isinstance(value, SchemaStruct):
        return _clone_sharing_data(value)
    if isinstance(value, list):
        return [_cloned_field(element) for element in value]
    return value


# The code of each graph operation, by the name of its method.
_OPERATIONS: dict[str, Callable[..., Any]] = {
    "clone_sharing_data": _clone_sharing_data,
}
