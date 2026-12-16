"""The case format of the ltr8 hubs: the layout of a family's file, the checks of the contract that
``docs/case-format.md`` in ltr8-io-standards states, the check of a README's line stating the
version and its tables of families, of capabilities and of choices, and planted faults. Each hub
holds a copy of this file, byte for byte, written by ltr8-io-standards'
``conformance/tools/sync.py``; a change is made there and synced.

A hub's ``check.py`` builds a ``Spec`` of its formats and calls ``main_check``; its
``write_cases.py`` builds ``Family`` objects and calls ``main_write``.

usage: ltr8cases.py plant --kind answer|layout --cases DIR --out DIR
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

CASE_KEYS = (
    "id", "format", "options", "input", "octets", "value", "refused", "accepted", "written"
)  # fmt: skip
REFUSAL_KEYS = ("reason", "index", "value", "constraint", "options")
FILE_KEYS = ("family", "about", "cases")
SUBJECTS = ("input", "octets", "value")
LARGEST = 2**53 - 1
VERSION = 2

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
VERSION_LINE = re.compile(r"^The cases are written to version ([0-9]+) of the case format\.$")
BEGIN = "<!-- common: begin -->"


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


def marks(case: dict, spec: Spec | None = None) -> list[str]:
    """The capabilities a case asks, each of which a port may declare it lacks: the contract's, and
    the hub's own that ``spec`` marks."""
    out = []
    if "octets" in case:
        out.append("octets")
    texts = ("options", "input", "value", "refused", "accepted", "written")
    if any(holds_code_points(case.get(k)) for k in texts):
        out.append("lone_surrogates")
    refused = case.get("refused")
    if "value" in case and isinstance(refused, dict) and isinstance(refused.get("reason"), str):
        out.append(refused["reason"])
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
        if key == "refused":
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

    ``options`` maps each option's name to a function answering what is wrong with a value of it,
    or None. ``reasons`` maps each reason to whether it names an index where a text is read; a
    value's refusal names none. ``reads`` and ``writes`` say whether a case may hold ``input`` and
    ``value``; ``octets`` whether it may hold ``octets``; ``written`` whether an accepted case holds
    ``written``. ``value`` answers what is wrong with an accepted value or a ``value``, or None.
    ``constraints`` names the options a value or a text may break, and the rules: those that are no
    option. ``whether`` says the format answers only whether a text is of it: ``accepted`` is a
    boolean, and a case refuses nothing but its options. ``defaults`` names the options that hold a
    default where a case does not set them. ``refusal_value`` says a refusal with an index carries
    the text the read made of the input, where that is another text. ``writer_options`` says the
    writer takes options, which a case of a ``value`` holds only then.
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
    refusal_value: bool = False
    writer_options: bool = False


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


def check_case(case, family: str, spec: Spec, faults: list[str], disputed: bool = False) -> None:
    cid = case.get("id", "?") if isinstance(case, dict) else "?"
    where = f"{family}: case {cid}"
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
        if "options" in case and not fmt.writer_options:
            faults.append(f"{where}: options beside a value, and {fmt.name}'s writer takes none")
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


def check_refusal(refused, case: dict, fmt: Format, where: str, faults: list[str]) -> None:
    if not isinstance(refused, dict) or not refused:
        faults.append(f"{where}: refused is no object")
        return
    in_order = [k for k in REFUSAL_KEYS if k in refused]
    if list(refused) != in_order or set(refused) - set(REFUSAL_KEYS):
        faults.append(f"{where}: refused holds {list(refused)}, not the contract's keys in order")
        return
    if "reason" in refused:
        beside = set(refused) - {"reason", "index", "value"}
        if beside:
            faults.append(f"{where}: a reason beside {sorted(beside)}")
            return
        reason = refused["reason"]
        if reason not in fmt.reasons:
            faults.append(f"{where}: {fmt.name} has no reason {reason!r}")
            return
        if "value" in case:
            if "index" in refused:
                faults.append(f"{where}: a value's refusal names an index")
        elif fmt.reasons[reason] != ("index" in refused):
            which = "an" if fmt.reasons[reason] else "no"
            faults.append(f"{where}: the reason {reason} names {which} index")
        if "value" in refused:
            fault = refusal_value_fault(refused, case, fmt)
            if fault:
                faults.append(f"{where}: {fault}")
                return
        if "index" in refused and "value" not in case:
            index = refused["index"]
            subject = case.get("input", case.get("octets"))
            if "value" in refused:
                length = len(code_points(refused["value"]))
            elif "octets" in case:
                length = len(case["octets"]) // 2
            elif "input" in case:
                length = len(code_points(subject))
            else:
                length = LARGEST
            if type(index) is not int or not 0 <= index <= length:
                faults.append(f"{where}: the index {index!r} is no index into the text judged")
    elif "constraint" in refused:
        broken = refused["constraint"]
        if set(refused) != {"constraint"}:
            faults.append(f"{where}: a constraint beside other keys")
        elif broken not in fmt.constraints:
            faults.append(f"{where}: {fmt.name} has no constraint {broken!r}")
        elif broken in fmt.options.keys() - case.get("options", {}).keys() - fmt.defaults:
            faults.append(f"{where}: the constraint {broken} is no option of it")
    elif refused != {"options": True}:
        faults.append(f"{where}: refused holds none of reason, constraint and options")
    elif "input" in case or "octets" in case or "value" in case:
        faults.append(f"{where}: options refused, in a case with a subject")


def refusal_value_fault(refused: dict, case: dict, fmt: Format) -> str | None:
    """What is wrong with the value a refusal holds, or None."""
    if not fmt.refusal_value:
        return f"a refusal of {fmt.name} carries no value"
    if "index" not in refused or "value" in case:
        return "a refusal's value beside no index into it"
    fault = text_fault(refused["value"])
    if fault:
        return f"a refusal's value is {fault}"
    if refused["value"] == case.get("input"):
        return "a refusal's value that is the input, which is left out"
    return None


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
) -> tuple[str, int]:
    """Checks a family's file, counting in ``capabilities``, where given, the cases each marks,
    and noting in ``refusals``, where given, each format's reason or constraint a case is refused
    with."""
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
        check_case(case, path.stem, spec, faults, disputed)
        cid = case.get("id") if isinstance(case, dict) else None
        if isinstance(cid, str):
            if cid in ids:
                faults.append(f"{path.name}: the id {cid} is also in {ids[cid]}")
            ids[cid] = path.name
        if capabilities is not None and isinstance(case, dict):
            for mark in marks(case, spec):
                capabilities[mark] = capabilities.get(mark, 0) + 1
        if refusals is not None and isinstance(case, dict):
            refused = case.get("refused")
            if isinstance(refused, dict):
                for key in ("reason", "constraint"):
                    if isinstance(refused.get(key), str):
                        refusals.add((case.get("format"), refused[key]))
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
) -> None:
    readme = cases_dir / "README.md"
    if not readme.exists():
        faults.append("README.md: missing")
        return
    listed: dict[str, int] = {}
    total = None
    lines = readme.read_text(encoding="utf-8").splitlines()
    check_version(lines, faults)
    check_capabilities(lines, capabilities, faults)
    check_choices(lines, ids, faults)
    if spec is not None:
        check_limits(lines, spec, refusals or set(), faults)
    for line in lines:
        row = ROW.match(line)
        if row:
            name, link, count = row.groups()
            if link != f"{name}.json":
                faults.append(f"README.md: the row for {name} links {link}")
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


def check_choices(lines: list[str], ids: dict[str, str], faults: list[str]) -> None:
    """The README's table of choices met within families of the standard's answers: each row's
    last cell names, in backquotes, ids of the suite."""
    within = False
    for line in lines:
        if line.startswith("## "):
            within = line == CHOICES
        if not within or not line.startswith("| ") or set(line) <= set("|- "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        named = re.findall(r"`([^`]+)`", cells[-1])
        if cells[-1] == "Cases":
            continue
        if not named:
            faults.append(f"README.md: the choice {cells[0]!r} names no case")
        for cid in named:
            if cid not in ids:
                faults.append(f"README.md: the choice {cells[0]!r} names {cid}, not in the suite")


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


def check_limits(
    lines: list[str], spec: Spec, refusals: set[tuple[str, str]], faults: list[str]
) -> None:
    """The README's section on the limits against the hub's formats and the suite: a reason or
    constraint of each row that each format it reads has, and that a case of each is refused
    with; a ceiling of eight times the default for each format with a ``max_length``."""
    if LIMITS not in lines:
        faults.append(f"README.md: no section {LIMITS!r}")
        return
    start = lines.index(LIMITS) + 1
    end = next(
        (i for i in range(start, len(lines)) if lines[i].startswith("## ") or lines[i] == BEGIN),
        len(lines),
    )
    section = lines[start:end]
    rows = table_rows(section, "Refusal")
    if NO_LIMIT in section:
        if rows is not None:
            faults.append(f"README.md: {LIMITS} says no refusal is a limit, and lists some")
    elif rows is None:
        faults.append(f"README.md: {LIMITS} has no table of refusals, and not {NO_LIMIT!r}")
    for cells in rows or []:
        if len(cells) < 2 or not names_in(cells[0]) or len(names_in(cells[0])) != 1:
            faults.append(f"README.md: a limit's row {cells[:1]} names no one refusal")
            continue
        refusal = names_in(cells[0])[0]
        formats = leading_names(cells[1])
        if not formats:
            faults.append(f"README.md: the limit {refusal} reads no format")
        for name in formats:
            fmt = spec.formats.get(name)
            if fmt is None:
                faults.append(f"README.md: the limit {refusal} reads {name}, which is no format")
                continue
            known = fmt.reasons if refusal.isupper() else fmt.constraints
            kind = "reason" if refusal.isupper() else "constraint"
            if refusal not in known:
                faults.append(f"README.md: the limit {refusal} is no {kind} of {name}")
            elif (name, refusal) not in refusals:
                faults.append(f"README.md: no case of {name} is refused for the limit {refusal}")
    check_ceilings(section, spec, faults)


def check_ceilings(section: list[str], spec: Spec, faults: list[str]) -> None:
    having = {n for n, f in spec.formats.items() if "max_length" in f.constraints}
    rows = table_rows(section, "`max_length` of")
    if rows is None and not having:
        return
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
        for name in formats:
            if name not in having:
                faults.append(f"README.md: {name} has no max_length constraint, and a row")
            elif name in listed:
                faults.append(f"README.md: {name} has two max_length rows")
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
    lists none."""
    listed: dict[str, int] = {}
    within = False
    for line in lines:
        if line.startswith("## "):
            within = line == CAPABILITIES
        row = CAPABILITY.match(line) if within else None
        if row:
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


def check_suite(cases_dir: Path, spec: Spec, faults: list[str]) -> dict[str, int]:
    ids: dict[str, str] = {}
    capabilities: dict[str, int] = {}
    for entry in irregular_entries(cases_dir):
        faults.append(f"{entry.name}: named as a file of the suite, and no regular file")
    refusals: set[tuple[str, str]] = set()
    counts = dict(
        check_file(p, spec, ids, faults, capabilities=capabilities, refusals=refusals)
        for p in family_files(cases_dir)
    )
    if not counts:
        faults.append(f"no *.json in {cases_dir}")
    elif not sum(counts.values()):
        faults.append(f"no case in any file of {cases_dir}")
    check_readme(cases_dir, counts, capabilities, ids, faults, spec, refusals)
    disputed = cases_dir.parent / "disputed"
    if disputed.is_dir():
        for path in family_files(disputed):
            check_file(path, spec, {}, faults, disputed=True)
    return counts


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
    spec: Spec, cases_dir: Path, families: Callable[[], tuple[list, list]] | None
) -> None:
    """Checks the suite in ``cases_dir`` against the contract and ``spec``, and, given the hub's
    writer, that the suite and the disputed cases are as it writes them. Exits 1 on any fault."""
    faults: list[str] = []
    counts = check_suite(cases_dir, spec, faults)
    if families is not None:
        suite, disputed = families()
        check_written(cases_dir, suite, faults)
        check_written(cases_dir.parent / "disputed", disputed, faults)
    for fault in faults[:200]:
        print(fault)
    if len(faults) > 200:
        print(f"... and {len(faults) - 200} more")
    total = sum(counts.values())
    print(f"{len(counts)} files, {total:,} cases: " + ("no fault" if not faults else "FAULTS"))
    sys.exit(1 if faults else 0)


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


def plant(kind: str, cases_dir: Path, out: Path) -> list[str]:
    """Copies the suite to ``out``, planting faults of ``kind``, and answers what was changed."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(cases_dir, out)
    files = family_files(out)
    loaded = [(p, json.loads(p.read_text(encoding="ascii"))) for p in files]
    if kind == "answer":
        return plant_answers(loaded)
    if kind == "layout":
        return plant_layout(files)
    raise ValueError(kind)


def plant_answers(loaded: list[tuple[Path, dict]]) -> list[str]:
    """Four cases' answers changed, each of a kind: an index, a value, a verdict, a written text."""
    changed: list[str] = []
    wanted = ["index", "value", "verdict", "written"]
    touched: set[Path] = set()
    for kind in wanted:
        for path, data in loaded:
            fitting = (c for c in data["cases"] if c["id"] not in changed and fits(kind, c, data))
            case = next(fitting, None)
            if case is None:
                continue
            mutate(kind, case, data)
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
    return "written" in case and isinstance(case["written"], str)


def donor(case: dict, data: dict) -> dict | None:
    """A refusal of another case of the file, of the same format and options and with a reason: a
    verdict turned to it names a reason the format has, so a reader fails the case rather than
    finding a fault."""
    for other in data["cases"]:
        refused = other.get("refused", {})
        same = other["format"] == case["format"] and other.get("options") == case.get("options")
        if same and "reason" in refused:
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

    lines = files[2].read_text(encoding="ascii").split("\n")
    first = json.loads(lines[1].rstrip(","))
    if len(lines) > 3:
        second = json.loads(lines[2].rstrip(","))
        second["id"] = first["id"]
        lines[2] = json.dumps(second) + ("," if lines[2].endswith(",") else "")
    files[2].write_text("\n".join(lines), encoding="ascii")
    notes.append(f"{files[2].name}: the id {first['id']} repeated")

    raw = files[3].read_bytes()
    files[3].write_bytes(raw.replace(b'"about": "', b'"about": "\xc3\xa9', 1))
    notes.append(f"{files[3].name}: a byte beyond ASCII in about")
    return notes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    planting = sub.add_parser("plant")
    planting.add_argument("--kind", choices=["answer", "layout"], required=True)
    default = Path(__file__).resolve().parent.parent / "cases"
    planting.add_argument("--cases", type=Path, default=default)
    planting.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for note in plant(args.kind, args.cases, args.out):
        print(note)


if __name__ == "__main__":
    main()
