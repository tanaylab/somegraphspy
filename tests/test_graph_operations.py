"""
The graph operations which the generated module of the schema writes by hand (see ``graph_operations``).
"""

# pylint: disable=missing-function-docstring

import pytest

from somegraphspy import somegraphs_schema as schema


def test_validate_a_valid_graph() -> None:
    schema.points_graph(
        x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[1.0, 4.0])
    ).validate()


def test_validate_an_invalid_graph() -> None:
    graph = schema.points_graph(x=schema.VectorTitledData(vector=[1.0, 2.0]), y=schema.VectorTitledData(vector=[1.0]))
    with pytest.raises(ValueError, match="graph.data.y.vector"):
        graph.validate()
