"""
Utilities for test code.
"""

# pylint: disable=wildcard-import,unused-wildcard-import,missing-function-docstring
# flake8: noqa: F403,F405

import json
from contextlib import contextmanager
from typing import Any
from typing import Iterator
from typing import Mapping
from typing import Never

import somegraphspy.somegraphs_schema as schema
from somegraphspy.somegraphs_schema import SCHEMA_VERSION
from somegraphspy.somegraphs_schema import Graph
from somegraphspy.somegraphs_schema import SchemaStruct
from somegraphspy.somegraphs_schema import from_wire

# The Python exception of each kind of error a fixture case expects.
ERROR_OF_KIND = {"invalid": ValueError, "io": OSError, "internal": Exception}


def read_wire(type_name: str, value: Any) -> SchemaStruct:
    """
    A value of a type of the schema, from the value of a wire message whose arrays are inline.
    """
    message = json.dumps({"version": SCHEMA_VERSION, "buffers": [], "value": value})
    return from_wire(getattr(schema, type_name), message, name=type_name)


def read_graph(graph_json: Mapping[str, Any]) -> Graph:
    """
    The graph of a fixture case, from its ``kind``, ``data`` and ``configuration``. Without a configuration, the graph
    has the default configuration.
    """
    kind = graph_json["kind"]
    graph = getattr(schema, kind)()
    graph.data = read_wire(f"{kind}Data", graph_json["data"])
    if "configuration" in graph_json:
        graph.configuration = read_wire(f"{kind}Configuration", graph_json["configuration"])
    return graph


def assert_graph_state(graph: Graph, expected: Mapping[str, Any], graph_json: Mapping[str, Any]) -> None:
    """
    Check the data of a graph against the ``expected`` of a fixture case, and its configuration if the case's
    ``graph_json`` gives one.
    """
    assert graph.data == read_wire(f"{graph_json['kind']}Data", expected["data"])
    if "configuration" in graph_json:
        assert graph.configuration == read_wire(f"{graph_json['kind']}Configuration", expected["configuration"])


@contextmanager
def assert_raises(expected: str) -> Iterator[Never]:
    try:
        yield  # type: ignore
        raise AssertionError("no exception was thrown")
    except Exception as exception:  # pylint: disable=broad-exception-caught
        actual = str(exception)
        if expected not in actual:
            raise exception
