"""
The bodies of the helpers: the functions of the schema's functions file which aren't graph operations. Each generated
front (e.g. :py:func:`somegraphspy.somegraphs_schema.number_text`) checks its arguments, and calls its body here, with
all of them (a left out computed default as ``...``). The bodies check only what the fronts can't (e.g. that exactly
one of ``digits`` and ``sigdigits`` is given). This is the port of ``ts/src/helper_bodies.ts`` of somegraphsts.
"""

from collections.abc import Mapping
from types import EllipsisType
from typing import Any

import numpy.typing as npt

from . import common
from . import export_driver
from . import number_texts
from . import somegraphs_schema as schema
from . import templates

__all__ = ["HelperBodies"]


class HelperBodies:
    """
    The bodies of the helpers, which ``GraphOperationsCode`` (the object the generated module calls) includes.
    """

    def number_text(self, value: float, *, digits: int | None, sigdigits: int | None, separated: bool) -> str:
        """The body of :py:func:`number_text`."""
        return number_texts.number_text(value, digits=digits, sigdigits=sigdigits, separated=separated)

    def percent_text(self, value: float, *, digits: int | None, sigdigits: int | None, separated: bool) -> str:
        """The body of :py:func:`percent_text`."""
        return number_texts.percent_text(value, digits=digits, sigdigits=sigdigits, separated=separated)

    def scientific_text(self, value: float, *, digits: int, separated: bool) -> str:
        """The body of :py:func:`scientific_text`."""
        return number_texts.scientific_text(value, digits=digits, separated=separated)

    def number_format(self, *, digits: int | None, sigdigits: int | None, separated: bool) -> schema.NumberFormat:
        """The body of :py:func:`number_format`."""
        return common.number_format(digits=digits, sigdigits=sigdigits, separated=separated)

    def percent_format(self, *, digits: int | None, sigdigits: int | None, separated: bool) -> schema.PercentFormat:
        """The body of :py:func:`percent_format`."""
        return common.percent_format(digits=digits, sigdigits=sigdigits, separated=separated)

    def scientific_format(self, *, digits: int, separated: bool) -> schema.ScientificFormat:
        """The body of :py:func:`scientific_format`."""
        return common.scientific_format(digits=digits, separated=separated)

    def log_hover_format(
        self, hover_format: schema.HoverFormat, *, log_base: schema.LogBase | None, percent: bool
    ) -> schema.HoverFormat:
        """The body of :py:func:`log_hover_format`."""
        return common.log_hover_format(hover_format, log_base=log_base, percent=percent)

    def categorical_palette(
        self,
        values: npt.NDArray[Any],
        *,
        palette: schema.NumericPalette | EllipsisType,
        empty_color: str | None,
    ) -> schema.ComputedCategoricalPalette:
        """The body of :py:func:`categorical_palette`."""
        return common.categorical_palette(values, palette=palette, empty_color=empty_color)

    def is_relevant_field(self, configuration: schema.AbstractGraphConfiguration, *, path: str) -> bool:
        """The body of :py:func:`is_relevant_field`."""
        return common.is_relevant_field(configuration, path=path)

    def is_specified_field(self, configuration: schema.AbstractGraphConfiguration, *, path: str) -> bool:
        """The body of :py:func:`is_specified_field`."""
        return common.is_specified_field(configuration, path=path)

    def fill_template(
        self, template: str, *, parameters: Mapping[str, Any], purpose: schema.TemplatePurpose, axis: str | None
    ) -> str:
        """The body of :py:func:`fill_template`."""
        return templates.fill_template(template, parameters=parameters, purpose=purpose, axis=axis)

    def set_figure_defaults(
        self,
        *,
        format: schema.DrawingFormat | EllipsisType,  # pylint: disable=redefined-builtin
        directory: str | None | EllipsisType,
        draw_seconds_per_entry: float | EllipsisType,
    ) -> None:
        """The body of :py:func:`set_figure_defaults`."""
        common.set_figure_defaults(format=format, directory=directory, draw_seconds_per_entry=draw_seconds_per_entry)

    def default_figure_format(self) -> schema.DrawingFormat:
        """The body of :py:func:`default_figure_format`."""
        return common.default_figure_format()

    def default_figure_directory(self) -> str | None:
        """The body of :py:func:`default_figure_directory`."""
        return common.default_figure_directory()

    def default_draw_seconds_per_entry(self) -> float:
        """The body of :py:func:`default_draw_seconds_per_entry`."""
        return export_driver.default_draw_seconds_per_entry()
