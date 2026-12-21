"""
Graphs showing distributions. See the Julia
`documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html>`__ for details.
"""

# The enum values are named exactly as they are in Julia, so they are not UPPER_CASE. The data classes mirror the Julia
# structures, which share fields, so the classes repeat each other.
# pylint: disable=invalid-name,duplicate-code

from typing import Sequence

from .common import AbstractGraphConfiguration
from .common import AbstractGraphData
from .common import AxisConfiguration
from .common import BandsConfiguration
from .common import BandsData
from .common import FigureConfiguration
from .common import Graph
from .common import IntegersVector
from .common import LineConfiguration
from .common import SubGraphsConfiguration
from .common import Validated
from .common import ValuesOrientation
from .common import VectorEntitiesData
from .common import VectorValuesData
from .julia_import import DEFAULT
from .julia_import import DefaultValue
from .julia_import import JlEnum
from .julia_import import JlObject
from .julia_import import _from_julia
from .julia_import import _given
from .julia_import import _graph_type_name
from .julia_import import _optional_jl_obj
from .julia_import import jl
from .julia_import import register_jl_type
from .sources import AxisVectorFields
from .sources import PartFields

__all__ = [
    "DistributionConfiguration",
    "DistributionData",
    "DistributionGraph",
    "DistributionGraphConfiguration",
    "DistributionGraphData",
    "DistributionStyle",
    "DistributionsGraph",
    "DistributionsGraphConfiguration",
    "DistributionsGraphData",
    "distribution_graph",
    "distributions_graph",
]


class DistributionStyle(JlEnum):
    """
    The style used to show a distribution. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionStyle>`__
    for details.
    """

    #: Show the density of the distribution as a curve.
    CurveDistribution = "CurveDistribution"
    #: Show the density of the distribution as a symmetric violin.
    ViolinDistribution = "ViolinDistribution"
    #: Show the quantiles of the distribution as a box.
    BoxDistribution = "BoxDistribution"
    #: Show the quantiles of the distribution as a box, with the outlier values.
    BoxOutliersDistribution = "BoxOutliersDistribution"
    #: Show both a curve and a box.
    CurveBoxDistribution = "CurveBoxDistribution"
    #: Show both a violin and a box.
    ViolinBoxDistribution = "ViolinBoxDistribution"
    #: Show the distribution as a histogram.
    HistogramDistribution = "HistogramDistribution"
    #: Show the cumulative distribution.
    CumulativeDistribution = "CumulativeDistribution"


register_jl_type("DistributionStyle", DistributionStyle)


class DistributionConfiguration(Validated):
    """
    Configure how to show a distribution. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionConfiguration>`__
    for details.
    """

    #: Whether the values are shown in the vertical or the horizontal axis.
    values_orientation: ValuesOrientation
    #: The style used to show the distribution.
    style: DistributionStyle
    #: How to show the outline of the distribution.
    line: LineConfiguration
    #: Normalize the density (or the histogram counts).
    normalize: bool
    #: Show the cumulative distribution in descending order.
    cumulative_descending: bool
    #: The title of the names of the values drawn as points in their hovers, as ``title: name``.
    points_title: str | None

    def __init__(
        self,
        *,
        values_orientation: ValuesOrientation | DefaultValue = DEFAULT,
        style: DistributionStyle | DefaultValue = DEFAULT,
        line: LineConfiguration | DefaultValue = DEFAULT,
        normalize: bool | DefaultValue = DEFAULT,
        cumulative_descending: bool | DefaultValue = DEFAULT,
        points_title: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.DistributionConfiguration(
                **_given(
                    values_orientation=values_orientation,
                    style=style,
                    line=line,
                    normalize=normalize,
                    cumulative_descending=cumulative_descending,
                    points_title=points_title,
                )
            )
        )


register_jl_type("DistributionConfiguration", DistributionConfiguration)


class DistributionGraphConfiguration(AbstractGraphConfiguration):
    """
    Configure a graph showing a single distribution. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionGraphConfiguration>`__
    for details.
    """

    #: How to size the overall figure.
    figure: FigureConfiguration
    #: How to show the distribution.
    distribution: DistributionConfiguration
    #: The axis showing the values.
    value_axis: AxisConfiguration
    #: Bands partitioning the graph by the value axis.
    value_bands: BandsConfiguration
    #: The axis showing the density.
    density_axis: AxisConfiguration
    #: Bands partitioning the graph by the cumulative axis.
    cumulative_bands: BandsConfiguration

    def __init__(
        self,
        *,
        figure: FigureConfiguration | DefaultValue = DEFAULT,
        distribution: DistributionConfiguration | DefaultValue = DEFAULT,
        value_axis: AxisConfiguration | DefaultValue = DEFAULT,
        value_bands: BandsConfiguration | DefaultValue = DEFAULT,
        density_axis: AxisConfiguration | DefaultValue = DEFAULT,
        cumulative_bands: BandsConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.DistributionGraphConfiguration(
                **_given(
                    figure=figure,
                    distribution=distribution,
                    value_axis=value_axis,
                    value_bands=value_bands,
                    density_axis=density_axis,
                    cumulative_bands=cumulative_bands,
                )
            )
        )


register_jl_type("DistributionGraphConfiguration", DistributionGraphConfiguration)


class DistributionData(JlObject):
    """
    One distribution of a :py:obj:`DistributionGraphData` or a :py:obj:`DistributionsGraphData`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionData>`__
    for details.
    """

    #: The values whose distribution is shown; their title is the value axis title.
    values: VectorValuesData
    #: The names, hovers and mask of the values.
    points: VectorEntitiesData
    #: The name of the distribution.
    name: str | None
    #: Prefixed to the hover of each value.
    hover: str | None
    #: Whether to show the distribution at all (in a graph of multiple distributions).
    is_shown: bool
    #: The color of the distribution.
    color: str | None

    def __init__(
        self,
        *,
        values: VectorValuesData | DefaultValue = DEFAULT,
        points: VectorEntitiesData | DefaultValue = DEFAULT,
        name: str | None | DefaultValue = DEFAULT,
        hover: str | None | DefaultValue = DEFAULT,
        is_shown: bool | DefaultValue = DEFAULT,
        color: str | None | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.DistributionData(
                **_given(values=values, points=points, name=name, hover=hover, is_shown=is_shown, color=color)
            )
        )


register_jl_type("DistributionData", DistributionData)


class DistributionGraphData(AbstractGraphData):
    """
    The data of a graph showing a single distribution. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionGraphData>`__
    for details.
    """

    #: The title of the figure.
    figure_title: str | None
    #: The distribution to show.
    distribution: DistributionData
    #: Override the offsets of the value bands.
    value_bands: BandsData
    #: Override the offsets of the cumulative bands.
    cumulative_bands: BandsData

    def __init__(
        self,
        *,
        figure_title: str | None | DefaultValue = DEFAULT,
        distribution: DistributionData | DefaultValue = DEFAULT,
        value_bands: BandsData | DefaultValue = DEFAULT,
        cumulative_bands: BandsData | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.DistributionGraphData(
                **_given(
                    figure_title=figure_title,
                    distribution=distribution,
                    value_bands=value_bands,
                    cumulative_bands=cumulative_bands,
                )
            )
        )


register_jl_type("DistributionGraphData", DistributionGraphData)


class DistributionGraph(Graph):
    """
    A graph visualizing a single distribution. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionGraph>`__
    for details.
    """

    #: What to display.
    data: DistributionGraphData
    #: How to display it.
    configuration: DistributionGraphConfiguration

    def __init__(
        self,
        *,
        data: DistributionGraphData | DefaultValue = DEFAULT,
        configuration: DistributionGraphConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.DistributionGraph(**_given(data=data, configuration=configuration)))

    def distribution_axis_vector_fields(self) -> AxisVectorFields:
        """
        The data source view of the values of the distribution, along the ``value_axis``.
        """
        return _from_julia(jl.SomeGraphs.distribution_axis_vector_fields(self.jl_obj))

    def distribution_entities(self) -> VectorEntitiesData:
        """
        The entities of the points of the distribution.
        """
        return _from_julia(jl.SomeGraphs.distribution_entities(self.jl_obj))


register_jl_type(_graph_type_name("DistributionGraphData"), DistributionGraph)


def distribution_graph(
    *,
    figure_title: str | None | DefaultValue = DEFAULT,
    distribution: DistributionData | DefaultValue = DEFAULT,
    value_bands: BandsData | DefaultValue = DEFAULT,
    cumulative_bands: BandsData | DefaultValue = DEFAULT,
    configuration: DistributionGraphConfiguration | DefaultValue = DEFAULT,
) -> DistributionGraph:
    """
    Create a :py:obj:`DistributionGraph` by specifying only the :py:obj:`DistributionGraphData` fields (with an
    optional :py:obj:`DistributionGraphConfiguration`). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.distribution_graph>`__
    for details.
    """
    return DistributionGraph(
        data=DistributionGraphData(
            figure_title=figure_title,
            distribution=distribution,
            value_bands=value_bands,
            cumulative_bands=cumulative_bands,
        ),
        configuration=configuration,
    )


class DistributionsGraphConfiguration(AbstractGraphConfiguration):
    """
    Configure a graph showing multiple distributions. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionsGraphConfiguration>`__
    for details.
    """

    #: How to size the overall figure.
    figure: FigureConfiguration
    #: How to show each distribution.
    distribution: DistributionConfiguration
    #: The axis showing the values.
    value_axis: AxisConfiguration
    #: Bands partitioning the graph by the value axis.
    value_bands: BandsConfiguration
    #: The axis showing the density.
    density_axis: AxisConfiguration
    #: The axis listing the distributions.
    series_axis: AxisConfiguration
    #: Whether each distribution has a sub-graph of its own, the gap between them, and their minimal size.
    sub_graphs: SubGraphsConfiguration

    def __init__(
        self,
        *,
        figure: FigureConfiguration | DefaultValue = DEFAULT,
        distribution: DistributionConfiguration | DefaultValue = DEFAULT,
        value_axis: AxisConfiguration | DefaultValue = DEFAULT,
        value_bands: BandsConfiguration | DefaultValue = DEFAULT,
        density_axis: AxisConfiguration | DefaultValue = DEFAULT,
        series_axis: AxisConfiguration | DefaultValue = DEFAULT,
        sub_graphs: SubGraphsConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.DistributionsGraphConfiguration(
                **_given(
                    figure=figure,
                    distribution=distribution,
                    value_axis=value_axis,
                    value_bands=value_bands,
                    density_axis=density_axis,
                    series_axis=series_axis,
                    sub_graphs=sub_graphs,
                )
            )
        )


register_jl_type("DistributionsGraphConfiguration", DistributionsGraphConfiguration)


class DistributionsGraphData(AbstractGraphData):
    """
    The data of a graph showing multiple distributions. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionsGraphData>`__
    for details.
    """

    #: The title of the figure.
    figure_title: str | None
    #: The distributions to show.
    distributions: Sequence[DistributionData]
    #: The (1-based) order to show the distributions in.
    order: IntegersVector | None
    #: The title of the axis showing the density.
    density_axis_title: str | None
    #: The title of the axis listing the distributions.
    series_axis_title: str | None
    #: Override the offsets of the value bands.
    value_bands: BandsData

    def __init__(
        self,
        *,
        figure_title: str | None | DefaultValue = DEFAULT,
        distributions: Sequence[DistributionData] | DefaultValue = DEFAULT,
        order: IntegersVector | None | DefaultValue = DEFAULT,
        density_axis_title: str | None | DefaultValue = DEFAULT,
        series_axis_title: str | None | DefaultValue = DEFAULT,
        value_bands: BandsData | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(
            jl.SomeGraphs.DistributionsGraphData(
                **_given(
                    figure_title=figure_title,
                    distributions=distributions,
                    order=order,
                    density_axis_title=density_axis_title,
                    series_axis_title=series_axis_title,
                    value_bands=value_bands,
                )
            )
        )


register_jl_type("DistributionsGraphData", DistributionsGraphData)


class DistributionsGraph(Graph):
    """
    A graph visualizing multiple distributions. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.DistributionsGraph>`__
    for details.
    """

    #: What to display.
    data: DistributionsGraphData
    #: How to display it.
    configuration: DistributionsGraphConfiguration

    def __init__(
        self,
        *,
        data: DistributionsGraphData | DefaultValue = DEFAULT,
        configuration: DistributionsGraphConfiguration | DefaultValue = DEFAULT,
    ) -> None:
        super().__init__(jl.SomeGraphs.DistributionsGraph(**_given(data=data, configuration=configuration)))

    def distribution_part_fields(self, index: int) -> PartFields:
        """
        The data source view of the (1-based) ``index`` distribution. Its ``values`` are along the (shared)
        ``value_axis``.
        """
        return _from_julia(jl.SomeGraphs.distribution_part_fields(self.jl_obj, index=index))

    def add_distribution(self, distribution: DistributionData | DefaultValue = DEFAULT) -> PartFields:
        """
        Append a ``distribution`` (by default, an empty one) and return its view. Whatever the distribution leaves at
        its defaults can be set later, through the view or directly.
        """
        return _from_julia(jl.SomeGraphs.add_distribution_b(self.jl_obj, *_optional_jl_obj(distribution)))


register_jl_type(_graph_type_name("DistributionsGraphData"), DistributionsGraph)


def distributions_graph(
    *,
    figure_title: str | None | DefaultValue = DEFAULT,
    distributions: Sequence[DistributionData] | DefaultValue = DEFAULT,
    order: IntegersVector | None | DefaultValue = DEFAULT,
    density_axis_title: str | None | DefaultValue = DEFAULT,
    series_axis_title: str | None | DefaultValue = DEFAULT,
    value_bands: BandsData | DefaultValue = DEFAULT,
    configuration: DistributionsGraphConfiguration | DefaultValue = DEFAULT,
) -> DistributionsGraph:
    """
    Create a :py:obj:`DistributionsGraph` by specifying only the :py:obj:`DistributionsGraphData` fields (with an
    optional :py:obj:`DistributionsGraphConfiguration`). See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/distributions.html#SomeGraphs.Distributions.distributions_graph>`__
    for details.
    """
    return DistributionsGraph(
        data=DistributionsGraphData(
            figure_title=figure_title,
            distributions=distributions,
            order=order,
            density_axis_title=density_axis_title,
            series_axis_title=series_axis_title,
            value_bands=value_bands,
        ),
        configuration=configuration,
    )
