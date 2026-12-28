"""
Write numbers as text, as SomeGraphs.js writes them in hovers. Each function rounds the exact binary value of the
number. A tie rounds away from zero (e.g. ``0.125`` to ``0.13`` with 2 digits). A value which rounds to zero has no sign
(never ``-0.00``). A value which isn't finite is ``NaN``, ``Inf`` or ``-Inf``. A large number has all its digits (never
``1e+21``).

This is the port of ``ts/src/render/number_texts.ts`` of somegraphsts. The helpers' fixture checks they write the same
texts. These are the bodies of the generated fronts (see ``helper_bodies``), which check the arguments' types, so they
aren't exported. They check only what the fronts can't: which digits are given, and their least values.
"""

import math
import re

from . import somegraphs_schema as schema

__all__: list[str] = []

# The groups of digits of the integer part of a number's text: each place which whole groups follow.
_INTEGER_GROUPS = re.compile(f"(?<=[0-9])(?=(?:[0-9]{{{schema._DIGITS_PER_GROUP}}})+$)")

# The groups of digits of the fraction part of a number's text, the last of which may be shorter.
_FRACTION_GROUPS = re.compile(f".{{1,{schema._DIGITS_PER_GROUP}}}")

# The parts of the text of a number: its sign, its integer digits, its fraction digits (if any), and what follows.
_NUMBER_PARTS = re.compile(r"^([+-]?)([0-9]+)(?:\.([0-9]+))?(.*)$", re.DOTALL)


def number_text(
    value: float, *, digits: int | None = None, sigdigits: int | None = None, separated: bool = True
) -> str:
    """
    The ``value`` as text. Exactly one of ``digits`` and ``sigdigits`` must be given.

    With ``digits``, the text has a fixed number of digits after the decimal point (e.g. ``0.01`` for ``0.012345`` with
    2 digits).

    With ``sigdigits``, the text has that many significant digits (e.g. ``0.0123`` for ``0.012345`` with 3 digits). It
    has as many digits after the decimal point as these need, so trailing zeros are kept (e.g. ``25.0`` for ``25`` with
    3 digits). It never uses scientific notation (e.g. ``1230`` for ``1234`` with 3 digits).

    If ``separated`` (the default), the digits are grouped by 3, with a narrow no-break space, on both sides of the
    decimal point (e.g. ``12 345.678 9``, or ``0.000 123``). This is a no-op for short numbers.

    Raises a ``ValueError`` if not exactly one of ``digits`` and ``sigdigits`` is given, or if it is too low.
    """
    return _checked_number_text("number_text", value, digits=digits, sigdigits=sigdigits, separated=separated)


def percent_text(
    value: float, *, digits: int | None = None, sigdigits: int | None = None, separated: bool = True
) -> str:
    """
    The ``value`` (a fraction) as a percent: the :py:func:`number_text` of the percent (100 times the value), with the
    same keywords, followed by ``%`` (e.g. ``25.0%`` for ``0.25`` with 1 digit, or ``0.123%`` for ``0.00123`` with 3
    significant digits). A value which isn't finite has no ``%``.

    Raises a ``ValueError`` if not exactly one of ``digits`` and ``sigdigits`` is given, or if it is too low.
    """
    text = _checked_number_text("percent_text", 100 * value, digits=digits, sigdigits=sigdigits, separated=separated)
    return f"{text}{schema._PERCENT_SIGN}" if math.isfinite(value) else text


def scientific_text(value: float, *, digits: int, separated: bool = True) -> str:
    """
    The ``value`` in scientific notation, with ``digits`` digits after the decimal point, and an exponent of at least 2
    digits (e.g. ``1.23e-02`` for ``0.012345`` with 2 digits). The digits of the mantissa are ``separated`` (by
    default) as in :py:func:`number_text`. Those of the exponent never are.

    Raises a ``ValueError`` if the ``digits`` isn't an integer of at least 0.
    """
    digits = _checked_at_least("scientific_text.digits", digits, 0)
    special = _special_text(value)
    if special is not None:
        return special
    scaled = 0
    power = 0
    if value != 0:
        decimals = _digits_decimals(value, digits + 1)
        scaled = _round_scaled(value, decimals)
        power = digits - decimals
    mantissa = _place_point(scaled, digits)
    exponent = f"{'-' if power < 0 else '+'}{str(abs(power)).rjust(schema._EXPONENT_DIGITS, '0')}"
    return f"{_separate_digits(mantissa) if separated else mantissa}{schema._EXPONENT_MARK}{exponent}"


def _checked_number_text(name: str, value: float, *, digits: int | None, sigdigits: int | None, separated: bool) -> str:
    # The ``number_text`` of a ``value``, whose keywords are checked as those of the function ``name``.
    digits, sigdigits = _checked_number_digits(name, digits, sigdigits)
    special = _special_text(value)
    if special is not None:
        return special
    if digits is not None:
        text = _place_point(_round_scaled(value, digits), digits)
    elif value == 0:
        assert sigdigits is not None
        text = _place_point(0, sigdigits - 1)
    else:
        assert sigdigits is not None
        decimals = _digits_decimals(value, sigdigits)
        text = _place_point(_round_scaled(value, decimals), decimals)
    return _separate_digits(text) if separated else text


def _checked_number_digits(name: str, digits: int | None, sigdigits: int | None) -> tuple[int | None, int | None]:
    # Check the numbers of digits of the keywords of the function ``name``: exactly one of the ``digits`` (an integer,
    # at least 0) and the ``sigdigits`` (an integer, at least 1).
    if (digits is None) == (sigdigits is None):
        raise ValueError(f"{name}: not exactly one of digits and sigdigits")
    if digits is not None:
        return (_checked_at_least(f"{name}.digits", digits, 0), None)
    assert sigdigits is not None
    return (None, _checked_at_least(f"{name}.sigdigits", sigdigits, 1))


def _checked_at_least(path: str, value: int, minimum: int) -> int:
    # Check that a number of digits (an integer, as the front checked) is at least the ``minimum``.
    if value < minimum:
        raise ValueError(f"{path}: expected an integer of at least {minimum}, got: {value!r}")
    return value


def _special_text(value: float) -> str | None:
    # The text of a ``value`` which isn't finite, or ``None`` for a finite one.
    if math.isnan(value):
        return schema._NAN_TEXT
    if math.isinf(value):
        return schema._INFINITY_TEXT if value > 0 else schema._NEGATIVE_INFINITY_TEXT
    return None


def _round_scaled(value: float, decimals: int) -> int:
    # The (finite) ``value`` times ``10 ** decimals``, rounded to an integer, with ties away from zero. This is exact:
    # it uses the exact rational value of the binary number.
    numerator, denominator = float(value).as_integer_ratio()
    if decimals >= 0:
        numerator *= 10**decimals
    else:
        denominator *= 10**-decimals
    magnitude = abs(numerator)
    rounded, remainder = divmod(magnitude, denominator)
    if 2 * remainder >= denominator:
        rounded += 1
    return -rounded if numerator < 0 else rounded


def _digits_decimals(value: float, digits: int) -> int:
    # The ``decimals`` for which the (nonzero, finite) ``value`` times ``10 ** decimals``, rounded, has exactly
    # ``digits`` digits. A floating estimate is corrected exactly, so it can't change the result.
    decimals = digits - 1 - math.floor(math.log10(abs(value)))
    while True:
        magnitude = abs(_round_scaled(value, decimals))
        if magnitude >= 10**digits:
            decimals -= 1
        elif magnitude < 10 ** (digits - 1):
            decimals += 1
        else:
            return decimals


def _place_point(scaled: int, decimals: int) -> str:
    # The text of ``scaled * 10 ** -decimals``: a point before the last ``decimals`` digits, or trailing zeros if
    # ``decimals`` is negative. A zero has no sign.
    sign = "-" if scaled < 0 else ""
    digits = str(abs(scaled))
    if decimals <= 0:
        return sign + (digits if digits == "0" else digits + "0" * -decimals)
    padded_digits = digits.rjust(decimals + 1, "0")
    return f"{sign}{padded_digits[:-decimals]}.{padded_digits[-decimals:]}"


def _separate_digits(text: str) -> str:
    # The ``text`` of a number, with its digits grouped by 3 on both sides of the decimal point: the integer digits from
    # the right, and the fraction digits from the left. What follows them (an exponent, a percent sign) is left as is.
    parts = _NUMBER_PARTS.match(text)
    assert parts is not None, f"not the text of a number: {text}"
    sign, integer, fraction, rest = parts.groups()
    grouped_integer = _INTEGER_GROUPS.sub(schema._DIGITS_SEPARATOR, integer)
    if fraction is None:
        return f"{sign}{grouped_integer}{rest}"
    return f"{sign}{grouped_integer}.{schema._DIGITS_SEPARATOR.join(_FRACTION_GROUPS.findall(fraction))}{rest}"
