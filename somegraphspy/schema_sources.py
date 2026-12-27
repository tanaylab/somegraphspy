"""
The bodies of the kind-neutral puts, gets, copies and visits of the generated module of the schema (see "Sinks and puts"
in the usage page of somegraphsts). A put takes data in hand and writes it into its sinks. It never reads a data source.

The generated module has the functions themselves (e.g. ``put_vector_data``), and their sink types (e.g.
``VectorDataSinks``). Each function checks its arguments, and calls its body, which a method of
:py:obj:`SchemaSourcesBodies` does. ``somegraphspy`` sets them as part of the code of its graph operations when it is
imported (see ``graph_operations``).

A sink is a view of a graph, which its ``..._fields`` methods (e.g. ``graph.x_axis_vector_fields()``) return, a half of
a view, a side of a heatmap, or a leaf. The views hold no data of their own. They reference the graph's own structs, so
writing into them changes the graph.
"""

import json
from types import EllipsisType
from typing import Any
from typing import Callable
from typing import Sequence
from typing import TypeVar

import numpy as np
import numpy.typing as npt

from .somegraphs_schema import AnyContainer
from .somegraphs_schema import AnyLeaf
from .somegraphs_schema import AnySink
from .somegraphs_schema import ArrangementData
from .somegraphs_schema import AxisConfigurationFields
from .somegraphs_schema import ColorsConfigurationFields
from .somegraphs_schema import ConfigurationContainer
from .somegraphs_schema import ConfigurationLeaf
from .somegraphs_schema import DataLeaf
from .somegraphs_schema import Graph
from .somegraphs_schema import HeatmapSide
from .somegraphs_schema import HoverFormat
from .somegraphs_schema import LegendConfiguration
from .somegraphs_schema import MatrixConfigurationFields
from .somegraphs_schema import MatrixDataFields
from .somegraphs_schema import MatrixDataLeaf
from .somegraphs_schema import MatrixDataSinks
from .somegraphs_schema import MatrixEntitiesData
from .somegraphs_schema import MatrixFields
from .somegraphs_schema import MatrixHoverLine
from .somegraphs_schema import MatrixHoverTexts
from .somegraphs_schema import MatrixHoverValues
from .somegraphs_schema import MatrixNames
from .somegraphs_schema import MatrixTitledData
from .somegraphs_schema import PartFields
from .somegraphs_schema import SchemaStruct
from .somegraphs_schema import SidePlacement
from .somegraphs_schema import Sinks
from .somegraphs_schema import SizesConfigurationFields
from .somegraphs_schema import Tree
from .somegraphs_schema import VectorDataFields
from .somegraphs_schema import VectorDataLeaf
from .somegraphs_schema import VectorDataSinks
from .somegraphs_schema import VectorEntitiesData
from .somegraphs_schema import VectorFields
from .somegraphs_schema import VectorHoverLine
from .somegraphs_schema import VectorHoverTexts
from .somegraphs_schema import VectorHoverValues
from .somegraphs_schema import VectorOnlyData
from .somegraphs_schema import VectorTitledData

__all__ = ["SchemaSourcesBodies"]

# A struct of the schema, whose clone is of its own class.
_Struct = TypeVar("_Struct", bound=SchemaStruct)


class SchemaSourcesBodies:
    """
    The bodies of the puts, gets, copies and visits of the generated module of the schema. Each is given the arguments
    which the function checked, so it checks only what it can't know before it walks the sinks (e.g. a sink of a matrix
    given to a put of a value per entity).
    """

    def visit_data_sinks(self, visitor: Callable[[DataLeaf], None], sinks: Sinks) -> None:
        """The body of ``visit_data_sinks``."""
        for leaf in _sinks_leaves(sinks):
            if isinstance(leaf, DataLeaf):
                visitor(leaf)

    def visit_configuration_sinks(self, visitor: Callable[[ConfigurationLeaf], None], sinks: Sinks) -> None:
        """The body of ``visit_configuration_sinks``."""
        for leaf in _sinks_leaves(sinks):
            if isinstance(leaf, ConfigurationLeaf):
                visitor(leaf)

    def visit_graph_parts(self, visitor: Callable[[Any], None], target: Sinks | Graph) -> None:
        """
        The body of ``visit_graph_parts``. The walk doesn't go into a ``LegendConfiguration`` either. For example, this
        hides every legend of a graph:

        .. code-block:: python

            def hide_legend(part: Any) -> None:
                if isinstance(part, ColorsConfiguration | SizesConfiguration | LinesGraphConfiguration):
                    part.legend = LegendConfiguration()

            visit_graph_parts(hide_legend, graph)
        """
        visited: dict[int, Any] = {}
        for part in _sinks_collection(target):
            _visit_part(visitor, part, visited)

    def put_vector_data(
        self,
        sinks: VectorDataSinks,
        value_per_entry: npt.NDArray[Any],
        *,
        title: str | None,
        hover_title: str | None | EllipsisType,
        hover_format: HoverFormat | None,
        is_hovered: bool,
    ) -> None:
        """The body of ``put_vector_data``."""
        line_title = title if isinstance(hover_title, EllipsisType) else hover_title

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, VectorTitledData):
                leaf.vector = value_per_entry
                leaf.title = title
            elif isinstance(leaf, VectorOnlyData):
                # The values of a data-only view have no title, so the title only titles the hover line of the entities.
                leaf.vector = value_per_entry
            elif isinstance(leaf, VectorEntitiesData):
                if is_hovered:
                    _add_vector_hover_line(
                        leaf, VectorHoverValues(values=value_per_entry, title=line_title, hover_format=hover_format)
                    )
            elif not isinstance(leaf, ArrangementData):
                # The arrangement of a heatmap side is written through its own views (its groups, its subgroups).
                raise _matrix_sink_error(leaf)

        self.visit_data_sinks(put_into, sinks)

    def put_vector_names_data(self, sinks: VectorDataSinks, name_per_entry: npt.NDArray[Any]) -> None:
        """The body of ``put_vector_names_data``."""

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, VectorEntitiesData):
                _put_entities_names(leaf, name_per_entry)
            elif isinstance(leaf, MatrixDataLeaf):
                raise _matrix_sink_error(leaf)

        self.visit_data_sinks(put_into, sinks)

    def get_vector_names_data(self, sinks: VectorDataSinks) -> npt.NDArray[Any] | None:
        """The body of ``get_vector_names_data``."""
        names: npt.NDArray[Any] | None = None
        for leaf in _sinks_leaves(sinks):
            if isinstance(leaf, VectorEntitiesData):
                names = _merged_names(names, leaf.names)
        return names

    def put_vector_mask_data(self, sinks: VectorDataSinks, is_shown_per_entry: npt.NDArray[np.bool_]) -> None:
        """The body of ``put_vector_mask_data``."""

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, VectorEntitiesData):
                leaf.mask = is_shown_per_entry
            elif isinstance(leaf, MatrixDataLeaf):
                raise _matrix_sink_error(leaf)

        self.visit_data_sinks(put_into, sinks)

    def put_vector_order_data(self, sinks: VectorDataSinks, order: npt.NDArray[np.integer[Any]]) -> None:
        """The body of ``put_vector_order_data``."""

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, VectorEntitiesData):
                leaf.order = order
            elif isinstance(leaf, MatrixDataLeaf):
                raise _matrix_sink_error(leaf)

        self.visit_data_sinks(put_into, sinks)

    def put_vector_tree_data(self, sinks: VectorDataSinks, hclust: Tree | None) -> None:
        """The body of ``put_vector_tree_data``."""

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, ArrangementData):
                leaf.hclust = hclust
            elif isinstance(leaf, MatrixDataLeaf):
                raise _matrix_sink_error(leaf)

        self.visit_data_sinks(put_into, sinks)

    def put_matrix_data(
        self,
        sinks: MatrixDataSinks,
        value_per_row_per_column: npt.NDArray[np.number[Any]],
        *,
        title: str | None,
        hover_title: str | None | EllipsisType,
        hover_format: HoverFormat | None,
    ) -> None:
        """The body of ``put_matrix_data``."""
        line_title = title if isinstance(hover_title, EllipsisType) else hover_title

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, MatrixTitledData):
                leaf.matrix = value_per_row_per_column
                leaf.title = title
            elif isinstance(leaf, MatrixEntitiesData):
                _add_matrix_hover_line(
                    leaf,
                    MatrixHoverValues(values=value_per_row_per_column, title=line_title, hover_format=hover_format),
                )
            else:
                raise ValueError(f"can't put a value per matrix entry into a vector sink: {type(leaf).__name__}")

        self.visit_data_sinks(put_into, sinks)

    def put_matrix_names_data(
        self, sinks: MatrixDataSinks, *, name_per_row: npt.NDArray[Any], name_per_column: npt.NDArray[Any]
    ) -> None:
        """The body of ``put_matrix_names_data``."""
        for data_fields in _matrix_data_fields(sinks, "name"):
            _put_entities_names(data_fields.rows_entities, name_per_row)
            _put_entities_names(data_fields.columns_entities, name_per_column)

    def get_matrix_names_data(self, sinks: MatrixDataSinks) -> MatrixNames:
        """The body of ``get_matrix_names_data``."""
        name_per_row: npt.NDArray[Any] | None = None
        name_per_column: npt.NDArray[Any] | None = None
        for data_fields in _matrix_data_fields(sinks, "get the names of"):
            name_per_row = _merged_names(name_per_row, data_fields.rows_entities.names)
            name_per_column = _merged_names(name_per_column, data_fields.columns_entities.names)
        return MatrixNames(name_per_row=name_per_row, name_per_column=name_per_column)

    def put_entities_data(self, sinks: VectorDataSinks, source: VectorEntitiesData) -> None:
        """The body of ``put_entities_data``."""

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, VectorEntitiesData):
                leaf.names = source.names
                leaf.hover_lines = [_clone_sharing_data(line) for line in source.hover_lines]
                leaf.mask = source.mask
                leaf.order = source.order
            elif isinstance(leaf, MatrixDataLeaf):
                raise _matrix_sink_error(leaf)

        self.visit_data_sinks(put_into, sinks)

    def put_arrangement_data(self, sinks: VectorDataSinks, source: ArrangementData) -> None:
        """The body of ``put_arrangement_data``."""

        def put_into(leaf: DataLeaf) -> None:
            if isinstance(leaf, ArrangementData):
                leaf.hclust = source.hclust
                leaf.groups = _clone_sharing_data(source.groups)
                leaf.subgroups = _clone_sharing_data(source.subgroups)
                leaf.order_by = _clone_sharing_data(source.order_by)
                leaf.arrange_by = source.arrange_by
            elif isinstance(leaf, MatrixDataLeaf):
                raise _matrix_sink_error(leaf)

        self.visit_data_sinks(put_into, sinks)

    def put_placement(self, target: HeatmapSide, placement: SidePlacement) -> None:
        """
        The body of ``put_placement``. It clears the inputs of the side which computed its own placement: the
        ``tree_source``, ``order_source``, ``linkage`` and ``metric`` of its configuration (the sources are inferred
        from the given order and tree instead), the ``arrange_by`` matrix of its arrangement (which nothing is clustered
        by), the ``order_by`` values of its arrangement (which the order replaces), and its groups if its ``groups_gap``
        is 0, and likewise its subgroups if its ``subgroups_gap`` is 0 (groups which are drawn as gaps are kept).
        """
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

    def copy_entities(self, *, destination: VectorDataSinks, source: HeatmapSide) -> None:
        """The body of ``copy_entities``."""
        self.put_entities_data(destination, source.data().entities)

    def copy_arrangement(self, *, destination: VectorDataSinks, source: HeatmapSide) -> None:
        """The body of ``copy_arrangement``."""
        self.put_arrangement_data(destination, source.data().arrangement)

    def copy_annotations(self, *, destination: HeatmapSide, source: HeatmapSide) -> None:
        """
        The body of ``copy_annotations``. Each annotation is a new struct, which shares the arrays of the source's.
        """
        destination_data = destination.data()
        source_data = source.data()
        destination_data.annotations = [_clone_sharing_data(annotation) for annotation in source_data.annotations]
        destination_data.annotations_order = source_data.annotations_order

    def copy_configuration(self, *, destination: HeatmapSide, source: HeatmapSide) -> None:
        """The body of ``copy_configuration``. The side's configuration becomes a clone of the source's."""
        configuration = _clone_sharing_data(source.configuration())
        if destination.is_rows:
            destination.graph.configuration.rows = configuration
        else:
            destination.graph.configuration.columns = configuration

    def copy_side(self, *, destination: HeatmapSide, source: HeatmapSide, placement: SidePlacement) -> None:
        """
        The body of ``copy_side``. The ``placement`` is the source's (its :py:obj:`HeatmapSide.placement`), as it was
        before the copy. When both sides are in one graph, the copy changes the source's graph too, so take its
        placement first.
        """
        self.copy_entities(destination=destination, source=source)
        self.copy_arrangement(destination=destination, source=source)
        self.copy_annotations(destination=destination, source=source)
        self.copy_configuration(destination=destination, source=source)
        self.put_placement(destination, placement)


# A clone of a value of a struct of the schema, which shares its data. Every struct which it holds is a new value of its
# class, and so is every list of structs. Every other array, and every matrix, is the value's own. Each new struct
# checks its fields, as its constructor does.
def _clone_sharing_data(value: _Struct) -> _Struct:
    return type(value)(**{name: _cloned_field(getattr(value, name)) for name in value.__match_args__})


# The value of a field of a clone which shares the data (see ``_clone_sharing_data``).
def _cloned_field(value: Any) -> Any:
    if isinstance(value, SchemaStruct):
        return _clone_sharing_data(value)
    if isinstance(value, list):
        return [_cloned_field(element) for element in value]
    return value


# Add a hover ``line`` to vector ``entities``, after checking it has the size of their existing lines. The list of lines
# is a new one, since a list in a graph is never changed in place.
def _add_vector_hover_line(entities: VectorEntitiesData, line: VectorHoverLine) -> None:
    if len(entities.hover_lines) > 0:
        _check_hover_line_size(_vector_hover_line_size(entities.hover_lines[0]), _vector_hover_line_size(line))
    entities.hover_lines = [*entities.hover_lines, line]


# Add a hover ``line`` to the cells of a matrix, after checking it has the size of their existing lines.
def _add_matrix_hover_line(entities: MatrixEntitiesData, line: MatrixHoverLine) -> None:
    if len(entities.hover_lines) > 0:
        _check_hover_line_size(_matrix_hover_line_size(entities.hover_lines[0]), _matrix_hover_line_size(line))
    entities.hover_lines = [*entities.hover_lines, line]


# Fail unless the ``added_size`` of a hover line is the ``existing_size`` of the lines the entities already have.
def _check_hover_line_size(existing_size: int | str, added_size: int | str) -> None:
    if added_size != existing_size:
        raise ValueError(
            f"invalid size of added hovers: {added_size}\nis different from size of existing hovers: {existing_size}"
        )


# The number of entities of a vector hover line.
def _vector_hover_line_size(line: VectorHoverLine) -> int:
    if isinstance(line, VectorHoverTexts):
        return len(line.texts)
    assert isinstance(line, VectorHoverValues)
    return len(line.values)


# The size of a matrix hover line, as ``rows x columns``.
def _matrix_hover_line_size(line: MatrixHoverLine) -> str:
    if isinstance(line, MatrixHoverTexts):
        rows, columns = line.texts.shape
    else:
        assert isinstance(line, MatrixHoverValues)
        rows, columns = line.values.shape
    return f"{rows} x {columns}"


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


# The error of a matrix ``leaf`` given to a put of a value per entity.
def _matrix_sink_error(leaf: DataLeaf) -> ValueError:
    return ValueError(f"can't put a value per entity into a matrix sink: {type(leaf).__name__}")


# Name the ``entities``, unless they already have other names.
def _put_entities_names(entities: VectorEntitiesData, name_per_entry: npt.NDArray[Any]) -> None:
    if entities.names is not None and not np.array_equal(entities.names, name_per_entry):
        raise ValueError(
            f"the names: {_names_text(name_per_entry)}\n"
            f"differ from the names the entities already have: {_names_text(entities.names)}"
        )
    entities.names = name_per_entry


# Some names as a JSON array, for errors.
def _names_text(names: npt.ArrayLike) -> str:
    return json.dumps([str(name) for name in np.asarray(names)])
