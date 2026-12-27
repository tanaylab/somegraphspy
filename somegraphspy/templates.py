"""
Fill the templates of file names and titles, the same way in every language (see "Templates of names and titles" in
the usage page of somegraphsts).
"""

# The enum values are named exactly as they are in TS and Julia, so they are not UPPER_CASE.
# pylint: disable=invalid-name

import math
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Sequence
from typing import Tuple

import numpy.typing as npt

from .somegraphs_schema import _check_instance
from .somegraphs_schema import _check_maybe
from .somegraphs_schema import _check_sequence
from .somegraphs_schema import _check_str
from .somegraphs_schema import _type_error

__all__ = [
    "TemplateNames",
    "TemplatePart",
    "TemplatePurpose",
    "fill_template",
]


class TemplatePurpose(Enum):
    """
    What a filled template is for.

    * ``FileNamePurpose`` fills the file name of a graph.
    * ``TitlePurpose`` fills a title of a graph.
    * ``DescriptionPurpose`` fills the description of a graph.
    """

    FileNamePurpose = "FileNamePurpose"
    TitlePurpose = "TitlePurpose"
    DescriptionPurpose = "DescriptionPurpose"


# The name of each purpose, as the form of a placeholder writes it.
_PURPOSE_NAMES = {
    TemplatePurpose.FileNamePurpose: "file_name",
    TemplatePurpose.TitlePurpose: "title",
    TemplatePurpose.DescriptionPurpose: "description",
}

# Checks that a value is a member of ``TemplatePurpose``, as the generated module checks a field of an enum.
_check_purpose = _check_instance(TemplatePurpose)


def _checked_mapping(
    value: Any, path: str, check_key: Callable[[Any, str], Any], check_item: Callable[[Any, str], Any]
) -> Dict[Any, Any]:
    # A copy of the ``value``, if it is a mapping whose keys pass ``check_key`` and whose items pass ``check_item``,
    # else a ``ValueError`` in the words of the generated module's checks, at the ``path``.
    if not isinstance(value, Mapping):
        raise _type_error(path, "a mapping", value)
    return {check_key(key, f"{path} key"): check_item(item, f"{path}[{key!r}]") for key, item in value.items()}


def _any_item(value: Any, _path: str) -> Any:
    # Any item of a mapping, as it is (the template filler checks the values of the parameters as it uses them).
    return value


@dataclass(frozen=True, kw_only=True)
class TemplateNames:
    """
    A list of ``names``, such as the types of the shown entries. Up to 2 are named, and more are counted by the word
    ``counted``, such as ``types`` in ``3 types``. The ``names`` are any sequence of strings (e.g. a list or a numpy
    array), held as a list. Anything else, or a ``counted`` which isn't a string, is a ``ValueError``.
    """

    #: The names, in their order.
    names: Sequence[str] | npt.NDArray[Any]

    #: The word which counts more than 2 names.
    counted: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "names", _check_sequence(_check_str)(self.names, "names"))
        _check_str(self.counted, "counted")


@dataclass(frozen=True, kw_only=True)
class TemplatePart:
    """
    A part with its own ``templates``, such as a gene selection or an entry filter. It has a template for each
    :py:class:`TemplatePurpose`, and the values of their ``parameters``. ``templates`` maps members of
    :py:class:`TemplatePurpose` to strings, and ``parameters`` maps strings to values. Anything else is a
    ``ValueError``.
    """

    #: The template of each purpose.
    templates: Mapping[TemplatePurpose, str]

    #: The values of the parameters of the templates, by name.
    parameters: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "templates", _checked_mapping(self.templates, "templates", _check_purpose, _check_str))
        object.__setattr__(self, "parameters", _checked_mapping(self.parameters, "parameters", _check_str, _any_item))


def fill_template(
    template: str,
    *,
    parameters: Mapping[str, Any],
    purpose: TemplatePurpose,
    axis: str | None = None,
) -> str:
    """
    Fill a ``template`` with the values of its ``parameters``, for a ``purpose``. The ``axis`` of the entries of the
    graph is given only for a file name. A template which can't be filled is a ``ValueError``, as is an argument of a
    wrong type: a ``template`` or an ``axis`` which isn't a string, ``parameters`` which don't map strings to values,
    or a ``purpose`` which isn't a member of :py:class:`TemplatePurpose`.

    * ``{name}`` puts in the value of the parameter ``name``. Other text stays as it is.
    * A value is a string, a number, a :py:class:`TemplateNames`, a :py:class:`TemplatePart`, or a list of parts. A
      number is written in its shortest form which reads back the same, as JavaScript's ``String`` writes it (``100``,
      ``1.5``, ``1e+21``). A list of parts is joined by ``_`` in a file name, and by a space otherwise.
    * A list of names is named if it has up to 2, and counted otherwise. Its form follows the ``purpose``. A file name
      gets ``of_A_B`` or ``of_3_types``. A title gets ``A, B`` or ``3 types``. A description gets ``of types A, B`` or
      ``of 3 types``. ``{name:file_name}``, ``{name:title}`` or ``{name:description}`` picks the form of a list of
      names instead.
    * A part is filled by its own template of the ``purpose``, with its own parameters.
    * An optional section ``[...]`` drops out if a list inside it is empty.
    * A file name is made safe: each character other than an ASCII letter, a digit, ``_``, ``.`` or ``-`` becomes
      ``_``. If an ``axis`` is given, ``.<axis>s`` is added first, as in ``.metacells``.

    For example, take the parameter ``gene`` of ``Foxa2``, and the parameter ``types`` of the names ``T1``, ``T2`` and
    ``T3``, counted as ``types``. The title of the template ``{gene}[ in {types}]`` is then ``Foxa2 in 3 types``.
    """
    _check_str(template, "template")
    parameters = _checked_mapping(parameters, "parameters", _check_str, _any_item)
    _check_purpose(purpose, "purpose")
    _check_maybe(_check_str)(axis, "axis")
    if axis is not None and purpose != TemplatePurpose.FileNamePurpose:
        raise ValueError(_template_message(template, f"an axis for a {_PURPOSE_NAMES[purpose]}"))
    text = _filled_text(template, parameters, purpose)
    if purpose != TemplatePurpose.FileNamePurpose:
        return text
    return re.sub(r"[^A-Za-z0-9_.-]", "_", text if axis is None else f"{text}.{axis}s")


# A parameter's name.
_PARAMETER_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _template_message(template: str, message: str) -> str:
    # The message of an error in a ``template``.
    return f"{message} in the template: {template!r}"


def _filled_text(template: str, parameters: Mapping[str, Any], purpose: TemplatePurpose) -> str:
    # The ``template`` filled with the ``parameters`` for the ``purpose``, before it is made a safe file name.
    texts: list[str] = []
    section_texts: list[str] | None = None
    is_empty_section = False
    index = 0
    while index < len(template):
        character = template[index]
        if character == "{":  # NOT F-STRING
            end_index = template.find("}", index)
            if end_index < 0:
                raise ValueError(_template_message(template, "an unclosed {"))  # NOT F-STRING
            start_index = index + 1
            value_text, is_empty_list = _placeholder_text(
                template, template[start_index:end_index], parameters, purpose
            )
            (texts if section_texts is None else section_texts).append(value_text)
            is_empty_section = is_empty_section or is_empty_list
            index = end_index
        elif character == "[":
            if section_texts is not None:
                raise ValueError(_template_message(template, "a [ inside a [...] section"))
            section_texts = []
            is_empty_section = False
        elif character == "]":
            if section_texts is None:
                raise ValueError(_template_message(template, "a ] without a ["))
            if not is_empty_section:
                texts += section_texts
            section_texts = None
        elif character == "}":
            raise ValueError(_template_message(template, "a } without a {"))  # NOT F-STRING
        else:
            (texts if section_texts is None else section_texts).append(character)
        index += 1
    if section_texts is not None:
        raise ValueError(_template_message(template, "an unclosed ["))
    return "".join(texts)


def _placeholder_text(
    template: str,
    placeholder: str,
    parameters: Mapping[str, Any],
    purpose: TemplatePurpose,
) -> Tuple[str, bool]:
    # The text of a ``placeholder`` (the text between ``{`` and ``}``), and whether its value is an empty list.
    name, *forms = placeholder.split(":")
    if _PARAMETER_NAME.fullmatch(name) is None or len(forms) > 1:
        raise ValueError(_template_message(template, f"a wrong placeholder {{{placeholder}}}"))
    if name not in parameters:
        raise ValueError(_template_message(template, f"the missing parameter {name}"))
    value = parameters[name]
    if len(forms) == 0:
        return _value_text(template, name, value, purpose)
    if isinstance(value, TemplateNames):
        return _names_text(value, _form_purpose(template, forms[0])), len(value.names) == 0
    raise ValueError(_template_message(template, f"a form of the parameter {name}, which isn't a list of names"))


def _form_purpose(template: str, form: str) -> TemplatePurpose:
    # The purpose named by the ``form`` of a placeholder.
    for purpose, purpose_name in _PURPOSE_NAMES.items():
        if form == purpose_name:
            return purpose
    raise ValueError(_template_message(template, f"the unknown form {form}"))


def _value_text(template: str, name: str, value: Any, purpose: TemplatePurpose) -> Tuple[str, bool]:
    # The text of the ``value`` of the parameter ``name`` for a ``purpose``, and whether it is an empty list.
    if isinstance(value, str):
        return value, False
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if not math.isfinite(value):
            raise ValueError(_template_message(template, f"the value {value} of the parameter {name}"))
        return _javascript_number_text(float(value)), False
    if isinstance(value, TemplateNames):
        return _names_text(value, purpose), len(value.names) == 0
    if isinstance(value, TemplatePart):
        return _filled_text(value.templates[purpose], value.parameters, purpose), False
    if isinstance(value, Sequence) and all(isinstance(part, TemplatePart) for part in value):
        texts = [_filled_text(part.templates[purpose], part.parameters, purpose) for part in value]
        return ("_" if purpose == TemplatePurpose.FileNamePurpose else " ").join(texts), len(value) == 0
    raise ValueError(_template_message(template, f"the parameter {name} is a {type(value).__name__}"))


def _names_text(names: TemplateNames, form: TemplatePurpose) -> str:
    # The text of a list of ``names`` in a ``form``: up to 2 are named, and more are counted.
    n_names = len(names.names)
    is_named = n_names <= 2
    if form == TemplatePurpose.FileNamePurpose:
        return f"of_{'_'.join(names.names)}" if is_named else f"of_{n_names}_{names.counted}"
    if form == TemplatePurpose.TitlePurpose:
        return ", ".join(names.names) if is_named else f"{n_names} {names.counted}"
    assert form == TemplatePurpose.DescriptionPurpose
    return f"of {names.counted} {', '.join(names.names)}" if is_named else f"of {n_names} {names.counted}"


def _javascript_number_text(value: float) -> str:
    # The text of a finite ``value`` as JavaScript's ``String`` writes it: the shortest digits which read back the same,
    # in plain notation if the decimal exponent is from -6 to 20, and in scientific notation (``1e+21``, ``1.5e-7``)
    # otherwise.
    if value == 0:
        return "0"
    if value < 0:
        return "-" + _javascript_number_text(-value)
    # Python's ``repr`` writes the same shortest digits, as ``100.0``, ``1.5e-07`` or ``1e+21``.
    mantissa, *exponent_texts = repr(value).split("e")
    integer_digits, _, fraction_digits = mantissa.partition(".")
    all_digits = integer_digits + fraction_digits
    # The value is ``0.<digits> * 10^n_point_digits``, as in the specification of JavaScript.
    n_point_digits = len(integer_digits) + (int(exponent_texts[0]) if exponent_texts else 0)
    n_leading_zeros = len(all_digits) - len(all_digits.lstrip("0"))
    digits = all_digits[n_leading_zeros:].rstrip("0")
    n_point_digits -= n_leading_zeros
    n_digits = len(digits)
    if n_digits <= n_point_digits <= 21:
        return digits + "0" * (n_point_digits - n_digits)
    if 0 < n_point_digits <= 21:
        return f"{digits[:n_point_digits]}.{digits[n_point_digits:]}"
    if -6 < n_point_digits <= 0:
        return "0." + "0" * -n_point_digits + digits
    exponent = n_point_digits - 1
    mantissa_text = digits if n_digits == 1 else f"{digits[0]}.{digits[1:]}"
    return f"{mantissa_text}e{'-' if exponent < 0 else '+'}{abs(exponent)}"
