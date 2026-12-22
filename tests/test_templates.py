"""
The template filler's fixture of somegraphsts (see "The template filler's fixture" in its usage page): the filler fills
each case's template as expected, or refuses it.
"""

# pylint: disable=missing-function-docstring

import json
from pathlib import Path
from typing import Any

import pytest

from somegraphspy.templates import TemplateNames
from somegraphspy.templates import TemplatePart
from somegraphspy.templates import TemplatePurpose
from somegraphspy.templates import fill_template

# The cases of the template filler's fixture, one JSON file each.
CASE_PATHS = sorted((Path(__file__).parent / "fixtures" / "template_filler").glob("*.json"))


def _value(value: Any) -> Any:
    # A parameter's value from its JSON: a list of names, a part, a list of parts, or a string or a number as is.
    if isinstance(value, list):
        return [_value(part) for part in value]
    if isinstance(value, dict) and "names" in value:
        return TemplateNames(names=value["names"], counted=value["counted"])
    if isinstance(value, dict):
        return TemplatePart(
            templates={TemplatePurpose[purpose]: template for purpose, template in value["templates"].items()},
            parameters=_parameters(value["parameters"]),
        )
    return value


def _parameters(parameters: dict[str, Any]) -> dict[str, Any]:
    return {name: _value(value) for name, value in parameters.items()}


def _filled(inputs: dict[str, Any]) -> str:
    return fill_template(
        inputs["template"],
        parameters=_parameters(inputs["parameters"]),
        purpose=TemplatePurpose[inputs["purpose"]],
        axis=inputs["axis"],
    )


def test_cases_exist() -> None:
    assert len(CASE_PATHS) == 32


@pytest.mark.parametrize("path", CASE_PATHS, ids=lambda path: path.stem)
def test_case(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    if case.get("error", False):
        with pytest.raises(ValueError, match="in the template: "):
            _filled(case["inputs"])
    else:
        assert _filled(case["inputs"]) == case["expected"]


def test_wrong_value() -> None:
    with pytest.raises(ValueError, match="the parameter flag is a bool in the template: '{flag}'"):  # NOT F-STRING
        fill_template("{flag}", parameters={"flag": True}, purpose=TemplatePurpose.TitlePurpose)  # NOT F-STRING


def test_infinite_number() -> None:
    with pytest.raises(ValueError, match="the value inf of the parameter fold"):
        fill_template("{fold}", parameters={"fold": float("inf")}, purpose=TemplatePurpose.TitlePurpose)  # NOT F-STRING
