"""Checks the suite without any port: every file and case against the contract in
``../cases/README.md`` and the formats below, the README's table of families against the files,
that the suite and the disputed cases are as ``write_cases.py`` writes them, and that the README's
table of choices names, row by row, exactly the cases ``write_cases.choices`` finds resting on each.
It works out each read of a float a second way, with none of the writer's arithmetic: the overflow,
the bounds and the nearest float; and each read of ``.nan`` to a binary64 or a binary32 with
``allow_special_values``: refused for its length where its length is broken, refused ``NAN`` at 0
under a bound or a step, and read as the NaN otherwise; and that a read of a float refused ``NAN``
or ``INFINITY`` is of a text that is that special value. It works out each read of ``rational``,
``complex``, ``hex-float`` and ``hex-float32``, of ltr8-io/ltr8-number#90, a second way: refused for
its length where its length is broken; a special value whole that ``number`` would read with
``allow_special_values``, refused ``NAN`` or ``INFINITY`` at 0 with the switch off and
``SPECIAL_VALUE`` at 0 with it on; and every other text refused for none of the three. It works out
each write of ``binary64-text`` a second way, from the value's bits: ``.nan``, ``.inf`` or
``-.inf``, read back by ``number`` with ``allow_special_values`` alone. It works out each case of an
integer's size, and each of ``uint64``, of ltr8-io/ltr8-number#84, a second way, from the text and
the options alone: whether the options make a parser, and the length, the form, ``SPECIAL_VALUE``,
``DECIMAL``, the size, an integer's digits, ``RANGE``, the bounds and the step, in that order; and
it holds the README's count of the cases of a ``bits`` below zero. It writes each value of
``int64``, ``uint64`` and ``integer`` a second way, from the rule of a write and not from a read,
``integer_write``, which the shared checker holds every ``value`` case of the three to; and it holds
each accepted case's ``written`` to the value's one text, and the README's list of the spellings out
of bounds to the accepted cases whose write that refuses. Exits 1 on any fault, naming each.

usage: check.py [--cases DIR]

Given ``--cases``, it checks that directory and not the hub's, and skips the comparison with the
writer: it is how a copy with planted faults is checked.
"""

from __future__ import annotations

import argparse
import decimal
import json
import math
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
# The size of an integer, of ltr8-io/ltr8-number#84: an object of bits and signedness, which every
# typed read takes, and the integer reads alone judge.
SIZE = {"size": lc.an_object({"bits": lc.an_int(-(2**31), 2**31 - 1), "signed": lc.a_bool})}
SYNTAX = {"CHARACTER": True, "END": True}
# A special value that the grammar of number would read with allow_special_values, which is off.
SPECIAL = {"NAN": True, "INFINITY": True}
NUMBER = {**SYNTAX, **SPECIAL}
# The reasons of rational, complex and the hexadecimal floats, which hold no special value: one
# that number would read whole is named, NAN or INFINITY with the switch off and SPECIAL_VALUE with
# it on.
HELD = {**NUMBER, "SPECIAL_VALUE": True}
TYPED = {**NUMBER, "DECIMAL": True, "SPECIAL_VALUE": True, "RANGE": True}
UNRANGED = {reason: at for reason, at in TYPED.items() if reason != "RANGE"}
FLOAT_RULES = frozenset({"refuse_overflow"})
HEX_FLOATS = ("hex-float", "hex-float32")
# The reads that hold no special value, and the capability a read of them lacks that has no switch
# for the special values, of ltr8-io/ltr8-number#90.
HOLDS_NONE = ("rational", "complex", *HEX_FLOATS)
SWITCH_CAPABILITY = "special_values_switch"
SIZED = frozenset(SIZE)
NATURAL = r"0|[1-9][0-9]*"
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
A_TERMS = lc.an_object(
    {"denominator": lc.a_string(r"[1-9][0-9]*"), "numerator": lc.a_string(r"0|-?[1-9][0-9]*")}
)
AN_EXACT_COMPLEX = lc.an_object({"imaginary": A_DECIMAL, "real": A_DECIMAL})


def either(*checks):
    """A check that a value passes one of ``checks``: a read's form or a write's value."""

    def check(v):
        faults = [c(v) for c in checks]
        return None if None in faults else faults[0]

    return check


WRITER_OPTIONS = {
    write_cases.MOST_PLACES: lc.an_int(-lc.LARGEST),
    write_cases.LEAST_PLACES: lc.an_int(-lc.LARGEST),
    write_cases.ROUNDING: lc.a_string(),
    write_cases.MOST_WHOLE: lc.an_int(-lc.LARGEST),
}


def formed(name: str, value, reasons=SYNTAX, **writes) -> lc.Format:
    """A format a grammar reads, refused for its form or its length; given ``writes``, a format
    that writes too."""
    return lc.Format(
        name,
        octets=True,
        options=GRAMMAR,
        reasons=reasons,
        constraints=LENGTHS,
        defaults=LIMIT,
        value=value,
        options_refused=True,
        digit_bounds=RUNS,
        **writes,
    )


# Each option that bounds a run of digits, which every format a grammar reads takes, and the reason
# a run past it gives, a reason of a read: the README's The bounds of a run of digits.
RUNS = dict.fromkeys(write_cases.DIGIT_BOUNDS, "CHARACTER")


def typed(
    name: str, value, switch: str | None = None, reasons=TYPED, rules=frozenset(), **writes
) -> lc.Format:
    """A format a parser reads, with the bounds, the step, a switch and constraints of its own;
    given ``writes``, a format that writes too."""
    options = {**GRAMMAR, **BOUNDS, **SIZE}
    if switch:
        options[switch] = lc.a_bool
    return lc.Format(
        name,
        octets=True,
        options=options,
        reasons=reasons,
        constraints=LENGTHS | frozenset(BOUNDS) | rules,
        # refuse_overflow holds a default, off, which a read of a float without
        # allow_special_values overrides: a case names it where it does not set it.
        defaults=LIMIT | (rules & FLOAT_RULES),
        value=value,
        options_refused=True,
        digit_bounds=RUNS,
        **writes,
    )


def integer_format(name: str, reasons) -> lc.Format:
    """An integer read, which writes its value as RFC 8259's int. Of integer, max_length counts the
    text, and of a decimal read with allow_integral_decimals the value's digits written out too."""
    two = frozenset({"max_length"}) if name == "integer" else frozenset()
    return typed(name, an_integer_of(name), "allow_integral_decimals", reasons, SIZED,
                 writes=True, written=True, two_unit_lengths=two,
                 write=integer_write(name))  # fmt: skip


# The value an integer format writes: an integer of its range, in RFC 8259's int with no minus on a
# zero, the one text each value has.
CANONICAL = r"0|-?[1-9][0-9]*"


def an_integer_of(fmt: str):
    """A check of an integer of the format's range, as a value read answers it or a value to be
    written states it: any integer for integer."""
    shape = lc.a_string(CANONICAL)

    def check(v):
        fault = shape(v)
        if fault:
            return fault
        if fmt in INTEGER_RANGES and not INTEGER_RANGES[fmt][0] <= int(v) <= INTEGER_RANGES[fmt][1]:
            return f"an integer outside {fmt}'s range"
        return None

    return check


INTEGER_RANGES = {"int64": (-(2**63), 2**63 - 1), "uint64": (0, 2**64 - 1)}


def integer_write(fmt: str):
    """The checker's own write of an integer format, from the rule of a write and not from a read:
    the value's text is its sign and its digits; a length counts its code points, min_length then
    max_length, the default 128; max_integer_digits counts its digits and is refused CHARACTER;
    then the size, by its bits; then the bounds and the step. It answers and never raises."""

    def write(value, options):
        try:
            v = int(value)
            magnitude = "".join(reversed(digits_of(abs(v))))
            text = ("-" if v < 0 else "") + magnitude
            n = len(text)
            if n < options.get("min_length", 0):
                return ("constraint", "min_length", n)
            if n > options.get("max_length", MOST_LENGTH):
                return ("constraint", "max_length", n)
            if len(magnitude) > options.get("max_integer_digits", n):
                return ("reason", "CHARACTER")
            if "size" in options:
                bits, signed = options["size"]["bits"], options["size"]["signed"]
                low, high = (-(1 << (bits - 1)), 1 << (bits - 1)) if signed else (0, 1 << bits)
                if not low <= v < high:
                    return ("constraint", "size", None)
            low, high = INTEGER_RANGES.get(fmt, (v, v))
            if not low <= v <= high:
                return ("reason", "RANGE")
            broken = broken_bound(options, Fraction(v))
            return ("constraint", broken, None) if broken else ("written", text)
        except Exception as e:  # an answer that names the fault, never a raise
            return ("reason", f"no write of {value!r}: {type(e).__name__}")

    return write


def digits_of(n: int) -> list[str]:
    """The decimal digits of a natural number, the lowest first."""
    out = []
    while True:
        n, d = divmod(n, 10)
        out.append("0123456789"[d])
        if not n:
            return out


def decimal_text_write(value, options):
    """The checker's own write of ``decimal-text``, from the README's Writing and not from the
    writer's arithmetic: the digits dropped below ``max_fraction_digits`` by a division of the
    unscaled value alone, a tie by ``rounding``; the digits before the point counted, a value of
    more than ``max_integer_digits`` refused; trailing zeros dropped to ``min_fraction_digits``; no
    sign on a zero. It answers and never raises."""
    try:
        unscaled, exponent = int(value["unscaled"]), int(value["exponent"])
        magnitude, negative = abs(unscaled), unscaled < 0
        most = options.get(write_cases.MOST_PLACES)
        if most is not None and exponent < -most:
            dropped = -most - exponent
            if dropped > len(str(magnitude)) + 1:
                magnitude = 0
            else:
                unit = 10**dropped
                kept, rest = divmod(magnitude, unit)
                half_even = options.get(write_cases.ROUNDING, "half_even") == "half_even"
                up = 2 * rest > unit or (2 * rest == unit and (kept % 2 == 1 or not half_even))
                magnitude = kept + 1 if up else kept
            exponent = -most
        digits = str(magnitude)
        whole_count = len(digits) + exponent if magnitude else 0
        if whole_count > options.get(write_cases.MOST_WHOLE, whole_count):
            return ("constraint", write_cases.MOST_WHOLE, None)
        if exponent >= 0:
            whole, fraction = digits + "0" * exponent if magnitude else "0", ""
        else:
            padded = digits.rjust(-exponent + 1, "0")
            whole, fraction = padded[:exponent], padded[exponent:]
        whole = whole.lstrip("0") or "0"
        fraction = fraction.rstrip("0")
        fraction += "0" * (options.get(write_cases.LEAST_PLACES, 0) - len(fraction))
        sign = "-" if negative and magnitude else ""
        return ("written", sign + whole + ("." + fraction if fraction else ""))
    except Exception as e:  # an answer that names the fault, never a raise
        return ("reason", f"no write of {value!r}: {type(e).__name__}")


# The writes of a float, a decimal, a complex and a rational, worked out a second way: the digits
# of a binary64 by Python's repr, of a binary32 by a search of the decimals of each length through
# Decimal and this checker's own rounding, each laid out by the README's rule; and each text judged
# by this checker's own reading. A decimal no read gives back is written as the same number in the
# layout the read takes.

PLAIN_POWERS = (-6, 21)  # a float's text is plain from 10^-6 up to but not including 10^21
LEAST_ADJUSTED = -6  # a decimal's text is plain to an adjusted exponent of -6, of an exponent <= 0


def float_digits(fmt: str, magnitude: float) -> tuple[str, int]:
    """The fewest digits that read back to the float, and the power of ten after them: the value
    is ``0.digits * 10^power``."""
    if fmt == "binary64":
        _, digits, exponent = decimal.Decimal(repr(magnitude)).as_tuple()
        text = "".join(map(str, digits)).lstrip("0")
        return text.rstrip("0"), len(text) + exponent
    code = CODES[fmt]
    exact = Fraction(magnitude)
    word = nearest_word(code, exact)
    for k in range(1, 10):
        with decimal.localcontext() as context:
            context.prec = k
            near = decimal.Decimal(exact.numerator) / decimal.Decimal(exact.denominator)
        unit = decimal.Decimal(1).scaleb(near.as_tuple().exponent)
        found = [
            c
            for c in (near - unit, near, near + unit)
            if c > 0 and nearest_word(code, Fraction(c)) == word
        ]
        if found:
            best = min(found, key=lambda c: (abs(Fraction(c) - exact), c.as_tuple().digits[-1] % 2))
            _, digits, exponent = best.as_tuple()
            text = "".join(map(str, digits)).lstrip("0")
            return text.rstrip("0"), len(text) + exponent
    raise ValueError("no digits read back")


def float_layout(negative: bool, digits: str, power: int, plain: bool) -> str:
    """The README's layout of a float's digits: plain within PLAIN_POWERS, else an exponent."""
    sign = "-" if negative else ""
    lead = power - 1
    if plain or PLAIN_POWERS[0] <= lead < PLAIN_POWERS[1]:
        if power <= 0:
            return f"{sign}0.{'0' * -power}{digits}"
        if power >= len(digits):
            return f"{sign}{digits}{'0' * (power - len(digits))}"
        return f"{sign}{digits[:power]}.{digits[power:]}"
    rest = f".{digits[1:]}" if len(digits) > 1 else ""
    return f"{sign}{digits[0]}{rest}e{'-' if lead < 0 else '+'}{abs(lead)}"


def judged_text(text: str, options: dict):
    """The refusal of a text written, by its length first, then its form under the options: an
    answer of a write, or None where both admit it."""
    n = len(text)
    if n < options.get("min_length", 0):
        return ("constraint", "min_length", n)
    if n > options.get("max_length", MOST_LENGTH):
        return ("constraint", "max_length", n)
    read = numeral(text, options)
    if read[0] == "bound":
        return ("reason", "CHARACTER")
    if read[0] == "special":
        # With the switch, a float reads the special value the grammar gives it.
        return None if read[1] == "SPECIAL_VALUE" else ("reason", read[1])
    if read[0] == "syntax" and len(read) > 1:
        return ("reason", read[1])
    if read == ("syntax",) and any(b in options for b in write_cases.DIGIT_BOUNDS):
        # A text written is well formed: what refuses it is a run of digits past its bound.
        return ("reason", "CHARACTER")
    if read[0] != "number":
        return ("reason", f"a text written that the grammar does not read: {text!r}")
    return None


def float_write(fmt: str):
    """The checker's own write of a float format: the text, its length, its form, then the bounds
    on the float it reads back to and the step on its exact value. It answers and never raises."""

    def write(value, options):
        try:
            code = CODES[fmt]
            real, whole, infinity = code
            word = int(value, 16)
            bits = 8 * struct.calcsize(whole)
            negative, magnitude_word = bool(word >> (bits - 1)), word & ((1 << (bits - 1)) - 1)
            if magnitude_word > infinity:
                text = ".nan"
            elif magnitude_word == infinity:
                text = "-.inf" if negative else ".inf"
            else:
                magnitude = struct.unpack(">" + real, struct.pack(">" + whole, magnitude_word))[0]
                if magnitude == 0:
                    text = "-0" if negative else "0"
                else:
                    digits, power = float_digits(fmt, magnitude)
                    plain = options.get("refuse_exponent") is True
                    text = float_layout(negative, digits, power, plain)
            refused = judged_text(text, options)
            if refused:
                return refused
            if text == ".nan":
                return ("reason", "NAN") if any(b in options for b in BOUNDS) else ("written", text)
            is_negative, magnitude_read = written(text)
            if isinstance(magnitude_read, str):
                name = broken(options, magnitude_read, is_negative, code)
            else:
                exact = -magnitude_read if is_negative else magnitude_read
                name = broken(options, to_float(code, exact), is_negative, code, exact)
            return ("constraint", name, None) if name else ("written", text)
        except Exception as e:  # an answer that names the fault, never a raise
            return ("reason", f"no write of {value!r}: {type(e).__name__}: {e}")

    return write


def decimal_held(unscaled: int, exponent: int, plain: bool) -> tuple[int, int]:
    """The decimal a write keeps where a read under the same options gives it back, and otherwise
    the same number in the layout the read takes: a zero of no power of ten above 0 and its places
    clamped at the read's own, and under ``refuse_exponent`` a power of ten above 0 written out."""
    if unscaled == 0:
        return 0, min(max(exponent, LEAST_EXPONENT), 0)
    if exponent > 0 and plain:
        return unscaled * 10**exponent, 0
    return unscaled, exponent


def decimal_text_of(unscaled: int, exponent: int, plain: bool) -> str:
    """The README's spelling of a decimal: the scientific string of the General Decimal Arithmetic,
    with a lowercase ``e`` and a signed exponent, or plain digits, of the decimal
    ``decimal_held`` gives."""
    unscaled, exponent = decimal_held(unscaled, exponent, plain)
    digits = "".join(reversed(digits_of(abs(unscaled))))
    sign = "-" if unscaled < 0 else ""
    adjusted = exponent + len(digits) - 1
    if exponent == 0:
        return sign + digits
    if exponent < 0 and (plain or adjusted >= LEAST_ADJUSTED):
        places = -exponent
        whole = digits[:-places] if len(digits) > places else "0"
        fraction = digits[-places:].rjust(places, "0")
        return f"{sign}{whole}.{fraction}"
    rest = f".{digits[1:]}" if len(digits) > 1 else ""
    return f"{sign}{digits[0]}{rest}e{'+' if adjusted >= 0 else '-'}{abs(adjusted)}"


def decimal_write(value, options):
    """The checker's own write of ``decimal``: the README's spelling, then this checker's own read
    of it, which must give the value back. It answers and never raises."""
    try:
        unscaled, exponent = int(value["unscaled"]), int(value["exponent"])
        plain = options.get("refuse_exponent") is True
        text = decimal_text_of(unscaled, exponent, plain)
        unscaled, exponent = decimal_held(unscaled, exponent, plain)
        answer = decimal_answer(text, options)
        if answer is None and any(b in options for b in write_cases.DIGIT_BOUNDS):
            # A text written is well formed: what refuses it is a run of digits past its bound.
            return ("reason", "CHARACTER")
        if answer is None:
            return ("reason", f"a text written that the grammar does not read: {text!r}")
        if "refused" in answer:
            refused = answer["refused"]
            if "reason" in refused:
                return ("reason", refused["reason"])
            return ("constraint", refused["constraint"], refused.get("count"))
        if answer["accepted"] != {"exponent": str(exponent), "unscaled": str(unscaled)}:
            return ("reason", f"{text!r} reads back as {answer['accepted']}")
        return ("written", text)
    except Exception as e:  # an answer that names the fault, never a raise
        return ("reason", f"no write of {value!r}: {type(e).__name__}: {e}")


def complex_write(value, options):
    """The checker's own write of ``complex``: each part spelled as a decimal, both always, the
    imaginary part's sign between them and ``i`` after; judged by its length. It answers and
    never raises."""
    try:
        plain = options.get("refuse_exponent") is True
        r = value["real"]
        real = decimal_text_of(int(r["unscaled"]), int(r["exponent"]), plain)
        u, e = int(value["imaginary"]["unscaled"]), int(value["imaginary"]["exponent"])
        text = f"{real}{'-' if u < 0 else '+'}{decimal_text_of(abs(u), e, plain)}i"
        n = len(text)
        if n < options.get("min_length", 0):
            return ("constraint", "min_length", n)
        if n > options.get("max_length", MOST_LENGTH):
            return ("constraint", "max_length", n)
        return ("written", text)
    except Exception as e:  # an answer that names the fault, never a raise
        return ("reason", f"no write of {value!r}: {type(e).__name__}: {e}")


def rational_write(value, options):
    """The checker's own write of ``rational``: the terms as given, the sign on the numerator, then
    ``/`` and the denominator; judged by its length. It answers and never raises."""
    try:
        numerator, denominator = int(value["numerator"]), int(value["denominator"])
        top = "".join(reversed(digits_of(abs(numerator))))
        bottom = "".join(reversed(digits_of(denominator)))
        text = f"{'-' if numerator < 0 else ''}{top}/{bottom}"
        n = len(text)
        if n < options.get("min_length", 0):
            return ("constraint", "min_length", n)
        if n > options.get("max_length", MOST_LENGTH):
            return ("constraint", "max_length", n)
        return ("written", text)
    except Exception as e:  # an answer that names the fault, never a raise
        return ("reason", f"no write of {value!r}: {type(e).__name__}: {e}")


def lowest_terms(value) -> bool:
    """Whether a rational's value, where a case holds one, is in its lowest terms: no common factor
    of its terms, and zero as 0/1. A case with no value, or a value no rational's, is so."""
    if not isinstance(value, dict) or set(value) != {"denominator", "numerator"}:
        return True
    try:
        numerator, denominator = int(value["numerator"]), int(value["denominator"])
    except (TypeError, ValueError):
        return True
    return math.gcd(numerator, denominator) == 1


def marks(case: dict) -> list[str]:
    """The hub's own capabilities: a case whose options give allow_leading_zeros, or
    refuse_exponent, of ltr8-io/ltr8-number#71, true or false; a case of a format a grammar reads
    whose options give a bound of ltr8-io/ltr8-number#72, digit_bounds; and every case of the
    writer of #72, decimal_writer, and of those each whose value's exponent is past an int32,
    exponent_past_int32; and, of ltr8-io/ltr8-number#84, a case whose options give a size, size,
    and every case of uint64, uint64; and, of ltr8-io/ltr8-number#90, a case of rational, complex,
    hex-float or hex-float32 whose options give allow_special_values, special_values_switch; and
    a value of rational whose terms are not its lowest, rational_terms."""
    if case.get("format") == "rational" and not lowest_terms(case.get("value")):
        return ["rational_terms", *marks({**case, "format": None})]
    if case.get("format") == "uint64":
        return ["uint64", *marks({**case, "format": None})]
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
    if "size" in options:
        found.append("size")
    if case.get("format") in HOLDS_NONE and isinstance(options.get("allow_special_values"), bool):
        found.append(SWITCH_CAPABILITY)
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
            digit_bounds=RUNS,
        ),
        # A rational's write is asked of value cases alone: no read of it holds written.
        "rational": formed(
            "rational", either(A_RATIONAL, A_TERMS), HELD, writes=True, write=rational_write
        ),
        "complex": formed(
            "complex",
            either(A_COMPLEX, AN_EXACT_COMPLEX),
            HELD,
            writes=True,
            written=True,
            write=complex_write,
        ),
        "hex-float": typed("hex-float", lc.a_string(BITS), "refuse_overflow", HELD, FLOAT_RULES),
        "hex-float32": typed(
            "hex-float32", lc.a_string(BITS32), "refuse_overflow", HELD, FLOAT_RULES
        ),
        "binary32": typed(
            "binary32",
            lc.a_string(BITS32),
            "refuse_overflow",
            NUMBER,
            FLOAT_RULES,
            writes=True,
            written=True,
            write=float_write("binary32"),
            exact_bounds=frozenset({"multiple_of"}),
        ),
        "int64": integer_format("int64", TYPED),
        "integer": integer_format("integer", UNRANGED),
        "uint64": integer_format("uint64", TYPED),
        "binary64": typed(
            "binary64",
            lc.a_string(BITS),
            "refuse_overflow",
            NUMBER,
            FLOAT_RULES,
            writes=True,
            written=True,
            write=float_write("binary64"),
            exact_bounds=frozenset({"multiple_of"}),
        ),
        "decimal": typed(
            "decimal",
            A_DECIMAL,
            rules=frozenset({"exponent"}),
            writes=True,
            written=True,
            write=decimal_write,
        ),
        "binary64-text": lc.Format(
            "binary64-text", reads=False, writes=True, value=lc.a_string(BITS)
        ),
        write_cases.WRITER: lc.Format(
            write_cases.WRITER,
            reads=False,
            writes=True,
            plain_write_options=frozenset(WRITER_OPTIONS),
            write=decimal_text_write,
            options=WRITER_OPTIONS,
            constraints=frozenset({write_cases.MOST_WHOLE}),
            value=A_DECIMAL,
            options_refused=True,
        ),
    },
    marks=marks,
)
assert all(re.fullmatch(DECIMAL, v) for c in write_cases.CONSTRAINT_OPTIONS for v in c.values())


def each_case(cases: Path):
    """Each case of each family file that parses as the contract's file, with its path: the
    workings below run over every such file, whether or not the shared checker found a fault, and a
    file that does not parse is the shared checker's to name."""
    for path in lc.family_files(cases):
        try:
            data = json.loads(path.read_text(encoding="ascii"))
        except (UnicodeDecodeError, ValueError):
            continue
        listed = data.get("cases") if isinstance(data, dict) else None
        for case in listed if isinstance(listed, list) else []:
            if isinstance(case, dict) and isinstance(case.get("format"), str):
                yield path, case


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


def nearest_word(code: tuple, magnitude: Fraction) -> int:
    """The bits of the float nearest ``magnitude``, zero or above, ties to the even one: found by
    halving the words between zero and the infinity's, each read by ``holds``."""
    low, high = 0, code[2]
    while low < high:
        middle = (low + high + 1) // 2
        if holds(code, middle) <= magnitude:
            low = middle
        else:
            high = middle - 1
    if low == code[2]:
        return low
    below, above = magnitude - holds(code, low), holds(code, low + 1) - magnitude
    return low + 1 if above < below or (above == below and (low + 1) % 2 == 0) else low


def to_float(code: tuple, value: Fraction) -> str | Fraction:
    """The float of the width nearest an exact value: its value, a zero of either sign 0, or the
    text ``"inf"`` for an infinity, whose sign is the value's."""
    word = nearest_word(code, abs(value))
    if word == code[2]:
        return "inf"
    return -holds(code, word) if value < 0 else holds(code, word)


def float_neighbour(code: tuple, value: Fraction, up: bool) -> Fraction | float:
    """The float of the width next above ``value``, a float of it, or next below: an infinity as a
    ``float``."""
    if value == 0:
        least = holds(code, 1)
        return least if up else -least
    word = nearest_word(code, abs(value)) + (1 if up == (value > 0) else -1)
    if word == code[2]:
        return math.inf if up else -math.inf
    return holds(code, word) if value > 0 else -holds(code, word)


def bound_of(options: dict, name: str, code: tuple | None) -> Fraction:
    """A bound as a read judges by it: exact, or, to a read of a float, its nearest float."""
    exact = Fraction(options[name])
    return exact if code is None else to_float(code, exact)


def broken(
    options: dict, value: str | Fraction, negative: bool, code: tuple | None = None, step=None
) -> str | None:
    """The first bound or step that an infinity or a value breaks. To a read of a float, ``value``
    is the float the text rounds to, judged against each bound rounded to the width, and ``step``
    the text's exact value, which the step judges. A NaN is no value here."""
    step = value if step is None else step
    for name in ("min", "exclusive_min", "max", "exclusive_max"):
        if name not in options:
            continue
        below = name.endswith("min")
        if isinstance(value, str):
            if negative == below:
                return name
            continue
        bound = bound_of(options, name, code)
        past = bound - value if below else value - bound
        if past > 0 or (past == 0 and name.startswith("exclusive")):
            return name
    if "multiple_of" in options and (
        isinstance(step, str) or step % Fraction(options["multiple_of"]) != 0
    ):
        return "multiple_of"
    return None


def hex_float(text: str, options: dict) -> bool:
    """Whether the grammar reads the text as a ``hex-float`` under the options, by the README's
    production: no digit bound and no ``refuse_exponent`` changes it."""
    sep = "_?" if options.get("allow_separators") is True else ""
    hexdigits, digits = f"[0-9a-fA-F](?:{sep}[0-9a-fA-F])*", f"[0-9](?:{sep}[0-9])*"
    lead = "[+-]?" if options.get("allow_plus_sign") is True else "-?"
    exp = f"[pP][+-]?{digits}"
    form = f"{lead}0x(?:{hexdigits}(?:\\.{hexdigits})?|\\.{hexdigits}){exp}"
    return re.fullmatch(form, text) is not None


def reads_infinity(case: dict) -> bool:
    """Whether the read answers an infinity for a finite text that rounds to one: a read of a
    number with ``allow_special_values`` and without ``refuse_overflow``. A hexadecimal float holds
    no special value under any switch, and reads none."""
    options = case.get("options", {})
    if case["format"] in ("hex-float", "hex-float32"):
        return False
    return (
        options.get("allow_special_values") is True and options.get("refuse_overflow") is not True
    )


def overflow_fault(case: dict) -> str | None:
    """What is wrong with a case refused ``refuse_overflow``: it is a text of a length the options
    admit, which the grammar reads under them, whose exact value rounds to an infinity, under a
    read that reads none."""
    text, options = case["input"], case.get("options", {})
    if not options.get("min_length", 0) <= len(text) <= options.get("max_length", MOST_LENGTH):
        return "refused refuse_overflow where its length is refused first"
    if case["format"] in ("hex-float", "hex-float32"):
        if not hex_float(text, options):
            return "refused refuse_overflow where the grammar reads no hex-float"
    elif numeral(text, options)[0] != "number":
        return "refused refuse_overflow where the grammar reads no number"
    if WRITTEN.fullmatch(text.replace("_", "").lower()) is None:
        return "refused refuse_overflow where the text is written in no form worked out here"
    code = CODES[case["format"]]
    special = isinstance(written(text)[1], str)
    if special or not is_nearest(code, code[2], written(text)[1]):
        return "refused refuse_overflow where the value rounds to no infinity"
    if reads_infinity(case):
        return "refused refuse_overflow where the read answers the infinity"
    return None


def float_fault(case: dict) -> str | None:
    """What is wrong with the answer of a read of a float, once its length and its form are read."""
    code, options = CODES[case["format"]], case.get("options", {})
    if ("p" in case["input"].lower()) != case["format"].startswith("hex-float"):
        return "a hexadecimal float read as a number, or a number as one"
    if WRITTEN.fullmatch(case["input"].replace("_", "").lower()) is None:
        return "a text that is no number, and is not refused for its form"
    negative, value = written(case["input"])
    special = isinstance(value, str)
    # A read that reads no infinity refuses a finite text that rounds to one, the option set or not.
    if not special and not reads_infinity(case) and is_nearest(code, code[2], value):
        wanted = {"constraint": "refuse_overflow"}
        return None if case.get("refused") == wanted else "an overflow that is not refused"
    exact = value if special else -value if negative else value
    # The bounds judge the float the text rounds to, each rounded to the width
    # (ltr8-io/ltr8-number#93).
    rounded = exact if special else to_float(code, exact)
    name = broken(options, rounded, negative, code, exact)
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
        wanted = {"constraint": "min_length", "count": length}
    elif length > options.get("max_length", MOST_LENGTH):
        wanted = {"constraint": "max_length", "count": length}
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
    for path, case in each_case(cases):
        if "value" in case:
            continue  # a write, which float_writes works out
        refused, options = case.get("refused", {}), case.get("options", {})
        if case["format"] in CODES and ("options" in refused or not made(options, case["format"])):
            # Options that make no parser, a bound that rounds to an infinity among them, and
            # a read under options that make none.
            count += 1
            if made(options, case["format"]) == ("options" in refused):
                faults.append(f"{path.name}: {case['id']}: options that make a parser, or"
                              " not, otherwise than the README says")  # fmt: skip
            continue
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
        if case["format"] in CODES and refused == {"constraint": "refuse_overflow"}:
            # Every case refused for the overflow is worked out, whatever refuses it first.
            count += 1
            fault = overflow_fault(case)
            if fault:
                faults.append(f"{path.name}: {case['id']}: {fault}")
            continue
        if case["format"] in CODES and refused.get("reason") in SPECIAL:
            # A refusal for a special value is of a text that is one: NAN of .nan, INFINITY of
            # an infinity, either sign.
            count += 1
            said = WRITTEN.fullmatch(case["input"].replace("_", "").lower())
            special = said.group(2) if said else None
            if (special == ".nan") != (refused["reason"] == "NAN") or special is None:
                faults.append(f"{path.name}: {case['id']}: refused {refused['reason']},"
                              " of a text that is not that special value")  # fmt: skip
            continue
        if (
            case["format"] not in CODES
            or refused.get("reason") in NUMBER
            or (case["format"] in HEX_FLOATS and refused.get("reason") == "SPECIAL_VALUE")
            or refused.get("constraint") in LENGTHS
            or "options" in refused
        ):
            continue
        count += 1
        fault = float_fault(case)
        if fault:
            faults.append(f"{path.name}: {case['id']}: {fault}")
    return count, faults


# A special value whole to rational, complex and the hexadecimal floats, of ltr8-io/ltr8-number#90,
# worked out a second way, from the text and the options alone.


def held_fault(case: dict) -> str | None:
    """What is wrong with a read of a production that holds no special value: a text its length
    breaks is refused for that; a text that is, whole, a special value that number would read with
    the switch on, the sign under ``allow_plus_sign`` and ``.nan`` unsigned, is refused ``NAN`` or
    ``INFINITY`` at 0 with the switch off and ``SPECIAL_VALUE`` at 0 with it on, before the bounds,
    the step and ``refuse_overflow``; and every other text is refused for none of those three."""
    options, text = case.get("options", {}), case["input"]
    if len(text) < options.get("min_length", 0):
        wanted = {"constraint": "min_length", "count": len(text)}
    elif len(text) > options.get("max_length", MOST_LENGTH):
        wanted = {"constraint": "max_length", "count": len(text)}
    else:
        read = recognized(text, options)
        if read[0] != "special":
            reason = case.get("refused", {}).get("reason")
            return f"{reason} of no special value whole" if reason in HELD.keys() - SYNTAX else None
        wanted = {"reason": read[1], "index": 0}
    return None if case.get("refused") == wanted else f"not refused {wanted}"


def held_faults(cases: Path) -> tuple[int, list[str]]:
    """How many reads of rational, complex and the hexadecimal floats were worked out, and the
    faults found in them."""
    count, faults = 0, []
    for path, case in each_case(cases):
        if (
            case["format"] not in HOLDS_NONE
            or not isinstance(case.get("input"), str)
            or "options" in case.get("refused", {})
        ):
            continue
        count += 1
        fault = held_fault(case)
        if fault:
            faults.append(f"{path.name}: {case['id']}: {fault}")
    return count, faults


# The size of an integer, and the read to uint64, of ltr8-io/ltr8-number#84, worked out a second
# way: from the text and the options alone, by a reading of the README written here, and none of
# the writer's.

# The most bits of a size, the ranges of the two reads of 64 bits, and decimal128's exponents.
CEILING = 3401
TYPE_RANGES = {"int64": (-(2**63), 2**63 - 1), "uint64": (0, 2**64 - 1)}
INTEGER_READS = ("int64", "integer", "uint64")
LEAST_EXPONENT, MOST_EXPONENT = -6176, 6144
# More digits than any size's end has, or any bound: a value of more is past every one.
VAST = 1100
RADICES = {"0x": (16, "0123456789abcdefABCDEF"), "0o": (8, "01234567"), "0b": (2, "01")}
# The README's sentence of the cases of a bits below zero, whose count this checker holds.
NEGATIVE_BITS = re.compile(r"passes the ([0-9,]+) cases of a `bits` below zero")


def run_of(text: str, i: int, alphabet: str, separators: bool) -> int:
    """The end of the run of digits from ``i``, a separator standing only between two digits."""
    j = i
    while j < len(text) and text[j] in alphabet:
        j += 1
        if separators and j + 1 < len(text) and text[j] == "_" and text[j + 1] in alphabet:
            j += 1
    return j


def digit_count(run: str) -> int:
    return len(run.replace("_", ""))


def stop(text: str, j: int, separators: bool) -> tuple:
    """The refusal of a text the grammar reads no further than ``j``: ``END`` where the text ends
    there, ``CHARACTER`` at ``j`` where it goes on. Where a separator stands at ``j`` and the
    separators are on, the index is not worked out here, and the verdict alone is held."""
    if j == len(text):
        return ("syntax", "END", j)
    if separators and text[j] == "_":
        return ("syntax",)
    return ("syntax", "CHARACTER", j)


def numeral(text: str, options: dict):
    """The text as the grammar reads it, held to the verdict alone where its index is not worked
    out here: under a bound on digits, which may refuse before the grammar does, and after a sign
    or at the start where a special value could begin, with the switch on."""
    read = recognized(text, options)
    if read[0] != "syntax" or len(read) == 1:
        return read
    unsigned = text[1:] if text[:1] in "+-" else text
    if any(b in options for b in write_cases.DIGIT_BOUNDS) or (
        options.get("allow_special_values") is True and unsigned[:1] == "."
    ):
        return ("syntax",)
    return read


def recognized(text: str, options: dict):
    """The text as the grammar reads it: ("syntax", reason, index) where it is no number, or
    ("syntax",) where the index is not worked out here; ("bound", index) where an integer has more
    digits than ``max_integer_digits``, the index after the last it admits; ("special", reason) of
    a special value; or ("number", negative, radix, whole, fraction, exponent, marker), the runs as
    written and the index of the point or the exponent's letter, or None where there is neither."""
    on = {k for k, v in options.items() if v is True}
    i, negative = 0, False
    if text[:1] == "-" or (text[:1] == "+" and "allow_plus_sign" in on):
        negative, i = text[0] == "-", 1
    rest = text[i:]
    if rest in (".inf", ".infinity") or (rest == ".nan" and i == 0):
        if "allow_special_values" in on:
            return ("special", "SPECIAL_VALUE")
        return ("special", "NAN" if rest == ".nan" else "INFINITY")
    separators = "allow_separators" in on
    if "allow_radix_prefixes" in on and rest[:2] in RADICES:
        radix, alphabet = RADICES[rest[:2]]
        end = run_of(text, i + 2, alphabet, separators)
        if end == i + 2 or end != len(text):
            return stop(text, end, separators)
        return ("number", negative, radix, text[i + 2 :], "", None, None)
    whole_end = run_of(text, i, "0123456789", separators)
    whole = text[i:whole_end]
    if whole and whole[0] == "0" and digit_count(whole) > 1 and "allow_leading_zeros" not in on:
        # The grammar ends the integer at its zero, and the next character is no part of a number.
        return stop(text, i + 1, separators)
    j, fraction, exponent, marker = whole_end, "", None, None
    if j < len(text) and text[j] == ".":
        marker, end = j, run_of(text, j + 1, "0123456789", separators)
        fraction, j = text[j + 1 : end], end
        if not whole and "allow_leading_point" not in on:
            return stop(text, marker, separators)
        if not fraction:
            return stop(text, end, separators)
    elif not whole:
        return stop(text, j, separators)
    if j < len(text) and text[j] in "eE" and "refuse_exponent" not in on:
        marker = j if marker is None else marker
        k = j + 1 + (text[j + 1 : j + 2] in ("+", "-"))
        end = run_of(text, k, "0123456789", separators)
        if end == k:
            return stop(text, k, separators)
        exponent, j = int(text[k:end].replace("_", "")) * (-1 if text[k - 1] == "-" else 1), end
    if j != len(text):
        return stop(text, j, separators)
    bounded = [b for b in write_cases.DIGIT_BOUNDS if b in options]
    if bounded and marker is not None:
        # A decimal under a bound on digits is held here to the grammar's verdict alone.
        held = options.get("max_decimal_integer_digits", options.get("max_integer_digits"))
        past = digit_count(whole) > (held or CEILING)
        if past or digit_count(fraction) > options.get("max_fraction_digits", CEILING):
            return ("syntax",)
    most = options.get("max_integer_digits")
    if marker is None and most is not None and digit_count(whole) > most:
        # The character after the last digit the bound admits, a separator or a digit.
        count = 0
        for n, c in enumerate(whole):
            count += c != "_"
            if count == most:
                return ("bound", i + n + 1)
    return ("number", negative, 10, whole, fraction, exponent, marker)


def size_span(options: dict) -> tuple[int, int] | None:
    size = options.get("size")
    if size is None:
        return None
    n = size["bits"]
    return (-(1 << (n - 1)), (1 << (n - 1)) - 1) if size["signed"] else (0, (1 << n) - 1)


def bound_digits(bound: str) -> tuple[int, int]:
    """The digits of a bound's unscaled value, and its power of ten."""
    mantissa, _, power = bound.lower().partition("e")
    whole, _, places = mantissa.lstrip("+-").partition(".")
    return len((whole + places).lstrip("0") or "0"), int(power or 0) - len(places)


def float_range(options: dict, code: tuple) -> bool:
    """Whether a read of a float's bounds, each rounded to its width, are each finite and leave a
    float of the width between them, an infinity among them."""
    given = {n: to_float(code, Fraction(options[n])) for n in BOUNDS if n in options}
    given.pop("multiple_of", None)
    if "inf" in given.values():
        return False
    low, high = given.get("min", -math.inf), given.get("max", math.inf)
    if "exclusive_min" in given:
        low = float_neighbour(code, given["exclusive_min"], True)
    if "exclusive_max" in given:
        high = float_neighbour(code, given["exclusive_max"], False)
    return low <= high


def float_of(code: tuple, value: Fraction) -> Fraction | float:
    """The float an exact value rounds to, an infinity as a ``float``."""
    got = to_float(code, value)
    return (-math.inf if value < 0 else math.inf) if got == "inf" else got


def multiple_within(options: dict, code: tuple, step: Fraction) -> bool:
    """Whether some multiple of the step rounds to a float within a read of a float's two bounds,
    each rounded to the width. Rounding keeps order, so the least multiple whose float is at or
    above the lower bound is found by halving, and the answer is whether its float is within the
    upper: no midpoint and no tie is worked out."""
    given = {
        n: to_float(code, Fraction(options[n]))
        for n in ("min", "exclusive_min", "max", "exclusive_max")
        if n in options
    }
    low = given["min"] if "min" in given else float_neighbour(code, given["exclusive_min"], True)
    high = given["max"] if "max" in given else float_neighbour(code, given["exclusive_max"], False)
    if math.isinf(low) or math.isinf(high):
        return True
    below = float_neighbour(code, low, False)
    lo = math.floor(below / step) if not math.isinf(below) else -(10**400)
    hi = math.ceil(low / step)  # its multiple is at or above the bound, and so is its float
    while lo < hi:
        middle = (lo + hi) // 2
        if float_of(code, middle * step) >= low:
            hi = middle
        else:
            lo = middle + 1
    return float_of(code, hi * step) <= high


def made(options: dict, fmt: str | None = None) -> bool:
    """Whether a parser is made with the options, by the README's rules of the options that make
    none, the size's among them. To a read of a float, its bounds are rounded to its width first."""
    least, most = options.get("min_length", 0), options.get("max_length", MOST_LENGTH)
    if least < 0 or not 1 <= most <= 1024 or least > most:
        return False
    digit = [options[b] for b in write_cases.DIGIT_BOUNDS if b in options]
    if any(not 1 <= b <= 1024 for b in digit):
        return False
    if options.get("max_decimal_integer_digits", 0) > options.get("max_integer_digits", 1024):
        return False
    for name in BOUNDS:
        if name in options:
            count, power = bound_digits(options[name])
            if count > 1024 or abs(power) > 8192:
                return False
    if ("min" in options and "exclusive_min" in options) or (
        "max" in options and "exclusive_max" in options
    ):
        return False
    if fmt in CODES and not float_range(options, CODES[fmt]):
        return False
    if "size" in options and not 1 <= options["size"]["bits"] <= CEILING:
        return False
    span = size_span(options)
    given = {name: Fraction(options[name]) for name in BOUNDS if name in options}
    if span and any(not span[0] <= v <= span[1] for n, v in given.items() if n != "multiple_of"):
        return False
    lower = "min" in options or "exclusive_min" in options
    upper = "max" in options or "exclusive_max" in options
    if fmt in CODES and lower and upper:
        # A read of a float takes a size and reads as with none: its two bounds are rounded.
        step = options.get("multiple_of")
        if step is not None and Fraction(step) <= 0:
            return False
        return step is None or multiple_within(options, CODES[fmt], Fraction(step))
    low = given.get("min", given.get("exclusive_min", span and Fraction(span[0])))
    high = given.get("max", given.get("exclusive_max", span and Fraction(span[1])))
    open_low, open_high = "exclusive_min" in given, "exclusive_max" in given
    step = given.get("multiple_of")
    if step is not None and step <= 0:
        return False
    if low is None or high is None:
        return True
    if low > high or (low == high and (open_low or open_high)):
        return False
    if step is None:
        return True
    first = math.floor(low / step) + 1 if open_low else math.ceil(low / step)
    last = math.ceil(high / step) - 1 if open_high else math.floor(high / step)
    return first <= last


def broken_bound(options: dict, value: Fraction) -> str | None:
    """The first bound or the step an exact value breaks: the lower, the upper, then the step."""
    checks = [
        ("min", lambda b: value < b), ("exclusive_min", lambda b: value <= b),
        ("max", lambda b: value > b), ("exclusive_max", lambda b: value >= b),
        ("multiple_of", lambda b: (value / b).denominator != 1),
    ]  # fmt: skip
    for name, breaks in checks:
        if name in options and breaks(Fraction(options[name])):
            return name
    return None


def integer_answer(fmt: str, text: str, options: dict) -> dict:
    """What a read of an integer answers, as ``{"refused": ...}``, ``{"accepted": ...}``, or
    ``{"syntax": True}`` where the grammar refuses the text at an index not worked out here."""
    if len(text) < options.get("min_length", 0):
        return {"refused": {"constraint": "min_length", "count": len(text)}}
    if len(text) > options.get("max_length", MOST_LENGTH):
        return {"refused": {"constraint": "max_length", "count": len(text)}}
    read = numeral(text, options)
    if read[0] == "syntax":
        if len(read) == 3:
            return {"refused": {"reason": read[1], "index": read[2]}}
        return {"syntax": True}
    if read[0] == "bound":
        return {"refused": {"reason": "CHARACTER", "index": read[1]}}
    if read[0] == "special":
        return {"refused": {"reason": read[1], "index": 0}}
    _, negative, radix, whole, fraction, exponent, marker = read
    sign = -1 if negative else 1
    vast = False
    if marker is None:
        value = sign * int(whole.replace("_", ""), radix)
    else:
        if not options.get("allow_integral_decimals"):
            return {"refused": {"reason": "DECIMAL", "index": marker}}
        digits = (whole + fraction).replace("_", "")
        unscaled, power = int(digits), (exponent or 0) - digit_count(fraction)
        while unscaled and unscaled % 10 == 0:
            unscaled, power = unscaled // 10, power + 1
        if unscaled and power < 0:
            return {"refused": {"reason": "DECIMAL", "index": marker}}
        if unscaled and len(str(unscaled)) + power > VAST:
            vast, value = True, None
        else:
            value = sign * unscaled * 10**power if unscaled else 0
    span = size_span(options)
    if span and (vast or not span[0] <= value <= span[1]):
        return {"refused": {"constraint": "size"}}
    # An integer's value's digits are held to max_length where an exponent makes them, and a
    # based integer by its text alone.
    most = options.get("max_length", MOST_LENGTH)
    # Its text is within the bound, so the refusal holds no count: the owner's ruling, the README's
    # The length of a text.
    if fmt == "integer" and marker is not None and (vast or len(str(abs(value))) > most):
        return {"refused": {"constraint": "max_length"}}
    if fmt in TYPE_RANGES and (vast or not TYPE_RANGES[fmt][0] <= value <= TYPE_RANGES[fmt][1]):
        return {"refused": {"reason": "RANGE", "index": 0}}
    broken = broken_bound(options, Fraction(value))
    return {"refused": {"constraint": broken}} if broken else {"accepted": str(value)}


def decimal_answer(text: str, options: dict) -> dict | None:
    """What a read of a decimal answers, as with no size; None where the grammar refuses it."""
    if len(text) < options.get("min_length", 0):
        return {"refused": {"constraint": "min_length", "count": len(text)}}
    if len(text) > options.get("max_length", MOST_LENGTH):
        return {"refused": {"constraint": "max_length", "count": len(text)}}
    read = numeral(text, options)
    if read[0] == "special":
        return {"refused": {"reason": read[1], "index": 0}}
    if read[0] == "bound":
        return {"refused": {"reason": "CHARACTER", "index": read[1]}}
    if read[0] == "syntax" and len(read) == 3:
        return {"refused": {"reason": read[1], "index": read[2]}}
    if read[0] != "number":
        return None
    _, negative, radix, whole, fraction, exponent, _ = read
    if radix != 10:
        unscaled, power = int(whole.replace("_", ""), radix), 0
    else:
        unscaled, power = int((whole + fraction).replace("_", "")), (exponent or 0) - len(fraction)
    if unscaled and not LEAST_EXPONENT <= len(str(unscaled)) - 1 + power <= MOST_EXPONENT:
        return {"refused": {"constraint": "exponent"}}
    if not unscaled:
        power = max(min(power, 0), LEAST_EXPONENT)
    value = Fraction(-unscaled if negative else unscaled) * Fraction(10) ** power
    broken = broken_bound(options, value)
    if broken:
        return {"refused": {"constraint": broken}}
    signed = -unscaled if negative else unscaled
    return {"accepted": {"exponent": str(power), "unscaled": str(signed)}}


def size_fault(case: dict) -> str | None:
    """What is wrong with a case of a size, or of uint64."""
    options = case.get("options", {})
    if made(options, case["format"]) != ("options" not in case.get("refused", {})):
        return "options that make a parser, or not, otherwise than the README says"
    if "input" not in case:
        return None
    text = lc.as_text(case["input"])
    answer = {k: case[k] for k in ("refused", "accepted") if k in case}
    if case["format"] in INTEGER_READS:
        wanted = integer_answer(case["format"], text, options)
        if "syntax" in wanted:
            reason = case.get("refused", {}).get("reason")
            return None if reason in SYNTAX else "a text the grammar refuses, read"
    elif case["format"] == "decimal":
        wanted = decimal_answer(text, options)
        if wanted is None:
            return None if case.get("refused", {}).get("reason") in SYNTAX else "not refused"
    else:
        # A read of a float under a size is worked out with the other floats, as with none.
        return None
    return None if answer == wanted else f"{answer}, where the README gives {wanted}"


def size_faults(cases: Path, readme: Path) -> tuple[int, list[str]]:
    """How many cases of a size or of uint64 were worked out, and the faults found in them and in
    the figures the README states of them."""
    count, faults, negative = 0, [], 0
    for path, case in each_case(cases):
        options = case.get("options", {})
        if "size" not in options and case["format"] != "uint64":
            continue
        count += 1
        if "size" in options and options["size"]["bits"] < 0:
            negative += 1
        fault = size_fault(case)
        if fault:
            faults.append(f"{path.name}: {case['id']}: {fault}")
    text = readme.read_text(encoding="utf-8").replace("\n", " ")
    stated = [int(m.replace(",", "")) for m in NEGATIVE_BITS.findall(text)]
    if stated != [negative]:
        faults.append(f"README.md: {negative:,} cases give a bits below zero, not {stated}")
    return count, faults


# The writes of the integer formats, worked out a second way: each accepted case's written is the
# value read in its one text, and the write of that value under the case's options, by the checker's
# own write, is refused exactly for the cases the README lists as spellings out of bounds.
SPELT = "the contract's spelling out of bounds:"
COUNTS_IN_WORDS = {18: "Eighteen", 39: "Thirty-nine"}
SMALL_IN_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
ON_THE_VALUE = ("max_length", *write_cases.BOUNDS, "size")


def again_ids(ids: list[str]) -> str:
    """Ids as the README lists them: the first whole, each other by its last part where it shares
    the rest, the last after ``and``."""
    stem = ids[0].rsplit(".", 1)[0]
    shown = [ids[0], *(f".{i.rsplit('.', 1)[1]}" if i.rsplit(".", 1)[0] == stem else i
                       for i in ids[1:])]  # fmt: skip
    return (
        f"`{shown[0]}`"
        if len(shown) == 1
        else (", ".join(f"`{i}`" for i in shown[:-1]) + f" and `{shown[-1]}`")
    )


def two_unit_faults(uncounted: list[dict], prose: str) -> list[str]:
    """The README's figures of integer's max_length with no count, against the cases, each stated
    once: how many, and those read again at the default whose write is refused for max_length with
    a count past the case's bound, by this checker's own read and write."""
    again, faults = [], []
    for case in uncounted:
        options = case.get("options", {})
        kept = {k: v for k, v in options.items() if k not in ON_THE_VALUE}
        answer = integer_answer("integer", case["input"], kept)
        if "accepted" not in answer:
            continue
        again.append(case["id"])
        written = integer_write("integer")(answer["accepted"], options)
        bound = options.get("max_length", MOST_LENGTH)
        if written[:2] != ("constraint", "max_length") or not written[2] > bound:
            faults.append(f"{case['id']}: written again {written}, not refused for max_length past"
                          f" {bound}")  # fmt: skip
    n, k = len(uncounted), len(again)
    stated = [
        f"{COUNTS_IN_WORDS.get(n, f'{n:,}')} cases of `integer` are so.",
        f"Of the {n} refused for `max_length` with no count,",
        f"the read again at the default gives a value to {SMALL_IN_WORDS.get(k, str(k))},"
        f" {again_ids(again)},"
        if again
        else "the read again at the default gives no value,",
        f"the other {n - k} are refused again,",
        f"The {n} refusals of `integer` for `max_length` that hold no count",
    ]
    for sentence in stated:
        times = prose.count(sentence)
        if times != 1:
            faults.append(f"README.md: {sentence!r} is stated {times} times, not once")
    return faults


def integer_write_faults(cases: Path, readme: Path) -> tuple[int, list[str]]:
    """How many accepted cases of an integer format were written a second way, and the faults: a
    ``written`` other than the value's text, and the README's list of the spellings out of bounds
    against the cases whose write of the value read is refused, both ways."""
    count, faults, spelt = 0, [], []
    for path, case in each_case(cases):
        if case["format"] not in INTEGER_READS or "accepted" not in case:
            continue
        count += 1
        value = int(case["accepted"])
        text = ("-" if value < 0 else "") + "".join(reversed(digits_of(abs(value))))
        if case["written"] != text:
            faults.append(f"{path.name}: {case['id']}: written {case['written']!r}, not {text!r}")
        answer = integer_write(case["format"])(case["accepted"], case.get("options", {}))
        if answer[0] != "written":
            spelt.append(case["id"])
    # Of integer's max_length, a count where the text breaks the bound and none where the value's
    # digits written out broke it: the owner's ruling, the README's The length of a text.
    uncounted = []
    for path, case in each_case(cases):
        refused = case.get("refused", {})
        if case["format"] != "integer" or refused.get("constraint") != "max_length":
            continue
        if "input" not in case:
            continue
        count += 1
        if "count" not in refused:
            uncounted.append(case)
        broken = len(case["input"]) > case.get("options", {}).get("max_length", MOST_LENGTH)
        if broken != ("count" in refused):
            which = (
                "no count, where its text breaks" if broken else "a count, where its text is within"
            )
            faults.append(f"{path.name}: {case['id']}: {which} the bound")
    prose = " ".join(readme.read_text(encoding="utf-8").split())
    if SPELT not in prose:
        return count, [*faults, f"README.md: no list after {SPELT!r}"]
    listed = re.findall(r"`([^`]+)`", prose.split(SPELT, 1)[1].split(". A reader", 1)[0])
    faults += [f"README.md: {i} is listed as a spelling out of bounds {listed.count(i)} times"
               for i in sorted(set(listed)) if listed.count(i) > 1]  # fmt: skip
    faults += two_unit_faults(uncounted, prose)
    faults += [f"README.md: {i} is listed as a spelling out of bounds, and is none"
               for i in listed if i not in spelt]  # fmt: skip
    faults += [f"README.md: {i}, a spelling out of bounds, is not listed"
               for i in spelt if i not in listed]  # fmt: skip
    words = COUNTS_IN_WORDS.get(len(spelt), f"{len(spelt):,}")
    if f"{words} accepted cases state a `written`" not in prose:
        faults.append(f"README.md: the spellings out of bounds are not said to be {words}")
    return count, faults


# The writes of the other formats that write a read's value, worked out a second way: each accepted
# case's written is the checker's own spelling of the value read, and the write of that value under
# the case's options is refused exactly for the cases the README lists after OTHER_SPELT; each of
# those refused for the step has a case that reads its written text under its options, refused for
# the step.
OTHER_SPELT = "the spellings out of bounds of the other formats that write:"
OTHER_WRITES = {
    "binary64": float_write("binary64"),
    "binary32": float_write("binary32"),
    "decimal": decimal_write,
    "complex": complex_write,
}
# The options a write of a value is judged by, which a spelling leaves out.
JUDGING = ("min_length", "max_length", *write_cases.DIGIT_BOUNDS, *write_cases.BOUNDS)


def complex_read(accepted: dict, options: dict) -> dict:
    """The complex number a read's form holds, each part read by this checker's own read of a
    decimal under the case's options, those that judge left out and the length the part's own, its
    sign applied, and a part not written zero."""
    kept = {k: v for k, v in options.items() if k not in JUDGING}
    parts = {}
    for part in ("real", "imaginary"):
        held = {"exponent": "0", "unscaled": "0"}
        if part in accepted:
            text = accepted[part]
            held = dict(decimal_answer(text, {**kept, "max_length": len(text)})["accepted"])
            if accepted.get(f"{part}_sign") == "-":
                held["unscaled"] = str(-int(held["unscaled"]))
        parts[part] = held
    return parts


def other_write_faults(cases: Path, readme: Path) -> tuple[int, list[str]]:
    """How many accepted cases of a float, a decimal or a complex were written a second way, and the
    faults: a ``written`` other than the checker's own spelling, the README's list after
    OTHER_SPELT against the cases whose write of the value read is refused, both ways, and a step
    so refused with no case of its text refused for it."""
    count, faults, spelt, stepped, reads, kinds = 0, [], [], [], {}, {}
    for path, case in each_case(cases):
        fmt, options = case["format"], case.get("options", {})
        if "input" in case and case.get("refused") == {"constraint": "multiple_of"}:
            reads[(fmt, case["input"], json.dumps(options, sort_keys=True))] = case["id"]
        if fmt not in OTHER_WRITES or "accepted" not in case:
            continue
        count += 1
        value = case["accepted"]
        if fmt == "complex":
            value = complex_read(value, options)
        # The spelling alone: no bound judges it, and no length, not even the default.
        spelling = {**{k: v for k, v in options.items() if k not in JUDGING}, "max_length": 10**9}
        if fmt in CODES:
            spelling["allow_special_values"] = True
        text = OTHER_WRITES[fmt](value, spelling)
        if text != ("written", case.get("written")):
            faults.append(f"{path.name}: {case['id']}: written {case.get('written')!r}, the"
                          f" checker's spelling {text}")  # fmt: skip
        answer = OTHER_WRITES[fmt](value, options)
        if answer[0] != "written":
            spelt.append(case["id"])
            kinds[case["id"]] = (
                "step"
                if answer[1] == "multiple_of"
                else "length"
                if answer[1] in LENGTHS
                else "run"
            )
            if answer[:2] == ("constraint", "multiple_of"):
                stepped.append(
                    (case["id"], fmt, case["written"], json.dumps(options, sort_keys=True))
                )
    for i, fmt, written, options in stepped:
        if (fmt, written, options) not in reads:
            faults.append(f"{i}: its write refused for the step, and no case reads {written!r}"
                          " refused for it")  # fmt: skip
    prose = " ".join(readme.read_text(encoding="utf-8").split())
    if OTHER_SPELT not in prose:
        return count, [*faults, f"README.md: no list after {OTHER_SPELT!r}"]
    listed = re.findall(r"`([^`]+)`", prose.split(OTHER_SPELT, 1)[1].split(". A reader", 1)[0])
    faults += [f"README.md: {i} is listed after {OTHER_SPELT!r} {listed.count(i)} times"
               for i in sorted(set(listed)) if listed.count(i) > 1]  # fmt: skip
    faults += [f"README.md: {i} is listed as a spelling out of bounds, and is none"
               for i in listed if i not in spelt]  # fmt: skip
    faults += [f"README.md: {i}, a spelling out of bounds, is not listed"
               for i in spelt if i not in listed]  # fmt: skip
    words = f"{len(spelt):,} accepted cases of the other formats that write state a `written`"
    if words not in prose:
        faults.append(
            f"README.md: the other spellings out of bounds are not said to be {len(spelt)}"
        )
    faults += other_figure_faults(cases, prose, kinds, stepped, reads)
    return count, faults


def in_words(n: int) -> str:
    """A count below a hundred in words, as the README writes one: ``forty-two``."""
    ones = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
    ones += ("ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen")
    ones += ("eighteen", "nineteen")
    tens = ("twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
    if n < 20:
        return ones[n]
    return tens[n // 10 - 2] + ("" if n % 10 == 0 else "-" + ones[n % 10])


def short_ids(ids: list[str]) -> str:
    """Ids by their last part alone, the last after ``and``: ```.85`, `.87` and `.93```."""
    shown = [f"`.{i.rsplit('.', 1)[1]}`" for i in ids]
    return shown[0] if len(shown) == 1 else ", ".join(shown[:-1]) + f" and {shown[-1]}"


def twice_rounded(text: str) -> float | None:
    """The binary32 nearest the binary64 nearest a text's exact value; None past the binary32s."""
    try:
        return struct.unpack(">f", struct.pack(">f", float(Fraction(text))))[0]
    except (OverflowError, ValueError, ZeroDivisionError):
        return None


def other_figure_faults(cases: Path, prose: str, kinds: dict, stepped: list, reads: dict) -> list:
    """The README's figures and ids of the other formats' writes, each stated once, against the
    cases: the spellings out of bounds by kind; the step's four and their partners; the two lengths
    refuse_exponent gives; the counts of reads and of writes; and the cases of a binary32 whose
    verdict a port that rounds twice turns, by its rounding of the text and of each bound."""
    n = {k: sum(1 for v in kinds.values() if v == k) for k in ("length", "run", "step")}
    step_ids = [i for i, *_ in stepped]
    partners = [reads.get((fmt, written, options)) for _, fmt, written, options in stepped]
    held = [i for i, p in zip(step_ids, partners, strict=True) if p and ".step-written." not in p]
    new = [(i, p) for i, p in zip(step_ids, partners, strict=True) if p and ".step-written." in p]
    stated = [
        f"{in_words(n['length']).capitalize()} are of a length, {in_words(n['run'])} of a run of"
        f" digits, refused `CHARACTER`, and {in_words(n['step'])} of the step (above).",
        f"{in_words(n['run'])} accepted cases of theirs are spellings out of bounds of a run"
        " (Writing).",
        f"{in_words(len(step_ids)).capitalize()} accepted cases are so, {again_ids(step_ids)}:",
    ]
    for i, p in zip(step_ids, partners, strict=True):
        if p in [q for _, q in new]:
            continue
        case = next(c for _, c in each_case(cases) if c["id"] == i)
        step = case["options"]["multiple_of"]
        stated.append(f"of {short_ids([i])}, `{case['input']}` written `{case['written']}` under a"
                      f" step of {step}, it is `{p}`, which the group held already,")  # fmt: skip
    if new:
        firsts = [p for _, p in new]
        stated.append(f"and of {short_ids([i for i, _ in new])}, `{firsts[0]}` to"
                      f" `.{firsts[-1].rsplit('.', 1)[1]}`.")  # fmt: skip
    if len(held) + len(new) != len(step_ids):
        stated.append("a partner of every case refused for the step")
    # The lengths refuse_exponent gives: the least binary64 and the decimal 1 and -6176, plain.
    least = len(float_layout(False, *float_digits("binary64", 5e-324), True))
    tiny = len(decimal_text_of(1, LEAST_EXPONENT, True))
    stated += [f"the least binary64 a text of {least:,} code points,",
               f"1 and -6176 a text of {tiny:,} code points,"]  # fmt: skip
    # The counts of a refusal for a length, of reads and of writes.
    counted = [c for _, c in each_case(cases) if "count" in c.get("refused", {})]
    reads_n = sum(1 for c in counted if "value" not in c)
    stated.append(f"{reads_n:,} reads and {len(counted) - reads_n:,} writes.")
    faults = []
    for sentence in stated:
        times = prose.count(sentence)
        if times != 1:
            faults.append(f"README.md: {sentence!r} is stated {times} times, not once")
    # The binary32 cases a port that rounds twice reads otherwise, under bounds alone.
    turned = []
    for _, case in each_case(cases):
        options = case.get("options", {})
        if not case["id"].startswith("at-a-bound.binary32.rounded.") or "input" not in case:
            continue
        if not options or set(options) - {"min", "exclusive_min", "max", "exclusive_max"}:
            continue
        text = twice_rounded(case["input"])
        bounds = {k: twice_rounded(v) for k, v in options.items()}
        if text is None or None in bounds.values():
            continue
        broken = next((k for k, b in bounds.items() if not {"min": text >= b,
                       "exclusive_min": text > b, "max": text <= b,
                       "exclusive_max": text < b}[k]), None)  # fmt: skip
        if (broken is None) != ("accepted" in case):
            turned.append(case["id"])
    section = prose.split("## Allowed differences", 1)[-1].split("## ", 1)[0]
    named = set(re.findall(r"`(at-a-bound\.binary32\.rounded\.\d+)`", section))
    if set(turned) != named:
        faults.append(f"README.md: Allowed differences names {sorted(named)} of a binary32 rounded"
                      f" twice, where the cases turned are {sorted(turned)}")  # fmt: skip
    return faults


# The special binary64 values a write states, worked out a second way: the spelling of each value's
# bits, read by struct, and the text read back by the reading above under allow_special_values
# alone. A finite binary64 is written in the port's own spelling, which no case states.
SPELLINGS = {"nan": ".nan", "inf": ".inf", "-inf": "-.inf"}


def binary64_text_fault(case: dict) -> str | None:
    """What is wrong with a case of ``binary64-text``: a finite value, a text other than the
    spelling of the value's special value, or one the grammar with ``allow_special_values`` alone
    does not read back as a special value."""
    value = struct.unpack(">d", bytes.fromhex(case["value"]))[0]
    if math.isfinite(value):
        return "a finite binary64 written, which no case states"
    text = case["written"]
    if text != SPELLINGS[str(value)]:
        return f"written {text!r}, not {SPELLINGS[str(value)]!r}"
    if recognized(text, {"allow_special_values": True})[0] != "special":
        return f"{text!r} not read back with allow_special_values alone"
    return None


def binary64_text_faults(cases: Path) -> tuple[int, list[str]]:
    """How many writes of ``binary64-text`` were worked out, and the faults found in them."""
    count, faults = 0, []
    for path, case in each_case(cases):
        if case["format"] == "binary64-text":
            count += 1
            fault = binary64_text_fault(case)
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
    faults: list[str] = []
    if not args.cases:
        faults = choice_faults(cases / "README.md")
        print(*faults, sep="\n")
    # The workings run before the shared checker, over each file that parses, so that one run names
    # every fault of a copy and the shared checker's last line counts them with its own.
    count, float_found = guarded(float_faults, cases)
    print(*float_found, f"{count:,} reads of a float worked out: {len(float_found)} faults",
          sep="\n")  # fmt: skip
    sized, size_found = guarded(size_faults, cases, cases / "README.md")
    print(*size_found[:200], f"{sized:,} cases of a size or of uint64 worked out:"
          f" {len(size_found)} faults", sep="\n")  # fmt: skip
    held, held_found = guarded(held_faults, cases)
    print(*held_found[:200], f"{held:,} reads of a production that holds no special value worked"
          f" out: {len(held_found)} faults", sep="\n")  # fmt: skip
    texts, text_found = guarded(binary64_text_faults, cases)
    print(*text_found, f"{texts:,} writes of binary64-text worked out: {len(text_found)} faults",
          sep="\n")  # fmt: skip
    integers, integer_found = guarded(integer_write_faults, cases, cases / "README.md")
    print(*integer_found[:200], f"{integers:,} writes of an integer read worked out:"
          f" {len(integer_found)} faults", sep="\n")  # fmt: skip
    others, other_found = guarded(other_write_faults, cases, cases / "README.md")
    print(*other_found[:200], f"{others:,} writes of a float, a decimal or a complex read worked"
          f" out: {len(other_found)} faults", sep="\n")  # fmt: skip
    found = (
        faults + float_found + size_found + held_found + text_found + integer_found + other_found
    )
    shared = 0
    try:
        lc.main_check(SPEC, cases, None if args.cases else write_cases.families, found)
    except SystemExit as end:
        shared = 1 if end.code else 0
    sys.exit(1 if shared or found else 0)


def guarded(working, *args) -> tuple[int, list[str]]:
    """A working's count and faults; a working that stops on a case it cannot take apart, which a
    fault the shared checker names may leave, is a fault itself, and the next working runs."""
    try:
        return working(*args)
    except Exception as e:  # each working's guard: its stop is reported, and the others go on
        return 0, [f"{working.__name__} stopped: {type(e).__name__}: {e}"]


if __name__ == "__main__":
    main()
