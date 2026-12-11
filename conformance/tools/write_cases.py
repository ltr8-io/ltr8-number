"""Writes the suite's families into ``../cases/`` and its disputed cases into ``../disputed/``.

usage: write_cases.py [--check]

Every answer is computed here from the grammar ``../cases/README.md`` states, written as Python
regular expressions built from its ABNF, and from Python's own exact arithmetic, never from a port:

- A text's verdict is whether the production's expression matches it whole. Under the grammar with
  every switch off, it is also held to an expression written straight from RFC 8259 section 6, and
  a disagreement stops the writer.
- A refusal's index is the end of the text's longest prefix that some text of the production
  begins with, found with the production's prefix closure; the reason is ``END`` where that is the
  whole text and ``CHARACTER`` otherwise.
- A value is ``int``'s, ``fractions.Fraction``'s and ``float``'s (which rounds to nearest, ties to
  even, as IEEE 754 does). Every hexadecimal float the grammar reads, ``float.fromhex`` must read.

A case on which a port answers otherwise is not changed to fit it: it is listed in ``DISPUTED`` and
written to ``../disputed/`` with the port's answer and the clause.

``--check`` writes nothing, and exits 1 if a file differs from what this script would write.
"""

from __future__ import annotations

import itertools
import math
import random
import re
import struct
import sys
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ltr8cases as lc  # noqa: E402

INT_MIN, INT_MAX = -(2**31), 2**31 - 1
LONG_MIN, LONG_MAX = -(2**63), 2**63 - 1
SWITCHES = (
    "allow_plus_sign",
    "allow_leading_point",
    "allow_separators",
    "allow_radix_prefixes",
    "allow_special_values",
)
BOUNDS = ("min", "exclusive_min", "max", "exclusive_max", "multiple_of")
TARGETS = ("long", "double", "big-integer", "big-decimal")

# Cases on which a port answers otherwise than the suite: id -> what it answers, and the clause.
DISPUTED: dict[str, str] = {}


# The grammar, as regular expressions with their prefix closures.


@dataclass(frozen=True)
class R:
    """An expression and its prefix closure: the language of every prefix of its texts."""

    full: str
    pre: str


def lit(s: str) -> R:
    return R(re.escape(s), "(?:" + "|".join(re.escape(s[:i]) for i in range(len(s) + 1)) + ")")


def cls(c: str) -> R:
    return R(c, "(?:|" + c + ")")


def seq(*xs: R) -> R:
    pres = ["".join(x.full for x in xs[:i]) + xs[i].pre for i in range(len(xs))]
    return R("(?:" + "".join(x.full for x in xs) + ")", "(?:" + "|".join(pres) + ")")


def alt(*xs: R) -> R:
    return R("(?:" + "|".join(x.full for x in xs) + ")", "(?:" + "|".join(x.pre for x in xs) + ")")


def star(x: R) -> R:
    return R("(?:" + x.full + ")*", "(?:" + x.full + ")*" + x.pre)


def opt(x: R) -> R:
    return R("(?:" + x.full + ")?", x.pre)


DIGIT, HEXDIG, ODIGIT, BDIGIT = cls("[0-9]"), cls("[0-9A-Fa-f]"), cls("[0-7]"), cls("[01]")
SIGN = cls("[+-]")


class Grammar:
    """The README's ABNF under one setting of the five switches, each production compiled whole
    and as its prefix closure."""

    def __init__(self, switches: frozenset[str]):
        self.switches = switches
        on = switches.__contains__
        sep = opt(lit("_")) if on("allow_separators") else None

        def run(d: R) -> R:
            return seq(d, star(seq(sep, d) if sep else d))

        digits = run(DIGIT)
        nonzero = seq(cls("[1-9]"), star(seq(sep, DIGIT) if sep else DIGIT))
        natural = alt(lit("0"), nonzero)
        lead = SIGN if on("allow_plus_sign") else lit("-")
        lead = opt(lead)
        exponent = seq(cls("[eE]"), opt(SIGN), digits)
        decimal = [seq(natural, lit("."), digits, opt(exponent))]
        if on("allow_leading_point"):
            decimal.append(seq(lit("."), digits, opt(exponent)))
        decimal.append(seq(natural, exponent))
        number = []
        if on("allow_special_values"):
            number.append(alt(seq(lead, alt(lit(".inf"), lit(".infinity"))), lit(".nan")))
        if on("allow_radix_prefixes"):
            number.append(seq(lead, alt(seq(lit("0x"), run(HEXDIG)), seq(lit("0o"), run(ODIGIT)),
                                        seq(lit("0b"), run(BDIGIT)))))  # fmt: skip
        number += [seq(lead, alt(*decimal)), seq(lead, natural)]
        hexd = run(HEXDIG)
        hexp = seq(cls("[pP]"), opt(SIGN), digits)
        hexfloat = alt(seq(lead, lit("0x"), hexd, opt(seq(lit("."), hexd)), hexp),
                       seq(lead, lit("0x"), lit("."), hexd, hexp))  # fmt: skip
        magnitude = [seq(natural, opt(seq(lit("."), digits)), opt(exponent))]
        if on("allow_leading_point"):
            magnitude.append(seq(lit("."), digits, opt(exponent)))
        mag = alt(*magnitude)
        complex_ = alt(seq(lead, mag, SIGN, mag, cls("[ij]")), seq(lead, mag, cls("[ij]")))
        rational = seq(lead, natural, lit("/"), nonzero)
        self.rules = {
            name: (re.compile(r.full), re.compile(r.pre))
            for name, r in [("number", alt(*number)), ("rational", rational),
                            ("complex", complex_), ("hex-float", hexfloat)]
        }  # fmt: skip

    def matches(self, rule: str, text: str) -> bool:
        return self.rules[rule][0].fullmatch(text) is not None

    def viable(self, rule: str, text: str) -> int:
        """The length of the longest prefix of ``text`` that some text of ``rule`` begins with."""
        pre = self.rules[rule][1]
        k = 0
        while k < len(text) and pre.fullmatch(text, 0, k + 1):
            k += 1
        return k

    def judge(self, rule: str, text: str):
        """``None`` where ``rule`` reads ``text`` whole, otherwise the refusal."""
        if self.matches(rule, text):
            return None
        k = self.viable(rule, text)
        return {"reason": "END" if k == len(text) else "CHARACTER", "index": k}


GRAMMARS: dict[frozenset, Grammar] = {}


def grammar(options: dict | None) -> Grammar:
    key = frozenset(k for k in SWITCHES if (options or {}).get(k))
    if key not in GRAMMARS:
        GRAMMARS[key] = Grammar(key)
    return GRAMMARS[key]


JSON = {}
ALL_ON = dict.fromkeys(SWITCHES, True)
EACH = [JSON] + [{s: True} for s in SWITCHES] + [ALL_ON]

# RFC 8259 section 6's number, written from its ABNF and nothing else, for the verdict under JSON.
RFC_8259 = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


# Values.


def sign_of(text: str) -> tuple[str | None, str]:
    return (text[0], text[1:]) if text[:1] in ("+", "-") else (None, text)


def radix_of(rest: str, g: Grammar) -> int:
    if "allow_radix_prefixes" in g.switches and rest[:2] in ("0x", "0o", "0b"):
        return {"0x": 16, "0o": 8, "0b": 2}[rest[:2]]
    return 10


def float_parts(rest: str) -> tuple[str | None, str | None, str | None, str | None]:
    """The integer part, the fraction, the exponent's sign and digits, of an unsigned decimal."""
    m = re.fullmatch(r"([0-9_]*)(?:\.([0-9_]+))?(?:[eE]([+-]?)([0-9_]+))?", rest)
    integer, fraction, esign, edigits = m.groups()
    return integer or None, fraction, esign or None, edigits


def decimal_value(text: str) -> tuple[int, int]:
    """The unscaled value and scale of a decimal text, as a decimal of its digits as written."""
    sign, rest = sign_of(text)
    integer, fraction, esign, edigits = float_parts(rest.replace("_", ""))
    digits = (integer or "") + (fraction or "")
    unscaled = int(digits) * (-1 if sign == "-" else 1)
    exponent = int(edigits) * (-1 if esign == "-" else 1) if edigits else 0
    return unscaled, len(fraction or "") - exponent


def number_form(g: Grammar, text: str) -> dict:
    sign, rest = sign_of(text)
    form: dict = {}
    if sign:
        form["sign"] = sign
    if rest[0] == "." and not rest[1].isdigit():
        form["kind"] = "special-value"
        form["special"] = "nan" if rest == ".nan" else "infinity"
        return form
    radix = radix_of(rest, g)
    if radix != 10:
        form.update(kind="based-integer", radix=radix, digits=rest[2:])
        value = int(rest[2:].replace("_", ""), radix)
        form["value"] = str(-value if sign == "-" else value)
        return form
    if not any(c in rest for c in ".eE"):
        form.update(kind="integer", digits=rest)
        value = int(rest.replace("_", ""))
        form["value"] = str(-value if sign == "-" else value)
        return form
    integer, fraction, esign, edigits = float_parts(rest)
    form["kind"] = "float"
    if integer is not None:
        form["integer"] = integer
    if fraction is not None:
        form["fraction"] = fraction
    if edigits is not None:
        form["exponent"] = edigits
        if esign:
            form["exponent_sign"] = esign
    unscaled, scale = decimal_value(text)
    form["unscaled"], form["scale"] = str(unscaled), scale
    return form


def rational_form(text: str) -> dict:
    sign, rest = sign_of(text)
    numerator, denominator = rest.split("/")
    form = {"numerator": numerator, "denominator": denominator}
    if sign:
        form["sign"] = sign
    return form


def complex_form(g: Grammar, text: str) -> dict:
    sign, rest = sign_of(text)
    body = rest[:-1]
    # The middle sign is the first + or - not directly after an exponent's e.
    middle = next(
        (i for i in range(1, len(body)) if body[i] in "+-" and body[i - 1] not in "eE"), None
    )
    if middle is None:
        form = {"imaginary": body}
        if sign:
            form["imaginary_sign"] = sign
        return form
    form = {"real": body[:middle], "imaginary_sign": body[middle], "imaginary": body[middle + 1 :]}
    if sign:
        form["real_sign"] = sign
    return form


def bits(x: float) -> str:
    return struct.pack(">d", x).hex()


def python_reads_hex(text: str) -> bool:
    """Whether ``float.fromhex``, which reads C99's form and more, reads ``text`` without its
    separators: every text the grammar accepts, it must."""
    try:
        float.fromhex(text.replace("_", ""))
    except OverflowError:
        return True
    except ValueError:
        return False
    return True


def exact(text: str, g: Grammar) -> Fraction:
    sign, rest = sign_of(text)
    radix = radix_of(rest, g)
    if radix != 10:
        value = int(rest[2:].replace("_", ""), radix)
        return Fraction(-value if sign == "-" else value)
    unscaled, scale = decimal_value(text)
    return (
        Fraction(unscaled) / Fraction(10) ** scale
        if scale >= 0
        else Fraction(unscaled * 10**-scale)
    )


def marker(text: str) -> int:
    return next(i for i, c in enumerate(text) if c in ".eE")


def is_decimal(text: str, g: Grammar) -> bool:
    _, rest = sign_of(text)
    return radix_of(rest, g) == 10 and any(c in rest for c in ".eE")


def constraint(options: dict, value_of) -> str | None:
    """The first bound or step the value ``value_of()`` answers breaks: an exact ``Fraction``, or a
    float that is NaN or an infinity. The value is not made where no bound or step is set."""
    if not any(b in options for b in BOUNDS):
        return None
    value = value_of()
    special = isinstance(value, float)
    lo = next((b for b in ("min", "exclusive_min") if b in options), None)
    hi = next((b for b in ("max", "exclusive_max") if b in options), None)

    def below(bound: str) -> bool:
        if special:
            return math.isnan(value) or value < 0
        limit = Fraction(Decimal(options[bound]))
        return value < limit if bound == "min" else value <= limit

    def above(bound: str) -> bool:
        if special:
            return math.isnan(value) or value > 0
        limit = Fraction(Decimal(options[bound]))
        return value > limit if bound == "max" else value >= limit

    if lo and below(lo):
        return lo
    if hi and above(hi):
        return hi
    if "multiple_of" in options and (
        special or (value / Fraction(Decimal(options["multiple_of"]))).denominator != 1
    ):
        return "multiple_of"
    return None


def builds(options: dict) -> bool:
    if "min" in options and "exclusive_min" in options:
        return False
    if "max" in options and "exclusive_max" in options:
        return False
    step = Fraction(Decimal(options["multiple_of"])) if "multiple_of" in options else None
    if step is not None and step <= 0:
        return False
    lo = next((b for b in ("min", "exclusive_min") if b in options), None)
    hi = next((b for b in ("max", "exclusive_max") if b in options), None)
    if lo and hi:
        low, high = Fraction(Decimal(options[lo])), Fraction(Decimal(options[hi]))
        if low > high or (low == high and (lo == "exclusive_min" or hi == "exclusive_max")):
            return False
        if step is not None:
            first = (low // step) + 1 if lo == "exclusive_min" else -((-low) // step)
            last = -((-high) // step) - 1 if hi == "exclusive_max" else high // step
            if first > last:
                return False
    return True


def stripped(unscaled: int, scale: int) -> tuple[int, int]:
    while unscaled and unscaled % 10 == 0:
        unscaled //= 10
        scale -= 1
    return unscaled, scale


def read(target: str, options: dict, text: str):
    """The answer of a typed read: ``("refused", refusal)`` or ``("accepted", value)``."""
    g = grammar(options)
    refused = g.judge("number", text)
    if refused:
        return "refused", refused
    sign, rest = sign_of(text)
    negative = sign == "-"
    if rest[0] == "." and not rest[1].isdigit():
        if target != "double":
            return "refused", {"reason": "SPECIAL_VALUE", "index": 0}
        value = float("nan") if rest == ".nan" else float("-inf") if negative else float("inf")
        broken = constraint(options, lambda: value)
        return ("refused", {"constraint": broken}) if broken else ("accepted", bits(value))
    radix = radix_of(rest, g)
    if target == "double":
        if radix != 10:
            try:
                magnitude = float(int(rest[2:].replace("_", ""), radix))
            except OverflowError:
                return "refused", {"reason": "RANGE", "index": 0}
            value = -magnitude if negative else magnitude
        else:
            value = float(text.replace("_", ""))
        if value in (float("inf"), float("-inf")):
            return "refused", {"reason": "RANGE", "index": 0}
        broken = constraint(options, lambda: exact(text, g))
        return ("refused", {"constraint": broken}) if broken else ("accepted", bits(value))
    if target == "big-decimal":
        if radix != 10 or not is_decimal(text, g):
            unscaled, scale = int(exact(text, g)), 0
        else:
            unscaled, scale = decimal_value(text)
            if not INT_MIN <= scale <= INT_MAX:
                return "refused", {"reason": "RANGE", "index": 0}
        broken = constraint(options, lambda: exact(text, g))
        if broken:
            return "refused", {"constraint": broken}
        return "accepted", {"scale": scale, "unscaled": str(unscaled)}
    # long and big-integer
    if is_decimal(text, g):
        if not options.get("allow_integral_decimals"):
            return "refused", {"reason": "DECIMAL", "index": marker(text)}
        unscaled, scale = stripped(*decimal_value(text))
        if unscaled and scale > 0:
            return "refused", {"reason": "DECIMAL", "index": marker(text)}
        if unscaled == 0:
            value = 0
        elif target == "long":
            if len(str(abs(unscaled))) - scale > 19:
                return "refused", {"reason": "RANGE", "index": 0}
            value = unscaled * 10**-scale
        else:
            if -scale > INT_MAX:
                broken = constraint_far(options, unscaled, scale)
                if broken:
                    return "refused", {"constraint": broken}
                return "refused", {"reason": "RANGE", "index": 0}
            value = unscaled * 10**-scale
    else:
        value = int(exact(text, g))
    if target == "long" and not LONG_MIN <= value <= LONG_MAX:
        return "refused", {"reason": "RANGE", "index": 0}
    broken = constraint(options, lambda: Fraction(value))
    return ("refused", {"constraint": broken}) if broken else ("accepted", str(value))


def constraint_far(options: dict, unscaled: int, scale: int) -> str | None:
    """The bound a value of more digits than can be written out breaks: it is past every bound on
    its side, and no step is judged where a bound breaks first."""
    big = Fraction(10) ** 40 * (1 if unscaled > 0 else -1)
    if any(abs(Fraction(Decimal(options[b]))) >= 10**39 for b in BOUNDS if b in options):
        raise ValueError("a bound too near the value stood in for")
    lo = next((b for b in ("min", "exclusive_min") if b in options), None)
    hi = next((b for b in ("max", "exclusive_max") if b in options), None)
    if lo and big < 0:
        return lo
    if hi and big > 0:
        return hi
    return None


# The cases.


class Writer:
    def __init__(self):
        self.families: list[lc.Family] = []
        self.disputed: dict[str, list[dict]] = {}
        self.counters: dict[str, int] = {}

    def family(self, name: str, about: str) -> list[dict]:
        cases: list[dict] = []
        self.families.append(lc.Family(name, about, cases))
        return cases

    def next_id(self, family: str, group: str) -> str:
        key = f"{family}.{group}"
        self.counters[key] = self.counters.get(key, 0) + 1
        return f"{key}.{self.counters[key]}"

    def add(self, cases: list[dict], family: str, case: dict) -> None:
        if case["id"] in DISPUTED:
            case["dispute"] = DISPUTED[case["id"]]
            self.disputed.setdefault(family, []).append(case)
        else:
            cases.append(case)

    def case(self, cases, family, group, fmt, text, options=None) -> dict:
        options = {k: v for k, v in (options or {}).items() if v is not False}
        case = {"id": self.next_id(family, group), "format": fmt}
        if options:
            case["options"] = options
        case["input"] = text
        g = grammar(options)
        if fmt in TARGETS:
            verdict, answer = read(fmt, options, text)
            case[verdict] = answer
        elif fmt == "scan":
            refused = g.judge("number", text)
            k = g.viable("number", text)
            if g.matches("number", text[:k]):
                case["accepted"] = {"end": k}
            else:
                case["refused"] = {"reason": "END" if k == len(text) else "CHARACTER", "index": k}
        else:
            refused = g.judge(fmt, text)
            if refused and fmt == "hex-float":
                case["refused"] = {"reason": "SYNTAX"}
            elif refused:
                case["refused"] = refused
            elif fmt == "number":
                case["accepted"] = number_form(g, text)
            elif fmt == "rational":
                case["accepted"] = rational_form(text)
            elif fmt == "complex":
                case["accepted"] = complex_form(g, text)
            else:
                case["accepted"] = True
                if not python_reads_hex(text):
                    raise SystemExit(
                        f"{text!r}: a hexadecimal float Python's float.fromhex refuses"
                    )
            if (
                fmt == "number"
                and not options
                and (refused is None) != (RFC_8259.fullmatch(text) is not None)
            ):
                raise SystemExit(f"{text!r}: the grammar and RFC 8259's expression disagree")
        self.add(cases, family, case)
        return case


def families() -> tuple[list[lc.Family], list[lc.Family]]:
    w = Writer()
    rfc_8259(w)
    short_texts(w)
    refusals(w)
    exact_values(w)
    scans(w)
    choice_switches(w)
    choice_special_values(w)
    choice_rational(w)
    choice_complex(w)
    choice_hex_float(w)
    choice_reads(w)
    choice_constraints(w)
    choice_float_token(w)
    module_tables(w)
    sampled(w)
    disputed = [lc.Family(name, f"The cases of {name} on which a port and the suite differ.", cases)
                for name, cases in w.disputed.items()]  # fmt: skip
    return w.families, disputed


RFC_ACCEPTED = ["-0", "0", "1.5e+10", "1E5", "123", "-1.0", "0.0e0", "1e-5", "-0.5E-07", "10",
                # RFC 8259 section 13's examples
                "800", "600", "100", "125", "38865", "234", "2342", "3", "37.7668", "-122.3959",
                "37.371991", "-122.026020", "94107", "95014", "116", "943", "1.7976931348623157e308",
                "-9007199254740991", "9007199254740991", "1E400", "3.141592653589793238462643383279",
                "0.1", "1e1", "1E-1", "-0e-0", "0E+0", "123456789012345678901234567890"]  # fmt: skip
RFC_REFUSED = ["+1", ".5", "5.", "01", "-01", "00", "1_000", "0x1F", "0o7", "0b1", ".nan", ".inf",
               "-.inf", "-", "1e", "1e+", "", "-.5", "1.e5", "--1", "1ee5", "Infinity", "NaN", " 1",
               "1 ", "1.5.5", "-a", "1e5.5", "0.", "-0.", ".e1", "e1", "1e-", "1E+-1", "0x", "\u0661",
               "1\u00a0", "1,5", "1.5e+1.0", "\t1", "1\n", "0-1", "1-", "1+1", "1d", "1f", "1.0f"]  # fmt: skip


def rfc_8259(w: Writer) -> None:
    cases = w.family(
        "rfc-8259",
        "RFC 8259 section 6's number and section 13's examples, and texts"
        " it refuses, read with every switch off.",
    )
    for text in RFC_ACCEPTED + RFC_REFUSED:
        w.case(cases, "rfc-8259", "number", "number", text)


def short_texts(w: Writer) -> None:
    cases = w.family(
        "short-texts",
        "Every text of up to two characters over the characters a"
        " number is made of, read with every switch off and with every switch on.",
    )
    alphabet = "019-+.eE_xon/"
    for n in range(3):
        for chars in itertools.product(alphabet, repeat=n):
            text = "".join(chars)
            w.case(cases, "short-texts", "strict", "number", text)
            w.case(cases, "short-texts", "all-on", "number", text, ALL_ON)


def refusals(w: Writer) -> None:
    cases = w.family(
        "refusals",
        "Numbers cut at each place and broken at each place by a character"
        " no number continues with, refused at the end or at that character.",
    )
    for options, texts in [(JSON, ["-12.5e+3", "0.25", "1E-7", "-0"]),
                           (ALL_ON, ["+1_0.5_5e-1_2", "-0x1_F", "0o17", "-0b10", ".5e3", "-.infinity",
                                     ".nan"])]:  # fmt: skip
        group = "strict" if not options else "all-on"
        for text in texts:
            for cut in range(len(text)):
                w.case(cases, "refusals", f"{group}.cut", "number", text[:cut], options)
            for at in range(len(text) + 1):
                w.case(
                    cases,
                    "refusals",
                    f"{group}.broken",
                    "number",
                    text[:at] + "#" + text[at:],
                    options,
                )


def exact_values(w: Writer) -> None:
    cases = w.family(
        "exact-values",
        "Numbers read to their components and exact value: zeros, a"
        " long's edges and past them, long runs of digits, scales of every sign.",
    )
    texts = ["0", "-0", "0.0", "-0.0", "0e0", "0e-9", "1", "-1", "9223372036854775807",
             "-9223372036854775808", "9223372036854775808", "-9223372036854775809",
             "18446744073709551616", "1" + "0" * 60, "-" + "9" * 80, "0." + "0" * 40 + "1",
             "1.50", "1.500e3", "15e-1", "1e-999999999", "1e999999999", "-2.5E+10", "12345.6789e-2",
             "4.9e-324", "2.2250738585072014e-308", "1.7976931348623157e308", "1e400", "1e-400"]  # fmt: skip
    for text in texts:
        w.case(cases, "exact-values", "strict", "number", text)
    for text in ["0x0", "0xFF", "0xff", "-0xFf", "0x7fff_ffff_ffff_ffff", "-0x8000000000000000",
                 "0x" + "f" * 40, "0o0", "0o755", "-0o17", "0o" + "7" * 30, "0b0", "0b1010",
                 "-0b1", "0b" + "1" * 70, "1_000_000", "+1_2.3_4e-5_6", ".5", "-.25e2", "+0"]:  # fmt: skip
        w.case(cases, "exact-values", "all-on", "number", text, ALL_ON)


def scans(w: Writer) -> None:
    cases = w.family(
        "scans",
        "Where a number opening a text ends, or where the text stops being a"
        " number first, as a tokenizer reads one out of a larger text.",
    )
    texts = ["12,", "-0.5e3]", "1.x", "1e+", "01", "1-2", "0x", "1e5e", "-", "", "1.5.5", "123",
             "1 2", "-0]", "1e", "1E-7}", "0.0.", "5.]", "007", "1__0", "1_0", "+1", ".5", "1/2",
             "3+4i", "1ex", "1e+x", "0.e"]  # fmt: skip
    for text in texts:
        w.case(cases, "scans", "strict", "scan", text)
    for text in ["0x1F,", "0x", "0xg", "1_0_", "1__0", ".inf]", ".infx", ".infi", ".infinity}",
                 ".na", ".nan,", "+.5e", "-0b12", "0o78", ".5.5", "+-1", "0b", "1_", "._5"]:  # fmt: skip
        w.case(cases, "scans", "all-on", "scan", text, ALL_ON)


SWITCH_TEXTS = ["+1", "+0.5", "+1e5", "+.inf", ".5", "-.5", ".5e3", ".", "._5", "1_000", "1__000",
                "1_", "_1", "1._5", "1.5_5", "1e1_0", "1e_1", "0x1F", "0XFF", "0x", "-0x1f", "0o17",
                "0o8", "0b101", "0b2", "0x_1", "0x1_f", "+0x1", ".nan", "-.nan", "+.nan", ".inf",
                "-.inf", ".infinity", "+.infinity", ".infin", "0", "-0", "1.5", "1e5"]  # fmt: skip


def choice_switches(w: Writer) -> None:
    cases = w.family(
        "choice-switches",
        "The texts each of the five switches admits, read with every"
        " switch off, each alone, and all on: grammars wider than RFC 8259 that the"
        " library makes its own.",
    )
    for options in EACH:
        group = next(iter(options), "strict").replace("_", "-") if len(options) < 2 else "all-on"
        for text in SWITCH_TEXTS:
            w.case(cases, "choice-switches", group, "number", text, options)


def choice_special_values(w: Writer) -> None:
    cases = w.family(
        "choice-special-values",
        "The special values spelled as YAML 1.2.2's core schema"
        " spells them and otherwise, lower case only, .infinity read, .nan never signed.",
    )
    for text in [".nan", ".NaN", ".NAN", ".inf", ".Inf", ".INF", ".infinity", ".Infinity", "+.inf",
                 "-.inf", "+.infinity", "-.infinity", "-.nan", "+.nan", "nan", "inf", "NaN",
                 "Infinity", ".na", ".in", ".infinit", ".infinityy", ".nann", "..inf", ". inf",
                 ".i", ".n", ".", "-."]:  # fmt: skip
        w.case(cases, "choice-special-values", "on", "number", text, {"allow_special_values": True})


def choice_rational(w: Writer) -> None:
    cases = w.family(
        "choice-rational",
        "The library's own rational form, a numerator over a"
        " denominator with no leading zero, with every switch off and every one on.",
    )
    texts = ["1/2", "-2/3", "0/5", "2/4", "1/0", "1/05", "01/2", "1/-3", "-1/2", "+1/2", "1/", "/2",
             "1", "1//2", "1/1_000", "1_0/3", "1/2/3", "1.5/2", "1/2.5", "1e2/3", " 1/2", "1 /2",
             "123456789012345678901234567890/987654321098765432109876543210", "0/1", "-0/1"]  # fmt: skip
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in texts:
            w.case(cases, "choice-rational", group, "rational", text, options)


def choice_complex(w: Writer) -> None:
    cases = w.family(
        "choice-complex",
        "The library's own complex form, a real and an imaginary"
        " magnitude or an imaginary alone, with every switch off and every one on.",
    )
    texts = ["3+4i", "3-4j", "4i", "-2.5j", "-3.5-2e1j", "0.5-0.25i", "0.5i", "0e3j", "3 4i", "3,4i",
             "3+4", "3+i", "i", "+4i", "-.5-.5j", ".5i", "1e+5i", "1e+5+1e-5i", "1_0+2i", "3+4_0i",
             "3+.5i", "1.5-2e1j", "00i", "3+04i", "3++4i", "3+4ii", "3+4k", "1e5", "3-", "-",
             "1.e1i", "3e+4-5E-6j"]  # fmt: skip
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in texts:
            w.case(cases, "choice-complex", group, "complex", text, options)


def choice_hex_float(w: Writer) -> None:
    cases = w.family(
        "choice-hex-float",
        "C99's hexadecimal floating constant as the library narrows"
        " it: 0x lower case, a digit after the point, no suffix, and a sign allowed.",
    )
    texts = ["0x1.8p3", "0x1p0", "0x.8p1", "-0x1p-1074", "0x1p-1075", "0x1.fffffffffffffp1023",
             "0x1p1024", "-0x1p1024", "0x1P+3", "0x1p", "0x1.p0", "0X1p0", "0x1", "0x1.8", "0xp1",
             "0x1p3f", "0x1p3L", "+0x1p3", "0x1_0p3", "0x1p1_0", "0xGp1", "0x1.8p+3", "0x0p0",
             "-0x0p0", "0x1.0000000000000000001p0", "1p3", "0x", "0x.p1", "0x1.8e3", "0x1.8p-3"]  # fmt: skip
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in texts:
            w.case(cases, "choice-hex-float", group, "hex-float", text, options)


READ_TEXTS = ["0", "-0", "1", "-1", "42", "9223372036854775807", "-9223372036854775808",
              "9223372036854775808", "-9223372036854775809", "1" + "0" * 30, "1.0", "1.5", "-.5",
              "1e3", "1E3", "100e-2", "1e-1", "1.000_000_1e7", "-9.223372036854775808e18",
              "9.223372036854775808e18", "1e19", "1e40", "-0.0001e44", "1e99999999999",
              "-0.0e-99999999999", "1e-99999999999", "0e9999999999", "1e2147483648",
              "1e2147483649", "-1e-2147483647", "1e-2147483648", "1.50", "0x7fff_ffff_ffff_ffff",
              "-0x8000000000000000", "0x8000000000000000", "0xFF", "0o17", "-0b101",
              "0xFFFF_FFFF_FFFF_FFFF_FF", "1_000.5", "1e308", "1.7976931348623158e308",
              "1.7976931348623159e308", "1e400", "-1e400", "4.9e-324", "2e-324", "-2e-324",
              "2.4703282292062328e-324", "0." + "0" * 399 + "1", "0.1", "0.3", ".nan", ".inf",
              "-.inf", "+.infinity", "+1", "0x" + "f" * 300, "-0x0", "1.", "", "x", "01"]  # fmt: skip


def choice_reads(w: Writer) -> None:
    cases = w.family(
        "choice-reads",
        "Numbers read to a long, a double, a BigInteger and a"
        " BigDecimal, with and without integral decimals: the library's targets, ranges"
        " and refusals.",
    )
    for target in TARGETS:
        for options, group in [(ALL_ON, "all-on"), ({**ALL_ON, "allow_integral_decimals": True}, "integral"),
                               (JSON, "strict")]:  # fmt: skip
            if group == "integral" and target in ("double", "big-decimal"):
                continue
            for text in READ_TEXTS:
                if (
                    group == "strict"
                    and not RFC_8259.fullmatch(text)
                    and text not in ("", "+1", ".5")
                ):
                    continue
                w.case(cases, "choice-reads", f"{target}.{group}", target, text, options)


CONSTRAINT_OPTIONS = [{"min": "0"}, {"exclusive_min": "0"}, {"max": "10"}, {"exclusive_max": "10"},
                      {"multiple_of": "0.5"},
                      {"exclusive_min": "0.1", "exclusive_max": "0.3", "multiple_of": "0.1"},
                      {"min": "1e20"}, {"min": "5", "multiple_of": "2"}]  # fmt: skip
CONSTRAINT_TEXTS = ["0", "-0.0", "1", "-1", "10", "10.00001", "0.1", "0.2", "0.3",
                    "0.30000000000000004", "1.5", "7.5", "6", "1e-400", "1e21", ".nan", "-.inf",
                    "0x10"]  # fmt: skip


def choice_constraints(w: Writer) -> None:
    cases = w.family(
        "choice-constraints",
        "The bounds and the step judged on the exact value a text"
        " writes, the lower bound first, then the upper, then the step, and options that"
        " build no parser.",
    )
    for target in TARGETS:
        for bounds in CONSTRAINT_OPTIONS:
            options = {**ALL_ON, **bounds}
            if target in ("long", "big-integer"):
                options["allow_integral_decimals"] = True
            for text in CONSTRAINT_TEXTS:
                w.case(cases, "choice-constraints", target, target, text, options)
    for target in TARGETS:
        for bounds in [{"min": "1", "exclusive_min": "0"}, {"max": "1", "exclusive_max": "2"},
                       {"multiple_of": "0"}, {"multiple_of": "-1"}, {"min": "2", "max": "1"},
                       {"min": "1", "exclusive_max": "1"}, {"exclusive_min": "1", "max": "1"},
                       {"min": "0.1", "max": "0.9", "multiple_of": "1"},
                       {"exclusive_min": "0", "exclusive_max": "1", "multiple_of": "1"}]:  # fmt: skip
            assert not builds(bounds)
            cases.append(
                {
                    "id": w.next_id("choice-constraints", f"{target}.refused"),
                    "format": target,
                    "options": bounds,
                    "refused": {"options": True},
                }
            )
        for bounds in [
            {"min": "1", "max": "1"},
            {"min": "0.2", "max": "0.8"},
            {"exclusive_min": "0", "exclusive_max": "2", "multiple_of": "1"},
        ]:
            assert builds(bounds)
            w.case(cases, "choice-constraints", f"{target}.coherent", target, "1", bounds)


def choice_float_token(w: Writer) -> None:
    cases = w.family(
        "choice-float-token",
        "The special doubles written in the grammar's own spelling,"
        " .nan, +.inf and -.inf, which every switch on reads back.",
    )
    for value, text in [(float("nan"), ".nan"), (float("inf"), "+.inf"), (float("-inf"), "-.inf")]:
        cases.append(
            {
                "id": w.next_id("choice-float-token", "special"),
                "format": "float-token",
                "value": bits(value),
                "written": text,
            }
        )
        assert grammar(ALL_ON).matches("number", text)


def module_tables(w: Writer) -> None:
    cases = w.family(
        "module-tables",
        "The texts the Java module's grammar tests state, read with"
        " every switch off and every one on, as number, rational and complex.",
    )
    texts = ["_", "-.inf", "-.nan", "-0.0", "-0x1A", "-2.5j", "-2/3", "-2e-3", "-3.5-2e1j", "-42",
             ".", ".5", ".inf", ".Inf", ".infinity", ".Infinity", ".nan", ".NAN", "", "+.infinity",
             "+.nan", "+0.0", "+42", "0.25", "0.5-0.25i", "0.5", "0.5i", "0", "0/5", "00", "007", "01",
             "02", "0b", "0b1010", "0b2", "0e3", "0e3j", "0o", "0o755", "0o9", "0x.8p1", "0x",
             "0x1.8p3", "0x71C7656EC7ab88b098defB751B7401B5f6d8976F", "0xFF", "0XFF", "0xFf1a", "0xG",
             "1__000", "1_000_000", "1_000", "1.2.3", "1.5", "1", "1/-3", "1/0", "1/05", "1/1_000",
             "10", "100_", "1000", "1010", "1e10", "1E10", "2.5", "2/3", "2025-03-13", "255", "2e1",
             "3 4i", "3,4i", "3+4", "3+4i", "4i", "5.", "6.02e23", "602e21", "A-100", "FF", "GOLD",
             "v1.2.3", "-.5-.5j", "-0x1.8p-3", "-0x1F", "-1.5e-3", "-1/2", "-3-4j", ".5_0", ".5e3",
             ".5i", "+.5", "+.5i", "+.inf", "+0", "+0x1F", "+0x1p3", "+1.5", "+1", "+1/2", "+1e5",
             "+3+4i", "+4i", "0b101", "0o17", "0x1_0p3", "0x1_F", "0x1F", "0x1p+3", "0x1p1_0",
             "0x1p3", "1_0/3", "1_0+2i", "1.0_5", "1.5-2e1j", "1/2", "1E+5", "1e+5i", "1e1_0", "1e5",
             "3+.5i", "3+4_0i"]  # fmt: skip
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in texts:
            w.case(cases, "module-tables", f"{group}.number", "number", text, options)
            if "/" in text:
                w.case(cases, "module-tables", f"{group}.rational", "rational", text, options)
            if text[-1:] in ("i", "j"):
                w.case(cases, "module-tables", f"{group}.complex", "complex", text, options)


FRAGMENTS = ["-", "+", "0", "1", "9", "00", "12", ".", ".5", "e", "E", "e+", "e-", "_", "x", "0x",
             "1F", "o", "b", "p", ".nan", ".inf", ".infinity", "nan", "Infinity", "i", "j", "/", " ",
             "\u0660"]  # fmt: skip


def numeral(rng: random.Random) -> str:
    """A number of every kind of value, after the Java module's ``NumberParserTest.numeral``, its
    runs shortened."""
    text = rng.choice(["-", "+", ""])
    if rng.randrange(6) == 0:
        which = rng.randrange(3)
        text += ["0x", "0o", "0b"][which]
        alphabet = ["0123456789abcdefABCDEF", "01234567", "01"][which]
        return text + digits_of(rng, alphabet, 1 + rng.randrange(70 if which == 2 else 24))
    integer = 0 if rng.randrange(4) == 0 else 1 + rng.randrange(21 if rng.random() < 0.5 else 60)
    if integer:
        text += str(1 + rng.randrange(9)) + digits_of(rng, "0123456789", integer - 1)
    if not integer or rng.randrange(3) == 0:
        text += "." + digits_of(rng, "0123456789", 1 + rng.randrange(25))
    if rng.randrange(3) == 0:
        text += rng.choice("eE") + rng.choice(["-", ""])
        text += str(1 + rng.randrange(400 if rng.randrange(8) == 0 else 30))
    return text


def digits_of(rng: random.Random, alphabet: str, count: int) -> str:
    out = ""
    for i in range(count):
        if i > 0 and rng.randrange(12) == 0:
            out += "_"
        out += rng.choice(alphabet)
    return out


def sampled(w: Writer) -> None:
    cases = w.family(
        "sampled",
        "Texts joined from the pieces numbers are made of, and numerals of"
        " every kind of value, drawn with a fixed seed and read under several grammars and"
        " as each target.",
    )
    rng = random.Random(8259)
    for _ in range(150):
        text = "".join(rng.choice(FRAGMENTS) for _ in range(1 + rng.randrange(6)))
        options = rng.choice(EACH)
        fmt = rng.choice(["number", "number", "scan", "rational", "complex", "hex-float"])
        w.case(cases, "sampled", "fragments", fmt, text, options)
    for _ in range(150):
        text = numeral(rng)
        options = dict(rng.choice([ALL_ON, JSON]))
        target = rng.choice(("number", *TARGETS))
        if target in ("long", "big-integer") and rng.random() < 0.5:
            options["allow_integral_decimals"] = True
        w.case(cases, "sampled", "numerals", target, text, options)


if __name__ == "__main__":
    lc.main_write(HERE, families)
