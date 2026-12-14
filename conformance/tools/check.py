"""Checks the suite without any port: every file and case against the contract in
``../cases/README.md`` and the formats below, the README's table of families against the files, and
that the suite and the disputed cases are as ``write_cases.py`` writes them. Exits 1 on any fault,
naming each.

usage: check.py [--cases DIR]

Given ``--cases``, it checks that directory and not the hub's, and skips the comparison with the
writer: it is how a copy with planted faults is checked.
"""

from __future__ import annotations

import argparse
import re
import sys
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
    **dict.fromkeys(write_cases.SWITCHES, lc.a_bool),
    **dict.fromkeys(LENGTHS, lc.an_int(-lc.LARGEST)),
}
BOUNDS = dict.fromkeys(write_cases.BOUNDS, lc.a_string(DECIMAL))
SYNTAX = {"CHARACTER": True, "END": True}
TYPED = {**SYNTAX, "DECIMAL": True, "SPECIAL_VALUE": True, "RANGE": True}
UNRANGED = {reason: at for reason, at in TYPED.items() if reason != "RANGE"}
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
A_COMPLEX = lc.an_object(
    {"real_sign": SIGN, "real": lc.a_string(), "imaginary_sign": SIGN, "imaginary": lc.a_string()},
    frozenset({"real_sign", "real", "imaginary_sign"}),
)


def an_exponent(v):
    """A decimal's exponent, the power of ten: the negated scale of -2^31 to 2^31 - 1 it holds."""
    fault = lc.a_string(INTEGER)(v)
    if fault:
        return fault
    return None if -(2**31 - 1) <= int(v) <= 2**31 else "an exponent past the decimal's range"


A_DECIMAL = lc.an_object({"unscaled": lc.a_string(INTEGER), "exponent": an_exponent})


def formed(name: str, value) -> lc.Format:
    """A format a grammar reads, refused for its form or its length."""
    return lc.Format(
        name,
        options=GRAMMAR,
        reasons=SYNTAX,
        constraints=LENGTHS,
        defaults=LIMIT,
        value=value,
        options_refused=True,
    )


def typed(name: str, value, integral: bool, reasons=TYPED) -> lc.Format:
    options = {**GRAMMAR, **BOUNDS}
    if integral:
        options["allow_integral_decimals"] = lc.a_bool
    return lc.Format(
        name,
        options=options,
        reasons=reasons,
        constraints=LENGTHS | frozenset(BOUNDS),
        defaults=LIMIT,
        value=value,
        options_refused=True,
    )


SPEC = lc.Spec(
    {
        "number": formed("number", a_number_form),
        # A scan is read under a grammar that holds a length, and is never refused for one.
        "scan": lc.Format(
            "scan",
            options=GRAMMAR,
            reasons=SYNTAX,
            defaults=LIMIT,
            value=lc.an_object({"end": lc.an_int()}),
            options_refused=True,
        ),
        "rational": formed("rational", A_RATIONAL),
        "complex": formed("complex", A_COMPLEX),
        "hex-float": formed("hex-float", lc.a_string(BITS)),
        "binary32": formed("binary32", lc.a_string(BITS32)),
        "int64": typed("int64", lc.a_string(INTEGER), True),
        "integer": typed("integer", lc.a_string(INTEGER), True, UNRANGED),
        "binary64": typed("binary64", lc.a_string(BITS), False),
        "decimal": typed("decimal", A_DECIMAL, False),
        "binary64-text": lc.Format(
            "binary64-text", reads=False, writes=True, value=lc.a_string(BITS)
        ),
    }
)
assert all(re.fullmatch(DECIMAL, v) for c in write_cases.CONSTRAINT_OPTIONS for v in c.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cases", type=Path)
    args = parser.parse_args()
    cases = args.cases or HERE.parent / "cases"
    lc.main_check(SPEC, cases, None if args.cases else write_cases.families)


if __name__ == "__main__":
    main()
