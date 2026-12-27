"""Checks the suite without any port: every file and case against the contract in
``../cases/README.md`` and the formats below, the README's table of families against the files,
that the suite and the disputed cases are as ``write_cases.py`` writes them, and that the README's
table of choices names, row by row, exactly the cases ``write_cases.choices`` finds resting on each.
It works out each read of a float a second way, with none of the writer's arithmetic: the overflow,
the bounds and the nearest float; and each read of ``.nan`` to a binary64 or a binary32 with
``allow_special_values``: refused for its length where its length is broken, refused ``NAN`` at 0
under a bound or a step, and read as the NaN otherwise. Exits 1 on any fault, naming each.

usage: check.py [--cases DIR]

Given ``--cases``, it checks that directory and not the hub's, and skips the comparison with the
writer: it is how a copy with planted faults is checked.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ltr8cases as lc  # noqa: E402
import write_cases  # noqa: E402

INTEGER = r"-?(0|[1-9][0-9]*)"
DECIMAL = r"-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?"
BITS = r"[0-9a-f]{16}"
BITS32 = r"[0-9a-f]{8}"
LENGTHS = frozenset(write_cases.LENGTHS)
LIMIT = frozenset({"max_length"})
GRAMMAR = {
    **dict.fromkeys(write_cases.GRAMMAR_SWITCHES, lc.a_bool),
    **dict.fromkeys(LENGTHS, lc.an_int(-lc.LARGEST)),
    **dict.fromkeys(write_cases.DIGIT_BOUNDS, lc.an_int(-lc.LARGEST)),
}
BOUNDS = dict.fromkeys(write_cases.BOUNDS, lc.a_string(DECIMAL))
SYNTAX = {"CHARACTER": True, "END": True}
# A special value that the grammar of number would read with allow_special_values, which is off.
SPECIAL = {"NAN": True, "INFINITY": True}
NUMBER = {**SYNTAX, **SPECIAL}
TYPED = {**NUMBER, "DECIMAL": True, "SPECIAL_VALUE": True, "RANGE": True}
UNRANGED = {reason: at for reason, at in TYPED.items() if reason != "RANGE"}
FLOAT_RULES = frozenset({"refuse_overflow"})
SIGN = lc.a_string(r"[+-]")


def a_number_form(v):
    """A form of ``number``: its kind's components, each as written."""
    kind = v.get("kind") if isinstance(v, dict) else None
    fields = {
        "integer": (
            {"kind": lc.a_string(), "digits": lc.a_string(), "value": lc.a_string(INTEGER)},
            {"sign"},
        ),
        "based-integer": (
            {"kind": lc.a_string(), "radix": lc.an_int(2, 16), "digits": lc.a_string(),
             "value": lc.a_string(INTEGER)},
            {"sign"},
        ),
        "float": (
            {"kind": lc.a_string(), "unscaled": lc.a_string(INTEGER),
             "scale": lc.an_int(-lc.LARGEST)},
            {"sign", "integer", "fraction", "exponent", "exponent_sign"},
        ),
        "special-value": (
            {"kind": lc.a_string(), "special": lc.a_string("nan|infinity")},
            {"sign"},
        ),
    }.get(kind)  # fmt: skip
    if fields is None:
        return "no number form"
    required, optional = fields
    for name in optional:
        required.setdefault(name, SIGN if name.endswith("sign") else lc.a_string(r"[0-9_]+"))
    return lc.an_object(required, frozenset(optional))(v)


A_RATIONAL = lc.an_object(
    {"sign": SIGN, "numerator": lc.a_string(r"[0-9_]+"), "denominator": lc.a_string(r"[0-9_]+")},
    frozenset({"sign"}),
)
COMPLEX_PARTS = lc.an_object(
    {"real_sign": SIGN, "real": lc.a_string(), "imaginary_sign": SIGN, "imaginary": lc.a_string()},
    frozenset({"real_sign", "real", "imaginary_sign", "imaginary"}),
)


def a_complex(v):
    """A form of ``complex``: a real and an imaginary part, an imaginary alone, or a real alone.
    The form alone is seen, not the text: each sign present stands beside its part, and the sign
    between two parts is present."""
    fault = COMPLEX_PARTS(v)
    if fault:
        return fault
    keys = set(v)
    shapes = (
        {"real", "imaginary_sign", "imaginary"},
        {"real_sign", "real", "imaginary_sign", "imaginary"},
        {"imaginary"},
        {"imaginary_sign", "imaginary"},
        {"real"},
        {"real_sign", "real"},
    )
    return None if keys in shapes else f"no complex form of {sorted(keys)}"


A_COMPLEX = a_complex


def an_exponent(v):
    """A decimal's exponent, the power of ten: the negated scale of -2^31 to 2^31 - 1 it holds."""
    fault = lc.a_string(INTEGER)(v)
    if fault:
        return fault
    return None if -(2**31 - 1) <= int(v) <= 2**31 else "an exponent past the decimal's range"


A_DECIMAL = lc.an_object({"unscaled": lc.a_string(INTEGER), "exponent": an_exponent})
# The writer of an exact decimal to a number of places, of ltr8-io/ltr8-number#72.
WRITER_OPTIONS = {
    write_cases.MOST_PLACES: lc.an_int(-lc.LARGEST),
    write_cases.LEAST_PLACES: lc.an_int(-lc.LARGEST),
    write_cases.ROUNDING: lc.a_string(),
    write_cases.MOST_WHOLE: lc.an_int(-lc.LARGEST),
}


def formed(name: str, value, reasons=SYNTAX) -> lc.Format:
    """A format a grammar reads, refused for its form or its length."""
    return lc.Format(
        name,
        octets=True,
        options=GRAMMAR,
        reasons=reasons,
        constraints=LENGTHS,
        defaults=LIMIT,
        value=value,
        options_refused=True,
    )


def typed(
    name: str, value, switch: str | None = None, reasons=TYPED, rules=frozenset()
) -> lc.Format:
    """A format a parser reads, with the bounds, the step, a switch and constraints of its own."""
    options = {**GRAMMAR, **BOUNDS}
    if switch:
        options[switch] = lc.a_bool
    return lc.Format(
        name,
        octets=True,
        options=options,
        reasons=reasons,
        constraints=LENGTHS | frozenset(BOUNDS) | rules,
        defaults=LIMIT,
        value=value,
        options_refused=True,
    )


def marks(case: dict) -> list[str]:
    """The hub's own capabilities: a case whose options give allow_leading_zeros, or
    refuse_exponent, of ltr8-io/ltr8-number#71, true or false; a case of a format a grammar reads
    whose options give a bound of ltr8-io/ltr8-number#72, digit_bounds; and every case of the
    writer of #72, decimal_writer, and of those each whose value's exponent is past an int32,
    exponent_past_int32."""
    if case.get("format") == write_cases.WRITER:
        value = case.get("value")
        exponent = value.get("exponent") if isinstance(value, dict) else None
        past = an_exponent(exponent) is None and int(exponent) > 2**31 - 1
        return ["decimal_writer", "exponent_past_int32"] if past else ["decimal_writer"]
    options = case.get("options")
    if not isinstance(options, dict):
        return []
    switches = (write_cases.LEADING_ZEROS, write_cases.NO_EXPONENT)
    found = [s for s in switches if isinstance(options.get(s), bool)]
    if any(b in options for b in write_cases.DIGIT_BOUNDS):
        found.append("digit_bounds")
    return found


SPEC = lc.Spec(
    {
        "number": formed("number", a_number_form, NUMBER),
        # A scan is read under a grammar that holds a length, and is never refused for one.
        "scan": lc.Format(
            "scan",
            octets=True,
            options=GRAMMAR,
            reasons=NUMBER,
            defaults=LIMIT,
            value=lc.an_object({"end": lc.an_int()}),
            options_refused=True,
        ),
        "rational": formed("rational", A_RATIONAL),
        "complex": formed("complex", A_COMPLEX),
        "hex-float": typed("hex-float", lc.a_string(BITS), "refuse_overflow", SYNTAX, FLOAT_RULES),
        "hex-float32": typed(
            "hex-float32", lc.a_string(BITS32), "refuse_overflow", SYNTAX, FLOAT_RULES
        ),
        "binary32": typed("binary32", lc.a_string(BITS32), "refuse_overflow", NUMBER, FLOAT_RULES),
        "int64": typed("int64", lc.a_string(INTEGER), "allow_integral_decimals"),
        "integer": typed("integer", lc.a_string(INTEGER), "allow_integral_decimals", UNRANGED),
        "binary64": typed("binary64", lc.a_string(BITS), "refuse_overflow", NUMBER, FLOAT_RULES),
        "decimal": typed("decimal", A_DECIMAL, rules=frozenset({"exponent"})),
        "binary64-text": lc.Format(
            "binary64-text", reads=False, writes=True, value=lc.a_string(BITS)
        ),
        write_cases.WRITER: lc.Format(
            write_cases.WRITER,
            reads=False,
            writes=True,
            writer_options=True,
            options=WRITER_OPTIONS,
            constraints=frozenset({write_cases.MOST_WHOLE}),
            value=A_DECIMAL,
            options_refused=True,
        ),
    },
    marks=marks,
)
assert all(re.fullmatch(DECIMAL, v) for c in write_cases.CONSTRAINT_OPTIONS for v in c.values())


# The reads of a float, worked out a second way.

# Each format's struct codes, of the float and of the integer of its bits, and its infinity's bits.
CODES = {
    "binary64": ("d", "Q", 0x7FF << 52),
    "hex-float": ("d", "Q", 0x7FF << 52),
    "binary32": ("f", "I", 0xFF << 23),
    "hex-float32": ("f", "I", 0xFF << 23),
}
WRITTEN = re.compile(
    r"([+-]?)(?:(\.inf(?:inity)?|\.nan)|(0[xob])([0-9a-f]*)(?:\.([0-9a-f]*))?(?:p([+-]?[0-9]+))?"
    r"|([0-9]*)(?:\.([0-9]*))?(?:e([+-]?[0-9]+))?)"
)
# Any power of two or of ten past these puts a value past every bound, and leaves what divides it.
MOST = {2: 50_000, 10: 15_000}
# The default of max_length, as the README states it.
MOST_LENGTH = 128


def written(text: str) -> tuple[bool, str | Fraction]:
    """Whether a text opens with a minus, and the special value it says or its exact magnitude."""
    sign, special, prefix, whole, part, power, integer, fraction, exponent = WRITTEN.fullmatch(
        text.replace("_", "").lower()
    ).groups()
    if special:
        return sign == "-", special
    if prefix:
        base, radix, digits, places = 2, {"0x": 16, "0o": 8, "0b": 2}[prefix], whole, part or ""
        e = int(power or 0) - 4 * len(places)
    else:
        base, radix, digits, places = 10, 10, integer, fraction or ""
        e = int(exponent or 0) - len(places)
    e = max(-MOST[base], min(e, MOST[base]))
    return sign == "-", int(digits + places, radix) * Fraction(base) ** e


def holds(code: str, word: int) -> Fraction:
    """The magnitude of the float of these bits, the next power of two for an infinity."""
    real, whole, infinity = code
    if word == infinity:
        return 2 * holds(code, word - (1 << (52 if real == "d" else 23)))
    return Fraction(struct.unpack(">" + real, struct.pack(">" + whole, word))[0])


def is_nearest(code: str, word: int, value: Fraction) -> bool:
    """Whether the float of these bits is the one nearest ``value``, the even one of two as near."""
    gap = abs(value - holds(code, word))
    if word == code[2] and value > holds(code, word):
        return True
    others = [w for w in (word - 1, word + 1) if 0 <= w <= code[2]]
    gaps = [abs(value - holds(code, w)) for w in others]
    return gap < min(gaps) or (gap == min(gaps) and word % 2 == 0)


def broken(options: dict, value: str | Fraction, negative: bool) -> str | None:
    """The first bound or step that an infinity or an exact value breaks. A NaN is no value here."""
    for name in ("min", "exclusive_min", "max", "exclusive_max"):
        if name not in options:
            continue
        below = name.endswith("min")
        if isinstance(value, str):
            if negative == below:
                return name
            continue
        bound = Fraction(options[name])
        past = bound - value if below else value - bound
        if past > 0 or (past == 0 and name.startswith("exclusive")):
            return name
    if "multiple_of" in options and (
        isinstance(value, str) or value % Fraction(options["multiple_of"]) != 0
    ):
        return "multiple_of"
    return None


def float_fault(case: dict) -> str | None:
    """What is wrong with the answer of a read of a float, once its length and its form are read."""
    code, options = CODES[case["format"]], case.get("options", {})
    if ("p" in case["input"].lower()) != case["format"].startswith("hex-float"):
        return "a hexadecimal float read as a number, or a number as one"
    negative, value = written(case["input"])
    special = isinstance(value, str)
    if not special and options.get("refuse_overflow") and is_nearest(code, code[2], value):
        wanted = {"constraint": "refuse_overflow"}
        return None if case.get("refused") == wanted else "an overflow that is not refused"
    name = broken(options, value if special else -value if negative else value, negative)
    if name:
        return None if case.get("refused") == {"constraint": name} else f"it breaks {name}"
    if "accepted" not in case:
        return "a refusal of a value that breaks nothing"
    bits = 8 * struct.calcsize(code[1])
    word = int(case["accepted"], 16)
    sign, word = word >> (bits - 1), word & ((1 << (bits - 1)) - 1)
    if bool(sign) != negative:
        return "the sign is not the text's"
    if special:
        return None if word == code[2] else "no infinity"
    return None if word <= code[2] and is_nearest(code, word, value) else "not the nearest float"


def quiet_nan(code: tuple) -> int:
    """The bits of the one NaN a case states: an infinity's, with the top bit of its fraction."""
    return code[2] + (code[2] & -code[2]) // 2


def nan_fault(case: dict) -> str | None:
    """What is wrong with the answer of a read of ``.nan`` with ``allow_special_values``: a text its
    length breaks is refused for that; then, under a bound or a step, it is refused ``NAN`` at 0, as
    it is without the switch, and compared with none; and with neither it is read as the NaN."""
    options = case.get("options", {})
    length = len(case["input"])
    if length < options.get("min_length", 0):
        wanted = {"constraint": "min_length"}
    elif length > options.get("max_length", MOST_LENGTH):
        wanted = {"constraint": "max_length"}
    elif any(b in options for b in BOUNDS):
        wanted = {"reason": "NAN", "index": 0}
    else:
        bits = case.get("accepted")
        nan = quiet_nan(CODES[case["format"]])
        return None if bits is not None and int(bits, 16) == nan else "a NaN that is not read"
    return None if case.get("refused") == wanted else f"a NaN not refused {wanted}"


def float_faults(cases: Path) -> tuple[int, list[str]]:
    """How many reads of a float were worked out, and the faults found in them."""
    count, faults = 0, []
    for path in lc.family_files(cases):
        for case in json.loads(path.read_text(encoding="ascii"))["cases"]:
            refused, options = case.get("refused", {}), case.get("options", {})
            if (
                case["format"] in ("binary64", "binary32")
                and case.get("input") == ".nan"
                and options.get("allow_special_values")
                and "options" not in refused
            ):
                count += 1
                fault = nan_fault(case)
                if fault:
                    faults.append(f"{path.name}: {case['id']}: {fault}")
                continue
            if (
                case["format"] not in CODES
                or refused.get("reason") in NUMBER
                or refused.get("constraint") in LENGTHS
                or "options" in refused
            ):
                continue
            count += 1
            fault = float_fault(case)
            if fault:
                faults.append(f"{path.name}: {case['id']}: {fault}")
    return count, faults


def choice_faults(readme: Path) -> list[str]:
    """The README's table of choices against the ids each choice decides, row by row in the order
    of ``write_cases.CHOICES``."""
    rows: list[list[str]] = []
    within = False
    for line in readme.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            within = line == lc.CHOICES
        if within and line.startswith("| ") and not set(line) <= set("|- "):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells[-1] != "Cases":
                rows.append(re.findall(r"`([^`]+)`", cells[-1]))
    found = write_cases.choices(write_cases.families()[0])
    if len(rows) != len(found):
        return [f"README.md: {len(rows)} choices listed, not {len(found)}"]
    return [
        f"README.md: the choice {name} names {sorted(set(listed) ^ set(ids))[:10]} wrongly"
        for listed, (name, ids) in zip(rows, found.items(), strict=True)
        if listed != ids
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cases", type=Path)
    args = parser.parse_args()
    cases = args.cases or HERE.parent / "cases"
    if not args.cases:
        faults = choice_faults(cases / "README.md")
        print(*faults, sep="\n")
        if faults:
            sys.exit(1)
    try:
        lc.main_check(SPEC, cases, None if args.cases else write_cases.families)
    except SystemExit as end:
        if end.code:
            raise
    # The suite is of the contract's form, so each case can be taken apart.
    count, faults = float_faults(cases)
    print(*faults, f"{count:,} reads of a float worked out: {len(faults)} faults", sep="\n")
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
