"""
Write data into graph objects: the sinks which a put writes, and the kind-neutral puts of data (see "Sinks and puts" in
the usage page of somegraphsts). A put takes data in hand and writes it into its sinks. It never reads a data source.

A sink is a view of a graph, which its ``..._fields`` methods (e.g. ``graph.x_axis_vector_fields()``) return, a half of
a view, a side of a heatmap, or a leaf. The views hold no data of their own. They reference the graph's own structs, so
writing into them changes the graph.
"""

# The juliacall module ``sources`` has aliases of the same names.
# pylint: disable=duplicate-code

from typing import Any
from typing import Callable
from typing import NamedTuple
from typing import Sequence

import numpy as np
import numpy.typing as npt

from .somegraphs_schema import ArrangementData
from .somegraphs_schema import AxisConfiguration
from .somegraphs_schema import AxisConfigurationFields
from .somegraphs_schema import ColorsConfiguration
from .somegraphs_schema import ColorsConfigurationFields
from .somegraphs_schema import Graph
from .somegraphs_schema import HeatmapSide
from .somegraphs_schema import LegendConfiguration
from .somegraphs_schema import MatrixConfigurationFields
from .somegraphs_schema import MatrixDataFields
from .somegraphs_schema import MatrixEntitiesData
from .somegraphs_schema import MatrixFields
from .somegraphs_schema import MatrixValuesData
from .somegraphs_schema import PartFields
from .somegraphs_schema import ScaleConfiguration
from .somegraphs_schema import SchemaStruct
from .somegraphs_schema import SizesConfiguration
from .somegraphs_schema import SizesConfigurationFields
from .somegraphs_schema import VectorDataFields
from .somegraphs_schema import VectorEntitiesData
from .somegraphs_schema import VectorFields
from .somegraphs_schema import VectorValuesData

__all__ = [
    "AnyContainer",
    "AnyLeaf",
    "AnySink",
    "ConfigurationContainer",
    "ConfigurationLeaf",
    "ConfigurationSink",
    "DataContainer",
    "DataLeaf",
    "DataSink",
    "MatrixDataLeaf",
    "MatrixDataSinks",
    "MatrixNames",
    "Sinks",
    "VectorDataLeaf",
    "VectorDataSinks",
    "get_matrix_names_data",
    "get_vector_names_data",
    "visit_configuration_sinks",
    "visit_data_sinks",
    "visit_graph_parts",
]

#: A leaf which holds a value per entity: the values of a role, the entities they belong to, or the arrangement of the
#: entities of a heatmap side.
VectorDataLeaf = VectorValuesData | VectorEntitiesData | ArrangementData

#: A leaf which holds a value per entry of a matrix: the entries of a heatmap, or the cells they belong to.
MatrixDataLeaf = MatrixValuesData | MatrixEntitiesData

#: A leaf which holds graph data: a :py:obj:`VectorDataLeaf` or a :py:obj:`MatrixDataLeaf`.
DataLeaf = VectorDataLeaf | MatrixDataLeaf

#: A leaf which holds graph configuration: how a role is shown.
ConfigurationLeaf = AxisConfiguration | ScaleConfiguration | ColorsConfiguration | SizesConfiguration

#: A :py:obj:`DataLeaf` or a :py:obj:`ConfigurationLeaf`.
AnyLeaf = DataLeaf | ConfigurationLeaf

#: A sink which holds graph data: a view, the data half of one, or a side of a heatmap.
DataContainer = VectorFields | MatrixFields | VectorDataFields | MatrixDataFields | HeatmapSide

#: A sink which holds graph configuration: a view, or the configuration half of one.
ConfigurationContainer = (
    VectorFields
    | MatrixFields
    | AxisConfigurationFields
    | ColorsConfigurationFields
    | SizesConfigurationFields
    | MatrixConfigurationFields
)

#: A :py:obj:`DataContainer` or a :py:obj:`ConfigurationContainer`.
AnyContainer = DataContainer | ConfigurationContainer

#: One object which a put writes data into: a :py:obj:`DataContainer` or a :py:obj:`DataLeaf`.
DataSink = DataContainer | DataLeaf

#: One object which a put writes configuration into: a :py:obj:`ConfigurationContainer` or a
#: :py:obj:`ConfigurationLeaf`.
ConfigurationSink = ConfigurationContainer | ConfigurationLeaf

#: One object which a put writes into. A part of a graph (a ``PartFields``) isn't a sink, since it may play several
#: roles. A put is given one of its roles (e.g. ``part.x``) or its ``entities`` instead.
AnySink = AnyContainer | AnyLeaf

#: What a put takes: one :py:obj:`AnySink`, or a sequence of them, so one set of data can feed several places in the
#: graph. A put writes only the leaves of the half it writes, and ignores the rest. So a mixed sequence is fine, and
#: either half may match nothing at all.
Sinks = AnySink | Sequence[AnySink]

#: What a put of a value per entity takes: every :py:obj:`Sinks` but a :py:obj:`MatrixDataLeaf`.
VectorDataSinks = AnyContainer | ConfigurationLeaf | VectorDataLeaf | Sequence[AnySink]

#: What a put of a value per entry of a matrix takes: every :py:obj:`Sinks` but a :py:obj:`VectorDataLeaf`.
MatrixDataSinks = AnyContainer | ConfigurationLeaf | MatrixDataLeaf | Sequence[AnySink]


class MatrixNames(NamedTuple):
    """
    The names of the rows and of the columns of some matrix sinks, as :py:obj:`get_matrix_names_data` gives them. It
    unpacks as a tuple.
    """

    #: The name of each row, or ``None`` if the rows have no names.
    name_per_row: npt.NDArray[Any] | None
    #: The name of each column, or ``None`` if the columns have no names.
    name_per_column: npt.NDArray[Any] | None


def visit_data_sinks(visitor: Callable[[DataLeaf], None], sinks: Sinks) -> None:
    """
    Call the ``visitor`` on each data leaf which the ``sinks`` reach. A leaf is visited once, however many sinks reach
    it. All the roles of the same entities share them, so a hover line added to them is added once. A matrix is walked
    into its entries only. Its rows and columns aren't walked into, since a value per entry doesn't fit them. A sink
    which isn't an :py:obj:`AnySink` is a ``ValueError``.
    """
    for leaf in _sinks_leaves(sinks):
        if isinstance(leaf, DataLeaf):
            visitor(leaf)


def visit_configuration_sinks(visitor: Callable[[ConfigurationLeaf], None], sinks: Sinks) -> None:
    """
    Call the ``visitor`` on each configuration leaf which the ``sinks`` reach, once (see :py:obj:`visit_data_sinks`). A
    sink which isn't an :py:obj:`AnySink` is a ``ValueError``.
    """
    for leaf in _sinks_leaves(sinks):
        if isinstance(leaf, ConfigurationLeaf):
            visitor(leaf)


def visit_graph_parts(visitor: Callable[[Any], None], target: Sinks | Graph) -> None:
    """
    Call the ``visitor`` on every struct which the ``target`` reaches: a whole graph, or some sinks. Each is visited
    once, however many reach it, before the structs it holds. A view, and a half of one, are visited too. The walk
    doesn't go into a leaf, the struct of a role (such as an ``AxisConfiguration``), which the ``visitor`` handles
    whole. Nor does it go into a ``LegendConfiguration``. For example, this hides every legend of a graph:

    .. code-block:: python

        def hide_legend(part: Any) -> None:
            if isinstance(part, ColorsConfiguration | SizesConfiguration | LinesGraphConfiguration):
                part.legend = LegendConfiguration()

        visit_graph_parts(hide_legend, graph)

    A put uses :py:obj:`visit_data_sinks` or :py:obj:`visit_configuration_sinks` instead. These call the ``visitor``
    only on the leaves of their half. A target which isn't a graph or :py:obj:`Sinks` is a ``ValueError``.
    """
    visited: dict[int, Any] = {}
    for part in _sinks_collection(target):
        _visit_part(visitor, part, visited)


def get_vector_names_data(sinks: VectorDataSinks) -> npt.NDArray[Any] | None:
    """
    The names of the entities of the ``sinks``, as ``put_vector_names_data`` gave them, or ``None`` if none of the
    entities have names. This lets a fill get the data of the entities which were already named, without being told
    again which entries they are. Entities with no names don't count. Sinks which reach entities with different names
    are a ``ValueError``.
    """
    names: npt.NDArray[Any] | None = None
    for leaf in _sinks_leaves(sinks):
        if isinstance(leaf, VectorEntitiesData):
            names = _merged_names(names, leaf.names)
    return names


def get_matrix_names_data(sinks: MatrixDataSinks) -> MatrixNames:
    """
    The names of the rows and of the columns of the matrix ``sinks``, as ``put_matrix_names_data`` gave them. The twin
    of :py:obj:`get_vector_names_data`. Each is ``None`` if they have none. A sink of a vector, which has no rows or
    columns, is a ``ValueError``, and so are sinks which reach rows, or columns, with different names.
    """
    name_per_row: npt.NDArray[Any] | None = None
    name_per_column: npt.NDArray[Any] | None = None
    for data_fields in _matrix_data_fields(sinks, "get the names of"):
        name_per_row = _merged_names(name_per_row, data_fields.rows_entities.names)
        name_per_column = _merged_names(name_per_column, data_fields.columns_entities.names)
    return MatrixNames(name_per_row=name_per_row, name_per_column=name_per_column)


# Each leaf which the ``sinks`` reach, once, in the order they are reached.
def _sinks_leaves(sinks: Sinks) -> list[AnyLeaf]:
    leaves: dict[int, AnyLeaf] = {}
    for sink in _sinks_collection(sinks):
        for leaf in _sink_leaves(sink):
            leaves.setdefault(id(leaf), leaf)
    return list(leaves.values())


# The leaves of one ``sink``.
def _sink_leaves(sink: AnySink) -> list[AnyLeaf]:
    if isinstance(sink, AnyLeaf):
        return [sink]
    return [leaf for part in _sink_parts(sink) for leaf in _sink_leaves(part)]


# The sinks which a ``sink`` other than a leaf holds. A view holds its data half and its configuration half. A data half
# holds its values and its entities, and a matrix one only those of its entries. A configuration half holds its
# configuration, whose scale is the one inside it. A side of a heatmap holds its entities and its arrangement, but not
# its annotations, which are roles of their own.
def _sink_parts(sink: AnyContainer) -> list[AnySink]:
    if isinstance(sink, HeatmapSide):
        data = sink.data()
        return [data.entities, data.arrangement]
    if isinstance(sink, VectorFields | MatrixFields):
        return [sink.data, sink.configuration]
    if isinstance(sink, VectorDataFields | MatrixDataFields):
        return [sink.values, sink.entities]
    if isinstance(sink, AxisConfigurationFields):
        return [sink.axis]
    if isinstance(sink, ColorsConfigurationFields | MatrixConfigurationFields):
        return [sink.colors]
    if isinstance(sink, SizesConfigurationFields):
        return [sink.sizes]
    raise _not_a_sink_error(sink)


# Call the ``visitor`` on a ``part`` of a graph and on the structs it holds (see ``visit_graph_parts``), unless it was
# already ``visited``. The ``visited`` parts are kept by their ``id``, which also keeps them alive during the walk.
def _visit_part(visitor: Callable[[Any], None], part: Any, visited: dict[int, Any]) -> None:
    if id(part) not in visited:
        visited[id(part)] = part
        visitor(part)
        for held_part in _held_parts(part):
            _visit_part(visitor, held_part, visited)


# The structs which a ``part`` of a graph holds, which the walk goes into: none for a leaf or a legend, which the
# visitor handles whole, the structs which the fields of a struct hold (directly or in a list), or the sinks which a
# view holds.
def _held_parts(part: Any) -> list[Any]:
    if isinstance(part, AnyLeaf | LegendConfiguration):
        return []
    if isinstance(part, SchemaStruct):
        return [held_part for name in part.__match_args__ for held_part in _field_structs(getattr(part, name))]
    return _sink_parts(part)


# The structs which the value of a field holds: the value itself if it is a struct, or its structs if it is a list.
def _field_structs(value: Any) -> list[SchemaStruct]:
    if isinstance(value, SchemaStruct):
        return [value]
    if isinstance(value, list):
        return [element for element in value if isinstance(element, SchemaStruct)]
    return []


# The data halves of the matrix views among the ``sinks``. The ``what`` names what is done to their rows and columns,
# for the error of a vector sink. Configurations and the leaves of a matrix are ignored, since they have no rows or
# columns.
def _matrix_data_fields(sinks: Sinks, what: str) -> list[MatrixDataFields]:
    data_fields: list[MatrixDataFields] = []
    for sink in _sinks_collection(sinks):
        if isinstance(sink, MatrixFields):
            data_fields.append(sink.data)
        elif isinstance(sink, MatrixDataFields):
            data_fields.append(sink)
        elif isinstance(sink, HeatmapSide | VectorFields | VectorDataFields | VectorDataLeaf):
            raise ValueError(f"can't {what} the rows and columns of a vector sink: {type(sink).__name__}")
        elif not isinstance(sink, ConfigurationContainer | MatrixDataLeaf | ConfigurationLeaf):
            raise _not_a_sink_error(sink)
    return data_fields


# The ``sinks`` as a sequence: a single sink (or a graph) on its own.
def _sinks_collection(sinks: Sinks | Graph) -> Sequence[Any]:
    if isinstance(sinks, Sequence):
        return sinks
    return [sinks]


# The error of a ``sink`` which isn't one: a part, or any other value.
def _not_a_sink_error(sink: Any) -> ValueError:
    if isinstance(sink, PartFields):
        return ValueError(f"a part isn't a sink, so give one of its roles or its entities: {type(sink).__name__}")
    return ValueError(f"not a sink: {type(sink).__name__}")


# The names of entities reached by several sinks, which must agree. Entities with no names don't count.
def _merged_names(names: npt.NDArray[Any] | None, other_names: npt.NDArray[Any] | None) -> npt.NDArray[Any] | None:
    if names is None:
        return other_names
    if other_names is not None and not np.array_equal(names, other_names):
        raise ValueError("the sinks have entities with different names")
    return names
