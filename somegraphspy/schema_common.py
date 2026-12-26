"""
The helpers of the generated types which aren't graph methods (for internal use until ``common`` takes them): the hover
formats, the categorical palette of some values, and whether a field of a configuration is specified or drawn.

This is the port of the helpers of ``ts/src/render/number_texts.ts``, ``ts/src/render/common.ts`` and
``ts/src/render/graphs.ts`` of somegraphsts. The helpers' fixture checks they do the same. A palette is never looked
into here: SomeGraphs.js expands a ``ComputedCategoricalPalette`` when it draws the graph.
"""

import math
from types import EllipsisType
from typing import Any
from typing import List
from typing import Sequence

import numpy.typing as npt

from . import somegraphs_schema as schema
from .schema_number_texts import _checked_at_least
from .schema_number_texts import _checked_number_digits

__all__: List[str] = []

# The facts of an axis which may hide its fields (see ``_AXIS_FACTS`` of the generated module).
_AXIS_FACT_NAMES = ("no_title", "no_ticks", "not_numeric", "not_positioned")


def number_format(
    *, digits: int | None = None, sigdigits: int | None = None, separated: bool = True
) -> schema.NumberFormat:
    """
    A hover format showing each value as its ``number_text`` with these keywords. A fixed number of ``digits`` suits a
    linear scale, and ``sigdigits`` suits a log scale.

    Raises a ``ValueError`` if not exactly one of ``digits`` and ``sigdigits`` is given, or if it is too low.
    """
    digits, sigdigits = _checked_number_digits("number_format", digits, sigdigits)
    return schema.NumberFormat(digits=digits, sigdigits=sigdigits, separated=separated)


def percent_format(
    *, digits: int | None = None, sigdigits: int | None = None, separated: bool = True
) -> schema.PercentFormat:
    """
    A hover format showing each value (a fraction) as its ``percent_text`` with these keywords. This matches an axis
    whose ``scale.percent`` is set.

    Raises a ``ValueError`` if not exactly one of ``digits`` and ``sigdigits`` is given, or if it is too low.
    """
    digits, sigdigits = _checked_number_digits("percent_format", digits, sigdigits)
    return schema.PercentFormat(digits=digits, sigdigits=sigdigits, separated=separated)


def scientific_format(*, digits: int, separated: bool = True) -> schema.ScientificFormat:
    """
    A hover format showing each value as its ``scientific_text`` with these keywords.

    Raises a ``ValueError`` if the ``digits`` isn't an integer of at least 0.
    """
    return schema.ScientificFormat(digits=_checked_at_least("scientific_format.digits", digits, 0), separated=separated)


def log_hover_format(
    hover_format: schema.HoverFormat, *, log_base: schema.LogBase | None, percent: bool = False
) -> schema.HoverFormat:
    """
    A hover format showing each value by the ``hover_format``, followed by its exponent in the ``log_base``, marked as
    the ticks of a ``Log2Base`` axis are. This matches an axis or a color scale with this ``log_base``. If ``percent``,
    the exponent is of the percent, as for an axis whose ``scale.percent`` is set. The exponent has 2 digits after the
    decimal point. A value which isn't positive has no exponent. Without a ``log_base``, this is just the
    ``hover_format``, so it may wrap any hover format.

    Raises a ``ValueError`` if the ``hover_format`` has an exponent already, and there is a ``log_base``.
    """
    if log_base is None:
        return hover_format
    if not isinstance(hover_format, schema.BaseHoverFormat):
        raise ValueError("log_hover_format.hover_format: has an exponent already")
    return schema.LogFormat(format=hover_format, log_base=log_base, percent=percent)


def categorical_palette(
    values: npt.ArrayLike,
    *,
    palette: schema.NumericPalette | str | Sequence[tuple[Any, Any]] | EllipsisType = ...,
    empty_color: str | None | EllipsisType = ...,
) -> schema.ComputedCategoricalPalette:
    """
    A categorical palette of some ``values`` (in any order, possibly repeated), whose colors are taken from the
    ``palette`` (by default, the named palette ``HSV``) when the graph is drawn. The empty value gets the
    ``empty_color`` (by default, ``EMPTY_CATEGORY_COLOR``). It is only checked then.
    """
    return schema.ComputedCategoricalPalette(
        categories=values,
        palette=palette,
        empty_color=schema.EMPTY_CATEGORY_COLOR if isinstance(empty_color, EllipsisType) else empty_color,
    )


def is_specified_field(configuration: schema.AbstractGraphConfiguration, *, path: str) -> bool:
    """
    Whether the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of the ``configuration`` of a graph is
    specified. That is, whether it differs from the same field of the default configuration of the same kind of graph.

    Raises a ``ValueError`` if the configuration has no field at the ``path``.
    """
    return not _is_same(_field_value(configuration, path), _field_value(type(configuration)(), path))


def is_relevant_field(configuration: schema.AbstractGraphConfiguration, *, path: str) -> bool:
    """
    Whether a graph draws the field at the ``path`` (e.g., ``"density_axis.ticks_font.size"``) of its
    ``configuration``. Specifying a field which isn't relevant is an error. Only the leaf fields of the axes are
    checked; any other field is relevant.

    Each kind of graph says, for each of its axes, whether it has a title, whether it has ticks, whether it is numeric,
    and whether it is positioned. The ``scale`` fields are relevant for a numeric axis. So are its ``show_grid``, and
    its ``grid_color`` if the ``show_grid`` is set. The ``show_ticks`` is relevant for an axis with ticks. If it is set,
    so are the ``ticks_angle`` and the ``ticks_font``, and the ``scale.ticks_digits`` of a numeric axis. The
    ``position`` and ``position_value`` are relevant for a positioned axis. The ``title`` and ``title_font`` are
    relevant for an axis with a title.

    Raises a ``ValueError`` if the ``path`` is in an axis, but isn't a leaf field of the axis.
    """
    axis_field, *axis_path_fields = path.split(".")
    axis = getattr(configuration, axis_field) if axis_field in type(configuration).__match_args__ else None
    if len(axis_path_fields) == 0 or not isinstance(axis, schema.AxisConfiguration):
        return True
    axis_path = ".".join(axis_path_fields)
    hiders = dict(schema._AXIS_FIELD_HIDERS).get(axis_path)
    if hiders is None:
        raise ValueError(f"not a leaf field of an axis: {path}")
    facts = _axis_facts(configuration, axis_field)
    for hider in hiders:
        if hider in _AXIS_FACT_NAMES:
            if hider in facts:
                return False
        elif hider == "ticks_hidden":
            if not axis.show_ticks:
                return False
        else:
            assert hider == "grid_hidden", f"unknown hider of an axis field: {hider}"
            if not axis.show_grid:
                return False
    return True


def _axis_facts(configuration: schema.AbstractGraphConfiguration, axis_field: str) -> set[str]:
    # The facts which hold of an axis of a graph (see ``_AXIS_FACTS`` of the generated module).
    conditions = schema._AXIS_FACTS[type(configuration).__name__][axis_field]
    return {fact for fact, condition in conditions.items() if _is_axis_fact_condition(configuration, condition)}


def _is_axis_fact_condition(configuration: schema.AbstractGraphConfiguration, condition: str) -> bool:
    # Whether the condition of a fact of an axis holds for the configuration of a graph.
    if condition == "always":
        return True
    if condition == "separate":
        return _is_separate_distributions(configuration)
    if condition == "overlay":
        return not _is_separate_distributions(configuration)
    assert condition == "no_density_scale", f"unknown condition of an axis fact: {condition}"
    assert isinstance(
        configuration, (schema.DistributionGraphConfiguration, schema.DistributionsGraphConfiguration)
    ), f"no distribution style in {type(configuration).__name__}"
    return configuration.distribution.style not in schema._DENSITY_STYLES


def _is_separate_distributions(configuration: schema.AbstractGraphConfiguration) -> bool:
    # Whether the configuration is of distributions which are drawn separately.
    return isinstance(configuration, schema.DistributionsGraphConfiguration) and configuration.sub_graphs.separate


def _field_value(value: Any, path: str) -> Any:
    # The value of the field at the dotted ``path`` in a ``value``.
    for field in path.split("."):
        if not isinstance(value, schema.SchemaStruct) or field not in type(value).__match_args__:
            raise ValueError(f"not a field of the configuration: {path}")
        value = getattr(value, field)
    return value


def _is_same(left: Any, right: Any) -> bool:
    # Whether two values of a field are the same value, as JavaScript's ``Object.is`` says: a struct or an array is only
    # the same as itself, a ``NaN`` is the same as a ``NaN``, and ``0.0`` isn't the same as ``-0.0``.
    if _is_number(left) and _is_number(right):
        left_number = float(left)
        right_number = float(right)
        if math.isnan(left_number) or math.isnan(right_number):
            return math.isnan(left_number) and math.isnan(right_number)
        return left_number == right_number and math.copysign(1.0, left_number) == math.copysign(1.0, right_number)
    if isinstance(left, (bool, str)) or left is None:
        return type(left) is type(right) and left == right
    return left is right


def _is_number(value: Any) -> bool:
    # Whether a value of a field is a number (JavaScript has one kind of number, so an int is a float).
    return isinstance(value, (int, float)) and not isinstance(value, bool)
