"""
The graph operations which the methods of the generated module of the schema call.
"""

# pylint: disable=missing-function-docstring

import pytest

from somegraphspy.graph_operations import graph_operation
from somegraphspy.somegraphs_schema import PointsGraph


def test_unknown_graph_operation() -> None:
    with pytest.raises(ValueError, match="no graph operation no_such_operation"):
        graph_operation("no_such_operation", PointsGraph(), {})
