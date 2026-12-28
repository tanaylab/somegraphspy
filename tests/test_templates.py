"""
The template filler's fixture of somegraphsts (see "The template filler's fixture" in its usage page): the filler fills
each case's template as expected, or refuses it.
"""

# pylint: disable=missing-function-docstring

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from somegraphspy import TemplateNames
from somegraphspy import TemplatePart
from somegraphspy import TemplatePurpose
from somegraphspy import fill_template

# The cases of the template filler's fixture, one JSON file each.
CASE_PATHS = sorted((Path(__file__).parent / "fixtures" / "template_filler").glob("*.json"))

# A template of the checks of the arguments' types.
GENE_TEMPLATE = "{gene}"  # NOT F-STRING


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


def test_fill_template_refuses_wrong_types() -> None:
    title = TemplatePurpose.TitlePurpose
    wrong_calls: list[tuple[dict[str, Any], str]] = [
        ({"template": 5}, r"^fill_template\.template: expected a str, got int: 5$"),
        (
            {"parameters": [("gene", "A")]},
            r"^fill_template\.parameters: expected a mapping from names to values, got list",
        ),
        ({"parameters": {1: "A"}}, r"^fill_template\.parameters: expected a mapping from names to values, got dict"),
        ({"purpose": "TitlePurpose"}, r"^fill_template\.purpose: expected a TemplatePurpose, got str: 'TitlePurpose'$"),
        ({"purpose": TemplatePurpose.FileNamePurpose, "axis": 5}, r"^fill_template\.axis: expected a str"),
    ]
    for wrong, message in wrong_calls:
        arguments: dict[str, Any] = {"template": GENE_TEMPLATE, "parameters": {"gene": "A"}, "purpose": title, **wrong}
        with pytest.raises(ValueError, match=message):
            fill_template(**arguments)
    assert fill_template(
        GENE_TEMPLATE, parameters={"gene": "A"}, purpose=TemplatePurpose.FileNamePurpose, axis="cell"
    ) == ("A.cells")


def test_template_names_and_parts_check_their_fields() -> None:
    assert TemplateNames(names=np.array(["A", "B"]), counted="types").names == ["A", "B"]
    for names, message in ((5, "^names: expected a sequence, got int: 5$"), ("AB", "^names: expected a sequence")):
        with pytest.raises(ValueError, match=message):
            TemplateNames(names=names, counted="types")  # type: ignore
    with pytest.raises(ValueError, match=r"^names\[1\]: expected a str, got int: 2$"):
        TemplateNames(names=["A", 2], counted="types")  # type: ignore
    with pytest.raises(ValueError, match="^counted: expected a str, got int: 3$"):
        TemplateNames(names=["A"], counted=3)  # type: ignore
    part = TemplatePart(templates={TemplatePurpose.TitlePurpose: GENE_TEMPLATE}, parameters={"gene": "A"})
    assert part.templates == {TemplatePurpose.TitlePurpose: GENE_TEMPLATE} and part.parameters == {"gene": "A"}
    with pytest.raises(ValueError, match="^templates key: expected a TemplatePurpose, got str: 'TitlePurpose'$"):
        TemplatePart(templates={"TitlePurpose": GENE_TEMPLATE}, parameters={})  # type: ignore
    with pytest.raises(ValueError, match=r"^templates\[<TemplatePurpose.TitlePurpose: 'TitlePurpose'>\]: expected"):
        TemplatePart(templates={TemplatePurpose.TitlePurpose: 5}, parameters={})  # type: ignore
    with pytest.raises(ValueError, match="^parameters: expected a mapping, got NoneType: None$"):
        TemplatePart(templates={}, parameters=None)  # type: ignore
