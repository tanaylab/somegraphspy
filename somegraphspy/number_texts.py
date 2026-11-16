"""
Write numbers as text, the same way in Python (by Julia) and in a browser. See the Julia
`documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/number_texts.html>`__ for details.
"""

from .julia_import import jl

__all__ = [
    "NUMBER_TEXTS_JAVASCRIPT",
    "number_text",
    "percent_text",
    "scientific_text",
]

#: The source of JavaScript functions giving the same text as the functions of this module, for the same value. See the
#: Julia
#: `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/number_texts.html#SomeGraphs.NumberTexts.NUMBER_TEXTS_JAVASCRIPT>`__
#: for details.
NUMBER_TEXTS_JAVASCRIPT = str(jl.SomeGraphs.NUMBER_TEXTS_JAVASCRIPT)


def number_text(
    value: float,
    *,
    digits: int | None = None,
    sigdigits: int | None = None,
    separated: bool = True,
) -> str:
    """
    The ``value`` as text, with either a fixed number of ``digits`` after the decimal point, or ``sigdigits``
    significant digits (keeping trailing zeros, and never in scientific notation). Exactly one of them must be given.
    If ``separated``, the digits are grouped by 3 with a narrow no-break space. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/number_texts.html#SomeGraphs.NumberTexts.number_text>`__
    for details.
    """
    return str(jl.SomeGraphs.number_text(value, digits=digits, sigdigits=sigdigits, separated=separated))


def percent_text(
    value: float,
    *,
    digits: int | None = None,
    sigdigits: int | None = None,
    separated: bool = True,
) -> str:
    """
    The ``value`` (a fraction) as a percent, by :py:func:`number_text` of the percent with the same keywords. See the
    Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/number_texts.html#SomeGraphs.NumberTexts.percent_text>`__
    for details.
    """
    return str(jl.SomeGraphs.percent_text(value, digits=digits, sigdigits=sigdigits, separated=separated))


def scientific_text(value: float, *, digits: int, separated: bool = True) -> str:
    """
    The ``value`` in scientific notation, with ``digits`` digits after the decimal point. The ``separated`` is as in
    :py:func:`number_text`. See the Julia
    `documentation <https://tanaylab.github.io/SomeGraphs.jl/v0.2.0/number_texts.html#SomeGraphs.NumberTexts.scientific_text>`__
    for details.
    """
    return str(jl.SomeGraphs.scientific_text(value, digits=digits, separated=separated))
