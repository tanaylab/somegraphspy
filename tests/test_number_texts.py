"""
Test the number texts: the same text as Julia's, for the same value.
"""

# pylint: disable=missing-function-docstring

import somegraphspy as sg

_SEPARATOR = "\N{NARROW NO-BREAK SPACE}"  # NOT F-STRING


def test_number_text() -> None:
    assert sg.number_text(0.125, digits=2) == "0.13"
    assert sg.number_text(1234.5, sigdigits=3, separated=False) == "1230"
    assert sg.number_text(12345.6789, digits=4) == f"12{_SEPARATOR}345.678{_SEPARATOR}9"


def test_percent_text() -> None:
    assert sg.percent_text(0.25, digits=1) == "25.0%"
    assert sg.percent_text(0.00123, sigdigits=3) == "0.123%"


def test_scientific_text() -> None:
    assert sg.scientific_text(0.012345, digits=2) == "1.23e-02"


def test_number_texts_javascript() -> None:
    assert "function number_text(" in sg.NUMBER_TEXTS_JAVASCRIPT
