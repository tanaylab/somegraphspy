"""
Write data into graph objects: the sinks which a put writes, and the kind-neutral puts of data (see "Sinks and puts" in
the usage page of somegraphsts). A put takes data in hand and writes it into its sinks. It never reads a data source.

A sink is a view of a graph, which its ``..._fields`` methods (e.g. ``graph.x_axis_vector_fields()``) return, a half of
a view, a side of a heatmap, or a leaf. The views hold no data of their own. They reference the graph's own structs, so
writing into them changes the graph.
"""

# The juliacall module ``sources`` has aliases of the same names.
# pylint: disable=duplicate-code

import json
from types import EllipsisType
from typing import Any
from typing import Callable
from typing import NamedTuple
from typing import Sequence

import numpy as np
import numpy.typing as npt

from .graph_operations import _add_matrix_hover_line
from .graph_operations import _add_vector_hover_line
from .graph_operations import _clone_sharing_data
from .somegraphs_schema import ArrangementData
from .somegraphs_schema import AxisConfiguration
from .somegraphs_schema import AxisConfigurationFields
from .somegraphs_schema import ColorsConfiguration
from .somegraphs_schema import ColorsConfigurationFields
from .somegraphs_schema import Graph
from .somegraphs_schema import HeatmapSide
from .somegraphs_schema import HoverFormat
from .somegraphs_schema import LegendConfiguration
from .somegraphs_schema import MatrixConfigurationFields
from .somegraphs_schema import MatrixDataFields
from .somegraphs_schema import MatrixEntitiesData
from .somegraphs_schema import MatrixFields
from .somegraphs_schema import MatrixHoverValues
from .somegraphs_schema import MatrixValuesData
from .somegraphs_schema import PartFields
from .somegraphs_schema import ScaleConfiguration
from .somegraphs_schema import SchemaStruct
from .somegraphs_schema import SidePlacement
from .somegraphs_schema import SizesConfiguration
from .somegraphs_schema import SizesConfigurationFields
from .somegraphs_schema import Tree
from .somegraphs_schema import VectorDataFields
from .somegraphs_schema import VectorEntitiesData
from .somegraphs_schema import VectorFields
from .somegraphs_schema import VectorHoverValues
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
    "copy_annotations",
    "copy_arrangement",
    "copy_configuration",
    "copy_entities",
    "copy_side",
    "get_matrix_names_data",
    "get_vector_names_data",
    "put_arrangement_data",
    "put_entities_data",
    "put_matrix_data",
    "put_matrix_names_data",
    "put_placement",
    "put_vector_data",
    "put_vector_mask_data",
    "put_vector_names_data",
    "put_vector_order_data",
    "put_vector_tree_data",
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


def put_vector_data(
    sinks: VectorDataSinks,
    value_per_entry: npt.ArrayLike,
    *,
    title: str | None = None,
    hover_title: str | None | EllipsisType = ...,
    hover_format: HoverFormat | None = None,
    is_hovered: bool = True,
) -> None:
    """
    Put a ``value_per_entry`` (numbers or strings) into the ``sinks``: as the values of a role, with the ``title``, and
    as a hover line of the entities, unless it isn't ``is_hovered``. Values which only arrange the entries, whose
    numbers mean nothing to the viewer, aren't hovered. The ``hover_title`` is the prefix of the hover line. It is the
    ``title`` if it is left out, and ``None`` gives no prefix. The ``hover_format`` says how to show each value in the
    hover line (e.g. as a percent). By default, a number is shown with 3 significant digits.

    The values are stored as they are: their configuration put says how to show them. That put should match the
    ``hover_format`` (e.g. a percent axis and a percent hover). A sink of a matrix, which has no place for a value per
    entity, is a ``ValueError``, and so are entities which already have hover lines of another size.
    """
    values = VectorValuesData(vector=value_per_entry).vector
    if values is None:
        raise ValueError("put_vector_data.value_per_entry: expected numbers or strings, got None")
    line_title = title if isinstance(hover_title, EllipsisType) else hover_title

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, VectorValuesData):
            leaf.vector = values
            leaf.title = title
        elif isinstance(leaf, VectorEntitiesData):
            if is_hovered:
                _add_vector_hover_line(
                    leaf, VectorHoverValues(values=values, title=line_title, hover_format=hover_format)
                )
        elif not isinstance(leaf, ArrangementData):
            # The arrangement of a heatmap side is written through its own views (its groups, its subgroups).
            raise _matrix_sink_error(leaf)

    visit_data_sinks(put_into, sinks)


def put_vector_names_data(sinks: VectorDataSinks, name_per_entry: npt.ArrayLike) -> None:
    """
    Name the entities of the ``sinks``. Where the graph has room to label the entities, the names are their tick labels.
    They are also the first line of the hover of each entity. Entities which already have names must have the same
    names, in the same order, so the values written so far stay under their names. A sink of a matrix, which has no
    place for a value per entity, is a ``ValueError``, and so are entities which already have other names.
    """

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, VectorEntitiesData):
            _put_entities_names(leaf, name_per_entry)
        elif isinstance(leaf, MatrixDataLeaf):
            raise _matrix_sink_error(leaf)

    visit_data_sinks(put_into, sinks)


def get_vector_names_data(sinks: VectorDataSinks) -> npt.NDArray[Any] | None:
    """
    The names of the entities of the ``sinks``, as :py:obj:`put_vector_names_data` gave them, or ``None`` if none of the
    entities have names. This lets a fill get the data of the entities which were already named, without being told
    again which entries they are. Entities with no names don't count. Sinks which reach entities with different names
    are a ``ValueError``.
    """
    names: npt.NDArray[Any] | None = None
    for leaf in _sinks_leaves(sinks):
        if isinstance(leaf, VectorEntitiesData):
            names = _merged_names(names, leaf.names)
    return names


def put_vector_mask_data(sinks: VectorDataSinks, is_shown_per_entry: npt.ArrayLike) -> None:
    """
    Hide the entities of the ``sinks`` which the mask doesn't show. Hidden entities are still part of the data, so they
    take part in whatever is computed from it, unless the configuration says otherwise. A sink of a matrix, which has no
    place for a value per entity, is a ``ValueError``.
    """
    mask = VectorEntitiesData(mask=is_shown_per_entry).mask
    if mask is None:
        raise ValueError("put_vector_mask_data.is_shown_per_entry: expected booleans, got None")

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, VectorEntitiesData):
            leaf.mask = mask
        elif isinstance(leaf, MatrixDataLeaf):
            raise _matrix_sink_error(leaf)

    visit_data_sinks(put_into, sinks)


def put_vector_order_data(sinks: VectorDataSinks, order: npt.ArrayLike) -> None:
    """
    Give the entities of the ``sinks`` an ``order``: a permutation of their (0-based) indices. What the order means
    depends on the graph: the order the points are drawn in, the order of the bars, or the layout of a heatmap side. A
    sink of a matrix, which has no place for a value per entity, is a ``ValueError``.
    """
    indices = VectorEntitiesData(order=order).order
    if indices is None:
        raise ValueError("put_vector_order_data.order: expected indices, got None")

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, VectorEntitiesData):
            leaf.order = indices
        elif isinstance(leaf, MatrixDataLeaf):
            raise _matrix_sink_error(leaf)

    visit_data_sinks(put_into, sinks)


def put_vector_tree_data(sinks: VectorDataSinks, hclust: Tree | None) -> None:
    """
    Give the arrangement of the ``sinks`` (of the sides of a heatmap among them) a clustering tree of its entries, or
    ``None`` for none. A sink of a matrix, which has no place for a value per entity, is a ``ValueError``.
    """

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, ArrangementData):
            leaf.hclust = hclust
        elif isinstance(leaf, MatrixDataLeaf):
            raise _matrix_sink_error(leaf)

    visit_data_sinks(put_into, sinks)


def put_matrix_data(
    sinks: MatrixDataSinks,
    value_per_row_per_column: npt.ArrayLike,
    *,
    title: str | None = None,
    hover_title: str | None | EllipsisType = ...,
    hover_format: HoverFormat | None = None,
) -> None:
    """
    Put a ``value_per_row_per_column`` into the ``sinks``: as the values of the entries, with the ``title``, and as a
    hover line of the cells. The twin of :py:obj:`put_vector_data`, with the same ``hover_title`` and ``hover_format``.
    The entities of the rows and of the columns aren't written. Each of them is sized by one side, so they are named by
    :py:obj:`put_matrix_names_data`. A sink of a vector, which has no place for a value per entry of a matrix, is a
    ``ValueError``, and so are cells which already have hover lines of another size.
    """
    matrix = MatrixValuesData(matrix=value_per_row_per_column).matrix
    if matrix is None:
        raise ValueError("put_matrix_data.value_per_row_per_column: expected a matrix of numbers, got None")
    line_title = title if isinstance(hover_title, EllipsisType) else hover_title

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, MatrixValuesData):
            leaf.matrix = matrix
            leaf.title = title
        elif isinstance(leaf, MatrixEntitiesData):
            _add_matrix_hover_line(leaf, MatrixHoverValues(values=matrix, title=line_title, hover_format=hover_format))
        else:
            raise ValueError(f"can't put a value per matrix entry into a vector sink: {type(leaf).__name__}")

    visit_data_sinks(put_into, sinks)


def put_matrix_names_data(
    sinks: MatrixDataSinks, *, name_per_row: npt.ArrayLike, name_per_column: npt.ArrayLike
) -> None:
    """
    Name the rows and the columns of the matrix ``sinks``. The twin of :py:obj:`put_vector_names_data`, with the same
    check of the names the entities already have. The rows and the columns are named together. A matrix is walked into
    its entries only, so this is what reaches the entities of its sides. A configuration has no rows or columns, so it
    is ignored. A sink of a vector, which has no rows or columns, is a ``ValueError``, and so are rows or columns which
    already have other names.
    """
    for data_fields in _matrix_data_fields(sinks, "name"):
        _put_entities_names(data_fields.rows_entities, name_per_row)
        _put_entities_names(data_fields.columns_entities, name_per_column)


def get_matrix_names_data(sinks: MatrixDataSinks) -> MatrixNames:
    """
    The names of the rows and of the columns of the matrix ``sinks``, as :py:obj:`put_matrix_names_data` gave them.
    The twin of :py:obj:`get_vector_names_data`. Each is ``None`` if they have none. A sink of a vector, which has no
    rows or columns, is a ``ValueError``, and so are sinks which reach rows, or columns, with different names.
    """
    name_per_row: npt.NDArray[Any] | None = None
    name_per_column: npt.NDArray[Any] | None = None
    for data_fields in _matrix_data_fields(sinks, "get the names of"):
        name_per_row = _merged_names(name_per_row, data_fields.rows_entities.names)
        name_per_column = _merged_names(name_per_column, data_fields.columns_entities.names)
    return MatrixNames(name_per_row=name_per_row, name_per_column=name_per_column)


def put_entities_data(sinks: VectorDataSinks, source: VectorEntitiesData) -> None:
    """
    Put the entities of a ``source`` into the entities of the ``sinks``: its names, hover lines, mask and order. Each
    hover line is a new line, which shares the arrays of the source's line. A sink of a matrix, which has no place for a
    value per entity, is a ``ValueError``.
    """

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, VectorEntitiesData):
            leaf.names = source.names
            leaf.hover_lines = [_clone_sharing_data(line) for line in source.hover_lines]
            leaf.mask = source.mask
            leaf.order = source.order
        elif isinstance(leaf, MatrixDataLeaf):
            raise _matrix_sink_error(leaf)

    visit_data_sinks(put_into, sinks)


def put_arrangement_data(sinks: VectorDataSinks, source: ArrangementData) -> None:
    """
    Put an arrangement into the arrangement of the ``sinks`` (of the sides of a heatmap among them): its tree, groups,
    subgroups, ``order_by`` values and ``arrange_by`` matrix. The tree is the source's. The groups, subgroups and
    ``order_by`` values are new structs, which share the arrays of the source's. A sink of a matrix, which has no place
    for a value per entity, is a ``ValueError``.
    """

    def put_into(leaf: DataLeaf) -> None:
        if isinstance(leaf, ArrangementData):
            leaf.hclust = source.hclust
            leaf.groups = _clone_sharing_data(source.groups)
            leaf.subgroups = _clone_sharing_data(source.subgroups)
            leaf.order_by = _clone_sharing_data(source.order_by)
            leaf.arrange_by = source.arrange_by
        elif isinstance(leaf, MatrixDataLeaf):
            raise _matrix_sink_error(leaf)

    visit_data_sinks(put_into, sinks)


def put_placement(target: HeatmapSide, placement: SidePlacement) -> None:
    """
    Put a computed ``placement`` into a side of a heatmap. The side is then placed exactly as the placement says,
    without clustering or slanting anything. The placement's order becomes the ``order`` of the entities, and the
    placement's tree becomes the ``hclust`` of the arrangement. The placement of another side is its
    :py:obj:`HeatmapSide.placement`.

    The inputs of the side which computed its own placement then have no effect, and giving an input with no effect is
    an error (see ``HeatmapSideConfiguration``). So this also clears them:

    * The ``tree_source``, ``order_source``, ``linkage`` and ``metric`` of its configuration. The sources are inferred
      from the given order and tree instead.
    * The ``arrange_by`` matrix of its arrangement, which nothing is clustered by.
    * The ``order_by`` values of its arrangement, which the order replaces. Their title stays.
    * The groups of its arrangement if its ``groups_gap`` is 0, and likewise the subgroups if its ``subgroups_gap`` is
      0. Groups which are drawn as gaps are kept. The titles stay.

    What is cleared depends on the configuration of the side, so put a configuration into it first. A ``target`` which
    isn't a :py:obj:`HeatmapSide` is a ``ValueError``.
    """
    _check_heatmap_side(target, "can't put a placement into anything but a heatmap side")

    data = target.data()
    data.entities.order = placement.order

    arrangement = data.arrangement
    arrangement.hclust = placement.hclust
    arrangement.order_by.vector = None
    arrangement.arrange_by = None

    configuration = target.configuration()
    configuration.tree_source = None
    configuration.order_source = None
    configuration.linkage = None
    configuration.metric = None
    if configuration.groups_gap == 0:
        arrangement.groups.vector = None
    if configuration.subgroups_gap == 0:
        arrangement.subgroups.vector = None


def copy_entities(*, destination: VectorDataSinks, source: HeatmapSide) -> None:
    """
    Copy the entities of a side of a heatmap into the entities of the ``destination`` sinks: its names, hover lines,
    mask and order. This is :py:obj:`put_entities_data` of the entities of the ``source``. A ``source`` which isn't a
    :py:obj:`HeatmapSide` is a ``ValueError``, and so is a sink of a matrix, which has no place for a value per entity.
    """
    _check_heatmap_side(source, "can't copy entities from anything but a heatmap side")
    put_entities_data(destination, source.data().entities)


def copy_arrangement(*, destination: VectorDataSinks, source: HeatmapSide) -> None:
    """
    Copy the arrangement of a side of a heatmap into the arrangement of the ``destination`` sinks (of the sides of a
    heatmap among them): its tree, groups, subgroups, ``order_by`` values and ``arrange_by`` matrix. This is
    :py:obj:`put_arrangement_data` of the arrangement of the ``source``. A ``source`` which isn't a
    :py:obj:`HeatmapSide` is a ``ValueError``, and so is a sink of a matrix, which has no place for a value per entity.
    """
    _check_heatmap_side(source, "can't copy an arrangement from anything but a heatmap side")
    put_arrangement_data(destination, source.data().arrangement)


def copy_annotations(*, destination: HeatmapSide, source: HeatmapSide) -> None:
    """
    Copy the annotations of a side of a heatmap into another side, and the order they are shown in. Each annotation is a
    new struct, which shares the arrays of the source's. A ``destination`` or ``source`` which isn't a
    :py:obj:`HeatmapSide` is a ``ValueError``.
    """
    _check_heatmap_side(destination, "can't copy annotations into anything but a heatmap side")
    _check_heatmap_side(source, "can't copy annotations from anything but a heatmap side")
    destination_data = destination.data()
    source_data = source.data()
    destination_data.annotations = [_clone_sharing_data(annotation) for annotation in source_data.annotations]
    destination_data.annotations_order = source_data.annotations_order


def copy_configuration(*, destination: HeatmapSide, source: HeatmapSide) -> None:
    """
    Copy the configuration of a side of a heatmap into another side. The side's configuration becomes a new struct,
    which is a clone of the source's. A ``destination`` or ``source`` which isn't a :py:obj:`HeatmapSide` is a
    ``ValueError``.
    """
    _check_heatmap_side(destination, "can't copy a configuration into anything but a heatmap side")
    _check_heatmap_side(source, "can't copy a configuration from anything but a heatmap side")
    configuration = _clone_sharing_data(source.configuration())
    if destination.is_rows:
        destination.graph.configuration.rows = configuration
    else:
        destination.graph.configuration.columns = configuration


def copy_side(*, destination: HeatmapSide, source: HeatmapSide, placement: SidePlacement) -> None:
    """
    Copy everything about a side of a heatmap into another side: its entities, arrangement, annotations and
    configuration, then its ``placement`` (see :py:obj:`put_placement`). The ``destination`` is then laid out exactly
    as the ``source``, even when the data of their graphs differ.

    The ``placement`` is the source's (its :py:obj:`HeatmapSide.placement`), as it was before the copy. When both sides
    are in one graph, the copy changes the source's graph too, so take its placement first. A ``destination`` or
    ``source`` which isn't a :py:obj:`HeatmapSide` is a ``ValueError``.
    """
    _check_heatmap_side(destination, "can't copy a side into anything but a heatmap side")
    _check_heatmap_side(source, "can't copy a side from anything but a heatmap side")
    copy_entities(destination=destination, source=source)
    copy_arrangement(destination=destination, source=source)
    copy_annotations(destination=destination, source=source)
    copy_configuration(destination=destination, source=source)
    put_placement(destination, placement)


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


# Raise a ``ValueError`` with a ``message``, followed by the type of the ``value``, unless it is a side of a heatmap.
def _check_heatmap_side(value: Any, message: str) -> None:
    if not isinstance(value, HeatmapSide):
        raise ValueError(f"{message}: {type(value).__name__}")


# The error of a matrix ``leaf`` given to a put of a value per entity.
def _matrix_sink_error(leaf: DataLeaf) -> ValueError:
    return ValueError(f"can't put a value per entity into a matrix sink: {type(leaf).__name__}")


# Name the ``entities``, unless they already have other names.
def _put_entities_names(entities: VectorEntitiesData, name_per_entry: npt.ArrayLike) -> None:
    if name_per_entry is None:
        raise ValueError("expected the names of the entities, got None")
    if entities.names is not None and not np.array_equal(entities.names, name_per_entry):
        raise ValueError(
            f"the names: {_names_text(name_per_entry)}\n"
            f"differ from the names the entities already have: {_names_text(entities.names)}"
        )
    entities.names = name_per_entry


# Some names as a JSON array, for errors.
def _names_text(names: npt.ArrayLike) -> str:
    return json.dumps([str(name) for name in np.asarray(names)])
