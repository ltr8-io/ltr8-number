"""Writes the suite's families into ``../cases/`` and its disputed cases into ``../disputed/``.

usage: write_cases.py [--check]

Every answer is computed here from the grammar ``../cases/README.md`` states, written as Python
regular expressions built from its ABNF, and from Python's own exact arithmetic, never from a port:

- A text's verdict is whether the production's expression matches it whole. Under the grammar with
  every switch off, it is also held to an expression written straight from RFC 8259 section 6, and
  a disagreement stops the writer.
- A refusal's index is the end of the text's longest prefix that some text of the production
  begins with, found with the production's prefix closure; the reason is ``END`` where that is the
  whole text and ``CHARACTER`` otherwise. A rational's denominator of zeros alone, a whole run, is
  refused ``CHARACTER`` at its first character instead.
- Before any family is made, ``ANCHORS``, texts with the answers stated for them by hand, stop the
  writer where the grammar answers otherwise: a fault made in the expressions and the walk at once.
- Under every setting of the seven switches, each verdict and each such prefix is held to a walk of
  the ABNF written by hand, ``Walk``, and a disagreement stops the writer.
- The families of ltr8-io/ltr8-number#71's two switches stop the writer where a class of their
  cases is missing, where a cell of the issue's table is not what is derived, or where an accepted
  value is not the one ``Decimal`` reads from the text.
- A text of a length the options refuse is refused for that before any of this.
- A value is ``int``'s and ``fractions.Fraction``'s. A binary64 or binary32 is rounded here from
  the exact value, to nearest with ties to even, as IEEE 754 does, and the binary64 of a decimal
  text is held to ``float``'s and of a hexadecimal text to ``float.fromhex``'s; a binary32 is held
  to its two neighbours, being nearer the exact value than either.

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
from collections.abc import Callable, Iterable, Iterator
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
# The two switches of ltr8-io/ltr8-number#71, which "every switch on" and ALL_ON leave off: one widens
# natural to any run of digits, and one takes the decimal exponent out of the grammar.
LEADING_ZEROS, NO_EXPONENT = "allow_leading_zeros", "refuse_exponent"
GRAMMAR_SWITCHES = (*SWITCHES, LEADING_ZEROS, NO_EXPONENT)
BOUNDS = ("min", "exclusive_min", "max", "exclusive_max", "multiple_of")
LENGTHS = ("min_length", "max_length")
MAX_LENGTH = 128  # the default of max_length
UPPER = 1024  # the greatest max_length, and the most digits of a bound
BOUND_EXPONENT = 8192  # the greatest power of ten of a bound, either side of zero
# A power of ten past this, either side of zero, stands for every one further: the value is past every
# bound, and a step of 1,024 digits holds 3,401 factors of two at most, so its answer is the same.
FAR = BOUND_EXPONENT + 4 * UPPER
# The same of a power of two: a bound lies within 2^30616 either side of zero, a step holds 11,593
# factors of two at most, and a significand of 1,024 digits is below 2^4096.
FAR_TWOS = 40000
TARGETS = ("int64", "binary64", "integer", "decimal")
# The reads that answer the nearest float, and every read a parser makes.
HEX_FLOATS = ("hex-float", "hex-float32")
FLOATS = ("binary64", "binary32", *HEX_FLOATS)
TYPED = (*TARGETS, "binary32", *HEX_FLOATS)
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
    """The README's ABNF under one setting of the seven switches, each production compiled whole
    and as its prefix closure."""

    def __init__(self, switches: frozenset[str]):
        self.switches = switches
        on = switches.__contains__
        sep = opt(lit("_")) if on("allow_separators") else None

        def run(d: R) -> R:
            return seq(d, star(seq(sep, d) if sep else d))

        def then(*xs: R) -> R:
            """The parts, where an exponent that refuse_exponent takes out is left out."""
            return seq(*(x for x in xs if x is not None))

        digits = run(DIGIT)
        nonzero = seq(cls("[1-9]"), star(seq(sep, DIGIT) if sep else DIGIT))
        natural = digits if on(LEADING_ZEROS) else alt(lit("0"), nonzero)
        # The denominator under allow_leading_zeros: *("0" sep) nonzero-digit *(sep DIGIT).
        zeros = star(seq(lit("0"), sep) if sep else lit("0"))
        denominator = seq(zeros, nonzero) if on(LEADING_ZEROS) else nonzero
        lead = SIGN if on("allow_plus_sign") else lit("-")
        lead = opt(lead)
        exponent = None if on(NO_EXPONENT) else opt(seq(cls("[eE]"), opt(SIGN), digits))
        decimal = [then(natural, lit("."), digits, exponent)]
        if on("allow_leading_point"):
            decimal.append(then(lit("."), digits, exponent))
        if exponent is not None:
            decimal.append(seq(natural, seq(cls("[eE]"), opt(SIGN), digits)))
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
        magnitude = [then(natural, opt(seq(lit("."), digits)), exponent)]
        if on("allow_leading_point"):
            magnitude.append(then(lit("."), digits, exponent))
        mag = alt(*magnitude)
        complex_ = alt(seq(lead, mag, SIGN, mag, cls("[ij]")), seq(lead, mag, cls("[ij]")))
        rational = seq(lead, natural, lit("/"), denominator)
        # A denominator whose run of digits is whole and holds no digit but zero, under
        # allow_leading_zeros: what opens the rational before it, and the run of zeros.
        self.head = re.compile(seq(lead, natural, lit("/")).full)
        self.zero_run = re.compile("0(?:_?0)*" if sep else "0+")
        self.rules = {
            name: (re.compile(r.full), re.compile(r.pre))
            for name, r in [("number", alt(*number)), ("rational", rational),
                            ("complex", complex_), ("hex-float", hexfloat)]
        }  # fmt: skip

    def matches(self, rule: str, text: str) -> bool:
        whole = self.rules[rule][0].fullmatch(text) is not None
        if whole != walk(self.switches, rule, text)[0]:
            raise SystemExit(f"{rule} {text[:40]!r}: the expression and the walk judge it apart")
        return whole

    def viable(self, rule: str, text: str) -> int:
        """The length of the longest prefix of ``text`` that some text of ``rule`` begins with."""
        pre = self.rules[rule][1]
        k = 0
        while k < len(text) and pre.fullmatch(text, 0, k + 1):
            k += 1
        if k != walk(self.switches, rule, text)[1]:
            raise SystemExit(f"{rule} {text[:40]!r}: the expression and the walk stop apart")
        return k

    def judge(self, rule: str, text: str):
        """``None`` where ``rule`` reads ``text`` whole, otherwise the refusal."""
        if self.matches(rule, text):
            refused = None
        elif (j := self.zeros_at(rule, text)) is not None:
            refused = {"reason": "CHARACTER", "index": j}
        else:
            k = self.viable(rule, text)
            refused = {"reason": "END" if k == len(text) else "CHARACTER", "index": k}
        if refused != walk_judge(self.switches, rule, text):
            raise SystemExit(f"{rule} {text[:40]!r}: the expression and the walk refuse it apart")
        return refused

    def zeros_at(self, rule: str, text: str) -> int | None:
        """Where a rational's denominator starts, under allow_leading_zeros, where its run of
        digits is whole and holds no digit but zero: the owner's ruling of 2026-12-22 refuses it
        there. A run the grammar does not finish, a separator with no digit after it, is not
        whole, and is refused where the grammar stops."""
        if rule != "rational" or LEADING_ZEROS not in self.switches:
            return None
        head = self.head.match(text)
        if head is None:
            return None
        run = self.zero_run.match(text, head.end())
        if run is None:
            return None
        after = text[run.end() : run.end() + 1]
        sep = "allow_separators" in self.switches
        if after and (after in DIGITS or (sep and after == "_")):
            return None
        return head.end()


class Stop(Exception):
    """The walk can go no further: no text of the production continues with the next character."""


class Walk:
    """A second reading of the ABNF, written by hand and sharing nothing with the expressions: a
    walk from the left that takes each character the production can go on with, and stops at the
    first it cannot. The grammar is decided by one character at each step, so the walk's stop is
    the end of the longest prefix that some text of the production begins with."""

    def __init__(self, switches: frozenset[str], text: str):
        self.on, self.t, self.i = switches.__contains__, text, 0
        self.zeros: int | None = None

    def at(self, chars: str) -> bool:
        return self.i < len(self.t) and self.t[self.i] in chars

    def take(self, chars: str) -> None:
        if not self.at(chars):
            raise Stop
        self.i += 1

    def run(self, chars: str) -> None:
        """A digit, then digits, each pair with a separator between them where that is allowed."""
        self.take(chars)
        while True:
            if self.on("allow_separators") and self.at("_"):
                self.i += 1
                self.take(chars)
            elif self.at(chars):
                self.i += 1
            else:
                return

    def lead(self) -> None:
        if self.at("-+" if self.on("allow_plus_sign") else "-"):
            self.i += 1

    def natural(self) -> None:
        if self.on(LEADING_ZEROS):
            self.run(DIGITS)
        elif self.at("0"):
            self.i += 1
        else:
            self.run_after_nonzero()

    def run_after_nonzero(self) -> None:
        self.take("123456789")
        self.i -= 1
        self.run(DIGITS)

    def exponent(self) -> None:
        if not self.on(NO_EXPONENT) and self.at("eE"):
            self.i += 1
            if self.at("+-"):
                self.i += 1
            self.run(DIGITS)

    def word(self, letters: str) -> None:
        for c in letters:
            self.take(c)

    def number(self) -> None:
        signed = self.at("-+")
        self.lead()
        signed = signed and self.i == 1
        if self.at(".") and (self.on("allow_leading_point") or self.on("allow_special_values")):
            self.i += 1
            if self.on("allow_leading_point") and self.at(DIGITS):
                self.run(DIGITS)
                self.exponent()
            elif self.on("allow_special_values") and self.at("i"):
                self.word("inf")
                if self.at("i"):
                    self.word("inity")
            elif self.on("allow_special_values") and not signed and self.at("n"):
                self.word("nan")
            else:
                raise Stop
            return
        if self.on("allow_radix_prefixes") and self.t[self.i : self.i + 1] == "0":
            prefix = self.t[self.i + 1 : self.i + 2]
            if prefix and prefix in "xob":
                self.i += 2
                self.run({"x": HEXDIGITS, "o": "01234567", "b": "01"}[prefix])
                return
        self.natural()
        if self.at("."):
            self.i += 1
            self.run(DIGITS)
        self.exponent()

    def denominator(self) -> None:
        if self.on(LEADING_ZEROS):
            start = self.i
            while self.at("0"):
                self.i += 1
                if self.on("allow_separators") and self.at("_"):
                    self.i += 1
                    if not self.at(DIGITS):
                        raise Stop
            if self.i > start and not self.at("123456789"):
                # The run is whole, and holds no digit but zero.
                self.zeros = start
        self.run_after_nonzero()

    def rational(self) -> None:
        self.lead()
        self.natural()
        self.take("/")
        self.denominator()

    def magnitude(self) -> None:
        if self.on("allow_leading_point") and self.at("."):
            self.i += 1
            self.run(DIGITS)
        else:
            self.natural()
            if self.at("."):
                self.i += 1
                self.run(DIGITS)
        self.exponent()

    def complex(self) -> None:
        self.lead()
        self.magnitude()
        if self.at("+-"):
            self.i += 1
            self.magnitude()
        self.take("ij")

    def hex_float(self) -> None:
        self.lead()
        self.word("0x")
        if self.at("."):
            self.i += 1
            self.run(HEXDIGITS)
        else:
            self.run(HEXDIGITS)
            if self.at("."):
                self.i += 1
                self.run(HEXDIGITS)
        self.take("pP")
        if self.at("+-"):
            self.i += 1
        self.run(DIGITS)


DIGITS, HEXDIGITS = "0123456789", "0123456789abcdefABCDEF"


def walked(switches: frozenset[str], rule: str, text: str) -> Walk:
    w = Walk(switches, text)
    try:
        {"number": w.number, "rational": w.rational, "complex": w.complex,
         "hex-float": w.hex_float}[rule]()  # fmt: skip
        w.whole = w.i == len(text)
    except Stop:
        w.whole = False
    return w


def walk(switches: frozenset[str], rule: str, text: str) -> tuple[bool, int]:
    """Whether the walk reads ``text`` whole as ``rule``, and where it stops."""
    w = walked(switches, rule, text)
    return w.whole, w.i


def walk_judge(switches: frozenset[str], rule: str, text: str) -> dict | None:
    """The walk's refusal: a denominator of zeros alone at its first zero, and any other text
    where the walk stops."""
    w = walked(switches, rule, text)
    if w.whole:
        return None
    if w.zeros is not None:
        return {"reason": "CHARACTER", "index": w.zeros}
    return {"reason": "END" if w.i == len(text) else "CHARACTER", "index": w.i}


def most_of(options: dict) -> int:
    """The greatest length of a text, which the digits of an integer are held to as well."""
    return options.get("max_length", MAX_LENGTH)


TOO_LONG = {"constraint": "max_length"}
# The power of ten of a decimal's leading digit, held to IEEE 754 decimal128's: Etiny, its subnormal
# floor, to Emax. A zero's exponent is held to -ETINY places, its clamp.
ETINY, EMAX = -6176, 6144
OUT_OF_RANGE = {"constraint": "exponent"}


def length_refusal(options: dict, text: str) -> dict | None:
    """The refusal of a text for its length, or None: its code points, a lone surrogate one."""
    return length_of(options, len(text))


def length_of(options: dict, code_points: int) -> dict | None:
    """The refusal of a text of so many code points for its length, or None."""
    if code_points < options.get("min_length", 0):
        return {"constraint": "min_length"}
    return TOO_LONG if code_points > most_of(options) else None


GRAMMARS: dict[frozenset, Grammar] = {}


def grammar(options: dict | None) -> Grammar:
    key = frozenset(k for k in GRAMMAR_SWITCHES if (options or {}).get(k))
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


@dataclass(frozen=True)
class Binary:
    """An IEEE 754 binary interchange format: ``p`` bits of precision, the largest exponent, and
    the width of its exponent field."""

    p: int
    emax: int
    width: int

    @property
    def emin(self) -> int:
        return 1 - self.emax

    @property
    def tiny(self) -> int:
        """The exponent of the smallest subnormal's one bit."""
        return self.emin - self.p + 1


BINARY64 = Binary(53, 1023, 11)
BINARY32 = Binary(24, 127, 8)


def encode(fmt: Binary, negative: bool, n: int | None, q: int = 0) -> str:
    """The bits of ``(-1)^negative * n * 2^q`` in ``fmt``, ``n`` None for an infinity, as lower-case
    hexadecimal digits."""
    total = 1 + fmt.width + fmt.p - 1
    if n is None:
        word = ((1 << fmt.width) - 1) << (fmt.p - 1)
    elif n < 1 << (fmt.p - 1):
        word = n
    else:
        word = ((q + fmt.p - 1 + fmt.emax) << (fmt.p - 1)) | (n - (1 << (fmt.p - 1)))
    word |= int(negative) << (total - 1)
    return f"{word:0{total // 4}x}"


def round_exact(fmt: Binary, negative: bool, num: int, den: int) -> str:
    """The bits of the value nearest ``num / den`` in ``fmt``, ties to the even one, an infinity
    past the largest finite value and a zero, signed, below half the smallest subnormal."""
    if num == 0:
        return encode(fmt, negative, 0)
    lead = num.bit_length() - den.bit_length()
    if (num << max(-lead, 0)) < (den << max(lead, 0)):
        lead -= 1
    if lead > fmt.emax:
        return encode(fmt, negative, None)
    q = max(lead - fmt.p + 1, fmt.tiny)
    n, r = divmod(num << max(-q, 0), den << max(q, 0))
    if 2 * r > den << max(q, 0) or (2 * r == den << max(q, 0) and n % 2 == 1):
        n += 1
    if n == 1 << fmt.p:
        n, q = n >> 1, q + 1
    if n and n.bit_length() - 1 + q > fmt.emax:
        return encode(fmt, negative, None)
    return encode(fmt, negative, n, q)


def round_binary(fmt: Binary, negative: bool, m: int, e: int) -> str:
    """The bits of the value nearest ``m * 2^e``, by ``round_exact``, judging an exponent too long to
    write out by the place of its leading bit alone."""
    if m == 0:
        return encode(fmt, negative, 0)
    lead = m.bit_length() - 1 + e
    if lead > fmt.emax:
        return encode(fmt, negative, None)
    if lead < fmt.tiny - 1:
        return encode(fmt, negative, 0)
    return round_exact(fmt, negative, m << max(e, 0), 1 << max(-e, 0))


def hex_parts(text: str) -> tuple[bool, int, int]:
    """A hexadecimal float's sign, and its significand ``m`` and exponent ``e``, its value being
    ``m * 2^e`` exactly."""
    sign, rest = sign_of(text.replace("_", ""))
    m = re.fullmatch(r"0x([0-9A-Fa-f]*)(?:\.([0-9A-Fa-f]*))?[pP]([+-]?[0-9]+)", rest)
    whole, fraction, exponent = m[1], m[2] or "", int(m[3])
    return sign == "-", int(whole + fraction or "0", 16), exponent - 4 * len(fraction)


def hex_float_bits(text: str) -> str:
    """The binary64 of a hexadecimal float, held to ``float.fromhex``'s reading of it."""
    negative, m, e = hex_parts(text)
    answer = round_binary(BINARY64, negative, m, e)
    try:
        theirs = bits(float.fromhex(text.replace("_", "")))
    except OverflowError:
        theirs = encode(BINARY64, negative, None)
    if theirs != answer:
        raise SystemExit(f"{text!r}: rounded to {answer}, float.fromhex to {theirs}")
    return answer


def decimal_fraction(text: str, g: Grammar) -> tuple[bool, int, int] | None:
    """A decimal or integer text's sign, and its exact magnitude as a numerator and a denominator,
    or None where its exponent puts it beyond every binary format's range."""
    negative = sign_of(text)[0] == "-"
    _, rest = sign_of(text)
    radix = radix_of(rest, g)
    if radix != 10:
        return negative, int(rest[2:].replace("_", ""), radix), 1
    unscaled, scale = decimal_value(text)
    if unscaled == 0:
        return negative, 0, 1
    if not -400 < len(str(abs(unscaled))) - scale < 400:
        return None
    if scale >= 0:
        return negative, abs(unscaled), 10**scale
    return negative, abs(unscaled) * 10**-scale, 1


def binary32_bits(text: str, g: Grammar) -> str:
    """The binary32 nearest the exact value of a text of ``number`` or of ``hex-float``, rounded
    once, a number's held to its neighbours: no binary32 lies nearer the exact value."""
    sign, rest = sign_of(text)
    negative = sign == "-"
    if rest[:1] == "." and not rest[1:2].isdigit():
        return "7fc00000" if rest == ".nan" else encode(BINARY32, negative, None)
    if g.matches("hex-float", text):
        negative, m, e = hex_parts(text)
        return round_binary(BINARY32, negative, m, e)
    parts = decimal_fraction(text, g)
    if parts is None:
        unscaled, scale = decimal_value(text)
        return encode(BINARY32, negative, None if len(str(abs(unscaled))) > scale else 0)
    negative, num, den = parts
    answer = round_exact(BINARY32, negative, num, den)
    nearest(answer, Fraction(num, den))
    return answer


def binary32_value(word: int) -> Fraction | None:
    """The magnitude a binary32's bits hold, None for an infinity."""
    exponent, mantissa = (word >> 23) & 0xFF, word & 0x7FFFFF
    if exponent == 0xFF:
        return None
    if exponent == 0:
        return Fraction(mantissa, 1 << 149)
    return Fraction((1 << 23) | mantissa) * Fraction(2) ** (exponent - 150)


def nearest(answer: str, exact: Fraction) -> None:
    """Stops the writer unless ``answer``, a binary32, is the nearest to ``exact``, ties to even: the
    binary32 on each side of it lies no nearer."""
    word = int(answer, 16) & 0x7FFFFFFF
    mine = binary32_value(word)
    if mine is None:
        largest = binary32_value(0x7F7FFFFF)
        if exact < largest + (largest - binary32_value(0x7F7FFFFE)) / 2:
            raise SystemExit(f"{exact}: rounded to an infinity below the overflow threshold")
        return
    gap = abs(exact - mine)
    for other in (word - 1, word + 1):
        if 0 <= other <= 0x7F7FFFFF:
            theirs = abs(exact - binary32_value(other))
            if theirs < gap or (theirs == gap and word % 2 == 1):
                raise SystemExit(f"{exact}: rounded to {answer}, not the nearest binary32")


def binary64_of_decimal(text: str, g: Grammar) -> str:
    """The binary64 of a decimal or integer text by ``round_exact``, a decimal's held to
    ``float``'s, which rounds correctly too."""
    decimal = radix_of(sign_of(text)[1], g) == 10
    theirs = bits(float(text.replace("_", ""))) if decimal else None
    parts = decimal_fraction(text, g)
    if parts is None:
        return theirs
    answer = round_exact(BINARY64, *parts)
    if decimal and theirs != answer:
        raise SystemExit(f"{text!r}: rounded to {answer}, float to {theirs}")
    return answer


def exact(text: str, g: Grammar) -> Fraction:
    """The value a text writes, as a bound or a step judges it: its power of ten cut to ``FAR``, and
    a hexadecimal float's of two to ``FAR_TWOS``."""
    sign, rest = sign_of(text)
    if g.matches("hex-float", text):
        negative, m, e = hex_parts(text)
        power = Fraction(2) ** max(-FAR_TWOS, min(e, FAR_TWOS))
        return (-m if negative else m) * power
    radix = radix_of(rest, g)
    if radix != 10:
        value = int(rest[2:].replace("_", ""), radix)
        return Fraction(-value if sign == "-" else value)
    unscaled, scale = decimal_value(text)
    scale = max(-FAR, min(scale, FAR))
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


def sized(bound: str) -> bool:
    """Whether a bound's digits and its power of ten are within what a parser takes."""
    _, digits, exponent = Decimal(bound).as_tuple()
    return len(digits) <= UPPER and abs(exponent) <= BOUND_EXPONENT


def builds(options: dict) -> bool:
    """Whether a grammar and a parser are made with the options: whether they admit anything."""
    least = options.get("min_length", 0)
    if least < 0 or not max(least, 1) <= most_of(options) <= UPPER:
        return False
    if not all(sized(options[b]) for b in BOUNDS if b in options):
        return False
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


INFINITIES = {encode(fmt, sign, None) for fmt in (BINARY64, BINARY32) for sign in (False, True)}


def nearest_float(target: str, text: str, g: Grammar) -> str:
    """The bits of the float nearest a text's exact value, or of the special value it says."""
    if target == "hex-float":
        return hex_float_bits(text)
    return binary64_of_decimal(text, g) if target == "binary64" else binary32_bits(text, g)


def read(target: str, options: dict, text: str):
    """The answer of a typed read: ``("refused", refusal)`` or ``("accepted", value)``."""
    refused = length_refusal(options, text)
    if refused:
        return "refused", refused
    g = grammar(options)
    refused = g.judge("hex-float" if target in HEX_FLOATS else "number", text)
    if refused:
        return "refused", refused
    sign, rest = sign_of(text)
    negative = sign == "-"
    if rest[0] == "." and not rest[1].isdigit():
        if target not in FLOATS:
            return "refused", {"reason": "SPECIAL_VALUE", "index": 0}
        value = float("nan") if rest == ".nan" else float("-inf") if negative else float("inf")
        broken = constraint(options, lambda: value)
        if broken:
            return "refused", {"constraint": broken}
        return "accepted", bits(value) if target == "binary64" else binary32_bits(text, g)
    if target in FLOATS:
        value = nearest_float(target, text, g)
        if options.get("refuse_overflow") and value in INFINITIES:
            return "refused", {"constraint": "refuse_overflow"}
        broken = constraint(options, lambda: exact(text, g))
        return ("refused", {"constraint": broken}) if broken else ("accepted", value)
    radix = radix_of(rest, g)
    if target == "decimal":
        if radix != 10 or not is_decimal(text, g):
            unscaled, scale = int(exact(text, g)), 0
        else:
            unscaled, scale = decimal_value(text)
            if unscaled and not ETINY <= len(str(abs(unscaled))) - scale - 1 <= EMAX:
                return "refused", OUT_OF_RANGE
            # A zero keeps the places after its point, to decimal128's clamp, and no power of ten.
            scale = scale if unscaled else min(max(scale, 0), -ETINY)
        broken = constraint(options, lambda: exact(text, g))
        if broken:
            return "refused", {"constraint": broken}
        return "accepted", {"exponent": str(-scale), "unscaled": str(unscaled)}
    # int64 and integer
    if is_decimal(text, g):
        if not options.get("allow_integral_decimals"):
            return "refused", {"reason": "DECIMAL", "index": marker(text)}
        unscaled, scale = stripped(*decimal_value(text))
        if unscaled and scale > 0:
            return "refused", {"reason": "DECIMAL", "index": marker(text)}
        if unscaled == 0:
            value = 0
        elif target == "int64":
            if len(str(abs(unscaled))) - scale > 19:
                return "refused", {"reason": "RANGE", "index": 0}
            value = unscaled * 10**-scale
        else:
            if len(str(abs(unscaled))) - scale > most_of(options):
                return "refused", TOO_LONG
            value = unscaled * 10**-scale
    else:
        value = int(exact(text, g))
    if target == "int64" and not LONG_MIN <= value <= LONG_MAX:
        return "refused", {"reason": "RANGE", "index": 0}
    broken = constraint(options, lambda: Fraction(value))
    return ("refused", {"constraint": broken}) if broken else ("accepted", str(value))


def limited(fmt: str, options: dict, text: str) -> bool:
    """Whether a case is refused for the greatest length, of its text or of the value it builds."""
    if fmt in TYPED:
        return read(fmt, options, text) == ("refused", TOO_LONG)
    return fmt != "scan" and length_refusal(options, text) == TOO_LONG


# The cases.

# The family the length limit is asked in. A case of any other that the default would refuse states
# the upper bound, unless that would refuse it too.
LIMIT_FAMILY = "choice-length-limit"
# The family of a decimal's exponent, which asks the default limit of an integer beside it.
EXPONENT_FAMILY = "choice-decimal-exponent"
# The families of ltr8-io/ltr8-number#71's two switches. The first asks the default maximum length
# too, its leading zeros counted.
ZEROS_FAMILY, NO_EXPONENT_FAMILY = "choice-leading-zeros", "choice-refuse-exponent"
ASKS_LIMIT = (LIMIT_FAMILY, EXPONENT_FAMILY, ZEROS_FAMILY)

# The ids that are retired, by group: no case takes one.
RETIRED = {
    f"{LIMIT_FAMILY}.malformed-all": {9},
    f"{LIMIT_FAMILY}.supplementary": {*range(1, 20, 2), 20},
    f"{LIMIT_FAMILY}.higher": {*range(93, 123)},
    f"{LIMIT_FAMILY}.refused": {*range(23, 99)},
}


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
        while self.counters[key] in RETIRED.get(key, ()):
            self.counters[key] += 1
        return f"{key}.{self.counters[key]}"

    def add(self, cases: list[dict], family: str, case: dict) -> None:
        if case["id"] in DISPUTED:
            case["dispute"] = DISPUTED[case["id"]]
            self.disputed.setdefault(family, []).append(case)
        else:
            cases.append(case)

    def refused(self, cases, family, group, fmt, options) -> None:
        """A case of options that make no grammar or no parser."""
        if builds(options):
            raise SystemExit(f"{options}: options that build a parser")
        case = {"id": self.next_id(family, group), "format": fmt, "options": options}
        cases.append({**case, "refused": {"options": True}})

    def case(self, cases, family, group, fmt, text, options=None, keep_false=()) -> dict:
        options = {k: v for k, v in (options or {}).items() if v is not False or k in keep_false}
        if not builds(options):
            raise SystemExit(f"{text[:40]!r}: a case read under options that build no parser")
        if family not in ASKS_LIMIT and limited(fmt, options, text):
            raised = {**options, "max_length": UPPER}
            options = options if limited(fmt, raised, text) else raised
        case = {"id": self.next_id(family, group), "format": fmt}
        if options:
            case["options"] = options
        case["input"] = lc.text(text)
        g = grammar(options)
        if fmt in TYPED:
            verdict, answer = read(fmt, options, text)
            case[verdict] = answer
        elif fmt != "scan" and length_refusal(options, text):
            case["refused"] = length_refusal(options, text)
        elif fmt == "scan":
            refused = g.judge("number", text)
            k = g.viable("number", text)
            if g.matches("number", text[:k]):
                case["accepted"] = {"end": k}
            else:
                case["refused"] = {"reason": "END" if k == len(text) else "CHARACTER", "index": k}
        else:
            refused = g.judge(fmt, text)
            if refused:
                case["refused"] = refused
            elif fmt == "number":
                case["accepted"] = number_form(g, text)
            elif fmt == "rational":
                case["accepted"] = rational_form(text)
            else:
                case["accepted"] = complex_form(g, text)
            if (
                fmt == "number"
                and not options
                and (refused is None) != (RFC_8259.fullmatch(text) is not None)
            ):
                raise SystemExit(f"{text!r}: the grammar and RFC 8259's expression disagree")
        self.add(cases, family, case)
        return case

    def octets(self, cases, family, group, fmt, octets: bytes, options=None) -> None:
        """A case of octets that are no UTF-8. No format holds one beyond ASCII, so each is refused
        for its length or its form, before anything a typed read makes of a number; a scan ends."""
        options = options or {}
        if not builds(options):
            raise SystemExit(f"{octets!r}: a case read under options that build no parser")
        case = {"id": self.next_id(family, group), "format": fmt}
        if options:
            case["options"] = options
        case["octets"] = octets.hex()
        text = octets.decode("latin-1")  # each octet as the character of its number
        # Each maximal subpart of an ill-formed sequence is one code point, the U+FFFD that replaces it.
        length = (
            None if fmt == "scan" else length_of(options, len(octets.decode("utf-8", "replace")))
        )
        if length is not None and family != LIMIT_FAMILY:
            raise SystemExit(f"{octets!r}: its length is of another family")
        rule = "number" if fmt == "scan" or fmt in TYPED else fmt
        rule = "hex-float" if fmt in HEX_FLOATS else rule
        g = grammar(options)
        refused = g.judge(rule, text)
        if refused is None:
            raise SystemExit(f"{octets!r}: the grammar reads it")
        end = g.viable("number", text)
        if fmt == "scan" and g.matches("number", text[:end]):
            case["accepted"] = {"end": end}
        else:
            case["refused"] = length or refused
        self.add(cases, family, case)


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
    choice_hex_float32(w)
    choice_reads(w)
    choice_constraints(w)
    choice_overflow(w)
    choice_binary64_text(w)
    module_tables(w)
    sampled(w)
    choice_binary32(w)
    choice_length_limit(w)
    choice_decimal_exponent(w)
    other_digits(w)
    at_a_bound(w)
    no_utf8(w)
    anchors()
    choice_leading_zeros(w)
    choice_refuse_exponent(w)
    complete(w.families)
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
        " 64-bit integer's edges and past them, long runs of digits, scales of every sign.",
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


HEX_VALUES = [
    "0x1.000200000000000004p-1060", "-0x1.000200000000000004p-1060",
    "0x1.fffffffffffff8p1023", "0x1.fffffffffffff7p1023", "-0x1.fffffffffffff8p1023",
    "0x1p-1075", "0x1.0000000000001p-1075", "-0x1p-1075", "-0x1.0000000000001p-1075",
    "0x1.00000000000008p0", "0x1.00000000000008000000000000000001p0", "0x1.00000000000018p0",
    "0x1p99999999999999999999", "0x1p-99999999999999999999", "-0x1p99999999999999999999",
    "-0x1p-99999999999999999999", "0x0p99999999999999999999", "-0x0.0p-99999999999999999999",
    " 0x1p0", "0x1p0 ", "0x1p0d", "0x1p0f", "0x1p0D", "0x1.8p1F",
]  # fmt: skip


def choice_hex_float(w: Writer) -> None:
    cases = w.family(
        "choice-hex-float",
        "C99's hexadecimal floating constant as the library narrows"
        " it, read to the nearest binary64: 0x lower case, a digit after the point, no"
        " suffix, and a sign allowed.",
    )
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in HEX_TEXTS:
            w.case(cases, "choice-hex-float", group, "hex-float", text, options)
    for text in HEX_VALUES:
        w.case(cases, "choice-hex-float", "values", "hex-float", text)


HEX_TEXTS = ["0x1.8p3", "0x1p0", "0x.8p1", "-0x1p-1074", "0x1p-1075", "0x1.fffffffffffffp1023",
             "0x1p1024", "-0x1p1024", "0x1P+3", "0x1p", "0x1.p0", "0X1p0", "0x1", "0x1.8", "0xp1",
             "0x1p3f", "0x1p3L", "+0x1p3", "0x1_0p3", "0x1p1_0", "0xGp1", "0x1.8p+3", "0x0p0",
             "-0x0p0", "0x1.0000000000000000001p0", "1p3", "0x", "0x.p1", "0x1.8e3", "0x1.8p-3"]  # fmt: skip

# Hexadecimal floats at and beside the points a binary32 rounds at, each of which a read to a number
# refuses: at the prefix, or at the exponent where allow_radix_prefixes admits the digits.
HEX_BINARY32 = ["0x1p0", "0x1.8p3", "0x1.000001p0", "0x1.000001000000001p0", "0x1.000003p0",
                "0x1p-149", "0x1p-150", "0x1.0000000000001p-150", "-0x1p-150", "0x1p128",
                "0x1.fffffep127", "0x1.ffffffp127", "0x1.fffffefp127"]  # fmt: skip


def choice_hex_float32(w: Writer) -> None:
    name = "choice-hex-float32"
    cases = w.family(
        name,
        "The texts of choice-hex-float, and those at and beside the points a binary32 rounds at, read"
        " to the nearest binary32, rounded once.",
    )
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in dict.fromkeys([*HEX_BINARY32, "0x1p", "0x1p0f", "0x1_0p-1_0", *HEX_TEXTS]):
            w.case(cases, name, group, "hex-float32", text, options)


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
        "Numbers read to a 64-bit integer, a binary64, an integer"
        " and a decimal, with and without integral decimals: the library's targets,"
        " ranges and refusals.",
    )
    for target in TARGETS:
        for options, group in [(ALL_ON, "all-on"), ({**ALL_ON, "allow_integral_decimals": True}, "integral"),
                               (JSON, "strict")]:  # fmt: skip
            if group == "integral" and target in ("binary64", "decimal"):
                continue
            for text in READ_TEXTS:
                if (
                    group == "strict"
                    and not RFC_8259.fullmatch(text)
                    and text not in ("", "+1", ".5")
                ):
                    continue
                w.case(cases, "choice-reads", f"{target}.{group}", target, text, options)
    for text in HALFWAY:
        w.case(cases, "choice-reads", "binary64.halfway", "binary64", text)
    # A hexadecimal float is no number, so the read to a binary64 refuses it.
    for options in (JSON, ALL_ON):
        for text in [*HEX_BINARY32[:4], "-0x1p-150", "0x.8p1", "0x1p", "0x1p0f"]:
            w.case(cases, "choice-reads", "binary64.hexadecimal", "binary64", text, options)
    integral = {"allow_integral_decimals": True}
    for text in ["99999999999999999999.5", "-99999999999999999999.5", "99999999999999999999.0"]:
        w.case(cases, "choice-reads", "int64.past-range", "int64", text, integral)
    for text in ["1e18446744073709551617", "-1e18446744073709551617", "10e-18446744073709551617",
                 "1e-18446744073709551615"]:  # fmt: skip
        w.case(cases, "choice-reads", "int64.exponent-past-64-bits", "int64", text, integral)


CONSTRAINT_OPTIONS = [{"min": "0"}, {"exclusive_min": "0"}, {"max": "10"}, {"exclusive_max": "10"},
                      {"multiple_of": "0.5"},
                      {"exclusive_min": "0.1", "exclusive_max": "0.3", "multiple_of": "0.1"},
                      {"min": "1e20"}, {"min": "5", "multiple_of": "2"}]  # fmt: skip
CONSTRAINT_TEXTS = ["0", "-0.0", "1", "-1", "10", "10.00001", "0.1", "0.2", "0.3",
                    "0.30000000000000004", "1.5", "7.5", "6", "1e-400", "1e21", ".nan", "-.inf",
                    "0x10"]  # fmt: skip


# An infinity under a bound on its own side and on the other, the bounds within the doubles and past
# them, where a bound rounded to a binary64 is an infinity itself.
INFINITY_BOUNDS = [
    (".inf", {"min": "1e300"}), (".inf", {"min": "1e400"}), (".inf", {"exclusive_min": "1e400"}),
    ("-.inf", {"max": "-1e300"}), ("-.inf", {"max": "-1e400"}),
    ("-.inf", {"exclusive_max": "-1e400"}),
    (".inf", {"max": "1e300"}), (".inf", {"max": "1e400"}), (".inf", {"exclusive_max": "1e400"}),
    ("-.inf", {"min": "-1e300"}), ("-.inf", {"min": "-1e400"}),
    ("-.inf", {"exclusive_min": "-1e400"}),
    (".nan", {"min": "1e400"}), (".nan", {"max": "-1e400"}),
]  # fmt: skip


# Bounds at and past the digits and the power of ten a parser takes: the digits are those of the
# unscaled value, a zero after the point among them.
BOUND_SIZES = ["1" + "0" * (UPPER - 1), "1" + "0" * UPPER, "1e8192", "1e8193", "1e-8192", "1e-8193",
               "0.1e8193", "1.0e-8192"]  # fmt: skip


# Exponents past any decimal of the greatest length, and past a binary64's least, each under every
# bound and a step; and steps of the most factors of two.
FAR_TEXTS = {
    "decimal": ["1e2147483648", "-1e2147483648", "1e-2147483647", "-1e-2147483647"],
    "binary64": ["1e-99999999999", "-1e-99999999999"],
}
TWOS = str(2**3401)
FAR_BOUNDS = [
    ("decimal", "1e2147483648", {"max": "1e8192"}),
    ("decimal", "1e-2147483647", {"min": "1e-8192"}),
    ("decimal", "1e-2147483647", {"multiple_of": "1e-8192"}),
    ("decimal", "3e2147483648", {"multiple_of": "3"}),
    ("decimal", "0e2147483648", {"multiple_of": "3"}),
    ("decimal", "1e2147483648", {"multiple_of": TWOS}),
    ("decimal", "1e3400", {"multiple_of": TWOS}),
    ("decimal", "1e3401", {"multiple_of": TWOS}),
    ("binary64", "0e99999999999", {"multiple_of": "3"}),
]


# A decimal of the greatest length, under each bound and a step, and the step of most factors of two
# that it is a multiple of, and one more.
EDGE_TEXTS = [f"{sign}1e{e}" for sign in ("", "-") for e in (UPPER - 1, 1 - UPPER)]
EDGE_BOUNDS = [
    ("1e1023", {"max": "1e8192"}), ("1e-1023", {"min": "1e-8192"}),
    ("1e-1023", {"multiple_of": "1e-8192"}), ("1e1023", {"multiple_of": str(2**1023)}),
    ("1e1023", {"multiple_of": str(2**1024)}),
]  # fmt: skip


# A value past the type of each read that has a range of its own, and a decimal past the greatest
# length.
RANGE_FIRST = {"int64": "1e19", "binary64": "1e999", "decimal": "1e2147483649"}
RANGE_OPTIONS = {"int64": {"allow_integral_decimals": True}, "binary64": {"refuse_overflow": True}}


NEGATIVE_BASED = [
    (text, {option: bound})
    for texts, bounds in [
        (("-0xF", "-0o17", "-0b1111"),
         [("min", "-15"), ("min", "-14"), ("exclusive_min", "-16"), ("exclusive_min", "-15"),
          ("max", "-15"), ("max", "-16"), ("exclusive_max", "-14"), ("exclusive_max", "-15"),
          ("multiple_of", "5"), ("multiple_of", "4")]),
        (("-0x0", "-0o0", "-0b0"), [("min", "0"), ("exclusive_max", "0")]),
    ]
    for text in texts
    for option, bound in bounds
]  # fmt: skip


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
            if target in ("int64", "integer"):
                options["allow_integral_decimals"] = True
            for text in CONSTRAINT_TEXTS:
                w.case(cases, "choice-constraints", target, target, text, options)
    for target in TARGETS:
        for bounds in NO_PARSER:
            w.refused(cases, "choice-constraints", f"{target}.refused", target, bounds)
        for bounds in COHERENT:
            w.case(cases, "choice-constraints", f"{target}.coherent", target, "1", bounds)
    for target in TARGETS:
        for sign, bounds in [("-", ("min", "exclusive_min")), ("", BOUNDS[2:])]:
            for bound, size in itertools.product(bounds, BOUND_SIZES):
                options = {bound: sign + size}
                if builds(options):
                    w.case(
                        cases, "choice-constraints", f"{target}.bound-size", target, "1", options
                    )
                else:
                    w.refused(cases, "choice-constraints", f"{target}.bound-size", target, options)
    for text, bounds in INFINITY_BOUNDS:
        options = {"allow_special_values": True, **bounds}
        w.case(cases, "choice-constraints", "binary64.infinities", "binary64", text, options)
    # A value past its type is refused for that, whatever bound or step it breaks too.
    for target, past in RANGE_FIRST.items():
        options = RANGE_OPTIONS.get(target, {})
        for bounds, text in [({"max": "10"}, past), ({"min": "0"}, "-" + past),
                             ({"multiple_of": "3"}, past)]:  # fmt: skip
            group = f"{target}.range-first"
            w.case(cases, "choice-constraints", group, target, text, {**options, **bounds})
    far = [(t, text, {b: "3" if b == "multiple_of" else "10"})
           for t, texts in FAR_TEXTS.items() for text in texts for b in BOUNDS]  # fmt: skip
    for target, text, bounds in far + FAR_BOUNDS:
        w.case(cases, "choice-constraints", f"{target}.far-exponent", target, text, bounds)
    edge = [(text, {b: "3" if b == "multiple_of" else "10"}) for text in EDGE_TEXTS for b in BOUNDS]
    for text, bounds in edge + EDGE_BOUNDS:
        w.case(cases, "choice-constraints", "decimal.edge-exponent", "decimal", text, bounds)
    # A zero is a multiple of a step of any power of ten.
    for target in ("decimal", "binary64"):
        for text, step in [("0", "10"), ("0.0", "3"), ("0", "1e3"), ("0.0", "1e3")]:
            group = f"{target}.zero-step"
            w.case(cases, "choice-constraints", group, target, text, {"multiple_of": step})
    for target in TARGETS:
        w.case(cases, "choice-constraints", f"{target}.zero-bound", target, "1", {"min": "0e8192"})
        for bounds in [{"min": "0e8193"}, {"max": "0e-8193"}]:
            w.refused(cases, "choice-constraints", f"{target}.zero-bound", target, bounds)
    # A based integer is judged with its sign: -15 in each radix, beside it and at it, and a zero.
    for target in TARGETS:
        for text, bounds in NEGATIVE_BASED:
            group, options = f"{target}.negative-based", {"allow_radix_prefixes": True, **bounds}
            w.case(cases, "choice-constraints", group, target, text, options)
    other_floats(w, cases)


# Options that no value is within, and options that hold together.
NO_PARSER = [{"min": "1", "exclusive_min": "0"}, {"max": "1", "exclusive_max": "2"},
             {"multiple_of": "0"}, {"multiple_of": "-1"}, {"min": "2", "max": "1"},
             {"min": "1", "exclusive_max": "1"}, {"exclusive_min": "1", "max": "1"},
             {"min": "0.1", "max": "0.9", "multiple_of": "1"},
             {"exclusive_min": "0", "exclusive_max": "1", "multiple_of": "1"}]  # fmt: skip
COHERENT = [{"min": "1", "max": "1"}, {"min": "0.2", "max": "0.8"},
            {"exclusive_min": "0", "exclusive_max": "2", "multiple_of": "1"}]  # fmt: skip

# Hexadecimal floats under CONSTRAINT_OPTIONS. The sixth is above 10 and rounds to it.
HEX_CONSTRAINT_TEXTS = ["0x0p0", "-0x0p0", "0x1p0", "-0x1p0", "0xAp0", "0xA.0000000000001p0",
                        "0x1p-1", "0x1p-2", "0x1.8p0", "0x1.ep2", "0x6p0", "0x1p-1075", "-0x1p-1075",
                        "0x1p70"]  # fmt: skip

# A text and the float it rounds to on two sides of a bound, or the bound at one of them: the text
# is judged. The float nearest 0.1 is above 0.1 in each format, and no multiple of it.
EXACT_BOUNDS = [
    *((target, *rest) for target, up, down in [
        ("binary64", "9007199254740993", "9007199254740991.5"),
        ("binary32", "16777217", "16777215.5"),
        ("hex-float", "0x20000000000001p0", "0x1fffffffffffff.8p0"),
        ("hex-float32", "0x1000001p0", "0xffffff.8p0")]
      for limit in ["16777216" if target in ("binary32", "hex-float32") else "9007199254740992"]
      for rest in [(up, {"max": limit}), (up, {"exclusive_min": limit}), ("-" + up, {"min": "-" + limit}),
                   (down, {"exclusive_max": limit}), (down, {"min": limit})]),
    ("binary64", "0.30000000000000001", {"exclusive_max": "0.3"}),
    ("binary64", "0.30000000000000001", {"max": "0.3"}),
    ("binary32", "0.300000001", {"exclusive_max": "0.3"}), ("binary32", "0.300000001", {"max": "0.3"}),
    *((target, "0.1", bounds) for target in ("binary64", "binary32")
      for bounds in [{"max": "0.1"}, {"exclusive_min": "0.1"}, {"multiple_of": "0.1"}]),
]  # fmt: skip

# Hexadecimal floats whose exponent is past every bound, and at the greatest bound: 1e8192 is between
# 2^27213 and 2^27214. TWOS is 2^3401.
HEX_FAR_BOUNDS = [
    *((text, {b: "3" if b == "multiple_of" else "10"})
      for text in ("0x1p99999999999999999999", "-0x1p99999999999999999999",
                   "0x1p-99999999999999999999", "-0x1p-99999999999999999999") for b in BOUNDS),
    ("0x3p99999999999", {"multiple_of": "3"}), ("0x0p99999999999", {"multiple_of": "3"}),
    ("0x1p99999999999", {"multiple_of": TWOS}), ("0x1p3401", {"multiple_of": TWOS}),
    ("0x1p3400", {"multiple_of": TWOS}), ("0x1p27213", {"max": "1e8192"}),
    ("0x1p27214", {"max": "1e8192"}), ("-0x1p27213", {"min": "-1e8192"}),
    ("-0x1p27214", {"min": "-1e8192"}), ("0x1p-27213", {"min": "1e-8192"}),
    ("0x1p-27214", {"min": "1e-8192"}), ("0x1p-8192", {"multiple_of": "1e-8192"}),
    ("0x1p-8193", {"multiple_of": "1e-8192"}), ("0x1p99999999999", {"multiple_of": "1e8192"}),
]  # fmt: skip


def other_floats(w: Writer, cases: list[dict]) -> None:
    """The bounds and the step of a binary32 and of a hexadecimal float, and the bounds of each float
    that its exact value and its rounded one break differently."""

    def add(target: str, group: str, text: str, options: dict) -> None:
        w.case(cases, "choice-constraints", f"{target}{group}", target, text, options)

    for target, texts, switches, one in [
        ("binary32", CONSTRAINT_TEXTS, ALL_ON, "1"),
        *((target, HEX_CONSTRAINT_TEXTS, JSON, "0x1p0") for target in HEX_FLOATS),
    ]:
        for bounds, text in itertools.product(CONSTRAINT_OPTIONS, texts):
            add(target, "", text, {**switches, **bounds})
        for bounds in NO_PARSER:
            w.refused(cases, "choice-constraints", f"{target}.refused", target, bounds)
        for bounds in COHERENT:
            add(target, ".coherent", one, bounds)
    for text, bounds in INFINITY_BOUNDS:
        add("binary32", ".infinities", text, {"allow_special_values": True, **bounds})
    for text, bounds in NEGATIVE_BASED:
        add("binary32", ".negative-based", text, {"allow_radix_prefixes": True, **bounds})
    for text in ("1e-99999999999", "-1e-99999999999"):
        for bound in BOUNDS:
            bounds = {bound: "3" if bound == "multiple_of" else "10"}
            add("binary32", ".far-exponent", text, bounds)
    for target, (text, bounds) in itertools.product(HEX_FLOATS, HEX_FAR_BOUNDS):
        add(target, ".far-exponent", text, bounds)
    for text, step in [("0", "10"), ("0.0", "3"), ("0", "1e3"), ("0.0", "1e3")]:
        add("binary32", ".zero-step", text, {"multiple_of": step})
    for target in HEX_FLOATS:
        for text, step in [("0x0p0", "10"), ("0x0.0p0", "3"), ("0x0p0", "1e3")]:
            add(target, ".zero-step", text, {"multiple_of": step})
    for target, text, bounds in EXACT_BOUNDS:
        add(target, ".exact", text, bounds)


# The point each float overflows at, halfway between its greatest finite value and the next power of
# two, and that greatest value.
HALF64, TOP64 = str(2**1024 - 2**970), str(2**1024 - 2**971)
HALF32, TOP32 = str(2**128 - 2**103), str(2**128 - 2**104)


def below(point: str) -> str:
    return str(int(point) - 1)


# Texts of a magnitude at the point and either side of it, to be read of each sign: below it, then at
# it and past it.
EDGES = {
    "binary64": (
        [TOP64, below(HALF64), below(HALF64) + ".999999999999999999999", "1.7976931348623158e308",
         "1e308", "0x" + "f" * 13 + "b" + "f" * 242],
        [HALF64, HALF64 + ".000000000000000000001", "1.7976931348623159e308", "1e309", "1e999",
         "1e99999999999999999999", "0x" + "f" * 13 + "c" + "0" * 242],
    ),
    "binary32": (
        [TOP32, below(HALF32), below(HALF32) + ".999999999999999999999", "3.4028235e38",
         "0xffffff7fffffffffffffffffffffffff"],
        [HALF32, HALF32 + ".000000000000000000001", "3.4028236e38", "1e39", "1e99999999999999999999",
         "0xffffff80000000000000000000000000"],
    ),
    "hex-float32": (
        ["0x1.fffffep127", "0x1.fffffefffffffffffffffp127", "0x.8p128", "0x1" + "0" * 32 + "p-1"],
        ["0x1.ffffffp127", "0x1.ffffff00000000000001p127", "0x1p128", "0x.8p129",
         "0x1" + "0" * 32 + "p0", "0x1p99999999999999999999"],
    ),
    "hex-float": (
        ["0x1.fffffffffffffp1023", "0x1.fffffffffffff7ffffffffffffffp1023", "0x.8p1024",
         "0x1" + "0" * 256 + "p-1"],
        ["0x1.fffffffffffff8p1023", "0x1.fffffffffffff80000000000001p1023", "0x1p1024", "0x.8p1025",
         "0x1" + "0" * 256 + "p0", "0x1p99999999999999999999"],
    ),
}  # fmt: skip

# Zeros of every exponent, and texts at and below half of the least float, which are read to a zero.
ZEROS = {
    "binary64": ["0", "0e99999999999999999999", "1e-400", "2e-324", "1e-99999999999999999999"],
    "binary32": ["0", "0e99999999999999999999", "1e-46", "7e-46", "1e-99999999999999999999"],
    "hex-float32": ["0x0p0", "0x0p99999999999999999999", "0x1p-150", "0x1p-99999999999999999999"],
    "hex-float": ["0x0p0", "0x0p99999999999999999999", "0x1p-1075", "0x1p-99999999999999999999"],
}

# Texts that overflow, beside a bound past the greatest float: one below the bound, one that is it and
# one above it. The last two of each are a multiple of 10 and of 3 alone.
PAST = {
    "binary64": ("1e400", "1e350", "1e400", "1e999", "1e999", "3e999"),
    "binary32": ("1e50", "1e45", "0.1e51", "1e60", "1e60", "3e60"),
    "hex-float": (str(2**1100), "0x1p1099", "0x1p1100", "0x1p1101", "0xAp1100", "0x3p1100"),
    "hex-float32": (str(2**200), "0x1p199", "0x1p200", "0x1p201", "0xAp200", "0x3p200"),
}


def choice_overflow(w: Writer) -> None:
    name = "choice-overflow"
    cases = w.family(
        name,
        "A finite text past the greatest float, read to a binary64, a binary32 and a hexadecimal"
        " float: the infinity it rounds to, or its refusal under refuse_overflow, either side of the"
        " point halfway to the next power of two; the zeros and the special values, which that option"
        " does not refuse; and the bounds, which judge the text's exact value.",
    )
    refuse = {"refuse_overflow": True}
    for target in FLOATS:
        narrow = target in ("binary32", "hex-float32")
        half, top = (HALF32, TOP32) if narrow else (HALF64, TOP64)
        under, over = EDGES[target]
        at_half, past_half = over[:2]
        one = "0x1p0" if target in HEX_FLOATS else "1"
        based = {"allow_radix_prefixes": True}

        def add(group: str, text: str, options: dict, target: str = target) -> None:
            w.case(cases, name, f"{target}.{group}", target, text, options)

        for option, group in [(JSON, "read"), (refuse, "refused")]:
            for text, sign in itertools.product(under + over, ("", "-")):
                needs = based if re.fullmatch("0x[0-9a-f]*", text) else {}
                add(group, sign + text, {**needs, **option})
        for text, sign in itertools.product(ZEROS[target], ("", "-")):
            add("zero", sign + text, refuse)

        # The length and the form come before the overflow, and the overflow before the bounds.
        far = "0x1p9999" if target in HEX_FLOATS else "1e9999"
        add("order", far + "x", refuse)
        add("order", far + ".5", refuse)
        add("order", far[:-4], refuse)
        add("order", far, {**refuse, "min_length": 9})
        for bounds, sign in [({"max": "10"}, ""), ({"exclusive_max": half}, ""), ({"min": "0"}, "-"),
                             ({"exclusive_min": "-" + half}, "-"), ({"multiple_of": "7"}, ""),
                             ({"min": "1e8192"}, ""), ({"max": "1e8192"}, "")]:  # fmt: skip
            add("order", sign + past_half, {**refuse, **bounds})
        for bounds in [{"max": "0.5"}, {"min": "2"}, {"multiple_of": "3"}, {"max": "1"}]:
            add("order", one, {**refuse, **bounds})

        if target not in HEX_FLOATS:
            # A hexadecimal float is no number, and no overflow.
            add("order", "0x1p9999", refuse)
            add("order", "0x1p9999", {**ALL_ON, **refuse})

        # A bound judges the exact value, so one past the greatest float admits an overflow.
        bound, less, same, more, tens, threes = PAST[target]
        for text in (less, same, more):
            for options in [JSON, refuse]:
                add("past-bound", text, {"max": bound, **options})
                add("past-bound", "-" + text, {"min": "-" + bound, **options})
            for low, high in [("exclusive_min", "exclusive_max"), ("max", "min")]:
                add("past-bound", text, {high: bound})
                add("past-bound", "-" + text, {low: "-" + bound})
        # One bound alone holds one side.
        add("past-bound", "-" + more, {"max": "10"})
        add("past-bound", more, {"min": "0"})
        for text, step in [(tens, "10"), (tens, "3"), (threes, "3"), (more, "1e8192")]:
            add("step", text, {"multiple_of": step})

        # A bound at the halfway point, and at the greatest float.
        for text in (under[1], at_half, past_half):
            for low, high in [("exclusive_min", "exclusive_max"), ("min", "max")]:
                add("at-halfway", text, {high: half})
                add("at-halfway", "-" + text, {low: "-" + half})
        for text in (under[0], under[1], at_half):
            add("at-greatest", text, {"max": top})
            add("at-greatest", "-" + text, {"min": "-" + top})

    # A special value is read under the option, where the grammar admits it and no bound refuses it.
    for target in ("binary64", "binary32"):
        special = {"allow_special_values": True, **refuse}
        bound = PAST[target][0]
        for text in [".inf", "-.inf", ".infinity", ".nan"]:
            w.case(cases, name, f"{target}.special", target, text, special)
            w.case(cases, name, f"{target}.special", target, text, refuse)
        for text, bounds in [(".inf", {"max": bound}), (".inf", {"min": bound}),
                             ("-.inf", {"min": "-" + bound}), ("-.inf", {"max": "-" + bound}),
                             (".inf", {"multiple_of": "10"}), (".nan", {"max": bound}),
                             (".nan", {"min": "0"})]:  # fmt: skip
            w.case(cases, name, f"{target}.special", target, text, {**special, **bounds})


def choice_binary64_text(w: Writer) -> None:
    cases = w.family(
        "choice-binary64-text",
        "The special binary64 values written in the grammar's own"
        " spelling, .nan, +.inf and -.inf, which every switch on reads back.",
    )
    for value, text in [(float("nan"), ".nan"), (float("inf"), "+.inf"), (float("-inf"), "-.inf")]:
        cases.append(
            {
                "id": w.next_id("choice-binary64-text", "special"),
                "format": "binary64-text",
                "value": bits(value),
                "written": text,
            }
        )
        assert grammar(ALL_ON).matches("number", text)


def module_tables(w: Writer) -> None:
    cases = w.family(
        "module-tables",
        "Texts first stated as one port's grammar tests, of which no"
        " port is the reference, read with every switch off and every one on, as number,"
        " rational and complex.",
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


# Decimal texts of more than 20 significant digits at a point halfway between two binary64 values,
# and beside it: 1 + 2^-53, 1 + 3 * 2^-53, 2^53 + 1, and half the smallest subnormal.
HALFWAY = [
    "1.00000000000000011102230246251565404236316680908203125",
    "1.00000000000000011102230246251565404236316680908203126",
    "1.00000000000000011102230246251565404236316680908203124",
    "1.00000000000000033306690738754696212708950042724609375",
    "1.00000000000000033306690738754696212708950042724609374",
    "9007199254740993.000000000000000000001",
    "9007199254740992.999999999999999999999",
    "-9007199254740993.0000000000000000000",
    "2.4703282292062327208828439643411068618252990130716238221279284125033775363510437593264991818081799618989828234772285886546332835517796989819938739800539093906315035659515570226392290858392449105184435931802849936536152500319370457678249219365623669863658480757001585769269903706311928279558551332927834338409351978015531246597263579574622766465272827220056374006485499977096599470454020828166226237857393450736339007967761930577506740176324673600968951340535537458516661134223766678604162159680461914467291840300530057530849048765391711386591646239524912623653881879636239373280423891018672348497668235089863388587925628302755995657524455507255189313690836254779186948667994968324049705821028513185451396213837722826145437693412532098591327667236328125e-324",
    "2.4703282292062327208828439643411068618252990130716238221279284125033775363510437593264991818081799618989828234772285886546332835517796989819938739800539093906315035659515570226392290858392449105184435931802849936536152500319370457678249219365623669863658480757001585769269903706311928279558551332927834338409351978015531246597263579574622766465272827220056374006485499977096599470454020828166226237857393450736339007967761930577506740176324673600968951340535537458516661134223766678604162159680461914467291840300530057530849048765391711386591646239524912623653881879636239373280423891018672348497668235089863388587925628302755995657524455507255189313690836254779186948667994968324049705821028513185451396213837722826145437693412532098591327667236328126e-324",
]  # fmt: skip

# Texts of the binary32 nearest their exact value, among them those that rounding first to a
# binary64 and then to a binary32 gets wrong, decimal kin of 1 + 2^-24; and the hexadecimal floats
# that no read to a number takes.
BINARY32_TEXTS = [
    "0", "-0", "1", "-1", "0.1", "1.5", "16777216", "16777217", "16777219", "3.4028235e38",
    "3.40282356779733661637539395458142568448e38", "3.40282356779733661637539395458142568447e38",
    "1e39", "-1e39", "1.4e-45", "7e-46", "7.1e-46", "1e-46", "-1e-46", "1e99999999999",
    "1e-99999999999", *HEX_BINARY32,
    "1.000000059604644775390625", "1.0000000596046447753906251", "1.0000000596046447753906249",
    "1.000000178813934326171875", "1.0000001788139343261718749", "",
    "1.", "0x1p", "1f", "0x1p0f", " 1", "+1", ".5", "1_0", ".nan", "0x1F",
]  # fmt: skip


def choice_binary32(w: Writer) -> None:
    cases = w.family(
        "choice-binary32",
        "Decimal texts and based integers read to the nearest binary32, rounded once from their exact"
        " value, with every switch off and every one on, and hexadecimal floats, which are refused.",
    )
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in BINARY32_TEXTS:
            w.case(cases, "choice-binary32", group, "binary32", text, options)
    for text in [".inf", "-.inf", "+.infinity", "0x1_0p-1_0", "1_000.5", "0b1", "0xFFFFFF1", "0o7"]:
        w.case(cases, "choice-binary32", "all-on", "binary32", text, ALL_ON)
    for text in BASED_BINARY32_TEXTS:
        options = {"allow_radix_prefixes": True}
        w.case(cases, "choice-binary32", "based", "binary32", text, options)


# Based integers of 25 significant bits and more: at, beside and either side of the point halfway
# between two binary32 values, within 64 bits and past them, and at the overflow threshold.
BASED_BINARY32_TEXTS = [
    "0x1000001000000001", "-0x1000001000000001", "0x1000001000000000", "0x1000000fffffffff",
    "0x10000010000000000000001", "0x10000010000000000000000", "0x1000000ffffffffffffffff",
    "0x3000003000000000000000000", "0o40000004000000000000000001",
    "0b1" + "0" * 23 + "1" + "0" * 60 + "1", "0b1" + "0" * 23 + "1" + "0" * 61,
    "0xffffff7fffffffffffffffffffffffff", "0xffffff80000000000000000000000000",
    "-0xffffff80000000000000000000000000", "-0x1F", "-0o17", "-0b1", "-0x0",
]  # fmt: skip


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
        if target in ("int64", "integer") and rng.random() < 0.5:
            options["allow_integral_decimals"] = True
        w.case(cases, "sampled", "numerals", target, text, options)


def run(count: int, cycle: str = "1234567890") -> str:
    """``count`` digits, ``cycle`` over and over, the first of them not zero."""
    return (cycle * (count // len(cycle) + 1))[:count]


HEX_CYCLE, OCTAL_CYCLE, BINARY_CYCLE = "123456789abcdefABCDEF0", "12345670", "10"
INTEGRAL = {"allow_integral_decimals": True}
RADIX = {"allow_radix_prefixes": True}


def fill(n: int, before: str, after: str = "", cycle: str = "1234567890") -> str:
    """A text of ``n`` characters, digits between ``before`` and ``after``."""
    return before + run(n - len(before) - len(after), cycle) + after


def separated(n: int) -> str:
    """A signed integer of ``n`` characters, a separator at every place one may stand."""
    text = "+" + "_".join(run(n // 2))
    return text + run(n - len(text))


def of_length(n: int) -> list[tuple[str, dict, str]]:
    """Texts of ``n`` characters, 100 or more, of every kind, for each format that reads a text: the
    format, the options it needs, and the text."""
    return [
        ("number", JSON, fill(n, "")),
        ("number", JSON, fill(n, "-12.")),
        ("number", JSON, fill(n, "1.", "e+10")),
        ("number", JSON, "1e-" + "0" * (n - 4) + "5"),
        ("number", RADIX, fill(n, "-0x", cycle=HEX_CYCLE)),
        ("number", RADIX, fill(n, "0o", cycle=OCTAL_CYCLE)),
        ("number", RADIX, fill(n, "0b", cycle=BINARY_CYCLE)),
        ("number", ALL_ON, separated(n)),
        ("rational", JSON, fill(n, "-" + run(60) + "/")),
        ("complex", JSON, fill(n, "-" + run(60) + ".25e-10+", "i")),
        ("complex", JSON, fill(n, "-", "j")),
        ("hex-float", JSON, fill(n, "-0x1.", "p-10", HEX_CYCLE)),
        ("binary32", JSON, fill(n, "-1.")),
        ("hex-float32", JSON, fill(n, "0x1.", "p+0", HEX_CYCLE)),
        ("int64", INTEGRAL, "7." + "0" * (n - 2)),
        ("int64", JSON, fill(n, "")),
        ("int64", JSON, fill(n, "1.")),
        ("integer", JSON, fill(n, "-")),
        ("integer", RADIX, "0x" + "f" * (n - 2)),
        ("binary64", JSON, fill(n, "1.")),
        ("binary64", JSON, fill(n, "", "e999")),
        ("decimal", JSON, fill(n, "-1.")),
    ]


# Texts read under a short limit with every switch on, at the limit and one past it: every character
# is counted, the signs, the points, the separators, the prefixes and the letters among them.
COUNTED = {
    "number": (4, ["1234", "12345", "1_23", "1_234", "+123", "+1234", "-123", "-1234", "1.23", "1.234",
                   ".123", ".1234", "1e23", "1e234", "1e+2", "1e-23", "0x1F", "0x1FF", "0o17", "0o177",
                   "0b10", "0b101", ".inf", ".nan", "-.inf", ".infinity"]),
    "rational": (4, ["1/23", "1/234", "12/34", "-1/2", "-1/23", "1/2_3"]),
    "complex": (4, ["1+2i", "1+23i", "-12j", "-123j", "1e2i", "1.5i", "-1.5i"]),
    "hex-float": (5, ["0x1p1", "0x1p10", "-0x1p1", "0x.8p1", "0x1P+1"]),
    "binary32": (5, ["1.234", "1.2345", "-1.23", "-1.234", "0x1p1", "0x1p+1", "0xFFF", "0xFFFF"]),
    "int64": (4, ["1234", "12345", "7.00", "7.000", "1.23", "1.234", "1e18", "1e99", ".inf", "0xff",
                  "0xfff", "-123", "-1234"]),
    "integer": (4, ["1234", "12345", "-123", "-1234", "0xff", "0xfff"]),
    "binary64": (5, ["1.234", "1.2345", "1e300", "1e999", "1e-99", "1e-999", ".nan"]),
    "decimal": (5, ["1.234", "1.2345", "1e999", "1e-99", "1e-999", ".nan"]),
}  # fmt: skip

READS = ("number", "rational", "complex", "hex-float", "binary32", *TARGETS)
SMILE = "\U0001f600"
WIDE = ("\u00e9", "\u20ac", SMILE)  # characters of two, three and four octets
HIGH, LOW = "\ud800", "\udc00"

# Texts of the default limit's length that no format reads, refused for their form; and of one
# character more, refused for their length, though nothing in them begins a number.
MALFORMED = [
    ("number", "a"), ("number", " "), ("number", "0"), ("number", "-"), ("number", SMILE),
    ("rational", "/"), ("complex", "i"), ("hex-float", "x"), ("binary64", "a"),
]  # fmt: skip

# Integral decimals whose value holds as many digits as the default limit, and more.
INTEGER_VALUES = ["1e127", "1e128", "-1e127", "-1e128", "1e700000000", "12e126", "12e127", "1.5e127",
                  "1.5e128", "10e126", "10e127", "100e126", "0.001e130", "0.001e131", "0e700000000",
                  "-0.0e99999999999", "1e18446744073709551617", "-1e18446744073709551617",
                  "10e-18446744073709551617", "1.5", "1e-128"]  # fmt: skip
LONG_BOUND = "1" + "0" * (UPPER - 1)

# Decimals of as many digits as the default limit when written out, and of more: large, small, signed
# and zero, of one digit and of several, a based integer among them, which is held to its text alone.
DECIMAL_VALUES = ["1e127", "1e128", "-1e127", "-1e128", "1e-127", "1e-128", "-1e-127", "-1e-128",
                  "12e126", "12e127", "1.5e127", "1.5e128", "15e-127", "15e-128", "10e126", "10e127",
                  "10e-127", "10e-128", "0.001e130", "0.001e131", "0.001e-124", "0.001e-125",
                  "1" * 100 + "e28", "1" * 100 + "e29", "1" * 100 + "e-127", "1" * 100 + "e-128",
                  "1" * 123 + "e-10", "1.5", "1000e-3",
                  "0e127", "0e128", "0e-127", "0e-128", "-0e-127", "-0e-128", "0.00", "-0.00", "0.00e1",
                  "0.00e2", "0.00e3", "0.00e-125", "0.00e-126", "0e3", "-0e3", "0e700000000",
                  "-0e700000000", "0e-80000000", "1e700000000", "1e-20000000", "1e-80000000",
                  "-1e-80000000", "1e2147483648", "1e2147483649", "1e18446744073709551617",
                  "1e-18446744073709551617", "0e18446744073709551617",
                  "0e-18446744073709551617"]  # fmt: skip
DECIMAL_SHORT = ["1e4", "1e5", "1e-4", "1e-5", "+1e4", "+1e5", "+1e-4", "+1e-5", ".5e-3", ".5e-4", "0e-4",
                 "0e-5", "0e9", "1_0e3", "1_0e4", ".0001", "0.001", ".00_1", "12345", "0x1F", "0xFFF",
                 "-0b11"]  # fmt: skip


def choice_length_limit(w: Writer) -> None:
    cases = w.family(
        LIMIT_FAMILY,
        "Texts at and past the length limit, 128 by default, set lower, set higher and to its"
        " upper bound, and at, below and past a least length, refused for their length before their"
        " form is read; texts beyond ASCII, whose length is their code points; an integer and a"
        " decimal of more digits than the limit; a scan, which is held to no length; and options"
        " on the length that build no grammar.",
    )

    def add(group: str, fmt: str, text: str, options: dict) -> None:
        w.case(cases, LIMIT_FAMILY, group, fmt, text, options)

    n = MAX_LENGTH
    for fmt, options, text in of_length(n):
        add("default.at", fmt, text, options)
    for fmt, options, text in of_length(n + 1):
        add("default.past", fmt, text, options)
    for fmt, (limit, texts) in COUNTED.items():
        integral = INTEGRAL if fmt in ("int64", "integer") else {}
        for text in texts:
            add("counted", fmt, text, {**ALL_ON, **integral, "max_length": limit})
    # A special value past the limit is refused for its length, and not for being one.
    for fmt in ("int64", "integer", "decimal"):
        add("counted", fmt, ".infinity", {**ALL_ON, "max_length": 4})

    for fmt in READS:
        malformed(add, fmt)
    for fmt, character in MALFORMED:
        if character.isascii():
            add("malformed-all", fmt, character * n, JSON)
        add("malformed-all", fmt, character * (n + 1), JSON)
    for text in ["a" * (UPPER + 1), run(n - 1) + ".", run(n) + ".", run(n - 2) + "e+", run(n - 1) + "e+",
                 run(64) + "x" + run(n - 65), run(64) + "x" + run(n - 64), "0" + run(n - 1),
                 "0" + run(n)]:  # fmt: skip
        add("malformed", "number", text, JSON)
    add("supplementary", "number", SMILE + run(n), JSON)

    for text in INTEGER_VALUES:
        add("integer-value", "integer", text, INTEGRAL)
    for text in ["1e128", "1e700000000"]:
        add("integer-value", "integer", text, JSON)
    for text in ["1e3", "1e4", "10e2", "10e3", ".5e4", ".5e5", "-1e3", "-1e4", "0e99", "0xff", "1e-1"]:  # fmt: skip
        add("integer-value", "integer", text, {**ALL_ON, **INTEGRAL, "max_length": 4})
    for text in DECIMAL_VALUES:
        add("decimal-value", "decimal", text, JSON)
    for text in DECIMAL_SHORT:
        add("decimal-value", "decimal", text, {**ALL_ON, "max_length": 5})
    for text in ["0x" + "f" * (n - 2), "-0x" + "f" * (n - 3), "0o" + "7" * (n - 2)]:
        add("decimal-value", "decimal", text, RADIX)
    for text in ["1e1023", "1e1024", "-1e1023", "-1e1024", "1e-1023", "1e-1024", "-1e-1023", "-1e-1024",
                 "0e1024", "0e-1023", "0e-1024", "1e-80000000"]:  # fmt: skip
        add("decimal-value", "decimal", text, {"max_length": UPPER})
    add("decimal-value", "decimal", "0x" + "f" * (UPPER - 2), {**RADIX, "max_length": UPPER})
    # The digits are judged before the bounds.
    for bounds, text in [({"max": "10"}, "1e127"), ({"max": "10"}, "1e128"), ({"min": "0"}, "-1e127"),
                         ({"min": "0"}, "-1e128"), ({"min": "0", "max": "100"}, "1e-127"),
                         ({"min": "0", "max": "100"}, "1e-80000000"), ({"multiple_of": "1"}, "1e-127"),
                         ({"multiple_of": "1"}, "1e-128"), ({"min": "1"}, "0e-127"),
                         ({"min": "1"}, "0e-128"), ({"min": "1"}, "0e128"),
                         ({"multiple_of": "3"}, "0e128")]:  # fmt: skip
        add("decimal-bound", "decimal", text, bounds)
    for bounds, text in [({"max": "10"}, "1e127"), ({"max": "10"}, "1e128"),
                         ({"max": "10"}, "1e700000000"), ({"min": "0"}, "-1e127"),
                         ({"min": "0"}, "-1e128"), ({"multiple_of": "3"}, "1e127"),
                         ({"multiple_of": "3"}, "1e128"), ({"max": "10"}, "1.5"),
                         ({"min": LONG_BOUND}, "1e127"), ({"min": LONG_BOUND}, "1e128")]:  # fmt: skip
        add("integer-bound", "integer", text, {**INTEGRAL, **bounds})
    for fmt in TARGETS:
        add("bound", fmt, run(n), {"max": "10"})
        add("bound", fmt, run(n + 1), {"max": "10"})
        add("long-bound", fmt, "1", {"min": LONG_BOUND})
        add("long-bound", fmt, "1", {"exclusive_max": LONG_BOUND})
    for fmt in TARGETS:
        add("long-bound", fmt, run(n), {"min": LONG_BOUND})
        add("long-bound", fmt, run(n + 1), {"min": LONG_BOUND})
    for text in ["1e128", "1e700000000"]:
        add("exponent-alone", "int64", text, INTEGRAL)
        for fmt in ("number", "binary32", "binary64", "decimal"):
            add("exponent-alone", fmt, text, JSON)
    for text in ["1e-128", "1e-80000000", "-1e-80000000"]:
        for fmt in ("number", "binary32", "binary64"):
            add("exponent-alone", fmt, text, JSON)

    for fmt, options, text in of_length(n + 1):
        add("higher", fmt, text, {**options, "max_length": n + 1})
    for fmt, options, text in of_length(n + 2):
        add("higher", fmt, text, {**options, "max_length": n + 1})
    for text in ["1e128", "1e129"]:
        add("higher", "integer", text, {**INTEGRAL, "max_length": n + 1})
    for fmt, options, text in of_length(UPPER) + of_length(UPPER + 1):
        add("higher", fmt, text, {**options, "max_length": UPPER})
    for text in ["1e1023", "1e1024"]:
        add("higher", "integer", text, {**INTEGRAL, "max_length": UPPER})
    for text, options in [(run(n + 1), JSON), (run(UPPER + 1) + ",", JSON), (run(n + 1) + ".x", JSON),
                          (run(n + 1) + ".", JSON), ("-" + run(n) + "e+10]", JSON), ("12," + "x" * n, JSON),
                          ("x" * (n + 1), JSON), ("0x" + run(n, HEX_CYCLE) + ",", RADIX),
                          ("12345,", {"max_length": 2}), ("1.2x", {"max_length": 1})]:  # fmt: skip
        add("scan", "scan", text, options)

    for fmt, limits in [*((fmt, (0, -1)) for fmt in (*READS, "scan")), ("number", (-n, INT_MIN))]:
        for limit in limits:
            w.refused(cases, LIMIT_FAMILY, "refused", fmt, {"max_length": limit})
    least(w, cases, add)
    octets(add)
    # The length before the overflow, and the overflow before a bound.
    for fmt, text in [("binary64", "1e999"), ("binary32", "1e999"), ("hex-float", "0x1p9999")]:
        overflow(add, fmt, text)
    hex_float32(w, cases, add)
    # Octets that are no UTF-8, each maximal subpart one of the length, as the U+FFFD that replaces it.
    e_acute = "\u00e9".encode()
    for fmt, options, text in of_length(n):
        w.octets(cases, LIMIT_FAMILY, "no-utf8", fmt, text.encode() + b"\xbf", options)
    for fmt in (*READS, "hex-float32"):
        past = [b"\xbf" * (n + 1), b"\xff" * (n + 1), e_acute * n + b"\xbf"]
        for text in past:
            w.octets(cases, LIMIT_FAMILY, "no-utf8", fmt, text)
        for text in (b"12\xbf", b"\xbf" * 3, e_acute * 2 + b"\xbf"):
            w.octets(cases, LIMIT_FAMILY, "no-utf8", fmt, text, {"min_length": 4})
            w.octets(cases, LIMIT_FAMILY, "no-utf8", fmt, text, {"max_length": 2})
    for text in (run(UPPER).encode() + b"\xbf", b"\xbf" * (UPPER + 1)):
        w.octets(cases, LIMIT_FAMILY, "no-utf8", "number", text, {"max_length": UPPER})
    code_points(w, cases)


Add = Callable[[str, str, str, dict], None]


def malformed(add: Add, fmt: str) -> None:
    n = MAX_LENGTH
    add("malformed-first", fmt, "x" + run(n - 1), JSON)
    add("malformed-first", fmt, "x" + run(n), JSON)
    add("malformed-last", fmt, run(n - 1) + "#", JSON)
    add("malformed-last", fmt, run(n) + "#", JSON)
    # A text beyond ASCII, past the limit in characters and in octets.
    add("supplementary", fmt, run(n) + SMILE, JSON)


def overflow(add: Add, fmt: str, text: str) -> None:
    for limit in (len(text), len(text) - 1):
        options = {"refuse_overflow": True, "max": "10", "max_length": limit}
        add("overflow", fmt, text, options)


def hex_float32(w: Writer, cases: list[dict], add: Add) -> None:
    """The cases of a length that READS have, of a hexadecimal float read to a binary32. They come
    last in each group, so that no other id moves."""
    fmt = "hex-float32"
    limit, texts = COUNTED["hex-float"]
    for text in [*texts, "0x1p+1"]:
        add("counted", fmt, text, {**ALL_ON, "max_length": limit})
    malformed(add, fmt)
    for limit in (0, -1):
        w.refused(cases, LIMIT_FAMILY, "refused", fmt, {"max_length": limit})
    about_six(add, fmt, (*SIZED["hex-float"], "0x1p-10"))
    for group, options, counts in SIZES:
        sizes(add, group, options, counts, (fmt,))
    no_length(w, cases, fmt)
    wide_texts(add, fmt)
    overflow(add, fmt, "0x1p9999")


# Texts of five, six and seven characters, each of its format.
SIZED = {
    "number": ("12.34", "12.345", "123.456"),
    "rational": ("12/34", "12/345", "123/456"),
    "complex": ("1+23i", "12+34i", "12+345i"),
    "hex-float": ("0x1p1", "0x1p10", "0x1p100"),
    "binary32": ("1.5e1", "1.5e10", "0x1p-10"),
    "int64": ("12345", "-12345", "1234567"),
    "integer": ("12345", "-12345", "1234567"),
    "binary64": ("1.5e1", "1.5e10", "1.5e100"),
    "decimal": ("1.5e1", "1.5e10", "1.5e100"),
}

# Options on the length that admit nothing, and options past the upper bound.
NO_LENGTH = [{"min_length": -1}, {"min_length": 3, "max_length": 2}, {"min_length": MAX_LENGTH + 1}]
PAST_UPPER = [{"max_length": UPPER + 1}, {"min_length": UPPER + 1, "max_length": UPPER + 1}]


# The lengths asked under options that leave the default, that hold a range, and at the upper bound.
SIZES = [
    ("least-default", {"min_length": 5}, (MAX_LENGTH, MAX_LENGTH + 1)),
    ("least-default", {"min_length": 200, "max_length": 300}, (199, 200, 300, 301)),
    (
        "upper-bound",
        {"min_length": UPPER, "max_length": UPPER},
        (UPPER - 1, UPPER, UPPER + 1),
    ),
]


def sizes(
    add: Add, group: str, options: dict, counts: tuple[int, ...], formats: tuple[str, ...]
) -> None:
    for fmt in formats:
        for count in counts:
            needed, text = next((o, t) for f, o, t in of_length(count) if f == fmt)
            add(group, fmt, text, {**needed, **options})


def about_six(add: Add, fmt: str, texts: tuple[str, ...]) -> None:
    for options in [{"min_length": 6}, {"min_length": 6, "max_length": 6}]:
        for text in texts:
            add("least", fmt, text, options)
    # A text of no form, of the wrong length and then of a right one.
    for options in [{"min_length": 5}, {"min_length": 4, "max_length": 4}]:
        add("least-malformed", fmt, "x123", options)
    for options in [{"min_length": 1}, {"min_length": 0}]:
        add("least-empty", fmt, "", options)


def no_length(w: Writer, cases: list[dict], fmt: str) -> None:
    for options in NO_LENGTH:
        w.refused(cases, LIMIT_FAMILY, "least-refused", fmt, options)
    for options in PAST_UPPER:
        w.refused(cases, LIMIT_FAMILY, "upper-bound-refused", fmt, options)


def least(w: Writer, cases: list[dict], add: Add) -> None:
    """The cases of a least length, alone and beside a greatest."""
    n = MAX_LENGTH
    for fmt, texts in SIZED.items():
        about_six(add, fmt, texts)
    for options, text in [({"min_length": 0}, "1"), ({"max_length": 1}, "1"),
                          ({"min_length": 0, "max_length": 1}, "1")]:  # fmt: skip
        add("least", "number", text, options)
    # The length before the type and before a bound.
    for fmt, text in [("int64", "1.5"), ("integer", "1e999"), ("decimal", ".inf"), ("binary64", "1e999")]:  # fmt: skip
        add("least-first", fmt, text, {"allow_special_values": True, "min_length": 6})
        add("least-first", fmt, "99", {"max": "10", "min_length": 3})

    # A least length leaves the default, and one past it needs a greatest beside it.
    *within, (group, options, counts) = SIZES
    for each in within:
        sizes(add, *each, READS)
    for count in (n - 1, n, n + 1):
        add("least-default", "number", run(count), {"min_length": n})
    sizes(add, group, options, counts, READS)

    # An integer's digits are held to the greatest length, and not to the least.
    for text, options in [("1e1", {"min_length": 3}), ("1e9", {"min_length": 5}), ("1e128", {"min_length": 5}),
                          (fill(200, "1.", "e299", "0"), {"min_length": 200, "max_length": 300}),
                          (fill(200, "1.", "e300", "0"), {"min_length": 200, "max_length": 300})]:  # fmt: skip
        add("least-integer", "integer", text, {**INTEGRAL, **options})

    for options in [{"min_length": 50}, {"min_length": 1, "max_length": 2}]:
        add("least-scan", "scan", "123,", options)
        add("least-scan", "scan", "1.x", options)
    add("upper-bound", "scan", run(UPPER + 1) + ",", {"max_length": UPPER})

    for fmt in (*READS, "scan"):
        no_length(w, cases, fmt)


# Each end of a decimal's exponent and one past it, of either sign and with more than one digit; the
# values of more digits written out than the default length; exponents past an int64;
# zeros, whose exponent is clamped; the switches, the length and the bounds beside the range.
EXPONENT_TEXTS = {
    "upper": ["1e6144", "-1e6144", "9.99e6144", "-9.99e6144", "9." + "9" * 39 + "e6144", "10e6143",
              "0.1e6145", "0.001e6147", "1e6145", "-1e6145", "10e6144", "0.1e6146", "99999e6140",
              "99999e6141"],
    "lower": ["1e-6143", "-1e-6143", "1e-6144", "1e-6176", "-1e-6176", "1.5e-6176", "10e-6177",
              "0.1e-6175", "0.0001e-6172", "1e-6177", "-1e-6177", "9.99e-6177", "0.1e-6176",
              "0.0001e-6173"],
    "default-length": ["1e200", "-1e200", "1e-200", "1e1024", "-1e1024", "1e-1024", "1.5e1024",
                       "1e4932"],
    "far": ["1e9007199254740993", "-1e9007199254740993", "1e-9007199254740993",
            "-1e-9007199254740993", "1e18446744073709551617", "1e-18446744073709551617"],
    "zero": ["0e9007199254740993", "-0e9007199254740993", "0e-9007199254740993",
             "-0e-9007199254740993", "0e-6176", "0e-6177", "0.000e-6173", "0.000e-6174", "0e6145",
             "-0.0e-99999999999"],
}  # fmt: skip
EXPONENT_OPTIONS = {
    "all-on": [(text, ALL_ON) for text in ("1e6144", "1e6145", "1e-6177", "-1e-6177")],
    "options": [*((text, ALL_ON) for text in ("+1e6_144", "+1e6_145", ".1e-6_175", ".1e-6_176")),
                ("1e6145", {"max_length": 5}), ("1e6145", {"max_length": 6}),
                ("1e6144", {"max_length": 6})],
    "bound": [("1e6145", {"max": "10"}), ("-1e6145", {"min": "0"}), ("1e6145", {"multiple_of": "3"}),
              ("1e-6177", {"exclusive_min": "0"}), ("1e-6177", {"multiple_of": "1"}),
              ("1e6144", {"max": "10"}), ("-1e6144", {"min": "0"}), ("1e6144", {"multiple_of": "3"}),
              ("1e6144", {"max": "1e8192"}), ("1e6144", {"multiple_of": "1e6144"}),
              ("1e-6176", {"exclusive_min": "0"}), ("1e-6176", {"multiple_of": "1e-8192"}),
              ("1e-6176", {"multiple_of": "1"}), ("0e-9007199254740993", {"min": "0", "max": "0"})],
}  # fmt: skip
# The order of judgement: the length, then the form, then the exponent, then the bounds. A malformed
# text is refused for its form whatever its exponent; one step inside each end is read.
EXPONENT_ORDER = [
    ("1e6145x", JSON), ("1e6145x", {"max_length": 6}), ("+1e6145", JSON), ("1.e6145", JSON),
    ("01e6145", JSON), ("1e6145_", {"allow_separators": True}), ("1e6143", JSON),
    ("1e-6175", JSON), ("-1e6143", JSON), ("-1e-6175", JSON),
]  # fmt: skip
INTEGER_EXPONENTS = [*((text, INTEGRAL) for text in ("1e127", "1e128", "1e129", "-1e129", "1e200", "1e6144")),
                     *((text, {**INTEGRAL, "max_length": UPPER})
                       for text in ("1e1023", "1e1024", "1e6144", "1e9007199254740993"))]  # fmt: skip


def choice_decimal_exponent(w: Writer) -> None:
    cases = w.family(
        EXPONENT_FAMILY,
        "The exponent of an exact decimal, held to IEEE 754 decimal128's, its subnormals among"
        " them: the power of ten of a value's leading digit, from -6,176 to 6,144, whatever its"
        " digits written out; each end and one past it, of either sign; values of more digits"
        " written out than the default length, read at it; exponents past an int64; a zero of any"
        " exponent, whose exponent is held to -6,176 to 0; the range under the options and before"
        " the bounds, after the length and the form; and an integer, which keeps the limit on its digits written out.",
    )
    for group, texts in EXPONENT_TEXTS.items():
        for text in texts:
            w.case(cases, EXPONENT_FAMILY, group, "decimal", text, JSON)
    for group, pairs in EXPONENT_OPTIONS.items():
        for text, options in pairs:
            w.case(cases, EXPONENT_FAMILY, group, "decimal", text, options)
    for text, options in EXPONENT_ORDER:
        w.case(cases, EXPONENT_FAMILY, "order", "decimal", text, options)
    for text, options in INTEGER_EXPONENTS:
        w.case(cases, EXPONENT_FAMILY, "integer", "integer", text, options)


def wide(count: int, character: str) -> str:
    """A text of ``count`` code points, ``character`` after as many digits as its octets leave over
    from ``count``."""
    size = len(character.encode("utf-8"))
    return run(count % size) + character * (count - count % size)


def wide_texts(add: Add, fmt: str) -> None:
    for character in WIDE:
        for count in (MAX_LENGTH, MAX_LENGTH + 1):
            add("octets", fmt, wide(count, character), JSON)
        for count in (11, 12, 13):
            add("octets", fmt, wide(count, character), {"min_length": 12, "max_length": 12})


def lead_pairs() -> list[str]:
    """The first and the last character that each octet from C2 to F4 begins in UTF-8, by the Unicode
    Standard's Table 3-7: 102 characters, of 256 octets."""
    pairs = []
    for lead in range(0xC2, 0xF5):
        least = {0xE0: 0xA0, 0xF0: 0x90}.get(lead, 0x80)
        greatest = {0xED: 0x9F, 0xF4: 0x8F}.get(lead, 0xBF)
        after = (lead >= 0xE0) + (lead >= 0xF0)
        first = bytes([lead, least]) + b"\x80" * after
        last = bytes([lead, greatest]) + b"\xbf" * after
        pairs.append((first + last).decode())
    return pairs


def octets(add: Add) -> None:
    """Texts beyond ASCII, whose length is their code points and not their octets. None is of a
    format, so each is refused for its length or, within the limits, for its form."""
    n = MAX_LENGTH
    for fmt in READS:
        wide_texts(add, fmt)
    for character in WIDE:
        # One character beyond ASCII, the last.
        for count in (n, n + 1):
            add("octets-last", "number", run(count - 1) + character, JSON)
        for count in (UPPER, UPPER + 1):
            add("octets-upper", "number", wide(count, character), {"max_length": UPPER})
        for count in (UPPER - 1, UPPER):
            options = {"min_length": UPPER, "max_length": UPPER}
            add("octets-upper", "number", wide(count, character), options)
    # A lone surrogate counts one.
    for text in [run(n - 1) + HIGH, run(n) + HIGH, run(2) + LOW * (n - 2), LOW * (n + 1)]:
        add("octets-lone", "number", text, JSON)
    for text in [run(10) + HIGH, run(11) + HIGH, run(12) + HIGH]:
        add("octets-lone", "number", text, {"min_length": 12, "max_length": 12})
    # Each character an octet from C2 to F4 begins counts one, however many octets it is.
    every = "1" + "".join(lead_pairs())
    octets = len(every.encode())
    every += run(octets - len(every))
    for fmt in READS:
        for count in (octets, octets - 1):
            add("lead", fmt, every, {"max_length": count})


def code_points(w: Writer, cases: list[dict]) -> None:
    """Octets at a limit and one past it in code points, each maximal subpart of a character cut
    short one."""
    n = MAX_LENGTH
    for fmt in READS:
        for octets in (b"\xe2\x82" * n, b"\xe2\x82" * (n + 1), b"\xbf" * n):
            w.octets(cases, LIMIT_FAMILY, "code-points", fmt, octets)
        for octets in (b"\xf0\x9f\x98" * 3, b"\xf0\x9f\x98" * 4, b"\xf0\x9f\x98" * 5):
            options = {"min_length": 4, "max_length": 4}
            w.octets(cases, LIMIT_FAMILY, "code-points", fmt, octets, options)


# The digit one of four scripts, which no place for a digit refuses for its value: Arabic-Indic,
# Osmanya, which is beyond the BMP, fullwidth and Devanagari.
ONES = ("\u0661", "\U000104a1", "\uff11", "\u0967")
# What is no decimal digit, and what some hosts' tests take for one: a superscript two, and a
# fullwidth letter, which Java's Character.digit reads as a hexadecimal digit.
SUPERSCRIPT, LETTER = "\u00b2", "\uff21"
# Texts with a digit in each place, which each format reads: with every switch off, and on.
PLACES = {
    "number": (["-12.34e+56", "12e34", "12"],
               ["12.34e56", "+1_2.3_4e-5_6", ".1_2e3_4", "1_2e3_4", "1_2", "0x12", "0x1_2", "0o1_2",
                "-0b1_1"]),
    "rational": (["-12/34"], ["+1_2/3_4"]),
    "complex": (["-12.34e56+12.34e-56i", "12.34e56j"],
                ["1_2.3_4e5_6+.1_2e3_4i", ".1_2e3_4-1_2.3_4e5_6j", "1_2.3_4e5_6i", ".1_2e3_4i"]),
    "hex-float": (["0x12.34p56", "-0x.12p-34", "0x12p34"], ["0x1_2.3_4p5_6", "+0x.1_2p+3_4"]),
}  # fmt: skip


def placed(text: str, character: str) -> Iterator[str]:
    """``text`` with ``character`` in place of each digit in turn, that of a radix prefix apart."""
    start = re.match(r"[+-]?(?:0[xob])?", text).end()
    for at in range(start, len(text)):
        if text[at].isdigit():
            yield text[:at] + character + text[at + 1 :]


def other_digits(w: Writer) -> None:
    name = "other-digits"
    cases = w.family(
        name,
        "A digit of another script, a superscript and a fullwidth letter in each place of a digit,"
        " refused there as any character that no number holds, and a scan's end.",
    )

    def add(
        group: str, fmt: str, texts: list[str], characters: Iterable[str], options=None
    ) -> None:
        for text in texts:
            for character in characters:
                for other in placed(text, character):
                    w.case(cases, name, group, fmt, other, options)

    for fmt, rule in [("number", "number"), ("scan", "number"), ("rational", "rational"),
                      ("complex", "complex"), ("hex-float", "hex-float"),
                      ("hex-float32", "hex-float")]:  # fmt: skip
        strict, wide = PLACES[rule]
        add(f"strict.{fmt}", fmt, strict, ONES)
        add(f"all-on.{fmt}", fmt, wide, ONES[:2], ALL_ON)
    for fmt in (*TARGETS, "binary32"):
        add(f"strict.{fmt}", fmt, ["12.34e56", "12"], ONES[:2])
    for fmt in ("number", "scan"):
        add(f"superscript.{fmt}", fmt, ["12.34e56"], [SUPERSCRIPT])
        add(f"letter.{fmt}", fmt, ["0x12"], [LETTER], ALL_ON)
    for fmt in HEX_FLOATS:
        add(f"letter.{fmt}", fmt, ["0x12.34p56"], [LETTER])


# A bound above zero, and for each kind of read the texts that equal it, then those beside it, above
# and below, nearer than a float tells apart.
HEX_AT = [("1", ["0x1p0", "0x10p-4", "0x1.0000000000001p0", "0x1.00000000000000001p0",
                 "0x0.fffffffffffff8p0", "0x0.ffffffffffffffffp0"]),
          ("0.1875", ["0x1.8p-3", "0x1.80000000000000001p-3", "0x1.7ffffffffffffffffp-3"]),
          ("9007199254740993", ["0x20000000000001p0", "0x20000000000001.1p0", "0x20000000000000.fp0"])]  # fmt: skip
DECIMALS_AT = [("1", ["1", "1.0", "10e-1", "1.00000000000000000000000001", "0.99999999999999999999999999"]),
               ("0.1875", ["0.1875", "1875e-4", "0.18750000000000000000000001", "0.18749999999999999999999999"]),
               ("9007199254740993", ["9007199254740993", "9007199254740993.1", "9007199254740992.9"])]  # fmt: skip
INTEGERS_AT = [("1", ["1", "2", "0"]), ("9007199254740993", ["9007199254740993", "9007199254740994", "9007199254740992"]),
               ("9223372036854775806", ["9223372036854775806", "9223372036854775807", "9223372036854775805"])]  # fmt: skip
SPELLED_AT = [("1.0", {"allow_integral_decimals": True}), ("10e-1", {"allow_integral_decimals": True}),
              ("0x1", {"allow_radix_prefixes": True})]  # fmt: skip


def at_a_bound(w: Writer) -> None:
    name = "at-a-bound"
    cases = w.family(
        name,
        "A value equal to its bound and the values beside it, of each sign and about zero, under"
        " each of the four bounds, in every typed read.",
    )

    def add(fmt: str, bound: str, text: str, options=None) -> None:
        for option in ("min", "exclusive_min", "max", "exclusive_max"):
            w.case(cases, name, fmt, fmt, text, {**(options or {}), option: bound})

    for fmts, points, zeros in [
        (HEX_FLOATS, HEX_AT, ["0x0p0", "-0x0p0", "0x1p-1074", "-0x1p-1074"]),
        (("binary64", "binary32", "decimal"), DECIMALS_AT, ["0", "-0.0", "1e-400", "-1e-400"]),
        (("int64", "integer"), INTEGERS_AT, ["0", "-0", "1", "-1"]),
    ]:
        for fmt in fmts:
            for sign in ("", "-"):
                for bound, texts in points:
                    for text in texts:
                        add(fmt, sign + bound, sign + text)
                if fmt in ("int64", "integer"):
                    for text, options in SPELLED_AT:
                        add(fmt, sign + "1", sign + text, options)
            for text in zeros:
                add(fmt, "0", text)


# A text of each format that reads one, and each kind of octets that are no UTF-8 of a text: one that
# continues nothing, one that UTF-8 never has, a character cut short, an overlong form, the three
# that UTF-8 would give a surrogate, and a value past the last.
STEMS = {
    "number": b"-1.5e+3", "scan": b"-1.5e+3", "rational": b"-12/34", "complex": b"1+2.5i",
    "hex-float": b"0x1.8p-1", "hex-float32": b"0x1.8p-1", "binary32": b"1.5e-7", "binary64": b"1.5e-7",
    "int64": b"-123", "integer": b"-123", "decimal": b"-1.50",
}  # fmt: skip
NO_UTF8 = (b"\x80", b"\xff", b"\xc3", b"\xe2\x82", b"\xf0\x9f\x98", b"\xc0\xb1", b"\xed\xa0\x80",
           b"\xf4\x90\x80\x80")  # fmt: skip


def no_utf8(w: Writer) -> None:
    name = "no-utf8"
    cases = w.family(
        name,
        "Octets that are no UTF-8, read by every format that reads a text: alone, in each place of a"
        " text and at its end, beside a whole character beyond ASCII and beside another fault, each"
        " refused where it stands; and where a scan ends at one.",
    )

    def add(group: str, fmt: str, *texts: bytes, options: dict | None = None) -> None:
        for text in texts:
            w.octets(cases, name, f"{fmt}.{group}", fmt, text, options)

    wholes = ["\u00e9".encode(), SMILE.encode()]
    for fmt, stem in STEMS.items():
        add("alone", fmt, *NO_UTF8, b"\xbf" * 8)
        add("added", fmt, *(stem[:at] + b"\xbf" + stem[at:] for at in range(len(stem) + 1)))
        add("placed", fmt, *(stem[:at] + b"\xff" + stem[at + 1 :] for at in range(len(stem))))
        add("end", fmt, *(stem + bad for bad in NO_UTF8))
        for whole in wholes:
            add("whole", fmt, whole + b"\xbf" + stem, b"\xbf" + whole, stem + whole + b"\xbf",
                stem + b"\xbf" + whole, stem[:1] + whole + b"\xff" + stem[1:])  # fmt: skip
    # Under every switch, after each part that a number may go on from or end at.
    parts = b"+ 0x 0x1f 0o7 0b1 1_ 1_0 . .5 .i .inf .nan 1e 1e-".split()
    for fmt in ("number", "scan", "binary64", "integer"):
        add("switches", fmt, *(part + b"\xbf" for part in parts), options=ALL_ON)
    # After another fault, which is refused, and before one.
    for fmt in ("number", "scan"):
        add("order", fmt, b"01\xbf", b"1.x\xbf", b"x\xbf", b"1 \xbf", b"12,\xbf", b"1\xbf.", b"-\xbfx", b"1e5.\xff",
            b"1.\xbfx", b"12\xbf34", b"1.5 \xff,")  # fmt: skip
    add("order", "rational", b"1/0\xbf", b"1/\xbf", b"1\xbf/0")
    add("order", "complex", b"1+\xbf", b"1+2\xbf", b"1+2k\xbf")
    # The form is judged before what a typed read makes of a number, and before its bounds.
    add("order", "int64", b"1.5\xbf", b"99999999999999999999\xbf")
    add("order", "int64", b".inf\xbf", options=ALL_ON)
    add("order", "int64", b"1.5\xbf", options=INTEGRAL)
    add("order", "integer", b"1.5\xbf", b"1e\xbf700000000")
    add("order", "integer", b"1e128\xbf", options=INTEGRAL)
    add("order", "decimal", b"1e128\xbf", b"1e-80000000\xbf")
    for fmt, text in [("binary64", b"1e999"), ("binary32", b"1e999"), ("hex-float", b"0x1p9999"),
                      ("hex-float32", b"0x1p9999")]:  # fmt: skip
        add("order", fmt, text + b"\xbf", options={"refuse_overflow": True, "max": "10"})
    for fmt in ("int64", "decimal"):
        add("order", fmt, b"12\xbf", options={"max": "10"})
    # At the greatest length, each maximal subpart one of it. A scan is held to none.
    n = MAX_LENGTH
    for fmt, options, text in of_length(n - 1):
        add("length", fmt, text.encode() + b"\xbf", options=options)
    for fmt in (*READS, "hex-float32"):
        add("length", fmt, b"\xbf" * n, "\u00e9".encode() * (n // 2 - 1) + b"1\xff")
        add("length", fmt, b"12\xbf", b"\xbf" * 3, options={"min_length": 3, "max_length": 3})
    for count in (n - 1, n, n + 1, UPPER + 1):
        add("length", "scan", run(count).encode() + b"\xbf", b"\xbf" * count)


# The two switches of ltr8-io/ltr8-number#71: allow_leading_zeros and refuse_exponent, each unset
# and set, alone and together, beside the five switches where they meet.

TOP64_TEXT, HALF64_TEXT = str(2**1024 - 2**971), str(2**1024 - 2**970)
TOP32_TEXT, HALF32_TEXT = str(2**128 - 2**104), str(2**128 - 2**103)
LZ, NE = {LEADING_ZEROS: True}, {NO_EXPONENT: True}
NEWS = [("unset", JSON), ("zeros", LZ), ("no-exponent", NE), ("both", {**LZ, **NE})]
BASE_NAMES = {"allow_plus_sign": "plus-sign", "allow_leading_point": "leading-point",
              "allow_separators": "separators", "allow_radix_prefixes": "radix-prefixes",
              "allow_special_values": "special-values"}  # fmt: skip


def touches(text: str) -> list[str]:
    """The five switches whose characters a text holds, each of which it is read under alone."""
    found = []
    if "+" in text:
        found.append("allow_plus_sign")
    if re.search(r"(?:^|[^0-9])\.", text):
        found.append("allow_leading_point")
    if "_" in text:
        found.append("allow_separators")
    if re.search(r"0[xob]", text):
        found.append("allow_radix_prefixes")
    if re.search(r"\.[in]", text):
        found.append("allow_special_values")
    return found


def bases(text: str, alone: Iterable[str] = SWITCHES) -> list[tuple[str, dict]]:
    """Every switch off, the five on, and each of ``alone`` the text holds, on by itself."""
    each = [(BASE_NAMES[s], {s: True}) for s in touches(text) if s in alone]
    return [("json", JSON), ("all-on", ALL_ON), *each]


# Leading zeros: none, one and two before each thing that may follow them, of each sign.
ZERO_FOLLOWERS = ["", "7", "42", ".5", ".", ".x", "e5", "E-5", "e", "_0", "_42", "_", "x1F", "b1",
                  "o7", ",", "\u0661", ".inf"]  # fmt: skip
ZERO_TEXTS = [
    *(sign + zeros + after for sign in ("", "-", "+") for zeros in ("0", "00") for after in ZERO_FOLLOWERS),
    "42", "-42", "+42", ".5", "10", "100", "1_0", "0x1F", "-0x1F", "7",
    "000", "0000000000", "000.5", "0042.0", "-007.50", "+007.50", "000.000", "10.01", "00.00e00",
    "1e05", "1e005", "00e+", "00E-", "007e1x", "00.5e-05",
    "0_0_0", "0__0", "0_.5", "00_.5", "0_0.5", "0.0_0", "0_0e0_0", "00_e1", "0_0.0_0e-0_0", "_00",
    "0x00", "0x001F", "0o00", "0b00", "-0x00", "0_0x1", "0x0_0", "00X1F", "000x1", "00x", "0x",
    ".0", ".00", ".05", "-.05", "+.00", ".0e0", ".00_5", "0.05", "00.05", "0.00",
    "0.infinity", "00.nan", "0.nan", ".nan", ".inf", "-.inf",
    "0\u0660", "\u0660", "0\uff10", "\uff100", "0\U000104a0", "00\u0967", "\u06610",
    "0" * 50 + "1", "-" + "0" * 40 + "9.5", "0 0", "00 ", "0-0", "0+0", "00/1", "00i", "",
]  # fmt: skip

# Rationals: zeros before the numerator and the denominator, a denominator of zeros alone, with and
# without separators, then a character that is no digit, and at the end of a longer text.
ZERO_RATIONALS = [
    "1/2", "01/2", "00/1", "-01/2", "+01/2", "0/1", "-0/01", "00/0", "0/0", "-00/00", "00/00",
    "1/01", "1/02", "1/002", "1/0002", "01/02", "01/002", "001/005", "0/05", "1/05", "-1/002",
    "+001/0003", "1/010", "1/100", "1/0010", "1/0", "1/00", "1/000", "-1/00", "+1/0", "-01/000",
    "1/0_2", "1/0__2", "1/_02", "1/0_", "1/0_0", "1/0_0_2", "1/00_2", "1/0_0_", "1/0_x", "1/0_0x", "0_1/2",
    "00/1_0", "0_0/1", "1/00x", "1/0x", "1/0x2", "1/00,", "1/02,", "1/00 ", "1/0 2", "1/02/3",
    "1/0.5", "1/02.5", "1/00.", "1e5/2", "1/2e5", "1/02e1", "1/00e1", "01.5/2", "1/", "/02", "01/",
    "1/0\u0661", "1/0\u06612", "1/\u06602", "1/" + "0" * 40 + "7", "0" * 40 + "1/" + "0" * 40 + "1",
    "1/" + "0" * 40,
    # A run the grammar does not finish is refused where it stops, before the zeros are judged.
    *(ZERO_ORDER := ["1/00_", "1/00_x", "-1/0_", "+01/0_0_", "1/0_0_0", "1/0_0_5", "1/0__"]),
]  # fmt: skip
ZERO_COMPLEX = [
    "00i", "0i", "03+04i", "3+04i", "03+4i", "-00.5-00.25j", "0+0i", "00+00i", "+00i", "-00j",
    "0_0i", "00_1+0_2i", "00.5i", ".05i", "-.05+.05j", "01e01+01e01i", "00e0i", "00+i", "00x1i",
    "0x1+2i", "0\u0661i", "00", "3+00", "00.i", "3+4i", "4i", "00.5e-1-00.5e-1j", "00_i",
]  # fmt: skip
ZERO_HEX = ["0x1p0", "0x001p0", "0x1p00", "0x1p-0010", "0x0.08p4", "00x1p0", "-00x1p0", "+0x01p0",
            "0x00p0", "0x.08p1", "0x1_0p0_1", "0x0_0p0", "1p0", "01p0"]  # fmt: skip

# The typed reads: values at the edges of each type, written with leading zeros.
ZERO_TYPED = {
    "int64": ["0", "00", "-00", "007", "-007", "+007", "09223372036854775807", "-09223372036854775808",
              "009223372036854775808", "-09223372036854775809", "0" * 30 + "1", "00x7f", "0x007f",
              "007.0", "0070e-1", "007.5", "007e0", "00.0", "01", "0_7", ".07"],
    "integer": ["0", "00", "-007", "0" * 100 + "1", "-" + "0" * 60 + "18446744073709551616", "007.0",
                "0070e-1", "007.5", "0x00ff", "01"],
    "binary64": ["0", "00", "-00", "-00.0", "000.1", "00.30000000000000004", "0001.7976931348623157e308",
                 "0001.7976931348623159e308", "-0001.7976931348623159e308", "0004.9e-324",
                 "0002.4703282292062328e-324", "0002.4703282292062327e-324", "00" + str(2**53 + 1),
                 "0x00ff", "007", "-00e5", "01"],
    "binary32": ["0", "-00", "0003.4028235e38", "0003.4028236e38", "00016777217", "0001.4e-45",
                 "0007e-46", "00.1", "00" + TOP32_TEXT, "00" + HALF32_TEXT, "-00" + HALF32_TEXT, "01"],
    "decimal": ["0001e6144", "0001e6145", "0010e6143", "0010e6144", "000.1e-6175", "0.0001e-6172",
                "001e-6176", "001e-6177", "00e9999", "00.00", "-00.000", "0" * 20 + "1.50", "007",
                "0x007", "00.0e-6177", "01", "-01.50"],
}  # fmt: skip

# Texts at a length and one past it, read under that maximum, and under a least length one above
# the first: every leading zero is counted.
ZERO_LENGTHS = {"number": ("0042", "00042"), "rational": ("01/02", "001/02"),
                "complex": ("003i", "0003i"), "int64": ("0042", "00042"),
                "integer": ("0042", "00042"), "binary64": ("0042", "00042"),
                "binary32": ("0042", "00042"), "decimal": ("00.5", "000.5")}  # fmt: skip
ZERO_BOUNDS = [({"max": "10"}, "0010"), ({"max": "10"}, "0011"), ({"min": "-10"}, "-0010"),
               ({"min": "-10"}, "-0011"), ({"multiple_of": "7"}, "0014"),
               ({"multiple_of": "7"}, "0015"), ({"min": "0"}, "-00"),
               ({"exclusive_min": "0"}, "-00")]  # fmt: skip


def choice_leading_zeros(w: Writer) -> None:
    name = ZEROS_FAMILY
    cases = w.family(
        name,
        "Texts with leading zeros and without, read with allow_leading_zeros and refuse_exponent"
        " each unset and set, alone and together, beside the five switches: in every format that"
        " reads a text, at the edges of each typed read, and at a length and past it with every"
        " zero counted.",
    )

    def add(group: str, fmt: str, text: str, options: dict) -> None:
        w.case(cases, name, group, fmt, text, options)

    for setting, new in NEWS:
        for text in ZERO_TEXTS:
            for base, options in bases(text):
                add(f"number.{setting}.{base}", "number", text, {**options, **new})
            for base, options in bases(text, ()):
                add(f"scan.{setting}.{base}", "scan", text, {**options, **new})
        for text in ZERO_RATIONALS:
            for base, options in bases(text, ("allow_plus_sign", "allow_separators")):
                add(f"rational.{setting}.{base}", "rational", text, {**options, **new})
        for text in ZERO_COMPLEX:
            alone = ("allow_plus_sign", "allow_separators", "allow_leading_point")
            for base, options in bases(text, alone):
                add(f"complex.{setting}.{base}", "complex", text, {**options, **new})
        for fmt in HEX_FLOATS:
            for text in ZERO_HEX:
                for base, options in bases(text, ()):
                    add(f"{fmt}.{setting}.{base}", fmt, text, {**options, **new})
        for fmt, texts in ZERO_TYPED.items():
            settings = [("json", JSON), ("all-on", ALL_ON)]
            if fmt in ("int64", "integer"):
                settings.append(("integral", {**ALL_ON, **INTEGRAL}))
            for base, options in settings:
                for text in texts:
                    add(f"{fmt}.{setting}.{base}", fmt, text, {**options, **new})
    # Every zero is counted in the length, and the length is judged first.
    n = MAX_LENGTH
    for setting, new in NEWS:
        group = f"length.{setting}"
        for fmt, (first, past) in ZERO_LENGTHS.items():
            for text in (first, past):
                add(group, fmt, text, {**new, "max_length": len(first)})
                add(group, fmt, text, {**new, "min_length": len(first) + 1})
        for fmt in ("number", *TARGETS, "binary32"):
            for count, limit in [(n, None), (n + 1, None), (UPPER, UPPER), (UPPER + 1, UPPER)]:
                options = {**new, "max_length": limit} if limit else new
                add(group, fmt, "0" * (count - 1) + "1", options)
        # The digits of an integer's value are counted with no leading zero.
        for text in ("0" * 10 + "1e127", "0" * 10 + "1e128"):
            add(group, "integer", text, {**new, **INTEGRAL})
        for fmt in TARGETS:
            for bounds, text in ZERO_BOUNDS:
                add(group, fmt, text, {**new, **bounds})
        for text in ("00" + HALF64_TEXT, "00" + below(HALF64_TEXT), "-00" + HALF64_TEXT):
            add(group, "binary64", text, {**new, "refuse_overflow": True, "max_length": UPPER})
        for text in ("00" + HALF32_TEXT, "00" + below(HALF32_TEXT)):
            add(group, "binary32", text, {**new, "refuse_overflow": True})
        add(group, "binary64", "00" + TOP64_TEXT, {**new, "max_length": UPPER})
    issue_texts(w, cases, name)
    # A switch given false is read as unset: alone, and with the other switch set.
    for setting, given in FALSE_SETTINGS:
        for fmt, text in FALSE_TEXTS:
            for base, options in (("json", JSON), ("all-on", ALL_ON)):
                w.case(cases, name, f"false.{setting}.{base}", fmt, text, {**options, **given},
                       keep_false=(LEADING_ZEROS, NO_EXPONENT))  # fmt: skip


# Exponents: in each place one stands, with e and E, each sign, with digits and without, at the end
# of the text and before another character.
NE_PLACES = {"integer": "1", "fraction": "1.5", "leading-point": ".5"}
NE_TEXTS = [
    *(place + letter + sign + digits + tail for place in NE_PLACES.values() for letter in "eE"
      for sign in ("", "+", "-") for digits in ("5", "") for tail in ("", ",")),
    "0e0", "-1e5", "+1e5", "-1.5E+5", "+1.5e-5", "-.5e3", "+.5e+3", "1_0e1_0", "1_0e5", "1e1_0",
    "1_e5", "1e_5", "1._5e5", "1e5x", "1e5.5", "1ex", "1.5e5]", "1e5e5", "1ee5", "1e5i", "1e+x",
    "12e34", "-0e-0", "0E+0", "1e05", "1e0", "100e-2", "1.0e0", "1.e5", ".e5", "e5", "E5", "-e5",
    "0x1e5", "0x1E5", "-0x1e5", "0b1e5", "0o7e1", "0x1p5", ".infe5", ".inf", ".nan", "01e5", "00e0",
    "-00.5e-5", "1e400", "1e-400", "9e9999999999", "1.7976931348623157e308", "1e1024", "123", "1.5",
    "-0.25", "0", "1d5", "1e\u0665", "1\u0665e5",
]  # fmt: skip
NE_COMPLEX = ["1e5i", "1E5j", "1e+5+1e-5i", "3+4e2i", "3e2+4i", "3-4E-2j", "1.5e-3-2e1j",
                    "3e+4-5E-6j", "1ei", "1e+i", "3+4ei", "3+4e", "3+4e+", "1e5", "3+4i", "3-4j",
                    "4i", "-2.5j", ".5e1i", "3+.5e1j", "1.5i", "3+i", "1e5-i", "3+", "1."]  # fmt: skip
NE_RATIONALS = ["1e2/3", "1/2e3", "1/2", "-1/2", "1/2e"]
# A hexadecimal float's binary exponent, which refuse_exponent does not reach, and a hexadecimal digit
# e, which is no exponent.
NE_HEX = ["0x1p3", "0x1P+3", "0x1.8p-3", "-0x1p1024", "0x1e3p0", "0x1E3p-1", "0x1.ep1",
                "0x1.8e3", "0x1p", "0x1p+", "0x1e", "0x1p3e1", "0x.8p1", "0x1p-1075", "1e3",
                "0x1", "0x1p1_0"]  # fmt: skip
NE_TYPED = {
    "int64": ["1e3", "1E3", "10e-1", "1.5e1", "1e19", "123", "-9223372036854775808", "1.0", "1e",
              "1e0"],
    "integer": ["1e3", "1e127", "1e128", "123", "1.0e2", "1.5", "1e"],
    "binary64": ["1e308", "1e309", "1.7976931348623157e308", "1e-400", "0.5", "1.5e", TOP64_TEXT,
                 "1" + "0" * 400, "-" + HALF64_TEXT, "4.9e-324", "0.1"],
    "binary32": ["1e38", "1e39", "3.4028235e38", "16777217", "1.5", TOP32_TEXT, HALF32_TEXT, "1e-46"],
    "decimal": ["1e6144", "1e6145", "1e-6176", "1.50", "1e", "15e-1", "0e9", "-0.00"],
}  # fmt: skip
# The length before the form, and the form before the bounds and the overflow.
NE_ORDER = [
    ("number", "1e5", {"max_length": 2}), ("number", "1e5", {"max_length": 3}),
    ("number", "1e5", {"min_length": 4}), ("decimal", "1e5", {"max": "10"}),
    ("int64", "1e5", {"max": "10", **INTEGRAL}), ("binary64", "1e999", {"refuse_overflow": True}),
    ("binary64", "1" + "0" * 309, {"refuse_overflow": True}),
    ("binary32", "1e99", {"refuse_overflow": True}), ("binary32", "1" + "0" * 39, {"refuse_overflow": True}),
    ("integer", "1e999", {**INTEGRAL, "max": "10"}), ("decimal", "1e6145", {"max_length": 6}),
]  # fmt: skip


def choice_refuse_exponent(w: Writer) -> None:
    name = NO_EXPONENT_FAMILY
    cases = w.family(
        name,
        "Texts with an exponent in each place one may stand and texts without one, read with"
        " refuse_exponent and allow_leading_zeros each unset and set, alone and together, beside"
        " the five switches: in every format that reads a text, a hexadecimal float's binary"
        " exponent among them, and in the order of a typed read's refusals.",
    )

    def add(group: str, fmt: str, text: str, options: dict) -> None:
        w.case(cases, name, group, fmt, text, options)

    for setting, new in NEWS:
        for text in NE_TEXTS:
            for base, options in bases(text):
                add(f"number.{setting}.{base}", "number", text, {**options, **new})
            for base, options in bases(text, ()):
                add(f"scan.{setting}.{base}", "scan", text, {**options, **new})
        for text in NE_COMPLEX:
            alone = ("allow_plus_sign", "allow_leading_point")
            for base, options in bases(text, alone):
                add(f"complex.{setting}.{base}", "complex", text, {**options, **new})
        for text in NE_RATIONALS:
            for base, options in bases(text, ()):
                add(f"rational.{setting}.{base}", "rational", text, {**options, **new})
        for fmt in HEX_FLOATS:
            for text in NE_HEX:
                for base, options in bases(text, ()):
                    add(f"{fmt}.{setting}.{base}", fmt, text, {**options, **new})
        for fmt, texts in NE_TYPED.items():
            settings = [("json", JSON), ("all-on", ALL_ON)]
            if fmt in ("int64", "integer"):
                settings.append(("integral", {**ALL_ON, **INTEGRAL}))
            for base, options in settings:
                for text in texts:
                    add(f"{fmt}.{setting}.{base}", fmt, text, {**options, **new})
        for fmt, text, options in NE_ORDER:
            add(f"order.{setting}", fmt, text, {**options, **new})
    issue_texts(w, cases, name)


# The two texts of the issue's table that no other list of the two families holds, in every format
# that reads a text, under each setting.
TABLE_TEXTS = ["-", "1."]


def issue_texts(w: Writer, cases: list, name: str) -> None:
    for setting, new in NEWS:
        for fmt in FORMATS_READ:
            for base, options in (("json", JSON), ("all-on", ALL_ON)):
                for text in TABLE_TEXTS:
                    w.case(cases, name, f"table.{setting}.{base}", fmt, text, {**options, **new})


# A switch given false, alone and beside the other switch set.
FALSE_SETTINGS = [
    ("zeros-false", {LEADING_ZEROS: False}),
    ("zeros-false-no-exponent", {LEADING_ZEROS: False, NO_EXPONENT: True}),
    ("exponent-false", {NO_EXPONENT: False}),
    ("exponent-false-zeros", {NO_EXPONENT: False, LEADING_ZEROS: True}),
    ("both-false", {LEADING_ZEROS: False, NO_EXPONENT: False}),
]
FALSE_TEXTS = [("number", "042"), ("number", "1e5"), ("number", "-007.5E-1"), ("scan", "042"),
               ("scan", "1e5"), ("rational", "1/02"), ("rational", "01/2"), ("complex", "1e5i"),
               ("int64", "007"), ("decimal", "1.5e3")]  # fmt: skip


# Anchors: texts and the answers this hub states for them, written by hand and held before any
# family is made, so that a fault made in both of the writer's derivations at once still stops it.
# Each ruled point of ltr8-io/ltr8-number#71 has a text whose answer would move were it read
# otherwise. None is accepted, and (reason, index) a refusal; a scan's answer is ("end", k).
SEP, RADIX = {"allow_separators": True}, {"allow_radix_prefixes": True}
ANCHORS = [
    ("number", "1e5", NE, ("CHARACTER", 1)), ("number", "1E5", NE, ("CHARACTER", 1)),
    ("number", "1.5e3", NE, ("CHARACTER", 3)), ("number", "1.5E-3", NE, ("CHARACTER", 3)),
    ("number", "1e5", JSON, None), ("number", "1E5", JSON, None), ("number", "1.5E-3", JSON, None),
    ("scan", "1E5", NE, ("end", 1)), ("scan", "1.5e3", NE, ("end", 3)),
    ("complex", "1e5i", NE, ("CHARACTER", 1)), ("complex", "1E5i", NE, ("CHARACTER", 1)),
    ("complex", "3+4E2i", NE, ("CHARACTER", 3)), ("complex", "3e2+4i", NE, ("CHARACTER", 1)),
    ("complex", "1.5E2i", NE, ("CHARACTER", 3)), ("complex", "3+4E2i", JSON, None),
    ("hex-float", "0x1p3", NE, None), ("hex-float", "0x1P-3", NE, None),
    ("hex-float", "0x1E3p0", NE, None), ("hex-float32", "0x1p3", NE, None),
    ("rational", "1/00", LZ, ("CHARACTER", 2)), ("rational", "1/0", LZ, ("CHARACTER", 2)),
    ("rational", "1/00x", LZ, ("CHARACTER", 2)), ("rational", "1/02", LZ, None),
    ("rational", "01/002", LZ, None), ("rational", "1/0", JSON, ("CHARACTER", 2)),
    ("rational", "1/02", JSON, ("CHARACTER", 2)), ("rational", "1/00_", {**LZ, **SEP}, ("END", 5)),
    ("rational", "1/0__", {**LZ, **SEP}, ("CHARACTER", 4)), ("rational", "1/0_0", {**LZ, **SEP},
    ("CHARACTER", 2)), ("rational", "1/0_2", {**LZ, **SEP}, None),
    ("rational", "1/00_", LZ, ("CHARACTER", 2)),
    ("number", "00x1F", {**LZ, **RADIX}, ("CHARACTER", 2)),
    ("number", "00b1", {**LZ, **RADIX}, ("CHARACTER", 2)),
    ("number", "00o7", {**LZ, **RADIX}, ("CHARACTER", 2)),
    ("number", "-00x1F", {**LZ, **RADIX}, ("CHARACTER", 3)),
    ("hex-float", "00x1p0", LZ, ("CHARACTER", 1)),
    ("number", "042", LZ, None), ("number", "00", LZ, None), ("number", "-007.50", LZ, None),
    ("number", "042", JSON, ("CHARACTER", 1)), ("number", "00", JSON, ("CHARACTER", 1)),
    ("number", "-007.50", JSON, ("CHARACTER", 2)), ("number", "0_42", {**LZ, **SEP}, None),
    ("number", "00_", {**LZ, **SEP}, ("END", 3)), ("number", "_00", {**LZ, **SEP}, ("CHARACTER", 0)),
]  # fmt: skip
# The values the issue gives, and the texts of the issue's table, held by issue_table() as well.
ANCHOR_VALUES = [("042", "42"), ("00", "0"), ("0_42", "42")]


def anchors() -> None:
    """Stops the writer unless each anchor, and each cell of the issue's table, is what the hub
    states; run before any family is made."""
    for fmt, text, options, stated in ANCHORS:
        g = grammar(options)
        if fmt == "scan":
            k = g.viable("number", text)
            got = ("end", k) if g.matches("number", text[:k]) else ("refused", k)
        else:
            refused = g.judge("hex-float" if fmt in HEX_FLOATS else fmt, text)
            got = refused and (refused["reason"], refused["index"])
        if got != stated:
            raise SystemExit(f"the anchor {fmt} {text!r} under {options}: {got}, not {stated}")
    for text, value in ANCHOR_VALUES:
        form = number_form(grammar({**LZ, **SEP}), text)
        if form.get("value") != value:
            raise SystemExit(f"the anchor {text!r}: {form}, not the value {value}")
    issue_table()


# The issue's table, cell by cell: the text, then the scan and the parse with neither switch, with
# allow_leading_zeros, with refuse_exponent and with both. Where a cell of the issue gives the parse
# alone, the scan beside it is the README's. An integer or a Fraction is the value of the form, "float"
# a float form, ("end", E) a scan's end, and (reason, index) a refusal.
ISSUE_TABLE = [
    ("042", [("end", 1), ("CHARACTER", 1)], [("end", 3), 42], [("end", 1), ("CHARACTER", 1)],
     [("end", 3), 42]),
    ("00", [("end", 1), ("CHARACTER", 1)], [("end", 2), 0], [("end", 1), ("CHARACTER", 1)],
     [("end", 2), 0]),
    ("-007.50", [("end", 2), ("CHARACTER", 2)], [("end", 7), Fraction(-750, 100)],
     [("end", 2), ("CHARACTER", 2)], [("end", 7), Fraction(-750, 100)]),
    ("1e5", [("end", 3), "float"], [("end", 3), "float"], [("end", 1), ("CHARACTER", 1)],
     [("end", 1), ("CHARACTER", 1)]),
    ("0e0", [("end", 3), "float"], [("end", 3), "float"], [("end", 1), ("CHARACTER", 1)],
     [("end", 1), ("CHARACTER", 1)]),
    ("1.5e", [("END", 4), ("END", 4)], [("END", 4), ("END", 4)], [("end", 3), ("CHARACTER", 3)],
     [("end", 3), ("CHARACTER", 3)]),
    ("-", [("END", 1), ("END", 1)], [("END", 1), ("END", 1)], [("END", 1), ("END", 1)],
     [("END", 1), ("END", 1)]),
    ("1.", [("END", 2), ("END", 2)], [("END", 2), ("END", 2)], [("END", 2), ("END", 2)],
     [("END", 2), ("END", 2)]),
]  # fmt: skip


def issue_table() -> None:
    """Stops the writer unless every cell of ltr8-io/ltr8-number#71's table is what it derives."""
    for text, *columns in ISSUE_TABLE:
        for (_, options), cells in zip(NEWS, columns, strict=True):
            g = grammar(options)
            parse = g.judge("number", text)
            k = g.viable("number", text)
            scan = ("end", k) if g.matches("number", text[:k]) else (parse["reason"], k)
            if parse is None:
                form = number_form(g, text)
                parsed = (
                    "float" if form["kind"] == "float" and cells[-1] == "float" else
                    Fraction(int(form["unscaled"])) / Fraction(10) ** form["scale"]
                    if form["kind"] == "float" else int(form["value"])
                )  # fmt: skip
            else:
                parsed = (parse["reason"], parse["index"])
            got = [scan, parsed]
            if got != cells:
                raise SystemExit(f"#71's table, {text!r} under {options}: {got}, not {cells}")


def answer_kind(fmt: str, answer) -> str:
    return "special" if fmt == "number" and answer["kind"] == "special-value" else "value"


def held(fmt: str, text: str, answer) -> None:
    """Stops the writer unless an accepted read of the two switches' families has the value that
    Python's ``Decimal`` and ``int`` read from the text, a second means beside the writer's."""
    if (
        fmt not in ("number", "decimal", "int64", "integer")
        or answer_kind(fmt, answer) == "special"
    ):
        return
    plain = text.replace("_", "")
    based = sign_of(plain)[1][:2] in ("0x", "0o", "0b")
    value = Decimal(int(plain, 0)) if based else Decimal(plain)
    if fmt == "number" and answer["kind"] == "float":
        mine = Decimal(f"{answer['unscaled']}E{-answer['scale']}")
    elif fmt == "number":
        mine = Decimal(answer["value"])
    elif fmt == "decimal":
        mine = Decimal(f"{answer['unscaled']}E{answer['exponent']}")
        exponent = value.as_tuple().exponent
        if not based and int(answer["unscaled"]) and exponent != int(answer["exponent"]):
            raise SystemExit(f"{text!r}: the exponent {answer['exponent']}, not {exponent}")
    else:
        mine = Decimal(int(answer))
    if mine != value:
        raise SystemExit(f"{fmt} {text[:40]!r}: read as {mine}, where Decimal reads {value}")


# What a family of the two switches must hold, so that a class dropped from it stops the writer.


def classes(family: lc.Family) -> set[tuple]:
    """The classes a family's cases fall in: each format under each setting of the two switches,
    and the kinds of text each switch is about."""
    found: set[tuple] = set()
    for case in family.cases:
        options = case.get("options", {})
        text = lc.as_text(case["input"])
        fmt = case["format"]
        setting = SETTINGS[bool(options.get(LEADING_ZEROS)) + 2 * bool(options.get(NO_EXPONENT))]
        found.add(("format", fmt, setting))
        verdict = ("accepted" if "accepted" in case else
                   case["refused"].get("reason") or case["refused"].get("constraint"))  # fmt: skip
        found.add(("verdict", fmt, setting, verdict))
        on = [s for s in SWITCHES if options.get(s)]
        if len(on) == 1:
            found.add(("switch", fmt, setting, on[0]))
        if fmt in ("number", "scan"):
            m = re.fullmatch(r"([+-]?)(0+)(.*)", text, re.DOTALL)
            if m:
                zeros = "one" if len(m[2]) == 1 else "several"
                after = m[3][:1]
                kind = ("end" if not after else "digit" if after.isdigit() and after.isascii()
                        else "other-digit" if after.isdigit() else
                        after if after in ".eE_xob" else "other")  # fmt: skip
                found.add(("zeros", fmt, setting, m[1], zeros, kind))
            m = re.fullmatch(r"[+-]?(\.5|1\.5|1)([eE])([+-]?)([0-9]*)(,?)", text)
            if m:
                place = {"1": "integer", "1.5": "fraction", ".5": "leading-point"}[m[1]]
                found.add(("exponent", fmt, setting, place, m[2], m[3], bool(m[4]), bool(m[5])))
        if fmt == "rational":
            m = re.fullmatch(r"[+-]?([0-9_]*)/([0_]*)(.*)", text, re.DOTALL)
            if m and m[2].startswith("0"):
                zeros = "one" if m[2].count("0") == 1 else "several"
                after = m[3][:1]
                kind = "end" if not after else "nonzero" if after in "123456789" else "other"
                found.add(("denominator", setting, zeros, "_" in m[2], kind))
            if m and m[2].startswith("0") and m[2].endswith("_") and not m[3][:1].isdigit():
                found.add(("denominator-unfinished", setting, "allow_separators" in options))
            if m and m[2].startswith("0") and "_" in text.partition("/")[2]:
                found.add(("order", setting, text, "allow_separators" in options))
            if m and text[:1] in "+-" and not m[3]:
                found.add(("signed-zero-denominator", setting))
            if text[:1] == "0":
                found.add(("numerator", setting))
        if fmt == "complex" and re.search(r"(?:^|[+-])0[0-9]", text):
            found.add(("complex-zeros", setting, bool(re.match(r"[+-]?0[0-9]", text)),
                       bool(re.search(r"[0-9.][+-]0[0-9]", text))))  # fmt: skip
        if fmt == "complex" and re.search(r"[eE]", text):
            found.add(("complex-exponent", setting, bool(re.search(r"[eE][^ij]*[+-][0-9.]", text))))
        refused = case.get("refused", {})
        if fmt in TYPED and refused.get("reason") not in ("CHARACTER", "END"):
            leading = bool(re.match(r"-?0[0-9]", text))
            found.add(("typed", fmt, setting, leading, verdict))
        if any(c.isdigit() and not c.isascii() for c in text) and "0" in text:
            found.add(("other-script", fmt, setting))
        if ".table." in case["id"]:
            found.add(("table", fmt, setting, text, bool(options.get("allow_plus_sign"))))
        given = tuple(s for s in (LEADING_ZEROS, NO_EXPONENT) if options.get(s) is False)
        if given:
            found.add(("false", fmt, given, tuple(s for s in SWITCHES_71 if options.get(s))))
        lengths = [k for k in LENGTHS if k in options]
        if lengths:
            found.add(("length", fmt, setting, lengths[0], verdict))
    return found


# The classes each family must hold: what is cheap to name, the rest by the formats and settings.
SETTINGS = [s for s, _ in NEWS]
SWITCHES_71 = (LEADING_ZEROS, NO_EXPONENT)
FORMATS_READ = ("number", "scan", "rational", "complex", *HEX_FLOATS, "binary32", *TARGETS)


def needed() -> dict[str, set[tuple]]:
    zeros = {("format", f, s) for f in FORMATS_READ for s in SETTINGS}
    zeros |= {
        ("zeros", f, s, sign, n, kind)
        for f in ("number", "scan")
        for s in SETTINGS
        for sign in ("", "-", "+")
        for n in ("one", "several")
        for kind in ("end", "digit", "other-digit", ".", "e", "E", "_", "x", "o", "b", "other")
    }
    zeros |= {("switch", "number", s, sw) for s in SETTINGS for sw in SWITCHES}
    zeros |= {
        ("verdict", "number", s, v) for s in SETTINGS for v in ("accepted", "CHARACTER", "END")
    }
    zeros |= {
        ("denominator", s, n, sep, kind)
        for s in SETTINGS
        for n in ("one", "several")
        for sep in (False, True)
        for kind in ("end", "nonzero", "other")
    }
    zeros |= {("denominator-unfinished", s, sep) for s in SETTINGS for sep in (False, True)}
    # Named here a second time, apart from the lists that make the cases, so that a text dropped
    # from those lists stops the writer: the order of an unfinished run and of the zeros, and a
    # switch given false.
    zeros |= {
        ("order", s, text, sep)
        for s in SETTINGS
        for text in ("1/00_", "1/00_x", "-1/0_", "+01/0_0_", "1/0_0_0", "1/0_0_5", "1/0__")
        for sep in (False, True)
    }
    zeros |= {
        ("false", f, given, also)
        for f in ("number", "scan", "rational", "complex", "int64", "decimal")
        for given, also in [
            ((LEADING_ZEROS,), ()),
            ((LEADING_ZEROS,), (NO_EXPONENT,)),
            ((NO_EXPONENT,), ()),
            ((NO_EXPONENT,), (LEADING_ZEROS,)),
            ((LEADING_ZEROS, NO_EXPONENT), ()),
        ]
    }
    zeros |= {("signed-zero-denominator", s) for s in SETTINGS} | {
        ("numerator", s) for s in SETTINGS
    }
    zeros |= {
        ("complex-zeros", s, real, imaginary)
        for s in SETTINGS
        for real, imaginary in [(True, False), (False, True), (True, True)]
    }
    # A typed read of a text with leading zeros reads it, or refuses it for its type, only under
    # allow_leading_zeros; and a decimal's exponent past decimal128's only without refuse_exponent.
    zeros |= {
        ("typed", f, s, True, v)
        for s in ("zeros", "both")
        for f, v in [
            *((f, "accepted") for f in (*TARGETS, "binary32")),
            ("int64", "RANGE"),
            ("int64", "DECIMAL"),
            ("integer", "max_length"),
            ("binary64", "refuse_overflow"),
            ("binary32", "refuse_overflow"),
        ]
    }
    zeros |= {("typed", "decimal", "zeros", True, "exponent")}
    zeros |= {
        ("length", f, s, k, v)
        for f in ("number", *TARGETS)
        for s in SETTINGS
        for k, v in [("max_length", "max_length"), ("min_length", "min_length")]
    }
    zeros |= {
        ("other-script", f, s) for f in ("number", "scan", "rational", "complex") for s in SETTINGS
    }
    exponent = {("format", f, s) for f in FORMATS_READ for s in SETTINGS}
    exponent |= {
        ("exponent", f, s, place, letter, sign, digits, tail)
        for f in ("number", "scan")
        for s in SETTINGS
        for place in NE_PLACES
        for letter in "eE"
        for sign in ("", "+", "-")
        for digits in (True, False)
        for tail in (True, False)
    }
    exponent |= {("switch", "number", s, sw) for s in SETTINGS for sw in SWITCHES}
    exponent |= {("complex-exponent", s, middle) for s in SETTINGS for middle in (False, True)}
    exponent |= {
        ("verdict", f, s, v)
        for f in (*HEX_FLOATS, "complex")
        for s in SETTINGS
        for v in ("accepted", "CHARACTER", "END")
    }
    exponent |= {
        ("typed", f, s, False, "accepted") for f in (*TARGETS, "binary32") for s in SETTINGS
    }
    exponent |= {
        ("verdict", f, s, "CHARACTER")
        for f in (*TARGETS, "binary32")
        for s in ("no-exponent", "both")
    }
    table = {
        ("table", f, s, text, plus)
        for f in FORMATS_READ
        for s in SETTINGS
        for text in ("-", "1.")
        for plus in (False, True)
    }
    return {ZEROS_FAMILY: zeros | table, NO_EXPONENT_FAMILY: exponent | table}  # fmt: skip


def complete(families: list[lc.Family]) -> None:
    """Stops the writer where a family of the two switches is missing, or a class it must hold,
    and checks the issue's table and every accepted value of those families a second way."""
    issue_table()
    by_name = {f.name: f for f in families}
    for name, wanted in needed().items():
        if name not in by_name:
            raise SystemExit(f"the family {name} is missing")
        missing = wanted - classes(by_name[name])
        if missing:
            raise SystemExit(
                f"{name}: {len(missing)} classes missing, {sorted(missing, key=str)[:5]}"
            )
        for case in by_name[name].cases:
            if "accepted" in case:
                held(case["format"], lc.as_text(case["input"]), case["accepted"])
            limited_here = case.get("refused", {}).get("constraint") == "max_length"
            if name == ZEROS_FAMILY and limited_here and ".length." not in case["id"]:
                raise SystemExit(f"{case['id']}: refused for its length outside the group length")


if __name__ == "__main__":
    lc.main_write(HERE, families)
