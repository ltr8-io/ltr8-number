"""The case format of the ltr8 hubs: the layout of a family's file, the checks of the contract that
``docs/case-format.md`` in ltr8-io-standards states, the check of a README's line stating the
version, of the contract between its markers and of its tables of families, of capabilities, of
choices, of limits and ceilings, of the writer's reasons and of the writer's options, and planted
faults. Each hub holds a copy of this file, byte for byte, written by ltr8-io-standards'
``conformance/tools/sync.py``; a change is made there and synced.

A hub's ``check.py`` builds a ``Spec`` of its formats and calls ``main_check``, giving it the faults
its own checks found; its ``write_cases.py`` builds ``Family`` objects and calls ``main_write``.

This is version 3 of the case format. A hub still written to version 2 holds the copy of
``conformance/versions/2/`` in ltr8-io-standards, which ``sync.py`` gives it by its README's line.

usage: ltr8cases.py plant --kind answer|layout|write --cases DIR --out DIR

``--kind write`` reads the hub's ``check.py`` beside this file for its ``SPEC``.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import itertools
import json
import re
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, field, fields
from pathlib import Path

CASE_KEYS = (
    "id", "format", "options", "input", "octets", "value", "refused", "accepted", "written"
)  # fmt: skip
REFUSAL_KEYS = ("reason", "index", "constraint", "count", "options")
FILE_KEYS = ("family", "about", "cases")
SUBJECTS = ("input", "octets", "value")
LARGEST = 2**53 - 1
VERSION = 3
# The bounds of a length, whose refusal holds ``count``.
LENGTHS = ("min_length", "max_length", "length")
# The capabilities of an answer, which skip no case.
WRITE_OPTIONS = "write_options"
WRITE_REASONS = "write_reasons"
COUNT = "count"
ANSWERS = (WRITE_REASONS, COUNT)

NAME = re.compile(r"[a-z0-9-]+(\.[a-z0-9-]+)*")
FAMILY_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
OCTETS = re.compile(r"([0-9a-f]{2})*")
ROW = re.compile(r"^\| \[`([^`]+)`\]\(([^)]+)\) \| ([0-9,]+) \|")
TOTAL = re.compile(r"^\| Total \| ([0-9,]+) \|")
CAPABILITY = re.compile(r"^\| `([^`]+)` \| ([0-9,]+) \|")
CAPABILITIES = "## The capabilities"
CHOICES = "## The choices"
FIGURE = re.compile(r"([0-9]+(?:,[0-9]{3})*)(?: ([KM]iB))?")
UNITS = {None: 1, "KiB": 1024, "MiB": 1024 * 1024}
LIMITS = "## The limits"
NO_LIMIT = "No refusal of this library is a limit."
WRITER_REASONS = "## The writer's reasons"
NO_WRITER_REASON = "No format of this library has a writer's reason."
NO_CASE = "no case:"
DIGIT_BOUNDS = "## The bounds of a run of digits"
UNBROKEN = "## The constraints no write breaks"
EXACT_BOUNDS = "## The bounds of a text's exact value"
WRITER_OPTIONS = "## The writer's options"
NO_WRITER_OPTION = "No option of this library is a writer's."
VERSION_LINE = re.compile(r"^The cases are written to version ([1-9][0-9]*) of the case format\.$")
BEGIN = "<!-- common: begin -->"
END = "<!-- common: end -->"
# The SHA-256 of this version's contract, from its first marker to its last, both held, as
# ``sync.py`` writes it into a hub's README: its tests hold it to ``docs/case-format.md``.
CONTRACT_DIGEST = "60b32d092a98f4f295eb53cb06be6fdccc012730438bb691bff782fb285c2cb9"


# Text values


def is_surrogate(c: int) -> bool:
    return 0xD800 <= c <= 0xDFFF


def text(value: str | list[int]) -> str | list[int]:
    """The text value of a string or of a list of code points: a string, or exactly when it holds a
    lone surrogate, the list of its code points."""
    cps = [ord(c) for c in value] if isinstance(value, str) else list(value)
    for a, b in itertools.pairwise(cps):
        if 0xD800 <= a <= 0xDBFF and 0xDC00 <= b <= 0xDFFF:
            raise ValueError(f"a high surrogate before a low one is no text value: {cps[:20]}")
    if any(map(is_surrogate, cps)):
        return cps
    return "".join(map(chr, cps))


def code_points(value: str | list[int]) -> list[int]:
    return [ord(c) for c in value] if isinstance(value, str) else list(value)


def text_fault(value) -> str | None:
    """What is wrong with a text value, or None."""
    if isinstance(value, str):
        if any(is_surrogate(ord(c)) for c in value):
            return "a string holding a lone surrogate"
        return None
    if not isinstance(value, list):
        return f"a {type(value).__name__}, neither a string nor an array"
    if not all(type(c) is int and 0 <= c <= 0x10FFFF for c in value):
        return "an array holding something other than code points"
    if not any(map(is_surrogate, value)):
        return "an array holding no lone surrogate, which must be a string"
    for a, b in itertools.pairwise(value):
        if 0xD800 <= a <= 0xDBFF and 0xDC00 <= b <= 0xDFFF:
            return "an array holding a high surrogate directly before a low one"
    return None


def utf16_index(value: str | list[int], index: int) -> int:
    """The UTF-16 index of the code-point index ``index`` into a text value."""
    return sum(2 if c > 0xFFFF else 1 for c in code_points(value)[:index])


def utf8_index(value: str | list[int], index: int) -> int:
    """The octet index of the code-point index ``index`` into a text value's UTF-8."""
    return len("".join(map(chr, code_points(value)[:index])).encode("utf-8", "surrogatepass"))


def is_code_points(value) -> bool:
    """Whether a JSON value is a text written as its code points: no shape holds an array of
    integers one of which is a surrogate but as a text."""
    return (
        isinstance(value, list)
        and bool(value)
        and all(type(c) is int for c in value)
        and any(map(is_surrogate, value))
    )


def holds_code_points(value) -> bool:
    if is_code_points(value):
        return True
    if isinstance(value, dict):
        return any(holds_code_points(v) for v in value.values())
    if isinstance(value, list):
        return any(holds_code_points(v) for v in value)
    return False


def texts_fault(value, where: str, faults: list[str]) -> None:
    """Every string within a value, and every array of code points, held to the contract's text."""
    if isinstance(value, str) or is_code_points(value):
        fault = text_fault(value)
        if fault:
            faults.append(f"{where}: {fault}")
    elif isinstance(value, dict):
        for k, v in value.items():
            texts_fault(v, f"{where}.{k}", faults)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            texts_fault(v, f"{where}[{i}]", faults)


def as_text(value) -> str:
    """A text value as a Python string, a lone surrogate held as itself."""
    return value if isinstance(value, str) else "".join(map(chr, value))


def text_count(case: dict) -> int | None:
    """The code points of a case's text: of its ``input``, or of what its ``octets`` decode to, each
    maximal subpart of an ill-formed sequence one (the Unicode Standard, section 3.9), as Python's
    decoder replaces each with one U+FFFD; None for a case of no text."""
    if "input" in case:
        return len(code_points(case["input"]))
    if "octets" in case:
        return len(bytes.fromhex(case["octets"]).decode("utf-8", "replace"))
    return None


def marks(case: dict, spec: Spec | None = None) -> list[str]:
    """The capabilities a case marks, each of which a port may declare it lacks: the contract's, of
    a question and of an answer, and the hub's own that ``spec`` marks. A ``value`` refused for a
    writer's reason marks it, and one holding an option outside the README's list of the writer's
    options marks ``write_options``. Without ``spec`` a ``value`` refused for any reason marks that
    reason, and every option beside a value marks ``write_options``."""
    out = []
    if "octets" in case:
        out.append("octets")
    texts = ("options", "input", "value", "refused", "accepted", "written")
    if any(holds_code_points(case.get(k)) for k in texts):
        out.append("lone_surrogates")
    fmt = spec.formats.get(case.get("format")) if spec is not None else None
    refused = case.get("refused")
    reason = refused.get("reason") if "value" in case and isinstance(refused, dict) else None
    if isinstance(reason, str) and (fmt is None or reason in fmt.write_reasons):
        out.append(reason)
    if "value" in case and isinstance(case.get("options"), dict):
        plain = fmt.plain_write_options if fmt is not None else frozenset()
        if set(case["options"]) - plain:
            out.append(WRITE_OPTIONS)
    if "value" in case and isinstance(refused, dict):
        out.append(WRITE_REASONS)
    if isinstance(refused, dict) and COUNT in refused:
        out.append(COUNT)
    if spec is not None:
        out.extend(spec.marks(case))
    return out


# The layout


def ordered(case: dict) -> dict:
    """A case with its keys and its refusal's in the contract's order, and every other object's keys
    in ascending order. A disputed case's ``dispute`` comes last."""
    unknown = set(case) - set(CASE_KEYS) - {"dispute"}
    if unknown:
        raise ValueError(f"a case with keys the contract does not name: {sorted(unknown)}")
    out = {}
    for key in (*CASE_KEYS, "dispute"):
        if key not in case:
            continue
        value = case[key]
        if key == "refused" and isinstance(value, dict):
            stray = set(value) - set(REFUSAL_KEYS)
            if stray:
                raise ValueError(f"a refusal with keys the contract does not name: {sorted(stray)}")
            value = {k: value[k] for k in REFUSAL_KEYS if k in value}
        elif key in ("options", "value", "accepted"):
            value = sort_keys(value)
        out[key] = value
    return out


def sort_keys(value):
    if isinstance(value, dict):
        return {k: sort_keys(value[k]) for k in sorted(value)}
    if isinstance(value, list):
        return [sort_keys(v) for v in value]
    return value


def dump_family(family: str, about: str, cases: list[dict]) -> str:
    """A family's file as the contract lays it out: one object, ASCII only, one case a line."""
    head = json.dumps({"family": family, "about": about}, ensure_ascii=True)[:-1]
    lines = [json.dumps(ordered(case), ensure_ascii=True) for case in cases]
    body = ",\n".join(lines)
    return f'{head}, "cases": [\n{body}\n]}}\n' if lines else f'{head}, "cases": [\n]}}\n'


def family_files(cases_dir: Path) -> list[Path]:
    """Every file of the suite: each regular file of the directory whose name ends in ``.json``."""
    return sorted(p for p in cases_dir.iterdir() if p.name.endswith(".json") and is_regular(p))


def irregular_entries(cases_dir: Path) -> list[Path]:
    return sorted(p for p in cases_dir.iterdir() if p.name.endswith(".json") and not is_regular(p))


def is_regular(path: Path) -> bool:
    # A symbolic link is refused even to a regular file: readers differ on following one.
    return path.is_file() and not path.is_symlink()


# A hub's formats


@dataclass
class Format:
    """What the contract leaves to a hub, for one format.

    ``options`` maps each option's name to a function answering what is wrong with a value of it, or
    None. ``reasons`` maps each reason of a read to whether it names an index where a text is read;
    a value's refusal names none. ``write_reasons`` names the writer's reasons, those the README
    lists under ``## The writer's reasons``: a ``value`` may be refused for one of them or for a
    reason of a read, and an ``input`` or ``octets`` only for a reason of a read. A name may be in
    both where it means the same in both. ``reads`` and ``writes`` say whether a case may hold
    ``input`` and ``value``; ``octets`` whether it may hold ``octets``; ``written`` whether an
    accepted case holds ``written``. ``value`` answers what is wrong with an accepted value or a
    ``value``, or None. ``constraints`` names the options a value or a text may break, and the
    rules: those that are no option. ``whether`` says the format answers only whether a text is of
    it: ``accepted`` is a boolean, and a case refuses nothing but its options. ``defaults`` names
    the options that hold a default where a case does not set them. ``value_lengths`` names the
    bounds of a length that the README says count the value and not the text, whose ``count`` the
    checker cannot hold to the text. ``two_unit_lengths`` names a bound of a length that counts the
    text in one read and the value in another, as ltr8-number's ``max_length`` of ``integer`` does:
    it is a bound on the text for an accepted text and for a text written, and a refusal for it
    holds the text's ``count`` where the text breaks it, and none where the text is within it and
    the value written out broke it; a write's refusal holds the count of the text it would have
    written. ``plain_write_options`` names the options the README lists under ``## The writer's
    options``, the writer's at version 2, which a ``value`` may hold without marking
    ``write_options``. ``digit_bounds`` maps each option that bounds a run of digits to the reason a
    run out of bounds gives, as the README lists them under ``## The bounds of a run of digits``.
    ``write``, where the hub gives one, is its own means of a write, ``write(value, options)``,
    answering what the format made with ``options`` gives for ``value``: ``("written", text)``,
    ``("reason", name)``, or ``("constraint", name, count)``, with the count of the text it would
    have written where ``name`` bounds a length and None where not. The checker holds every
    ``value`` case of the format to it, both ways; with none, it judges no write. ``exact_bounds``
    names the options that judge a text's exact value where the value read is rounded, as the
    README lists them under ``## The bounds of a text's exact value``: where ``write`` refuses an
    accepted case's value for one the case sets, the suite reads the case's ``written`` under the
    case's options, refused for it.
    """

    name: str
    reads: bool = True
    writes: bool = False
    octets: bool = False
    written: bool = False
    options: dict[str, Callable] = field(default_factory=dict)
    reasons: dict[str, bool] = field(default_factory=dict)
    constraints: frozenset[str] = frozenset()
    value: Callable = lambda v: None
    options_refused: bool = False
    whether: bool = False
    defaults: frozenset[str] = frozenset()
    write_reasons: frozenset[str] = frozenset()
    value_lengths: frozenset[str] = frozenset()
    two_unit_lengths: frozenset[str] = frozenset()
    plain_write_options: frozenset[str] = frozenset()
    digit_bounds: dict[str, str] = field(default_factory=dict)
    write: Callable[[object, dict], tuple] | None = None
    exact_bounds: frozenset[str] = frozenset()


# The fields of a Format at an older version that this one does not have, and what each became: a
# hub whose check.py still passes one is told so, and not shown a TypeError.
FORMER_FIELDS = {
    "writer_options": "plain_write_options, the options the README lists as the writer's",
    "refusal_value": "nothing: no refusal holds a value",
}
_format_init = Format.__init__


def _checked_init(self, *args, **kwargs) -> None:
    known = {f.name for f in fields(Format)}
    unknown = sorted(set(kwargs) - known)
    if unknown:
        said = "; ".join(f"{k} is {FORMER_FIELDS.get(k, 'no field')}" for k in unknown)
        moved = (
            f" A hub that moves to version {VERSION} changes its check.py to this version's Format"
            " in the same pull request (ltr8-io-standards docs/case-format.md, Where it lives)."
            if set(unknown) & FORMER_FIELDS.keys()
            else ""
        )
        raise SystemExit(
            f"check.py: Format takes no {unknown} at version {VERSION} of the case format"
            f" ({said}).{moved}"
        )
    _format_init(self, *args, **kwargs)


Format.__init__ = _checked_init


@dataclass
class Spec:
    """A hub's formats, and ``marks``, the capabilities of the hub's own a case's content marks."""

    formats: dict[str, Format]
    marks: Callable[[dict], list[str]] = lambda case: []


def a_bool(v):
    return None if isinstance(v, bool) else "no boolean"


def an_int(lo: int = 0, hi: int = LARGEST):
    def check(v):
        return None if type(v) is int and lo <= v <= hi else f"no integer from {lo} to {hi}"

    return check


def a_string(pattern: str | None = None):
    compiled = re.compile(pattern) if pattern else None

    def check(v):
        if not isinstance(v, str):
            return "no string"
        if compiled and not compiled.fullmatch(v):
            return f"a string not of the form {pattern}"
        return None

    return check


def strings(pattern: str | None = None):
    """A check of an array of strings, the empty array among them: a list is the set it holds."""
    one = a_string(pattern)

    def check(v):
        if not isinstance(v, list):
            return "no array of strings"
        for s in v:
            fault = one(s)
            if fault:
                return fault
        return None

    return check


def an_octet_string(v):
    return None if isinstance(v, str) and OCTETS.fullmatch(v) else "no lower-case base16 octets"


def an_object(fields: dict[str, Callable], optional: frozenset[str] = frozenset()):
    """A check of an object holding exactly ``fields``, each checked, those of ``optional`` possibly
    absent."""

    def check(v):
        if not isinstance(v, dict):
            return "no object"
        unknown = set(v) - set(fields)
        if unknown:
            return f"an object with unknown keys {sorted(unknown)}"
        missing = set(fields) - set(v) - optional
        if missing:
            return f"an object missing {sorted(missing)}"
        for k, f in fields.items():
            if k in v:
                fault = f(v[k])
                if fault:
                    return f"{k}: {fault}"
        return None

    return check


# Checking


def no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"a key appears twice: {sorted(k for k in keys if keys.count(k) > 1)}")
    return dict(pairs)


def no_constant(name):
    raise ValueError(f"{name} is no JSON number the suite admits")


def no_null(value, where: str, faults: list[str]) -> None:
    if value is None:
        faults.append(f"{where}: null")
    elif isinstance(value, dict):
        for k, v in value.items():
            no_null(v, f"{where}.{k}", faults)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            no_null(v, f"{where}[{i}]", faults)
    elif type(value) is int and abs(value) > LARGEST:
        faults.append(f"{where}: an integer beyond 2^53 - 1")
    elif isinstance(value, float):
        faults.append(f"{where}: a number that is no integer")


def check_case(
    case,
    family: str,
    spec: Spec,
    faults: list[str],
    disputed: bool = False,
    defaults: dict | None = None,
    exceptions: list[str] | None = None,
    ceilings: dict | None = None,
) -> None:
    """Checks a case against the contract and ``spec``. Given ``defaults``, each format's default
    ``max_length`` by the README, it holds each length the case bounds, noting in ``exceptions``
    each accepted case whose ``written`` breaks its own bound of a length. Given ``ceilings``, each
    format's ceiling of ``max_length`` by the README, it holds that a case that sets ``max_length``
    past it builds no parser."""
    cid = case.get("id", "?") if isinstance(case, dict) else "?"
    where = f"{family}: case {cid}"
    before = len(faults)
    if not isinstance(case, dict):
        faults.append(f"{where}: not an object")
        return
    keys = CASE_KEYS + (("dispute",) if disputed else ())
    unknown = set(case) - set(keys)
    if unknown:
        faults.append(f"{where}: unknown keys {sorted(unknown)}")
        return
    if list(case) != [k for k in keys if k in case]:
        faults.append(f"{where}: the keys {list(case)} are not in the contract's order")
    no_null(case, where, faults)
    for key in ("options", "value", "accepted"):
        if key in case:
            texts_fault(case[key], f"{where}: {key}", faults)
    if disputed and not isinstance(case.get("dispute"), str):
        faults.append(f"{where}: no dispute")
    prefix = family + "."
    if not (isinstance(cid, str) and cid.startswith(prefix) and NAME.fullmatch(cid[len(prefix) :])):
        faults.append(f"{where}: the id is no string of the form {family}.NAME")
    fmt = spec.formats.get(case.get("format"))
    if fmt is None:
        faults.append(f"{where}: the format {case.get('format')!r} is not the hub's")
        return
    if "options" in case:
        options = case["options"]
        if not isinstance(options, dict) or not options:
            faults.append(f"{where}: options is no object of at least one option")
            return
        for name, value in options.items():
            check = fmt.options.get(name)
            if check is None:
                faults.append(f"{where}: {fmt.name} has no option {name!r}")
            else:
                fault = check(value)
                if fault:
                    faults.append(f"{where}: the option {name} is {fault}")
    subjects = [k for k in SUBJECTS if k in case]
    if len(subjects) > 1:
        faults.append(f"{where}: holds {subjects}, of which at most one is allowed")
        return
    subject = subjects[0] if subjects else None
    answers = [k for k in ("refused", "accepted", "written") if k in case]
    if subject is None:
        if answers != ["refused"] or case["refused"] != {"options": True} or "options" not in case:
            faults.append(f"{where}: a case of no subject holds options and refused options")
        elif not fmt.options_refused:
            faults.append(f"{where}: {fmt.name} refuses no options")
        return
    if subject == "input":
        if not fmt.reads:
            faults.append(f"{where}: {fmt.name} reads no text")
        fault = text_fault(case["input"])
        if fault:
            faults.append(f"{where}: the input is {fault}")
            return
    if subject == "octets":
        if not fmt.octets:
            faults.append(f"{where}: {fmt.name} reads no octets")
        fault = an_octet_string(case["octets"])
        if fault:
            faults.append(f"{where}: octets is {fault}")
            return
        try:
            bytes.fromhex(case["octets"]).decode("utf-8")
            faults.append(f"{where}: octets that are UTF-8 of a text, which is written as input")
        except UnicodeDecodeError:
            pass
    if subject == "value":
        if not fmt.writes:
            faults.append(f"{where}: {fmt.name} writes no value")
        fault = fmt.value(case["value"])
        if fault:
            faults.append(f"{where}: the value is {fault}")
        if answers not in (["refused"], ["written"]):
            faults.append(f"{where}: a value with {answers}, not one of refused and written")
            return
    else:
        expected = [["refused"], ["accepted", "written"] if fmt.written else ["accepted"]]
        if answers not in expected:
            faults.append(f"{where}: holds {answers}, not one of {expected}")
            return
    if fmt.whether and case.get("refused", {"options": True}) != {"options": True}:
        faults.append(f"{where}: {fmt.name} answers whether, and refuses nothing but options")
    if "refused" in case:
        check_refusal(case["refused"], case, fmt, where, faults)
    if "accepted" in case and fmt.whether:
        if not isinstance(case["accepted"], bool):
            faults.append(f"{where}: {fmt.name} answers whether, and accepted is no boolean")
    elif "accepted" in case:
        fault = fmt.value(case["accepted"])
        if fault:
            faults.append(f"{where}: the accepted value is {fault}")
    if "written" in case:
        fault = text_fault(case["written"])
        if fault:
            faults.append(f"{where}: written is {fault}")
            return
    # The hub's write judges only a case the contract finds no fault in, and no disputed case.
    if subject == "value" and fmt.write is not None and not disputed and len(faults) == before:
        check_write(case, fmt, where, faults)
    if defaults is not None:
        check_lengths(case, fmt, defaults, where, faults, exceptions)
    if ceilings is not None:
        check_ceiling(case, ceilings, where, faults)


def said(answer: tuple) -> str:
    """An answer of a write, or a case's, in words."""
    if answer[0] == "written":
        return f"writes {as_text(answer[1])!r}"
    return f"refuses for the {answer[0]} {answer[1]}"


def check_write(case: dict, fmt: Format, where: str, faults: list[str]) -> None:
    """Holds a ``value`` case to the hub's own means of a write, ``fmt.write``: what the format
    made with the case's options gives for the value, written or refused, and for what."""
    try:
        got = fmt.write(case["value"], case.get("options", {}))
    except (Exception, SystemExit) as e:
        # A write that raises or exits is the hub's fault, reported, and ends no run.
        faults.append(f"{where}: the hub's write cannot judge the value: {type(e).__name__}: {e}")
        return
    shapes = {"written": 2, "reason": 2, "constraint": 3}
    if not isinstance(got, tuple) or not got or shapes.get(got[0]) != len(got):
        faults.append(f"{where}: the hub's write answers {got!r}, which is no answer")
        return
    if got[0] == "constraint" and (got[1] in LENGTHS) != isinstance(got[2], int):
        faults.append(f"{where}: the hub's write answers {got!r}, a count only of a length")
        return
    refused = case.get("refused", {})
    if "written" in case:
        if got[0] != "written":
            faults.append(f"{where}: written, where the hub's write {said(got)}")
        elif code_points(got[1]) != code_points(case["written"]):
            faults.append(
                f"{where}: written {as_text(case['written'])!r}, where the hub's write {said(got)}"
            )
        return
    kind = "reason" if "reason" in refused else "constraint"
    stated = (kind, refused.get(kind))
    if got[:2] != stated:
        faults.append(
            f"{where}: refused for the {kind} {stated[1]}, where the hub's write {said(got)}"
        )
    elif COUNT in refused and refused[COUNT] != got[2]:
        faults.append(f"{where}: the count {refused[COUNT]}, where the hub's write counts {got[2]}")


def check_refusal(refused, case: dict, fmt: Format, where: str, faults: list[str]) -> None:
    if not isinstance(refused, dict) or not refused:
        faults.append(f"{where}: refused is no object")
        return
    unknown = [k for k in refused if k not in REFUSAL_KEYS]
    if unknown:
        faults.append(f"{where}: refused holds {unknown}, no key of a refusal")
        return
    if list(refused) != [k for k in REFUSAL_KEYS if k in refused]:
        faults.append(f"{where}: refused holds {list(refused)}, not the contract's keys in order")
        return
    if "reason" in refused:
        beside = set(refused) - {"reason", "index"}
        if beside:
            faults.append(f"{where}: a reason beside {sorted(beside)}")
            return
        reason = refused["reason"]
        if "value" in case and reason not in fmt.reasons and reason not in fmt.write_reasons:
            faults.append(f"{where}: {fmt.name} has no reason {reason!r} of a read or a writer's")
            return
        if "value" not in case and reason not in fmt.reasons:
            if reason in fmt.write_reasons:
                faults.append(
                    f"{where}: {reason} is a writer's reason of {fmt.name}, never a read's"
                )
            else:
                faults.append(f"{where}: {fmt.name} has no reason {reason!r} of a read")
            return
        if "value" in case:
            if "index" in refused:
                faults.append(f"{where}: a value's refusal names an index")
        elif fmt.reasons[reason] != ("index" in refused):
            which = "an" if fmt.reasons[reason] else "no"
            faults.append(f"{where}: the reason {reason} names {which} index")
        if "index" in refused and "value" not in case:
            index = refused["index"]
            subject = case.get("input", case.get("octets"))
            if "octets" in case:
                length = len(case["octets"]) // 2
            elif "input" in case:
                length = len(code_points(subject))
            else:
                length = LARGEST
            if type(index) is not int or not 0 <= index <= length:
                faults.append(f"{where}: the index {index!r} is no index into the text judged")
    elif "constraint" in refused:
        broken = refused["constraint"]
        count = refused.get(COUNT)
        if set(refused) - {"constraint", COUNT}:
            faults.append(f"{where}: a constraint beside other keys")
            return
        if broken in LENGTHS and COUNT not in refused and broken not in fmt.two_unit_lengths:
            faults.append(f"{where}: a refusal for {broken}, a length, that holds no count")
        if broken not in LENGTHS and COUNT in refused:
            faults.append(f"{where}: a count beside {broken!r}, which bounds no length")
        if COUNT in refused and not (type(count) is int and count >= 0):
            faults.append(f"{where}: the count {count!r} is no integer of zero or more")
        if broken not in fmt.constraints:
            faults.append(f"{where}: {fmt.name} has no constraint {broken!r}")
        elif broken in fmt.options.keys() - case.get("options", {}).keys() - fmt.defaults:
            faults.append(f"{where}: the constraint {broken} is no option of it")
    elif refused != {"options": True}:
        faults.append(f"{where}: refused holds none of reason, constraint and options")
    elif "input" in case or "octets" in case or "value" in case:
        faults.append(f"{where}: options refused, in a case with a subject")


# The bounds of a length


def length_bound(case: dict, name: str, defaults: dict) -> int | None:
    """The figure a bound of a length holds for a case: as its options set it, or for a
    ``max_length`` they do not set, the format's default by the README's table of ceilings, where
    the case sets each option the row names after ``with``; None where it holds none."""
    options = case.get("options")
    options = options if isinstance(options, dict) else {}
    if name in options:
        figure = options[name]
        return figure if type(figure) is int else None
    if name != "max_length" or case.get("format") not in defaults:
        return None
    default, needs = defaults[case.get("format")]
    return default if all(options.get(o) not in (None, False) for o in needs) else None


def length_ceiling(case: dict, ceilings: dict) -> int | None:
    """The ceiling of ``max_length`` for a case, by the README's table of ceilings: the most a
    parser of its format can be made with, where the case sets each option the row names after
    ``with``; None where the table gives it none."""
    options = case.get("options")
    options = options if isinstance(options, dict) else {}
    if case.get("format") not in ceilings:
        return None
    ceiling, needs = ceilings[case.get("format")]
    return ceiling if all(options.get(o) not in (None, False) for o in needs) else None


def check_ceiling(case: dict, ceilings: dict, where: str, faults: list[str]) -> None:
    """A case of a subject that sets ``max_length`` past its format's ceiling is a fault: such
    options build no parser, so the case holds no subject and is refused its options, which
    ``check_case`` holds before it asks this. So no case states that a parser reads or writes a text
    past the ceiling."""
    options = case.get("options")
    figure = options.get("max_length") if isinstance(options, dict) else None
    ceiling = length_ceiling(case, ceilings)
    if type(figure) is int and ceiling is not None and figure > ceiling:
        faults.append(
            f"{where}: a max_length of {figure:,}, past its ceiling of {ceiling:,}, builds no"
            " parser: the case holds no subject and is refused its options"
        )


def spelt_options(case: dict, fmt: Format, defaults: dict, ceilings: dict) -> dict | None:
    """The options of the parser that writes an accepted case's ``written`` exactly: the case's own,
    but where ``written`` breaks a bound of a length on the text that the text read keeps, a
    spelling out of bounds. A ``max_length`` so broken, set or by its default, is then at the
    format's ceiling, and another bound so broken, which the case sets, is left out: the README
    gives no bound but ``max_length`` a default. None where no parser writes it, and the reader asks
    the refused write alone: where ``written`` is past the ceiling, which no parser reads, or where
    the ceiling is not found. A bound on a run of digits, which the shared checker cannot count, is
    the reader's to lift as the README says."""
    options = dict(case.get("options") or {})
    if "written" not in case:
        return None
    count = len(code_points(case["written"]))
    for name in text_lengths(fmt):
        bound = length_bound(case, name, defaults)
        if bound is None or not breaks(name, bound, count):
            continue
        if name != "max_length":
            del options[name]
            continue
        ceiling = length_ceiling(case, ceilings)
        if ceiling is None or count > ceiling:
            return None
        options[name] = ceiling
    return options


def breaks(name: str, bound: int, count: int) -> bool:
    """Whether a count breaks a bound of a length: ``min_length``, ``max_length`` or ``length``."""
    if name == "min_length":
        return count < bound
    if name == "max_length":
        return count > bound
    return count != bound


def text_lengths(fmt: Format) -> list[str]:
    """The bounds of a length a format holds its text to: its constraints of a length that do not
    count the value alone. A length of two units is one: it holds the text, and the value too."""
    return [n for n in LENGTHS if n in fmt.constraints and n not in fmt.value_lengths]


def spelt_refusal(case: dict, text, fmt: Format, defaults: dict) -> dict | None:
    """The refusal of a write that would spell ``text`` under the case's options, where the text
    breaks one of its bounds of a length on the text: the constraint and its count, the text's code
    points. None where it breaks none."""
    count = len(code_points(text))
    for name in text_lengths(fmt):
        bound = length_bound(case, name, defaults)
        if bound is not None and breaks(name, bound, count):
            return {"constraint": name, COUNT: count}
    return None


def written_refusal(case: dict, fmt: Format, defaults: dict) -> dict | None:
    """The refusal a reader expects of the write of the value read, by the exception of a bound
    that judges the spelling: an accepted case whose ``written`` breaks the case's own bound of a
    length on the text, set or by default, is refused for that bound, with ``written``'s code points
    as the count. None where the write writes ``written``. A bound on a run of digits is no part of
    version 3's checker (``docs/case-format.md``, The decisions)."""
    if "accepted" not in case or "written" not in case:
        return None
    return spelt_refusal(case, case["written"], fmt, defaults)


def rewrite_refusals(case: dict, fmt: Format) -> list[dict]:
    """The refusals a reader takes from the write again of the value of a case refused for a
    constraint on the value: the case's own refusal, with its count where it holds one, and a
    refusal for each bound of a length on the text that the case sets, which the text the write
    would write may break, with no count. A length the case does not set, held by its default, is
    none of them. Whether the case's constraint is on the value is the README's to say."""
    refused = case.get("refused")
    if not isinstance(refused, dict) or "constraint" not in refused:
        return []
    options = case.get("options")
    options = options if isinstance(options, dict) else {}
    out = [dict(refused)]
    for name in text_lengths(fmt):
        if name in options and name != refused["constraint"]:
            out.append({"constraint": name})
    return out


def takes_rewrite(case: dict, fmt: Format, refusal: dict, defaults: dict | None = None) -> bool:
    """Whether a reader takes ``refusal`` from the write again of a case's value: one of
    ``rewrite_refusals``, a length's compared by its constraint alone where the case states no
    count for it. A case refused for a length of two units with no count, whose value written out
    broke it, takes that constraint with a count that breaks the case's bound, by its options or
    by ``defaults``, the README's table of ceilings: the write's refusal of a value holds one.
    Where no bound is found, it takes a count of zero or more."""
    refused = case.get("refused")
    for taken in rewrite_refusals(case, fmt):
        name = taken["constraint"]
        if taken == refused and name in fmt.two_unit_lengths and COUNT not in taken:
            count = refusal.get(COUNT)
            bound = length_bound(case, name, defaults or {})
            if (
                refusal.get("constraint") == name
                and set(refusal) <= {"constraint", COUNT}
                and type(count) is int
                and (count >= 0 if bound is None else breaks(name, bound, count))
            ):
                return True
        elif COUNT in taken or taken == refused:
            if refusal == taken:
                return True
        elif refusal.get("constraint") == taken["constraint"] and set(refusal) <= {
            "constraint",
            COUNT,
        }:
            return True
    return False


def check_lengths(
    case: dict,
    fmt: Format,
    defaults: dict,
    where: str,
    faults: list[str],
    exceptions: list[str] | None,
) -> None:
    """A case's lengths against its bounds: a refusal's count breaks the bound it names, and is the
    text's code points where the bound counts the text; an accepted text breaks none of its bounds;
    a ``value``'s ``written`` breaks none. An accepted case whose ``written`` breaks a bound is the
    exception of a bound that judges the spelling, noted in ``exceptions``. A refusal for a length
    of two units holds the text's count where the text breaks the bound, and none where the text is
    within it, since the value written out broke it; a write's refusal for one holds a count."""
    refused = case.get("refused")
    n = text_count(case)
    held = isinstance(refused, dict) and refused.get("constraint") in LENGTHS
    if held:
        name, count = refused["constraint"], refused.get(COUNT)
        bound = length_bound(case, name, defaults)
        two = name in fmt.two_unit_lengths
        within = n is not None and bound is not None and not breaks(name, bound, n)
        if two and within:
            if COUNT in refused:
                faults.append(
                    f"{where}: a count beside {name}, whose text of {n} code points is within its"
                    f" bound of {bound}: the value written out broke it, and the refusal holds none"
                )
            return
        if two and COUNT not in refused:
            faults.append(f"{where}: a refusal for {name}, a length, that holds no count")
        if type(count) is int and bound is not None and not breaks(name, bound, count):
            faults.append(f"{where}: the count {count} does not break the {name} of {bound}")
        if type(count) is int and n is not None and name not in fmt.value_lengths and count != n:
            faults.append(f"{where}: the count {count} is not the text's {n} code points")
    if "accepted" in case and n is not None:
        for name in text_lengths(fmt):
            bound = length_bound(case, name, defaults)
            if bound is not None and breaks(name, bound, n):
                faults.append(f"{where}: an accepted text of {n} code points breaks its {name}")
        if exceptions is not None and written_refusal(case, fmt, defaults) is not None:
            exceptions.append(case["id"])
    if "value" in case and "written" in case:
        spelt = spelt_refusal(case, case["written"], fmt, defaults)
        if spelt is not None:
            faults.append(
                f"{where}: the value's written breaks its {spelt['constraint']}, so its write is"
                " refused"
            )


def read_file(path: Path, faults: list[str]) -> dict | None:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        faults.append(f"{path.name}: a byte order mark")
        return None
    bad = [i for i, b in enumerate(raw) if not (0x20 <= b <= 0x7E or b == 0x0A)]
    if bad:
        faults.append(f"{path.name}: a byte that is not printable ASCII or a line feed at {bad[0]}")
        return None
    try:
        data = json.loads(raw, object_pairs_hook=no_duplicates, parse_constant=no_constant)
    except ValueError as e:
        faults.append(f"{path.name}: not JSON the suite admits: {e}")
        return None
    if not isinstance(data, dict) or list(data) != list(FILE_KEYS):
        faults.append(f"{path.name}: not an object of exactly {list(FILE_KEYS)}, in order")
        return None
    return data


def check_file(
    path: Path,
    spec: Spec,
    ids: dict,
    faults: list[str],
    disputed=False,
    capabilities=None,
    refusals=None,
    value_refusals=None,
    defaults=None,
    exceptions=None,
    ceilings=None,
) -> tuple[str, int]:
    """Checks a family's file, counting in ``capabilities``, where given, the cases each marks;
    noting in ``refusals``, where given, each format's reason or constraint a text is refused for,
    and in ``value_refusals`` each format's reason or constraint a ``value`` is refused for. Given
    ``defaults``, it holds each case's lengths, noting in ``exceptions`` each accepted case whose
    ``written`` breaks its own bound, and given ``ceilings``, each ``max_length`` a case sets to
    its ceiling (``check_case``)."""
    data = read_file(path, faults)
    if data is None:
        return path.stem, 0
    family, about, cases = data["family"], data["about"], data["cases"]
    if family != path.stem:
        faults.append(f"{path.name}: the family is {family!r}, not the file's name")
    if not FAMILY_NAME.fullmatch(path.stem):
        faults.append(f"{path.name}: a family's name is lower-case words joined by '-'")
    if not isinstance(about, str) or not about.endswith(".") or "\n" in about:
        faults.append(f"{path.name}: about is no sentence")
    if not isinstance(cases, list):
        faults.append(f"{path.name}: cases is no array")
        return path.stem, 0
    for case in cases:
        check_case(case, path.stem, spec, faults, disputed, defaults, exceptions, ceilings)
        cid = case.get("id") if isinstance(case, dict) else None
        if isinstance(cid, str):
            if cid in ids:
                faults.append(f"{path.name}: the id {cid} is also in {ids[cid]}")
            ids[cid] = path.name
        if capabilities is not None and isinstance(case, dict):
            for mark in marks(case, spec):
                capabilities[mark] = capabilities.get(mark, 0) + 1
        if refusals is not None and isinstance(case, dict) and "value" not in case:
            refused = case.get("refused")
            if isinstance(refused, dict):
                for key in ("reason", "constraint"):
                    if isinstance(refused.get(key), str):
                        refusals.add((case.get("format"), refused[key]))
        if value_refusals is not None and isinstance(case, dict) and "value" in case:
            refused = case.get("refused")
            if isinstance(refused, dict):
                for key in ("reason", "constraint"):
                    if isinstance(refused.get(key), str):
                        value_refusals.add((case.get("format"), refused[key]))
    if isinstance(about, str) and all(isinstance(c, dict) for c in cases):
        try:
            laid_out = dump_family(family, about, cases)
        except (ValueError, TypeError, KeyError, AttributeError):
            laid_out = None
        if raw_text(path) != laid_out:
            faults.append(f"{path.name}: not laid out as the contract lays a file out")
    return path.stem, len(cases)


def raw_text(path: Path) -> str:
    return path.read_bytes().decode("ascii", "replace")


def check_readme(
    cases_dir: Path,
    counts: dict[str, int],
    capabilities: dict[str, int],
    ids: dict[str, str],
    faults: list[str],
    spec: Spec | None = None,
    refusals: set[tuple[str, str]] | None = None,
    value_refusals: set[tuple[str, str]] | None = None,
) -> None:
    readme = cases_dir / "README.md"
    if not readme.exists():
        faults.append("README.md: missing")
        return
    listed: dict[str, int] = {}
    total = None
    raw = readme.read_bytes()
    if b"\r" in raw:
        faults.append("README.md: a carriage return, where a line ends with a line feed alone")
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    check_version(lines, faults)
    check_contract(raw.decode("utf-8"), faults)
    check_capabilities(lines, {**dict.fromkeys(ANSWERS, 0), **capabilities}, faults)
    check_choices(lines, ids, faults)
    if spec is not None:
        check_limits(lines, spec, refusals or set(), faults)
        check_writer_reasons(lines, spec, value_refusals or set(), faults)
        check_writer_options(lines, spec, faults)
        check_digit_bounds(lines, spec, faults)
        check_exact_bounds(lines, spec, faults)
    for line in lines:
        row = ROW.match(line)
        if row:
            name, link, count = row.groups()
            if link != f"{name}.json":
                faults.append(f"README.md: the row for {name} links {link}")
            if name in listed:
                faults.append(f"README.md: {name} has two rows in the table of families")
            listed[name] = int(count.replace(",", ""))
        found = TOTAL.match(line)
        if found:
            total = int(found.group(1).replace(",", ""))
    for name in sorted(set(counts) | set(listed)):
        if name not in listed:
            faults.append(f"README.md: no row for {name}.json")
        elif name not in counts:
            faults.append(f"README.md: a row for {name}, which has no file")
        elif listed[name] != counts[name]:
            faults.append(f"README.md: {name} has {counts[name]:,} cases, not {listed[name]:,}")
    if total != sum(counts.values()):
        faults.append(f"README.md: the total is {sum(counts.values()):,} cases, not {total}")


def check_version(lines: list[str], faults: list[str]) -> None:
    """The README's line stating the version its cases are written to, before the contract."""
    head = lines[: lines.index(BEGIN)] if BEGIN in lines else lines
    stated = [int(m[1]) for m in map(VERSION_LINE.match, head) if m]
    if len(stated) != 1:
        faults.append("README.md: no one line before the contract stating the format's version")
    elif stated[0] != VERSION:
        faults.append(f"README.md: the cases are written to version {stated[0]}, not {VERSION}")


def check_contract(readme: str, faults: list[str]) -> None:
    """The contract in the README: each marker on one line of its own, once, the first before the
    last, and between them this version's contract byte for byte, as ``sync.py`` writes it, which
    ``CONTRACT_DIGEST`` names. A hub's own check runs this, and ``sync.py --check`` only where it is
    run, over a clone of every hub."""
    lines = readme.split("\n")
    if lines.count(BEGIN) != 1 or lines.count(END) != 1 or lines.index(BEGIN) > lines.index(END):
        faults.append(
            f"README.md: no one line {BEGIN!r} before one line {END!r}, between which the"
            " contract is"
        )
        return
    first, last = lines.index(BEGIN), lines.index(END)
    block = "\n".join(lines[first : last + 1])
    if hashlib.sha256(block.encode("utf-8")).hexdigest() != CONTRACT_DIGEST:
        faults.append(
            f"README.md: the contract between the markers is not the contract of version {VERSION}"
            " as it stands: run sync.py of ltr8-io-standards, where a change to it is made"
        )


def check_choices(lines: list[str], ids: dict[str, str], faults: list[str]) -> None:
    """The README's table of choices met within families of the standard's answers: each row's
    last cell names, in backquotes, ids of the suite. A table of no row is a fault: a README with
    no such choice has no section."""
    header, rows = False, 0
    for line in single_section(lines, CHOICES, faults) or []:
        if not line.startswith("| ") or set(line) <= set("|- "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        named = re.findall(r"`([^`]+)`", cells[-1])
        if cells[-1] == "Cases":
            header = True
            continue
        rows += 1
        if not named:
            faults.append(f"README.md: the choice {cells[0]!r} names no case")
        for cid in named:
            if cid not in ids:
                faults.append(f"README.md: the choice {cells[0]!r} names {cid}, not in the suite")
    if header and not rows:
        no_row(CHOICES, [], "where none has no section", faults)


def table_rows(section: list[str], header: str) -> list[list[str]] | None:
    """The cells of each row of the table in ``section`` whose first header cell is ``header``,
    or None where there is no such table."""
    rows: list[list[str]] | None = None
    for line in section:
        if not line.startswith("|"):
            if rows is not None:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if rows is None:
            if cells[0] == header:
                rows = []
        elif not set(line) <= set("|-: "):
            rows.append(cells)
    return rows


def names_in(cell: str) -> list[str]:
    return re.findall(r"`([^`]+)`", cell)


def leading_names(cell: str) -> list[str]:
    """The name in backquotes that leads each ``, ``-separated item of a cell: what follows it,
    as ``with`` and an option's name, or a note, is no name of a format."""
    found = (re.match(r"`([^`]+)`", item) for item in cell.split(", "))
    return [m[1] for m in found if m]


def figure(cell: str) -> int | None:
    """A length as the README writes it, ``N`` or ``N,NNN`` with an optional `` KiB`` or
    `` MiB``, in octets; None where it is none."""
    m = FIGURE.fullmatch(cell)
    return int(m[1].replace(",", "")) * UNITS[m[2]] if m else None


def section_of(lines: list[str], heading: str) -> list[str] | None:
    """The lines of the README's section under ``heading``, to the next section or the contract;
    None where there is no such section."""
    if heading not in lines:
        return None
    start = lines.index(heading) + 1
    end = next(
        (i for i in range(start, len(lines)) if lines[i].startswith("## ") or lines[i] == BEGIN),
        len(lines),
    )
    return lines[start:end]


def ceiling_rows(lines: list[str]) -> list[tuple[list[str], int | None, int | None, list[str]]]:
    """The rows of the README's table of ceilings under ``## The limits``: each row's formats, its
    default and its ceiling, None where a cell is no figure, and the options it names after
    ``with``."""
    out = []
    for cells in table_rows(section_of(lines, LIMITS) or [], "`max_length` of") or []:
        if len(cells) != 3:
            continue
        items = cells[0].split(", ")
        needs = [n for item in items if item.startswith("with ") for n in names_in(item)]
        out.append((leading_names(cells[0]), figure(cells[1]), figure(cells[2]), needs))
    return out


def length_defaults(lines: list[str]) -> dict[str, tuple[int, frozenset[str]]]:
    """Each format's default ``max_length``, by the README's table of ceilings under
    ``## The limits``, with the options its row names after ``with``: the default holds of a case
    only where the case sets each of them, as ``mailbox``, with ``allow_dot_atom_domain`` says."""
    return {
        name: (default, frozenset(needs))
        for names, default, _, needs in ceiling_rows(lines)
        if default is not None
        for name in names
    }


def length_ceilings(lines: list[str]) -> dict[str, tuple[int, frozenset[str]]]:
    """Each format's ceiling of ``max_length``, by the same table, with the options its row names
    after ``with``: the most a parser can be made with, eight times the default. A spelling out of
    bounds of ``max_length`` is written at it, and a ``max_length`` past it builds no parser."""
    return {
        name: (ceiling, frozenset(needs))
        for names, _, ceiling, needs in ceiling_rows(lines)
        if ceiling is not None
        for name in names
    }


def check_writer_reasons(
    lines: list[str], spec: Spec, value_refusals: set[tuple[str, str]], faults: list[str]
) -> None:
    """The README's table of the writer's reasons against the hub's formats and the suite: each
    row's reason is a writer's reason of each format it names, a ``value`` of each is refused for
    it, and each writer's reason of each format has a row. A row whose last cell begins
    ``no case``, of a value no file of the suite can hold, has no ``value`` refused for it."""
    section = single_section(lines, WRITER_REASONS, faults)
    if section is None:
        faults.append(f"README.md: no section {WRITER_REASONS!r}")
        return
    rows = table_rows(section, "Reason")
    if NO_WRITER_REASON in section:
        if rows is not None:
            faults.append(f"README.md: {WRITER_REASONS} says there is none, and lists some")
    elif rows is None:
        faults.append(
            f"README.md: {WRITER_REASONS} has no table of reasons, and not {NO_WRITER_REASON!r}"
        )
    else:
        no_row(WRITER_REASONS, rows, f"where none says {NO_WRITER_REASON!r}", faults)
    listed: set[tuple[str, str]] = set()
    for cells in rows or []:
        if len(cells) < 2 or len(names_in(cells[0])) != 1:
            faults.append(f"README.md: a writer's reason's row {cells[:1]} names no one reason")
            continue
        reason = names_in(cells[0])[0]
        formats = leading_names(cells[1])
        last = cells[-1] if len(cells) > 2 else ""
        no_case = last.startswith(NO_CASE) and bool(last[len(NO_CASE) :].strip())
        if last.startswith(NO_CASE) and not no_case:
            faults.append(
                f"README.md: the row of the writer's reason {reason} says no case, not why"
            )
        elif last.startswith("no case") and not no_case:
            first = " ".join(last.split()[:2])
            faults.append(
                f"README.md: the row of the writer's reason {reason} begins {first!r},"
                f" not {NO_CASE!r}"
            )
        if not formats:
            faults.append(f"README.md: the writer's reason {reason} is of no format")
        for name in formats:
            fmt = spec.formats.get(name)
            if fmt is None:
                faults.append(f"README.md: the writer's reason {reason} is of {name}, no format")
            elif reason not in fmt.write_reasons:
                faults.append(f"README.md: {reason} is no writer's reason of {name}")
            elif no_case and (name, reason) in value_refusals:
                faults.append(
                    f"README.md: a value of {name} is refused for {reason}, whose row says no"
                    " case states it"
                )
            elif not no_case and (name, reason) not in value_refusals:
                faults.append(f"README.md: no value of {name} is refused for {reason}")
            listed.add((name, reason))
    for name, fmt in sorted(spec.formats.items()):
        for reason in sorted(fmt.write_reasons):
            if (name, reason) not in listed:
                faults.append(f"README.md: no row of {WRITER_REASONS!r} for {reason} of {name}")


def check_writer_options(lines: list[str], spec: Spec, faults: list[str]) -> None:
    """The README's list of the writer's options against the hub's formats, both ways: each row's
    option is one of each format it names and in that format's ``plain_write_options``, and each
    option there has a row."""
    section = single_section(lines, WRITER_OPTIONS, faults)
    if section is None:
        faults.append(f"README.md: no section {WRITER_OPTIONS!r}")
        return
    rows = table_rows(section, "Option")
    if NO_WRITER_OPTION in section:
        if rows is not None:
            faults.append(f"README.md: {WRITER_OPTIONS} says there is none, and lists some")
    elif rows is None:
        faults.append(
            f"README.md: {WRITER_OPTIONS} has no table of options, and not {NO_WRITER_OPTION!r}"
        )
    else:
        no_row(WRITER_OPTIONS, rows, f"where none says {NO_WRITER_OPTION!r}", faults)
    listed: set[tuple[str, str]] = set()
    for cells in rows or []:
        if len(cells) < 2 or len(names_in(cells[0])) != 1:
            faults.append(f"README.md: a writer's option's row {cells[:1]} names no one option")
            continue
        option = names_in(cells[0])[0]
        formats = leading_names(cells[1])
        if not formats:
            faults.append(f"README.md: the writer's option {option} is of no format")
        for name in formats:
            fmt = spec.formats.get(name)
            if fmt is None:
                faults.append(f"README.md: the writer's option {option} is of {name}, no format")
            elif option not in fmt.options:
                faults.append(f"README.md: {option} is no option of {name}")
            elif option not in fmt.plain_write_options:
                faults.append(f"README.md: {option} is no writer's option of {name} in check.py")
            listed.add((name, option))
    for name, fmt in sorted(spec.formats.items()):
        for option in sorted(fmt.plain_write_options):
            if (name, option) not in listed:
                faults.append(f"README.md: no row of {WRITER_OPTIONS!r} for {option} of {name}")


def check_digit_bounds(lines: list[str], spec: Spec, faults: list[str]) -> None:
    """The README's table of the options that bound a run of digits against the hub's formats,
    both ways: each row's option bounds a run of each format it names with the reason the row
    names, a reason of a read of the format, and each bound ``check.py`` names has a row. A hub
    whose formats have none has no such section."""
    section = single_section(lines, DIGIT_BOUNDS, faults)
    having = any(f.digit_bounds for f in spec.formats.values())
    if section is None:
        if having:
            faults.append(f"README.md: no section {DIGIT_BOUNDS!r}")
        return
    rows = table_rows(section, "Option")
    if rows is None:
        faults.append(f"README.md: {DIGIT_BOUNDS} has no table of options")
    else:
        no_row(DIGIT_BOUNDS, rows, "where none has no section", faults)
    listed: set[tuple[str, str]] = set()
    for cells in rows or []:
        if len(cells) < 3 or len(names_in(cells[0])) != 1 or len(names_in(cells[2])) != 1:
            faults.append(f"README.md: a bound of a run of digits {cells[:1]} names no one option")
            continue
        option, reason = names_in(cells[0])[0], names_in(cells[2])[0]
        formats = leading_names(cells[1])
        if not formats:
            faults.append(f"README.md: the bound of a run of digits {option} is of no format")
        for name in formats:
            fmt = spec.formats.get(name)
            if fmt is None:
                faults.append(f"README.md: the bound {option} is of {name}, no format")
            elif fmt.digit_bounds.get(option) != reason:
                faults.append(
                    f"README.md: {option} of {name} bounds no run of digits with {reason} in"
                    " check.py"
                )
            elif reason not in fmt.reasons:
                faults.append(f"README.md: {reason} is no reason of a read of {name}")
            listed.add((name, option))
    for name, fmt in sorted(spec.formats.items()):
        for option in sorted(fmt.digit_bounds):
            if (name, option) not in listed:
                faults.append(f"README.md: no row of {DIGIT_BOUNDS!r} for {option} of {name}")


def check_exact_bounds(lines: list[str], spec: Spec, faults: list[str]) -> None:
    """The README's table of the options that judge a text's exact value against the hub's
    formats, both ways: each row's option is one of ``exact_bounds`` of each format it names, and
    each one ``check.py`` names has a row. A hub whose formats have none has no such section."""
    for name, fmt in sorted(spec.formats.items()):
        for option in sorted(fmt.exact_bounds & fmt.defaults):
            faults.append(
                f"{name}: {option} judges a text's exact value, and such a bound has no default"
            )
    section = single_section(lines, EXACT_BOUNDS, faults)
    having = any(f.exact_bounds for f in spec.formats.values())
    if section is None:
        if having:
            faults.append(f"README.md: no section {EXACT_BOUNDS!r}")
        return
    rows = table_rows(section, "Option")
    if rows is None:
        faults.append(f"README.md: {EXACT_BOUNDS} has no table of options")
    else:
        no_row(EXACT_BOUNDS, rows, "where none has no section", faults)
    listed: set[tuple[str, str]] = set()
    seen: set[str] = set()
    for cells in rows or []:
        if len(cells) < 2 or len(names_in(cells[0])) != 1:
            faults.append(f"README.md: a bound of a text's exact value {cells[:1]} names no option")
            continue
        option, formats = names_in(cells[0])[0], leading_names(cells[1])
        once_each(EXACT_BOUNDS, option, formats, seen, faults)
        if not formats:
            faults.append(f"README.md: the bound of a text's exact value {option} is of no format")
        for name in formats:
            fmt = spec.formats.get(name)
            if fmt is None:
                faults.append(f"README.md: the bound {option} is of {name}, no format")
            elif option not in fmt.exact_bounds:
                faults.append(
                    f"README.md: {option} of {name} judges no text's exact value in check.py"
                )
            listed.add((name, option))
    for name, fmt in sorted(spec.formats.items()):
        for option in sorted(fmt.exact_bounds):
            if (name, option) not in listed:
                faults.append(f"README.md: no row of {EXACT_BOUNDS!r} for {option} of {name}")


def check_exact_partners(cases_dir: Path, spec: Spec, faults: list[str]) -> None:
    """Each accepted case that holds ``written`` and sets an option that judges a text's exact
    value, whose value the hub's ``write`` refuses for that option under the case's options, has a
    partner: a case of the same format and options whose ``input`` is that ``written``, refused
    for that option alone. Only a case so refused is a partner: the accepted case itself, whose
    ``written`` may be its ``input``, is none, and nor is a case of another format or options. A
    case whose value or options are faulted is not asked of the ``write``. A format with no
    ``write`` is not held here: the hub's generator holds it."""
    cases = []
    for path in family_files(cases_dir):
        data = read_file(path, [])
        if isinstance(data, dict) and isinstance(data.get("cases"), list):
            cases += [c for c in data["cases"] if isinstance(c, dict)]

    def key(case: dict, text) -> tuple:
        options = case.get("options", {})
        return case.get("format"), json.dumps(options, sort_keys=True), tuple(code_points(text))

    refused_for: dict[tuple, set[str]] = {}
    for case in cases:
        refused = case.get("refused")
        alone = isinstance(refused, dict) and list(refused) == ["constraint"]
        text = case.get("input")
        held = alone and isinstance(text, (str, list)) and isinstance(case.get("options", {}), dict)
        if held and isinstance(refused["constraint"], str):
            refused_for.setdefault(key(case, text), set()).add(refused["constraint"])
    for case in cases:
        fmt = spec.formats.get(case.get("format"))
        options = case.get("options")
        if fmt is None or fmt.write is None or not isinstance(options, dict):
            continue
        set_here = sorted(fmt.exact_bounds & set(options))
        if not set_here or "accepted" not in case or not isinstance(case.get("written"), str):
            continue
        checks = [fmt.options.get(name) for name in options]
        if None in checks or any(c(options[n]) for c, n in zip(checks, options, strict=True)):
            continue
        if fmt.value(case["accepted"]) is not None:
            continue
        try:
            got = fmt.write(case["accepted"], options)
        except (Exception, SystemExit) as e:
            faults.append(
                f"case {case.get('id')}: the hub's write cannot judge the value read:"
                f" {type(e).__name__}: {e}"
            )
            continue
        if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "constraint"):
            continue
        if got[1] not in set_here:
            continue
        if got[1] not in refused_for.get(key(case, case["written"]), set()):
            faults.append(
                f"case {case.get('id')}: its value's write is refused for {got[1]}, and no case"
                f" reads its written {case['written']!r} under its options, refused for it"
            )


def check_limits(
    lines: list[str], spec: Spec, refusals: set[tuple[str, str]], faults: list[str]
) -> None:
    """The README's section on the limits against the hub's formats and the suite: a reason or
    constraint of each row that each format it reads has, and that a text of each is refused
    with; a ceiling of eight times the default for each format with a ``max_length``."""
    section = single_section(lines, LIMITS, faults)
    if section is None:
        faults.append(f"README.md: no section {LIMITS!r}")
        return
    rows = table_rows(section, "Refusal")
    if NO_LIMIT in section:
        if rows is not None:
            faults.append(f"README.md: {LIMITS} says no refusal is a limit, and lists some")
    elif rows is None:
        faults.append(f"README.md: {LIMITS} has no table of refusals, and not {NO_LIMIT!r}")
    else:
        no_row(LIMITS, rows, f"where none says {NO_LIMIT!r}", faults)
    seen: set[tuple[str, str]] = set()
    for cells in rows or []:
        if len(cells) < 2 or not names_in(cells[0]) or len(names_in(cells[0])) != 1:
            faults.append(f"README.md: a limit's row {cells[:1]} names no one refusal")
            continue
        refusal = names_in(cells[0])[0]
        formats = leading_names(cells[1])
        if not formats:
            faults.append(f"README.md: the limit {refusal} reads no format")
        for name in formats:
            if (refusal, name) in seen:
                faults.append(f"README.md: the limit {refusal} of {name} is given twice")
            seen.add((refusal, name))
            fmt = spec.formats.get(name)
            if fmt is None:
                faults.append(f"README.md: the limit {refusal} reads {name}, which is no format")
                continue
            known = fmt.reasons if refusal.isupper() else fmt.constraints
            kind = "reason of a read" if refusal.isupper() else "constraint"
            if refusal not in known and refusal in fmt.write_reasons:
                faults.append(
                    f"README.md: the limit {refusal} is a writer's reason of {name}, and a"
                    " writer's reason is no limit"
                )
            elif refusal not in known:
                faults.append(f"README.md: the limit {refusal} is no {kind} of {name}")
            elif (name, refusal) not in refusals:
                faults.append(f"README.md: no text of {name} is refused for the limit {refusal}")
    check_ceilings(section, spec, faults)


def check_ceilings(section: list[str], spec: Spec, faults: list[str]) -> None:
    """The README's table of the ceilings of ``max_length``: a row for each format that holds one,
    of a default the format's ``check.py`` names and a ceiling eight times it, the options it names
    after ``with`` each one of the format."""
    having = {n for n, f in spec.formats.items() if "max_length" in f.constraints}
    rows = table_rows(section, "`max_length` of")
    if rows is None and not having:
        return
    if rows == []:
        faults.append(
            f"README.md: the table of ceilings under {LIMITS!r} has no row, where a hub with no"
            " max_length has no table"
        )
    listed: set[str] = set()
    for cells in rows or []:
        formats = leading_names(cells[0])
        if len(cells) != 3 or not formats:
            faults.append(f"README.md: a max_length row {cells[:1]} names no format or a figure")
            continue
        default, ceiling = figure(cells[1]), figure(cells[2])
        if default is None or ceiling is None:
            faults.append(f"README.md: the max_length row of {formats} has no figures")
            continue
        items = cells[0].split(", ")
        needs = [n for item in items if item.startswith("with ") for n in names_in(item)]
        if any(i.split(" ")[0] == "with" and not names_in(i) for i in items):
            faults.append(f"README.md: the max_length row of {formats} is with no option")
        for name in formats:
            fmt = spec.formats.get(name)
            if name not in having:
                faults.append(f"README.md: {name} has no max_length constraint, and a row")
            elif name in listed:
                faults.append(f"README.md: {name} has two max_length rows")
            elif "max_length" not in fmt.defaults:
                faults.append(
                    f"README.md: the max_length row gives {name} a default, which check.py does"
                    " not name"
                )
            for option in needs:
                if fmt is not None and option not in fmt.options:
                    faults.append(
                        f"README.md: the max_length row of {name} is with {option}, no option of"
                        f" {name}"
                    )
            listed.add(name)
        if ceiling != 8 * default:
            faults.append(
                f"README.md: the max_length ceiling of {formats} is {cells[2]}, not eight times"
                f" its default {cells[1]}"
            )
    for name in sorted(having - listed):
        faults.append(f"README.md: no max_length row for {name}")


def check_capabilities(lines: list[str], capabilities: dict[str, int], faults: list[str]) -> None:
    """The README's table of capabilities against the cases each marks: a README with no section
    lists none. A capability of an answer, which a port may declare whatever the suite marks, has
    its row in every README, of 0 where no case marks it."""
    listed: dict[str, int] = {}
    for line in single_section(lines, CAPABILITIES, faults) or []:
        row = CAPABILITY.match(line)
        if row:
            if row[1] in listed:
                faults.append(f"README.md: the capability {row[1]} has two rows")
            listed[row[1]] = int(row[2].replace(",", ""))
    for name in sorted(set(capabilities) | set(listed)):
        if name not in listed:
            faults.append(f"README.md: no row for the capability {name}")
        elif name not in capabilities:
            faults.append(f"README.md: a row for the capability {name}, which no case marks")
        elif listed[name] != capabilities[name]:
            faults.append(
                f"README.md: {name} marks {capabilities[name]:,} cases, not {listed[name]:,}"
            )


def check_suite(
    cases_dir: Path, spec: Spec, faults: list[str], exceptions: list[str] | None = None
) -> dict[str, int]:
    """Checks the suite and its README, noting in ``exceptions``, where given, each accepted case
    whose ``written`` breaks its own bound of a length, whose write a reader expects refused."""
    ids: dict[str, str] = {}
    capabilities: dict[str, int] = {}
    for entry in irregular_entries(cases_dir):
        faults.append(f"{entry.name}: named as a file of the suite, and no regular file")
    readme = cases_dir / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else []
    defaults = length_defaults(lines)
    ceilings = length_ceilings(lines)
    refusals: set[tuple[str, str]] = set()
    value_refusals: set[tuple[str, str]] = set()
    noted: list[str] = [] if exceptions is None else exceptions
    counts = dict(
        check_file(
            p,
            spec,
            ids,
            faults,
            capabilities=capabilities,
            refusals=refusals,
            value_refusals=value_refusals,
            defaults=defaults,
            exceptions=noted,
            ceilings=ceilings,
        )
        for p in family_files(cases_dir)
    )
    if not counts:
        faults.append(f"no *.json in {cases_dir}")
    elif not sum(counts.values()):
        faults.append(f"no case in any file of {cases_dir}")
    check_readme(cases_dir, counts, capabilities, ids, faults, spec, refusals, value_refusals)
    if counts:
        check_value_constraints(spec, value_refusals, faults, lines)
        check_exact_partners(cases_dir, spec, faults)
    disputed = cases_dir.parent / "disputed"
    if disputed.is_dir():
        for path in family_files(disputed):
            check_file(path, spec, {}, faults, disputed=True, defaults=defaults, ceilings=ceilings)
    return counts


def single_section(lines: list[str], heading: str, faults: list[str]) -> list[str] | None:
    """The README's section under ``heading``, as ``section_of`` finds it, with a fault where the
    heading is given more than once."""
    if lines.count(heading) > 1:
        faults.append(f"README.md: {heading} is given {lines.count(heading)} times")
    return section_of(lines, heading)


def no_row(heading: str, rows: list[list[str]], instead: str, faults: list[str]) -> None:
    """Faults a table of no row under ``heading``: ``instead`` says what the README holds then."""
    if not rows:
        faults.append(f"README.md: {heading} has a table of no row, {instead}")


def once_each(heading: str, name: str, formats: list[str], seen: set, faults: list[str]) -> None:
    """Faults a row's name given twice under ``heading``, and a format given twice in one row."""
    if name in seen:
        faults.append(f"README.md: {name} has two rows under {heading!r}")
    seen.add(name)
    for twice in sorted({f for f in formats if formats.count(f) > 1}):
        faults.append(f"README.md: {twice} is named twice in the row of {name} under {heading!r}")


def unbroken_constraints(
    lines: list[str], spec: Spec, value_refusals: set[tuple[str, str]], faults: list[str]
) -> set[tuple[str, str]]:
    """The constraints the README lists under ``## The constraints no write breaks``, each of the
    formats its row names: a constraint of a format that writes a value, which no write of a value
    can break, with the row's last cell saying why. No ``value`` case is refused for one. A README
    with no such section lists none."""
    section = single_section(lines, UNBROKEN, faults)
    if section is None:
        return set()
    rows = table_rows(section, "Constraint")
    if rows is None:
        faults.append(f"README.md: {UNBROKEN} has no table of constraints")
        return set()
    no_row(UNBROKEN, rows, "where none has no section", faults)
    marked: set[tuple[str, str]] = set()
    seen: set[str] = set()
    for cells in rows:
        if len(names_in(cells[0])) != 1:
            faults.append(f"README.md: a row of {UNBROKEN!r} {cells[:1]} names no one constraint")
            continue
        if len(cells) < 3:
            faults.append(
                f"README.md: the row of {names_in(cells[0])[0]} under {UNBROKEN!r} has no cell"
                " that says why"
            )
            continue
        constraint, formats = names_in(cells[0])[0], leading_names(cells[1])
        once_each(UNBROKEN, constraint, formats, seen, faults)
        if not cells[-1].strip():
            faults.append(f"README.md: the row of {constraint} under {UNBROKEN!r} says not why")
        if not formats:
            faults.append(f"README.md: the row of {constraint} under {UNBROKEN!r} is of no format")
        for name in formats:
            fmt = spec.formats.get(name)
            if fmt is None:
                faults.append(f"README.md: {constraint} no write breaks is of {name}, no format")
            elif constraint not in fmt.constraints:
                faults.append(f"README.md: {constraint} is no constraint of {name}")
            elif not fmt.writes:
                faults.append(f"README.md: {name} writes no value, so no row of {UNBROKEN!r}")
            elif (name, constraint) in value_refusals:
                faults.append(
                    f"README.md: a value of {name} is refused for {constraint}, which its row of"
                    f" {UNBROKEN!r} says no write of a value can break"
                )
            else:
                marked.add((name, constraint))
    return marked


def check_value_constraints(
    spec: Spec, value_refusals: set[tuple[str, str]], faults: list[str], lines: list[str] = ()
) -> None:
    """Each constraint of a format that writes a value, which a write of a value can break, has a
    ``value`` case refused for it, so that a write of a value that skips that judgement fails a
    reader. One the README lists under ``## The constraints no write breaks`` has none."""
    marked = unbroken_constraints(list(lines), spec, value_refusals, faults)
    for name, fmt in sorted(spec.formats.items()):
        if fmt.writes:
            for constraint in sorted(fmt.constraints):
                if (name, constraint) in marked:
                    continue
                if (name, constraint) not in value_refusals:
                    faults.append(
                        f"{name}: no `value` case is refused for {constraint}, which its write of a"
                        " value judges"
                    )


# Writing


@dataclass
class Family:
    name: str
    about: str
    cases: list[dict]


def written_files(families: list[Family]) -> dict[str, str]:
    seen: set[str] = set()
    for family in families:
        for case in family.cases:
            if case["id"] in seen:
                raise ValueError(f"the id {case['id']} is written twice")
            seen.add(case["id"])
    return {f"{f.name}.json": dump_family(f.name, f.about, f.cases) for f in families}


def check_written(directory: Path, families: list[Family], faults: list[str]) -> None:
    for name, content in written_files(families).items():
        path = directory / name
        if not path.exists() or path.read_bytes() != content.encode("ascii"):
            faults.append(f"{path.name}: not as write_cases.py writes it")


def write(directory: Path, families: list[Family]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, content in written_files(families).items():
        (directory / name).write_bytes(content.encode("ascii"))


def main_check(
    spec: Spec,
    cases_dir: Path,
    families: Callable[[], tuple[list, list]] | None,
    hub_faults: list[str] | None = None,
) -> None:
    """Checks the suite in ``cases_dir`` against the contract and ``spec``, and, given the hub's
    writer, that the suite and the disputed cases are as it writes them. Exits 1 on any fault.
    ``hub_faults`` are the faults the hub's own checks found, which it has printed: given them, the
    summary says no fault only where neither found one, and exits 1 where either did. Without them
    it says what the shared check found, and no more."""
    faults: list[str] = []
    exceptions: list[str] = []
    counts = check_suite(cases_dir, spec, faults, exceptions)
    if families is not None:
        suite, disputed = families()
        check_written(cases_dir, suite, faults)
        check_written(cases_dir.parent / "disputed", disputed, faults)
    for fault in faults[:200]:
        print(fault)
    if len(faults) > 200:
        print(f"... and {len(faults) - 200} more")
    total = sum(counts.values())
    if exceptions:
        print(
            f"{len(exceptions):,} accepted cases whose written breaks their own bound of a length,"
            " whose write a reader expects refused for it"
        )
    print(summary(len(counts), total, faults, hub_faults))
    sys.exit(1 if faults or hub_faults else 0)


def summary(files: int, total: int, faults: list[str], hub_faults: list[str] | None) -> str:
    """The last line of a check: no fault only where the shared check and the hub's own, where the
    hub gives its faults, found none."""
    head = f"{files} files, {total:,} cases: "
    if hub_faults is None:
        return head + ("FAULTS" if faults else "no fault") + " of the shared check"
    if not faults and not hub_faults:
        return head + "no fault"
    return head + f"FAULTS, {len(hub_faults):,} of the hub's and {len(faults):,} of the shared"


def main_write(here: Path, families: Callable[[], tuple[list, list]], argv=None) -> None:
    """Writes the hub's families into ``cases/`` and its disputed cases into ``disputed/``; with
    ``--check``, writes nothing and exits 1 where a file differs."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    suite, disputed = families()
    cases_dir = here.parent / "cases"
    disputed_dir = here.parent / "disputed"
    if args.check:
        faults: list[str] = []
        check_written(cases_dir, suite, faults)
        check_written(disputed_dir, disputed, faults)
        for fault in faults:
            print(fault)
        sys.exit(1 if faults else 0)
    write(cases_dir, suite)
    if disputed:
        write(disputed_dir, disputed)
    for family in suite:
        print(f"{family.name}: {len(family.cases)}")
    print(f"{len(suite)} families, {sum(len(f.cases) for f in suite):,} cases;"
          f" {sum(len(f.cases) for f in disputed)} disputed")  # fmt: skip


# Planted faults


def plant(kind: str, cases_dir: Path, out: Path, spec: Spec | None = None) -> list[str]:
    """Copies the suite to ``out``, planting faults of ``kind``, and answers what was changed.
    ``--kind write`` needs the hub's spec, so that it plants nothing its checker cannot report."""
    if kind == "write" and spec is None:
        raise ValueError("--kind write needs the hub's spec, its check.py's SPEC")
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(cases_dir, out)
    files = family_files(out)
    loaded = [(p, json.loads(p.read_text(encoding="ascii"))) for p in files]
    if kind == "answer":
        return plant_answers(loaded)
    if kind == "layout":
        return plant_layout(files)
    if kind == "write":
        return plant_writes(out, loaded, spec)
    raise ValueError(kind)


def plant_answers(loaded: list[tuple[Path, dict]]) -> list[str]:
    """Four cases' answers changed, each of a kind: an index, a value, a verdict, a written text;
    and where the suite holds them, three more: a length refusal's count, the text written for a
    ``value`` under options, and the reason a ``value`` is refused for."""
    changed: list[str] = []
    wanted = ["index", "value", "verdict", "written", "count", "value-written", "write-reason"]
    touched: set[Path] = set()
    suite = {"cases": [c for _, data in loaded for c in data["cases"]]}
    for kind in wanted:
        for path, data in loaded:
            # A reason a value is refused for is taken from the whole suite: a file of writes may
            # hold one reason of a format alone.
            pool = suite if kind == "write-reason" else data
            fitting = (c for c in data["cases"] if c["id"] not in changed and fits(kind, c, pool))
            case = next(fitting, None)
            if case is None:
                continue
            mutate(kind, case, pool)
            changed.append(case["id"])
            touched.add(path)
            break
    for path, data in loaded:
        if path in touched:
            laid_out = dump_family(data["family"], data["about"], data["cases"])
            path.write_text(laid_out, encoding="ascii")
    return changed


def fits(kind: str, case: dict, data: dict) -> bool:
    refused = case.get("refused", {})
    if kind == "index":
        return "index" in refused
    if kind == "value":
        return "accepted" in case and changeable(case["accepted"])
    if kind == "verdict":
        return "accepted" in case and "input" in case and donor(case, data) is not None
    if kind == "count":
        return refused.get("constraint") == "max_length" and type(refused.get(COUNT)) is int
    if kind == "value-written":
        return "value" in case and "options" in case and isinstance(case.get("written"), str)
    if kind == "write-reason":
        return "value" in case and "reason" in refused and reason_donor(case, data) is not None
    return "written" in case and isinstance(case["written"], str)


def reason_donor(case: dict, data: dict) -> str | None:
    """Another reason a ``value`` of the case's format is refused for, among ``data``'s cases, or
    failing that, a reason a text of it is refused for."""
    others = sorted(data["cases"], key=lambda other: "value" not in other)
    for other in others:
        reason = other.get("refused", {}).get("reason")
        same = other["format"] == case["format"]
        if same and reason is not None and reason != case["refused"]["reason"]:
            return reason
    return None


def donor(case: dict, data: dict) -> dict | None:
    """A refusal of another case of the file, of the same format and options and with a reason: a
    verdict turned to it names a reason the format has, so a reader fails the case rather than
    finding a fault."""
    for other in data["cases"]:
        refused = other.get("refused", {})
        same = other["format"] == case["format"] and other.get("options") == case.get("options")
        if same and "reason" in refused and "value" not in other:
            return refused
    return None


def changeable(value) -> bool:
    if isinstance(value, (str, bool)) or type(value) is int:
        return True
    if isinstance(value, dict):
        return any(changeable(v) for v in value.values())
    if isinstance(value, list):
        return any(changeable(v) for v in value)
    return False


def mutate(kind: str, case: dict, data: dict) -> None:
    if kind == "index":
        case["refused"]["index"] += 1
    elif kind == "value":
        case["accepted"] = changed(case["accepted"])
    elif kind == "verdict":
        refusal = dict(donor(case, data))
        if "index" in refusal:
            refusal["index"] = 0
        del case["accepted"]
        case.pop("written", None)
        case["refused"] = refusal
    elif kind == "count":
        case["refused"][COUNT] += 1
    elif kind == "write-reason":
        case["refused"]["reason"] = reason_donor(case, data)
    else:
        case["written"] = case["written"] + "x"


def changed(value):
    """The value with its first scalar changed."""
    if isinstance(value, bool):
        return not value
    if type(value) is int:
        return value + 1
    if isinstance(value, str):
        if not value:
            return "00"
        c = value[-1]
        return value[:-1] + ("1" if c == "0" else "0")
    if isinstance(value, dict):
        out = dict(value)
        for k in sorted(out):
            if changeable(out[k]):
                out[k] = changed(out[k])
                return out
    if isinstance(value, list):
        out = list(value)
        for i, v in enumerate(out):
            if changeable(v):
                out[i] = changed(v)
                return out
    return value


def plant_writes(out: Path, loaded: list[tuple[Path, dict]], spec: Spec) -> list[str]:
    """Faults in the parts version 3 adds, each of a kind and each where the suite holds what it
    needs, that the hub's ``check.py --cases`` on the copy must report: a length refusal's count
    dropped; a count set to the bound it names, which it then does not break; a text's count moved
    by one from its code points, which the checker holds where the bound counts the text; a count
    beside a refusal that bounds no length; options of a bound of a length put beside a ``value``
    that holds none, which ``write_options`` then marks; an accepted text's ``max_length`` set below
    its length; of a bound of two units, a count put where the text is within the bound and the
    refusal holds none, and a count dropped where the text breaks it; and the first row of the
    README's table of the writer's reasons dropped; and the first row of the README's table of the
    constraints no write breaks dropped. Each is planted only in a case of a format of ``spec``
    whose checker reports it: no text's count where the bound counts the value."""
    readme = out / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else []
    defaults = length_defaults(lines)
    cases = [(path, data, case) for path, data in loaded for case in data["cases"]]
    used: set[str] = set()
    touched: set[Path] = set()
    notes: list[str] = []

    def fmt_of(case: dict) -> Format | None:
        return spec.formats.get(case.get("format"))

    def first(test: Callable[[dict], bool]) -> tuple[Path, dict] | None:
        for path, _, case in cases:
            if case["id"] not in used and fmt_of(case) is not None and test(case):
                used.add(case["id"])
                touched.add(path)
                return path, case
        return None

    def length_refusal(case: dict) -> bool:
        """A refusal for a length that must hold a count: every one but a read's of two units
        whose text is within the bound."""
        constraint = case.get("refused", {}).get("constraint")
        return constraint in LENGTHS and not uncounted(case)

    def two_units(case: dict) -> bool:
        constraint = case.get("refused", {}).get("constraint")
        return constraint in fmt_of(case).two_unit_lengths

    def uncounted(case: dict) -> bool:
        """A read refused for a length of two units whose text is within the bound."""
        if not two_units(case):
            return False
        n, bound = text_count(case), length_bound(case, case["refused"]["constraint"], defaults)
        return (
            n is not None
            and bound is not None
            and not breaks(case["refused"]["constraint"], bound, n)
        )

    found = first(lambda case: length_refusal(case) and COUNT in case["refused"])
    if found:
        del found[1]["refused"][COUNT]
        notes.append(f"{found[1]['id']}: the count dropped from a refusal for a length")

    def bounded(case: dict) -> bool:
        refused = case.get("refused", {})
        return (
            length_refusal(case) and length_bound(case, refused["constraint"], defaults) is not None
        )

    found = first(bounded)
    if found:
        refused = found[1]["refused"]
        refused[COUNT] = length_bound(found[1], refused["constraint"], defaults)
        notes.append(f"{found[1]['id']}: the count set to the {refused['constraint']} it names")

    def text_counted(case: dict) -> bool:
        constraint = case.get("refused", {}).get("constraint")
        held = constraint in text_lengths(fmt_of(case))
        return held and text_count(case) is not None and type(case["refused"].get(COUNT)) is int

    found = first(text_counted)
    if found:
        found[1]["refused"][COUNT] += 1
        notes.append(f"{found[1]['id']}: the count moved by one from the text's code points")

    found = first(uncounted)
    if found:
        found[1]["refused"][COUNT] = text_count(found[1])
        notes.append(
            f"{found[1]['id']}: a count put beside a length of two units the text is within"
        )

    found = first(lambda case: two_units(case) and COUNT in case["refused"])
    if found:
        del found[1]["refused"][COUNT]
        notes.append(f"{found[1]['id']}: the count dropped where a length of two units needs one")

    def no_length(case: dict) -> bool:
        constraint = case.get("refused", {}).get("constraint")
        return constraint is not None and constraint not in LENGTHS

    found = first(no_length)
    if found:
        found[1]["refused"][COUNT] = 0
        notes.append(f"{found[1]['id']}: a count beside {found[1]['refused']['constraint']}")

    bounds = {
        c["format"]: {"max_length": len(code_points(c["input"]))}
        for _, _, c in cases
        if "max_length" in c.get("options", {}) and "accepted" in c and "input" in c
    }

    def unmarked(case: dict) -> bool:
        plain = "max_length" in fmt_of(case).plain_write_options
        return "value" in case and "options" not in case and case["format"] in bounds and not plain

    found = first(unmarked)
    if found:
        found[1]["options"] = bounds[found[1]["format"]]
        notes.append(f"{found[1]['id']}: options of a length beside a value that held none")

    def accepted_bounded(case: dict) -> bool:
        options = case.get("options", {})
        long = "input" in case and len(code_points(case["input"])) > 1
        held = "max_length" in text_lengths(fmt_of(case))
        return (
            "accepted" in case
            and long
            and held
            and "max_length" in options
            and "min_length" not in options
        )

    found = first(accepted_bounded)
    if found:
        found[1]["options"]["max_length"] = len(code_points(found[1]["input"])) - 1
        notes.append(f"{found[1]['id']}: an accepted text's max_length set below its length")

    for path, data in loaded:
        if path in touched:
            path.write_text(dump_family(data["family"], data["about"], data["cases"]), "ascii")
    within = False
    for i, line in enumerate(lines):
        if line.startswith("## "):
            within = line == WRITER_REASONS
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if within and line.startswith("| `") and len(names_in(cells[0])) == 1:
            del lines[i]
            readme.write_text("\n".join(lines) + "\n", encoding="utf-8")
            notes.append(
                f"README.md: the row of the writer's reason {names_in(cells[0])[0]} dropped"
            )
            break
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else []
    within = False
    for i, line in enumerate(lines):
        if line.startswith("## "):
            within = line == UNBROKEN
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if within and line.startswith("| `") and len(names_in(cells[0])) == 1:
            del lines[i]
            readme.write_text("\n".join(lines) + "\n", encoding="utf-8")
            notes.append(
                f"README.md: the row of the constraint {names_in(cells[0])[0]} no write breaks"
                " dropped"
            )
            break
    if not notes:
        notes.append(
            "the suite: no case and no row holds what a fault of a write needs, so none planted"
        )
    return notes


def plant_layout(files: list[Path]) -> list[str]:
    """Four files' layout breached, each of a kind."""
    if len(files) < 4:
        files = (files * 4)[:4]
    notes = []
    lines = files[0].read_text(encoding="ascii").split("\n")
    case = json.loads(lines[1].rstrip(","))
    keys = list(case)
    swapped = {keys[1]: case[keys[1]], keys[0]: case[keys[0]], **{k: case[k] for k in keys[2:]}}
    lines[1] = json.dumps(swapped) + ("," if lines[1].endswith(",") else "")
    files[0].write_text("\n".join(lines), encoding="ascii")
    notes.append(f"{files[0].name}: keys out of order in {case['id']}")

    text1 = files[1].read_text(encoding="ascii")
    files[1].write_text(text1.replace('", "', '",  "', 1), encoding="ascii")
    notes.append(f"{files[1].name}: a second space after a comma")

    # The id is repeated in a file of two cases or more: the third, or failing it the first such.
    def two_cases(path: Path) -> bool:
        return len(path.read_text(encoding="ascii").split("\n")) > 4

    third = next((f for f in [files[2], *files] if two_cases(f)), None)
    if third is None:
        notes.append("no file holds two cases: no id repeated, and none of that kind planted")
    else:
        lines = third.read_text(encoding="ascii").split("\n")
        first = json.loads(lines[1].rstrip(","))
        second = json.loads(lines[2].rstrip(","))
        second["id"] = first["id"]
        lines[2] = json.dumps(second) + ("," if lines[2].endswith(",") else "")
        third.write_text("\n".join(lines), encoding="ascii")
        notes.append(f"{third.name}: the id {first['id']} repeated")

    raw = files[3].read_bytes()
    files[3].write_bytes(raw.replace(b'"about": "', b'"about": "\xc3\xa9', 1))
    notes.append(f"{files[3].name}: a byte beyond ASCII in about")
    return notes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    planting = sub.add_parser("plant")
    planting.add_argument("--kind", choices=["answer", "layout", "write"], required=True)
    default = Path(__file__).resolve().parent.parent / "cases"
    planting.add_argument("--cases", type=Path, default=default)
    planting.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = None
    beside = Path(__file__).resolve().parent / "check.py"
    if args.kind == "write":
        if not beside.exists():
            sys.exit(f"--kind write needs the hub's check.py beside this file, at {beside}")
        loader = importlib.util.spec_from_file_location("ltr8_hub_check", beside)
        module = importlib.util.module_from_spec(loader)
        sys.path.insert(0, str(beside.parent))
        loader.loader.exec_module(module)
        spec = module.SPEC
    for note in plant(args.kind, args.cases, args.out, spec):
        print(note)


if __name__ == "__main__":
    main()
