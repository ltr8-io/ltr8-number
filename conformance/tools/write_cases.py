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
  refused ``CHARACTER`` at its first character instead. A special value that the grammar would read
  with ``allow_special_values``, where that switch is off, is refused ``NAN`` or ``INFINITY`` at 0
  instead, by ``number`` whole and by a scan that would end after it. ``rational``, ``complex`` and
  ``hex-float``, which hold none, refuse such a text whole for it too, ``NAN`` or ``INFINITY`` with
  the switch off and ``SPECIAL_VALUE`` with it on. A NaN that a read of a float reads, with the
  switch on, is refused ``NAN`` at 0 where a bound or a step is set, and is never compared with one.
- Before any family is made, ``ANCHORS``, texts with the answers stated for them by hand, stop the
  writer where the grammar answers otherwise: a fault made in the expressions and the walk at once.
- Under every setting of the seven switches, each verdict and each such prefix is held to a walk of
  the ABNF written by hand, ``Walk``, and a disagreement stops the writer.
- The families of ltr8-io/ltr8-number#71's two switches stop the writer where a class of their
  cases is missing, where a cell of the issue's table is not what is derived, or where an accepted
  value is not the one ``Decimal`` reads from the text.
- A text of a length the options refuse is refused for that before any of this.
- An integer's size, of ltr8-io/ltr8-number#84, is judged by the integer reads after the form,
  ``SPECIAL_VALUE`` and ``DECIMAL``, and before an integer's digits, ``RANGE``, the bounds and the
  step, from the value's digits where they are more than its ends have. ``SIZE_ANCHORS`` and
  ``SIZE_BUILD_ANCHORS``, written by hand, hold each answer the cases README states of a size.
- A value is ``int``'s and ``fractions.Fraction``'s. A binary64 or binary32 is rounded here from
  the exact value, to nearest with ties to even, as IEEE 754 does, and the binary64 of a decimal
  text is held to ``float``'s and of a hexadecimal text to ``float.fromhex``'s; a binary32 is held
  to its two neighbours, being nearer the exact value than either.

A case on which a port answers otherwise is not changed to fit it: it is listed in ``DISPUTED`` and
written to ``../disputed/`` with the port's answer and the clause.

``--check`` writes nothing, and exits 1 if a file differs from what this script would write.
"""

from __future__ import annotations

import decimal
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
# The three bounds of ltr8-io/ltr8-number#72 on a number's digits as written, each unset unless
# given, 1 to 1,024: the digits of an integer, those before the point of a decimal (unset, the
# first), and those after the point. They hold number and scan, and so every typed read of a
# number, and no other production.
INTEGER_DIGITS, DECIMAL_DIGITS, FRACTION_DIGITS = (
    "max_integer_digits",
    "max_decimal_integer_digits",
    "max_fraction_digits",
)
DIGIT_BOUNDS = (INTEGER_DIGITS, DECIMAL_DIGITS, FRACTION_DIGITS)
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
# The read to an unsigned integer of 64 bits, of ltr8-io/ltr8-number#84, and its range.
UINT64, ULONG_MAX = "uint64", 2**64 - 1
# The reads that answer the nearest float, and every read a parser makes.
HEX_FLOATS = ("hex-float", "hex-float32")
FLOATS = ("binary64", "binary32", *HEX_FLOATS)
TYPED = (*TARGETS, "binary32", *HEX_FLOATS, UINT64)
# The size of an integer, of ltr8-io/ltr8-number#84: an object of bits and signedness, unset unless
# given. The integer reads alone judge it, and a parser's other reads take it and read as with none.
# 2^3401 has 1,024 digits, a bound's most, and 2^3402 has 1,025: so 3,401 bits, signed or not.
SIZE, SIZE_CEILING = "size", 3401
INTEGER_READS = ("int64", "integer", UINT64)
PAST_SIZE = {"constraint": SIZE}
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


def upto(x: R, m: int) -> R:
    """``x`` repeated from none to ``m`` times."""
    if m == 0:
        return R("(?:)", "(?:)")
    return R(f"(?:{x.full}){{0,{m}}}", f"(?:{x.full}){{0,{m - 1}}}{x.pre}")


DIGIT, HEXDIG, ODIGIT, BDIGIT = cls("[0-9]"), cls("[0-9A-Fa-f]"), cls("[0-7]"), cls("[01]")
SIGN = cls("[+-]")


Bounds = tuple[int | None, int | None, int | None]
UNBOUNDED: Bounds = (None, None, None)


class Grammar:
    """The README's ABNF under one setting of the seven switches and of the three bounds on a
    number's digits, the integer's, the decimal's before its point and the fraction's, each
    production compiled whole and as its prefix closure."""

    def __init__(self, switches: frozenset[str], bounds: Bounds = UNBOUNDED):
        self.switches, self.bounds = switches, bounds
        on = switches.__contains__
        sep = opt(lit("_")) if on("allow_separators") else None

        def run(d: R) -> R:
            return seq(d, star(seq(sep, d) if sep else d))

        def bounded(d: R, n: int | None) -> R:
            """A run of ``d`` of at most ``n`` digits, separators not counted."""
            return run(d) if n is None else seq(d, upto(seq(sep, d) if sep else d, n - 1))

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

        def natural_of(n: int | None) -> R:
            """``natural`` of at most ``n`` digits, as a number's integer or decimal holds it."""
            if n is None:
                return natural
            if on(LEADING_ZEROS):
                return bounded(DIGIT, n)
            return alt(lit("0"), seq(cls("[1-9]"), upto(seq(sep, DIGIT) if sep else DIGIT, n - 1)))

        whole, before, after = bounds
        integral, part = natural_of(whole), natural_of(before)
        fraction = bounded(DIGIT, after)
        decimal = [then(part, lit("."), fraction, exponent)]
        if on("allow_leading_point"):
            decimal.append(then(lit("."), fraction, exponent))
        if exponent is not None:
            decimal.append(seq(part, seq(cls("[eE]"), opt(SIGN), digits)))
        number = []
        special = alt(seq(lead, alt(lit(".inf"), lit(".infinity"))), lit(".nan"))
        # The special values the switch would admit, under the same sign: a text that is one, where
        # the switch is off, is refused with a reason of its own.
        self.special = re.compile(special.full)
        if on("allow_special_values"):
            number.append(special)
        if on("allow_radix_prefixes"):
            number.append(seq(lead, alt(seq(lit("0x"), run(HEXDIG)), seq(lit("0o"), run(ODIGIT)),
                                        seq(lit("0b"), run(BDIGIT)))))  # fmt: skip
        number += [seq(lead, alt(*decimal)), seq(lead, integral)]
        hexd = run(HEXDIG)
        hexp = seq(cls("[pP]"), opt(SIGN), digits)
        hexfloat = alt(seq(lead, lit("0x"), hexd, opt(seq(lit("."), hexd)), hexp),
                       seq(lead, lit("0x"), lit("."), hexd, hexp))  # fmt: skip
        magnitude = [then(natural, opt(seq(lit("."), digits)), exponent)]
        if on("allow_leading_point"):
            magnitude.append(then(lit("."), digits, exponent))
        mag = alt(*magnitude)
        complex_ = alt(seq(lead, mag, SIGN, mag, cls("[ij]")), seq(lead, mag, cls("[ij]")),
                       seq(lead, mag))  # fmt: skip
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
        if whole != walk(self.switches, rule, text, self.bounds)[0]:
            raise SystemExit(f"{rule} {text[:40]!r}: the expression and the walk judge it apart")
        return whole

    def viable(self, rule: str, text: str) -> int:
        """The length of the longest prefix of ``text`` that some text of ``rule`` begins with."""
        pre = self.rules[rule][1]
        k = 0
        while k < len(text) and pre.fullmatch(text, 0, k + 1):
            k += 1
        if k != walk(self.switches, rule, text, self.bounds)[1]:
            raise SystemExit(f"{rule} {text[:40]!r}: the expression and the walk stop apart")
        return k

    def judge(self, rule: str, text: str):
        """``None`` where ``rule`` reads ``text`` whole, otherwise the refusal."""
        if self.matches(rule, text):
            refused = None
        elif reason := self.special_of(text) if rule == "number" else self.special_held(text):
            refused = {"reason": reason, "index": 0}
        elif (j := self.zeros_at(rule, text)) is not None:
            refused = {"reason": "CHARACTER", "index": j}
        else:
            k = self.viable(rule, text)
            refused = {"reason": "END" if k == len(text) else "CHARACTER", "index": k}
        if refused != walk_judge(self.switches, rule, text, self.bounds):
            raise SystemExit(f"{rule} {text[:40]!r}: the expression and the walk refuse it apart")
        return refused

    def special_of(self, text: str) -> str | None:
        """``NAN`` or ``INFINITY`` where ``text`` is, whole, a special value that
        allow_special_values would read under the grammar's other switches, and that switch is off;
        otherwise None. A text that only begins like one is no special value."""
        if SPECIAL in self.switches or not self.special.fullmatch(text):
            return None
        return "NAN" if text.endswith("nan") else "INFINITY"

    def special_held(self, text: str) -> str | None:
        """Of a rational, a complex or a hex-float, none of which holds a special value: where
        ``text`` is, whole, one that number's grammar would read with allow_special_values and the
        other switches as they are, ``NAN`` or ``INFINITY`` with that switch off, and
        ``SPECIAL_VALUE`` with it on, as a typed read that holds none answers; otherwise None."""
        if not self.special.fullmatch(text):
            return None
        if SPECIAL in self.switches:
            return "SPECIAL_VALUE"
        return "NAN" if text.endswith("nan") else "INFINITY"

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

    def __init__(self, switches: frozenset[str], text: str, bounds: Bounds = UNBOUNDED):
        self.on, self.t, self.i = switches.__contains__, text, 0
        self.zeros: int | None = None
        # The special value read, NAN or INFINITY, once its last letter is taken.
        self.special: str | None = None
        self.whole_digits, self.before_point, self.after_point = bounds
        # Where a bound is what stopped the walk: a digit, a separator, a point or an exponent's
        # letter that the walk would take with no bound set.
        self.at_bound = False

    def at(self, chars: str) -> bool:
        return self.i < len(self.t) and self.t[self.i] in chars

    def take(self, chars: str) -> None:
        if not self.at(chars):
            raise Stop
        self.i += 1

    def run(self, chars: str, most: int | None = None) -> int:
        """A digit, then digits, each pair with a separator between them where that is allowed,
        and at most ``most`` digits: the count of digits taken."""
        self.take(chars)
        count = 1
        while True:
            if most is not None and count == most:
                if self.at(chars) or (self.on("allow_separators") and self.at("_")):
                    self.at_bound = True
                return count
            if self.on("allow_separators") and self.at("_"):
                self.i += 1
                self.take(chars)
            elif self.at(chars):
                self.i += 1
            else:
                return count
            count += 1

    def lead(self) -> None:
        if self.at("-+" if self.on("allow_plus_sign") else "-"):
            self.i += 1

    def natural(self, most: int | None = None) -> int:
        if self.on(LEADING_ZEROS):
            return self.run(DIGITS, most)
        if self.at("0"):
            self.i += 1
            return 1
        return self.run_after_nonzero(most)

    def run_after_nonzero(self, most: int | None = None) -> int:
        self.take("123456789")
        self.i -= 1
        return self.run(DIGITS, most)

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
                self.run(DIGITS, self.after_point)
                self.exponent()
            elif self.on("allow_special_values") and self.at("i"):
                self.word("inf")
                if self.at("i"):
                    self.word("inity")
                self.special = "INFINITY"
            elif self.on("allow_special_values") and not signed and self.at("n"):
                self.word("nan")
                self.special = "NAN"
            else:
                raise Stop
            return
        if self.on("allow_radix_prefixes") and self.t[self.i : self.i + 1] == "0":
            prefix = self.t[self.i + 1 : self.i + 2]
            if prefix and prefix in "xob":
                self.i += 2
                self.run({"x": HEXDIGITS, "o": "01234567", "b": "01"}[prefix])
                return
        count = self.natural(self.whole_digits)
        # A decimal's digits before its point are held to their own bound, which is the integer's
        # where it is not set: a point or an exponent's letter after more is refused at it.
        before = self.whole_digits if self.before_point is None else self.before_point
        decimal = self.at(".") or (not self.on(NO_EXPONENT) and self.at("eE"))
        if decimal and before is not None and count > before:
            self.at_bound = True
            raise Stop
        if self.at("."):
            self.i += 1
            self.run(DIGITS, self.after_point)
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
        elif self.at("ij"):
            self.i += 1
        # Otherwise a real alone, whole where nothing follows it.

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
SPECIAL = "allow_special_values"


def walked(switches: frozenset[str], rule: str, text: str, bounds: Bounds = UNBOUNDED) -> Walk:
    w = Walk(switches, text, bounds)
    try:
        {"number": w.number, "rational": w.rational, "complex": w.complex,
         "hex-float": w.hex_float}[rule]()  # fmt: skip
        w.whole, w.stopped = w.i == len(text), False
    except Stop:
        w.whole, w.stopped = False, True
    return w


def walk(
    switches: frozenset[str], rule: str, text: str, bounds: Bounds = UNBOUNDED
) -> tuple[bool, int]:
    """Whether the walk reads ``text`` whole as ``rule``, and where it stops."""
    w = walked(switches, rule, text, bounds)
    return w.whole, w.i


def walk_judge(
    switches: frozenset[str], rule: str, text: str, bounds: Bounds = UNBOUNDED
) -> dict | None:
    """The walk's refusal: a denominator of zeros alone at its first zero, and any other text
    where the walk stops."""
    w = walked(switches, rule, text, bounds)
    if w.whole:
        return None
    if rule == "number" and SPECIAL not in switches:
        wide = walked(switches | {SPECIAL}, rule, text, bounds)
        if wide.whole and wide.special:
            return {"reason": wide.special, "index": 0}
    if rule != "number":
        # A production that holds no special value names one that number would read whole.
        wide = walked(switches | {SPECIAL}, "number", text, bounds)
        if wide.whole and wide.special:
            reason = "SPECIAL_VALUE" if SPECIAL in switches else wide.special
            return {"reason": reason, "index": 0}
    if w.zeros is not None:
        return {"reason": "CHARACTER", "index": w.zeros}
    return {"reason": "END" if w.i == len(text) else "CHARACTER", "index": w.i}


def most_of(options: dict) -> int:
    """The greatest length of a text, which the digits of an integer are held to as well."""
    return options.get("max_length", MAX_LENGTH)


TOO_LONG = "max_length"
# The count of an integer refused for max_length by its value's digits, where its text is within
# the bound. The owner ruled "agree with no count when the value written out broke it": "none"
# holds no count there. "text" would count the text's code points, and "digits" the value's digits
# written out, the two readings not taken. A write's text never has fewer code points than its
# value's digits, so a write counts its text under each.
VALUE_DIGITS_COUNT = "none"
# The power of ten of a decimal's leading digit, held to IEEE 754 decimal128's: Etiny, its subnormal
# floor, to Emax. A zero's exponent is held to -ETINY places, its clamp.
ETINY, EMAX = -6176, 6144
OUT_OF_RANGE = {"constraint": "exponent"}


def length_refusal(options: dict, text: str) -> dict | None:
    """The refusal of a text for its length, or None: its code points, a lone surrogate one."""
    return length_of(options, len(text))


def length_of(options: dict, code_points: int) -> dict | None:
    """The refusal of a text of so many code points for its length, with its count, or None."""
    if code_points < options.get("min_length", 0):
        return {"constraint": "min_length", "count": code_points}
    return too_long(code_points) if code_points > most_of(options) else None


def too_long(count: int | None) -> dict:
    """A refusal for max_length, of so many code points, or with no count where it is None."""
    return {"constraint": TOO_LONG} if count is None else {"constraint": TOO_LONG, "count": count}


def value_too_long(text: str, digits: int) -> dict:
    """The refusal of an integer read whose value has more digits than max_length, its text within
    the bound, by the reading ``VALUE_DIGITS_COUNT`` names."""
    return too_long({"text": len(text), "digits": digits, "none": None}[VALUE_DIGITS_COUNT])


def is_too_long(refusal) -> bool:
    return isinstance(refusal, dict) and refusal.get("constraint") == TOO_LONG


GRAMMARS: dict[tuple, Grammar] = {}


def bounds_of(options: dict | None) -> Bounds:
    """The three bounds on a number's digits, a decimal's before its point the integer's where it
    is not given."""
    o = options or {}
    whole = o.get(INTEGER_DIGITS)
    return whole, o.get(DECIMAL_DIGITS, whole), o.get(FRACTION_DIGITS)


def grammar(options: dict | None) -> Grammar:
    key = (frozenset(k for k in GRAMMAR_SWITCHES if (options or {}).get(k)), bounds_of(options))
    if key not in GRAMMARS:
        GRAMMARS[key] = Grammar(*key)
    return GRAMMARS[key]


def unbounded(g: Grammar) -> Grammar:
    """The grammar of the same switches with no bound on a number's digits."""
    return grammar(dict.fromkeys(g.switches, True))


def widened(g: Grammar) -> Grammar:
    """The grammar of the same switches and bounds with allow_special_values on."""
    key = (g.switches | {SPECIAL}, g.bounds)
    if key not in GRAMMARS:
        GRAMMARS[key] = Grammar(*key)
    return GRAMMARS[key]


def scan_of(g: Grammar, text: str) -> dict:
    """A scan's answer, ``{"accepted": {"end": E}}`` or ``{"refused": ...}``: the longest prefix
    that some number begins with, accepted where it is a number, unless a bound is what ends it.
    Then the text is refused at the character the bound does not take, which the grammar of no
    bound would take: a scan never ends between two digits a bound parts, nor before a point or
    an exponent's letter that a decimal's bound refuses. Where allow_special_values is off, and
    the scan with it on would end after a special value, the text is refused for that value at 0.
    The walk's flags say the same, a second way, and a disagreement stops the writer."""
    k = g.viable("number", text)
    parted = k < len(text) and unbounded(g).viable("number", text[: k + 1]) == k + 1
    special = None
    if SPECIAL not in g.switches:
        wide = widened(g)
        j = wide.viable("number", text)
        special = g.special_of(text[:j]) if wide.matches("number", text[:j]) else None
    if special:
        answer = {"refused": {"reason": special, "index": 0}}
    elif g.matches("number", text[:k]) and not parted:
        answer = {"accepted": {"end": k}}
    else:
        answer = {"refused": {"reason": "END" if k == len(text) else "CHARACTER", "index": k}}
    w = walked(g.switches, "number", text, g.bounds)
    wide_walk = (
        None if SPECIAL in g.switches else walked(g.switches | {SPECIAL}, "number", text, g.bounds)
    )
    if wide_walk is not None and not wide_walk.stopped and wide_walk.special:
        theirs = {"refused": {"reason": wide_walk.special, "index": 0}}
    elif w.at_bound:
        theirs = {"refused": {"reason": "CHARACTER", "index": w.i}}
    elif not w.stopped:
        theirs = {"accepted": {"end": w.i}}
    else:
        theirs = {"refused": {"reason": "END" if w.i == len(text) else "CHARACTER", "index": w.i}}
    if answer != theirs:
        raise SystemExit(f"scan {text[:40]!r}: the expression and the walk scan it apart")
    return answer


JSON = {}
ALL_ON = dict.fromkeys(SWITCHES, True)
PLUS, LP, SV = {"allow_plus_sign": True}, {"allow_leading_point": True}, {SPECIAL: True}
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
    if rest[-1:] not in ("i", "j"):
        # A real alone, of no imaginary part.
        form = {"real": rest}
        if sign:
            form["real_sign"] = sign
        return form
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


# The width each read of a float rounds to, and its bounds with it.
WIDTHS = {
    "binary64": BINARY64,
    "hex-float": BINARY64,
    "binary32": BINARY32,
    "hex-float32": BINARY32,
}


def float_value(answer: str) -> Fraction | float:
    """The value of a float's bits: an exact ``Fraction``, a zero of either sign being 0, or an
    infinity as a ``float``. No NaN comes here."""
    real = struct.unpack(">d" if len(answer) == 16 else ">f", bytes.fromhex(answer))[0]
    if math.isnan(real):
        raise SystemExit("a NaN taken for a value")
    return real if math.isinf(real) else Fraction(real)


def rounded_bound(target: str, bound: str) -> Fraction | float:
    """A bound rounded once to the width of a read of a float, to the nearest value of it, ties to
    the even one, as a read rounds a text: a ``Fraction``, or an infinity as a ``float``."""
    sign, digits, exponent = Decimal(bound).as_tuple()
    n = int("".join(map(str, digits)) or "0")
    num, den = (n * 10**exponent, 1) if exponent >= 0 else (n, 10**-exponent)
    return float_value(round_exact(WIDTHS[target], sign == 1, num, den))


def float_step(target: str, value: Fraction, up: bool) -> Fraction | float:
    """The value of the width next above ``value``, or next below it, ``value`` one of the width:
    from either zero, the least subnormal of that sign."""
    width = WIDTHS[target]
    if value == 0:
        word = 1 | (0 if up else 1 << (width.width + width.p - 1))
        return float_value(f"{word:0{(1 + width.width + width.p - 1) // 4}x}")
    answer = round_exact(width, value < 0, abs(value.numerator), value.denominator)
    word = int(answer, 16) + (1 if up == (value > 0) else -1)
    return float_value(f"{word:0{len(answer)}x}")


def bound_value(options: dict, bound: str, target: str | None) -> Fraction | float:
    """The value a bound holds to a read: exact, or, to a read of a float, rounded to its width."""
    if target in WIDTHS:
        return rounded_bound(target, options[bound])
    return Fraction(Decimal(options[bound]))


def constraint(options: dict, value_of, target: str | None = None, float_of=None) -> str | None:
    """The first bound or step the value ``value_of()`` answers breaks: an exact ``Fraction``, or a
    float that is an infinity. A read of a float judges its bounds by ``float_of()``, the float the
    text rounds to, each bound rounded to its width, and its step by the exact value. A NaN is
    never compared: ``read`` refuses it before. The value is not made where no bound or step is
    set."""
    if not any(b in options for b in BOUNDS):
        return None
    value = value_of()
    special = isinstance(value, float)
    if special and math.isnan(value):
        raise SystemExit("a NaN judged against a bound or a step")
    judged = float_of() if float_of else value
    lo = next((b for b in ("min", "exclusive_min") if b in options), None)
    hi = next((b for b in ("max", "exclusive_max") if b in options), None)

    def below(bound: str) -> bool:
        limit = bound_value(options, bound, target)
        return judged < limit if bound == "min" else judged <= limit

    def above(bound: str) -> bool:
        limit = bound_value(options, bound, target)
        return judged > limit if bound == "max" else judged >= limit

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


def size_range(options: dict) -> tuple[int, int] | None:
    """The least and the greatest integer of the options' size, or None where none is given:
    two's complement's range where it is signed, and the raw bits' where it is not."""
    if SIZE not in options:
        return None
    n = options[SIZE]["bits"]
    return (-(2 ** (n - 1)), 2 ** (n - 1) - 1) if options[SIZE]["signed"] else (0, 2**n - 1)


def float_range(options: dict, target: str) -> bool:
    """Whether the bounds of a read of a float, each rounded once to its width, are each a finite
    value of it and leave a value of it between them, an infinity among them."""
    given = {b: rounded_bound(target, options[b]) for b in BOUNDS[:4] if b in options}
    if any(isinstance(v, float) for v in given.values()):
        return False
    least, greatest = -math.inf, math.inf
    if "min" in given:
        least = given["min"]
    if "exclusive_min" in given:
        least = float_step(target, given["exclusive_min"], True)
    if "max" in given:
        greatest = given["max"]
    if "exclusive_max" in given:
        greatest = float_step(target, given["exclusive_max"], False)
    return least <= greatest


def word_value(width: Binary, word: int) -> Fraction:
    """The magnitude of a word of the width, the infinity's taken as the next power of two."""
    if word == ((1 << width.width) - 1) << (width.p - 1):
        return Fraction(2) ** (width.emax + 1)
    return float_value(f"{word:0{(1 + width.width + width.p - 1) // 4}x}")


def rounds_into(target: str, value: Fraction, up: bool) -> tuple[Fraction, bool]:
    """The end above ``value``, or below it, of the exact values that round to ``value``, a finite
    value of the width, and whether a value at that end rounds to it: halfway to the next value of
    the width, ties going to the even word."""
    width = WIDTHS[target]
    if value == 0:
        half = word_value(width, 1) / 2
        return (half if up else -half), True
    word = int(round_exact(width, False, abs(value.numerator), value.denominator), 16)
    other = word_value(width, word + 1 if up == (value > 0) else word - 1)
    middle = (abs(value) + other) / 2
    return (middle if value > 0 else -middle), word % 2 == 0


def float_steps(options: dict, target: str, step: Fraction) -> bool:
    """Whether a multiple of the step has a float within a read of a float's bounds, both given and
    each rounded to its width: whether one lies among the exact values that round within them
    (ltr8-io/ltr8-number#93)."""
    given = {b: rounded_bound(target, options[b]) for b in BOUNDS[:4] if b in options}
    least = given["min"] if "min" in given else float_step(target, given["exclusive_min"], True)
    most = given["max"] if "max" in given else float_step(target, given["exclusive_max"], False)
    if isinstance(least, float) or isinstance(most, float):
        return True  # an infinity's values have no end on its side
    low, low_held = rounds_into(target, least, False)
    high, high_held = rounds_into(target, most, True)
    first = -((-low) // step) if low_held else low // step + 1
    last = high // step if high_held else -((-high) // step) - 1
    return first <= last


def builds(options: dict, target: str | None = None) -> bool:
    """Whether a grammar and a parser are made with the options: whether they admit anything. To a
    read of a float, its bounds are rounded to its width first (``float_range``)."""
    least = options.get("min_length", 0)
    if least < 0 or not max(least, 1) <= most_of(options) <= UPPER:
        return False
    if not all(sized(options[b]) for b in BOUNDS if b in options):
        return False
    if SIZE in options and not 1 <= options[SIZE]["bits"] <= SIZE_CEILING:
        return False
    span = size_range(options)
    # A bound outside the size's range makes no parser, whichever its kind.
    if span and not all(
        span[0] <= Fraction(Decimal(options[b])) <= span[1] for b in BOUNDS[:4] if b in options
    ):
        return False
    if not all(1 <= options[b] <= UPPER for b in DIGIT_BOUNDS if b in options):
        return False
    if options.get(DECIMAL_DIGITS, 0) > options.get(INTEGER_DIGITS, UPPER):
        return False
    if "min" in options and "exclusive_min" in options:
        return False
    if "max" in options and "exclusive_max" in options:
        return False
    if target in WIDTHS and not float_range(options, target):
        return False
    step = Fraction(Decimal(options["multiple_of"])) if "multiple_of" in options else None
    if step is not None and step <= 0:
        return False
    lo = next((b for b in ("min", "exclusive_min") if b in options), None)
    hi = next((b for b in ("max", "exclusive_max") if b in options), None)
    if target in WIDTHS and lo and hi:
        # Both bounds are rounded, and a step's multiple is judged by the float it rounds to.
        return step is None or float_steps(options, target, step)
    # The range the bounds and the size leave: a size's end stands for a bound not given.
    low = Fraction(Decimal(options[lo])) if lo else span and Fraction(span[0])
    high = Fraction(Decimal(options[hi])) if hi else span and Fraction(span[1])
    if low is not None and high is not None:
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
        if rest == ".nan" and any(b in options for b in BOUNDS):
            # A NaN is never compared: under a bound or a step it is refused as the read refuses
            # it without allow_special_values.
            return "refused", {"reason": "NAN", "index": 0}
        value = float("nan") if rest == ".nan" else float("-inf") if negative else float("inf")
        broken = constraint(options, lambda: value, target)
        if broken:
            return "refused", {"constraint": broken}
        return "accepted", bits(value) if target == "binary64" else binary32_bits(text, g)
    if target in FLOATS:
        value = nearest_float(target, text, g)
        # A read that reads no infinity refuses a finite text that rounds to one, the option set or
        # not: a read of a number without allow_special_values, and a hexadecimal float, which
        # holds no special value under any switch. Otherwise the option alone refuses it.
        reads_infinity = options.get(SPECIAL) and target not in HEX_FLOATS
        overflow = options.get("refuse_overflow") or not reads_infinity
        if overflow and value in INFINITIES:
            return "refused", {"constraint": "refuse_overflow"}
        # The bounds judge the float the text rounds to, each rounded to the width, and the step the
        # text's exact value (ltr8-io/ltr8-number#93).
        broken = constraint(options, lambda: exact(text, g), target, lambda: float_value(value))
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
    # int64, uint64 and integer. A size is judged after the form, SPECIAL_VALUE and DECIMAL, and
    # before the type's range, an integer's digits and the bounds; from the value's digits where
    # they are more than its ends have, so that no vast value is built.
    span = size_range(options)
    if is_decimal(text, g):
        if not options.get("allow_integral_decimals"):
            return "refused", {"reason": "DECIMAL", "index": marker(text)}
        unscaled, scale = stripped(*decimal_value(text))
        if unscaled and scale > 0:
            return "refused", {"reason": "DECIMAL", "index": marker(text)}
        if unscaled == 0:
            value = 0
        else:
            digits = len(str(abs(unscaled))) - scale
            if span and (
                digits > len(str(max(-span[0], span[1])))
                or not span[0] <= unscaled * 10**-scale <= span[1]
            ):
                return "refused", PAST_SIZE
            if target != "integer" and digits > (19 if target == "int64" else 20):
                return "refused", {"reason": "RANGE", "index": 0}
            if target == "integer" and digits > most_of(options):
                return "refused", value_too_long(text, digits)
            value = unscaled * 10**-scale
    else:
        value = int(exact(text, g))
    if span and not span[0] <= value <= span[1]:
        return "refused", PAST_SIZE
    if target == "int64" and not LONG_MIN <= value <= LONG_MAX:
        return "refused", {"reason": "RANGE", "index": 0}
    if target == UINT64 and not 0 <= value <= ULONG_MAX:
        return "refused", {"reason": "RANGE", "index": 0}
    broken = constraint(options, lambda: Fraction(value))
    return ("refused", {"constraint": broken}) if broken else ("accepted", str(value))


def integer_text(value: int) -> str:
    """The text an integer format writes: RFC 8259's ``int``, no plus sign, no leading zero, no
    separator and no prefix, whatever the switches, and ``0`` for zero."""
    return str(value)


def write(fmt: str, value: int, options: dict) -> tuple:
    """The answer of an integer format's write of ``value`` under ``options``, by the rule of a
    write: the read of the text it would write, which judges it in the read's order, a length
    first. ``("written", text)``, ``("reason", name)``, with no index, or ``("constraint", name,
    count)``, the count of the text where the constraint bounds a length and None where not. No
    value of the case format's shapes is past what the form can spell, so no writer's reason
    refuses one."""
    text = integer_text(value)
    verdict, answer = read(fmt, options, text)
    if verdict == "accepted":
        if answer != text:
            raise SystemExit(f"{value} of {fmt} under {options}: read back as {answer}")
        return "written", text
    if "reason" in answer:
        return "reason", answer["reason"]
    count = answer.get("count")
    if answer["constraint"] in LENGTHS and count != len(text):
        raise SystemExit(f"{value} of {fmt} under {options}: a length counted {count}")
    return "constraint", answer["constraint"], count


# The spelling of a float and of an exact decimal. The manager asked the owner: "Do you agree that a
# format writes a float in the ECMAScript layout with negative zero kept as `-0` and a 32-bit float
# in its own shortest digits, and a decimal with its scale kept and a lowercase `e`, including
# `0e+3` for zero?" The owner's answer: "yes.. agree with both recommendations." The zero of an
# exponent above 0 is back with the owner, as are the points below.
#
# Under refuse_exponent the manager put to the owner: "a caller who sets refuse_exponent is
# describing a text grammar with no exponents, and would expect the format to write that grammar."
# The owner's answer: "this is correct. if what is written can't be written to a value that can be
# read the write should be rejected." So a write under it writes the plain layout.
SPELLING_ASKED = (
    "Do you agree that a format writes a float in the ECMAScript layout with negative zero kept as"
    " `-0` and a 32-bit float in its own shortest digits, and a decimal with its scale kept and a"
    " lowercase `e`, including `0e+3` for zero?"
)
SPELLING_RULED = "yes.. agree with both recommendations."

# Each value no read under the options gives back, and its write: "same", written as the same
# number in the layout the read takes, or "refused", the write refused for WRITE_REFUSAL; None
# states no case that turns on it. The first is the owner's, who asked: "if the source is a
# BigDecimal and is stored as 1x10^3 and it is being written to a decimal format with
# refuse_exponent true, why refuse it?  1000 is a valid number that another program reading with
# the same schema could read. So why reject it?" The two zeros are the manager's reading of it.
UNRULED: dict[str, str | None] = {
    # A decimal of an exponent above 0 under refuse_exponent: 1E+3 as 1000, or refused.
    "positive_exponent": "same",
    # A decimal zero of an exponent above 0, which no read gives: 0, or refused.
    "zero_above": "same",
    # A decimal zero below the read's clamp of its places, -6,176: 0e-6176, or refused.
    "zero_below": "same",
}
# The refusal of such a write where the owner rules "refused": a reason with no index, as a write's
# refusal states one. Proposed: the read's reason for an exponent, CHARACTER, under refuse_exponent;
# a writer's reason of its own for a zero no read gives.
WRITE_REFUSAL = {"positive_exponent": "CHARACTER", "zero_above": "ZERO", "zero_below": "ZERO"}


class Unruled(Exception):
    """A write whose text turns on a point the owner has yet to rule."""


class Unwritten(Exception):
    """A write refused for a point the owner ruled so: its reason."""


def ruled(point: str) -> bool:
    """Whether a write that turns on ``point`` writes the same number; raises where it is refused,
    or not ruled."""
    mode = UNRULED[point]
    if mode is None:
        raise Unruled(point)
    if mode == "refused":
        raise Unwritten(WRITE_REFUSAL[point])
    return True


# The formats whose accepted reads hold written, and those that write a value case.
WRITTEN_FORMATS = ("binary64", "binary32", "decimal", "complex")
VALUE_FORMATS = (*WRITTEN_FORMATS, "rational")
FLOAT_WRITES = ("binary64", "binary32")
# The bounds a float's read judges on the float the text rounds to: its constraints on the value.
FLOAT_BOUNDS = ("min", "exclusive_min", "max", "exclusive_max")


def ten_power(magnitude: Fraction) -> int:
    """The ``n`` of a magnitude above zero: 10^(n-1) <= magnitude < 10^n."""
    n = len(str(magnitude.numerator)) - len(str(magnitude.denominator))
    while Fraction(10) ** n <= magnitude:
        n += 1
    while Fraction(10) ** (n - 1) > magnitude:
        n -= 1
    return n


def shortest(width: Binary, magnitude: Fraction) -> tuple[str, int]:
    """The fewest digits ``d1...dk`` and the power ``n`` of a decimal ``0.d1...dk * 10^n`` that
    rounds to the same float of the width as ``magnitude``, a float's own value above zero: of the
    fewest, the nearest it, and of two as near the even one, as ECMAScript's Number::toString."""
    word = round_exact(width, False, magnitude.numerator, magnitude.denominator)
    n0 = ten_power(magnitude)
    for k in range(1, 20):
        scaled = magnitude * Fraction(10) ** (k - n0)
        low = scaled.numerator // scaled.denominator
        found = []
        for c in (low, low + 1):
            num, den = (c * 10 ** (n0 - k), 1) if n0 >= k else (c, 10 ** (k - n0))
            if c and round_exact(width, False, num, den) == word:
                found.append(c)
        if found:
            best = min(found, key=lambda c: (abs(c - scaled), c % 2))
            digits = str(best)
            return digits.rstrip("0"), len(digits) + n0 - k
    raise SystemExit(f"{magnitude}: no digits read back")


def laid_out(negative: bool, digits: str, n: int, plain: bool = False) -> str:
    """The text of ``0.d1...dk * 10^n``, its sign before it: ECMAScript's layout, plain digits from
    10^-6 up to but not including 10^21, no point on a whole number, and otherwise the first digit,
    the others after a point, and an exponent with its sign; or, ``plain``, the digits always."""
    k = len(digits)
    if digits == "0":
        body = "0"
    elif k <= n and (plain or n <= 21):
        body = digits + "0" * (n - k)
    elif n > 0 and (plain or n <= 21):
        body = digits[:n] + "." + digits[n:]
    elif plain or -6 < n <= 0:
        body = "0." + "0" * -n + digits
    else:
        e = n - 1
        rest = "." + digits[1:] if k > 1 else ""
        body = f"{digits[0]}{rest}e{'+' if e > 0 else '-'}{abs(e)}"
    return ("-" if negative else "") + body


def float_spelling(fmt: str, answer: str, options: dict) -> str:
    """The text a float format writes of its bits: ``.nan`` of every NaN, whatever its sign and
    payload; ``.inf`` and ``-.inf``; and of a finite value its fewest digits in ECMAScript's layout,
    a zero ``0`` and a negative one ``-0``."""
    width = WIDTHS[fmt]
    word = int(answer, 16)
    top = 1 << (width.width + width.p - 1)
    negative, magnitude_word = bool(word & top), word & (top - 1)
    infinity = ((1 << width.width) - 1) << (width.p - 1)
    if magnitude_word > infinity:
        return ".nan"
    if magnitude_word == infinity:
        return "-.inf" if negative else ".inf"
    size = (1 + width.width + width.p - 1) // 4
    magnitude = float_value(f"{magnitude_word:0{size}x}")
    if magnitude == 0:
        return "-0" if negative else "0"
    digits, n = shortest(width, magnitude)
    # Under refuse_exponent the plain layout, by the owner's ruling.
    return laid_out(negative, digits, n, plain=bool(options.get(NO_EXPONENT)))


def decimal_spelling(unscaled: int, exponent: int, options: dict) -> str:
    """The text of the decimal ``unscaled * 10^exponent``, its scale kept: the General Decimal
    Arithmetic's scientific string, with a lowercase ``e`` and a sign on every exponent. Plain where
    the exponent is 0 or below and the adjusted exponent, that of the first digit, is -6 or above;
    otherwise the first digit, the others after a point, and the adjusted exponent."""
    if unscaled == 0 and exponent > 0 and ruled("zero_above"):
        exponent = 0
    if unscaled == 0 and exponent < ETINY and ruled("zero_below"):
        exponent = ETINY
    digits = str(abs(unscaled))
    adjusted = exponent + len(digits) - 1
    plain = exponent <= 0 and adjusted >= -6
    # Under refuse_exponent the plain layout, by the owner's ruling: of an exponent of 0 or below
    # the same unscaled value and exponent read back; of one above, no read gives the scale back.
    if options.get(NO_EXPONENT):
        plain = exponent <= 0 or ruled("positive_exponent")
    if plain and exponent >= 0:
        body = digits + ("0" * exponent if unscaled else "")
    elif plain:
        padded = digits.rjust(-exponent + 1, "0")
        body = padded[:exponent] + "." + padded[exponent:]
    else:
        rest = "." + digits[1:] if len(digits) > 1 else ""
        body = f"{digits[0]}{rest}e{'+' if adjusted >= 0 else '-'}{abs(adjusted)}"
    return ("-" if unscaled < 0 else "") + body


def part_value(sign: str | None, magnitude: str) -> tuple[int, int]:
    """The unscaled value and exponent of a part of a complex, as ``decimal`` reads it: its digits
    as written, a zero of no sign, its places clamped and no power of ten above 0."""
    text = ("-" if sign == "-" else "") + magnitude
    unscaled, scale = decimal_value(text)
    if unscaled == 0:
        scale = min(max(scale, 0), -ETINY)
    return unscaled, -scale


def decimal_of(pair: tuple[int, int]) -> dict:
    return {"exponent": str(pair[1]), "unscaled": str(pair[0])}


def complex_value(form: dict) -> dict:
    """The exact complex number of a form: each part as ``decimal`` reads it, 0 for a part not
    written."""
    real = part_value(form.get("real_sign"), form["real"]) if "real" in form else (0, 0)
    imaginary = (
        part_value(form.get("imaginary_sign"), form["imaginary"]) if "imaginary" in form else (0, 0)
    )
    return {"imaginary": decimal_of(imaginary), "real": decimal_of(real)}


def complex_spelling(value: dict, options: dict) -> str:
    """The text a complex format writes: the real part, ``+`` or ``-``, the imaginary part's
    magnitude, and ``i``, each part spelled as a decimal is; both parts always."""
    real, imaginary = value["real"], value["imaginary"]
    r = decimal_spelling(int(real["unscaled"]), int(real["exponent"]), options)
    u = int(imaginary["unscaled"])
    i = decimal_spelling(abs(u), int(imaginary["exponent"]), options)
    return f"{r}{'-' if u < 0 else '+'}{i}i"


def rational_value(form: dict) -> dict:
    """The terms of a rational's form as read: the numerator signed, a zero of no sign."""
    numerator = int(form["numerator"].replace("_", ""))
    numerator = -numerator if form.get("sign") == "-" else numerator
    denominator = int(form["denominator"].replace("_", ""))
    return {"denominator": str(denominator), "numerator": str(numerator)}


def in_lowest_terms(value: dict) -> bool:
    """Whether a rational's terms are its lowest, the sign on the numerator, 0/1 for zero: what a
    port whose type reduces holds."""
    return math.gcd(int(value["numerator"]), int(value["denominator"])) == 1


def spelling(fmt: str, value, options: dict) -> str:
    """The text ``fmt`` writes of ``value``, in the shape a case states it."""
    if fmt in FLOAT_WRITES:
        return float_spelling(fmt, value, options)
    if fmt == "decimal":
        return decimal_spelling(int(value["unscaled"]), int(value["exponent"]), options)
    if fmt == "complex":
        return complex_spelling(value, options)
    return f"{int(value['numerator'])}/{int(value['denominator'])}"


def value_read(fmt: str, accepted):
    """The value a read gives, as a write takes it: a float's bits, a decimal, the exact complex
    number of a form, or a rational's terms."""
    if fmt == "complex":
        return complex_value(accepted)
    if fmt == "rational":
        return rational_value(accepted)
    return accepted


def read_written(fmt: str, options: dict, text: str):
    """The verdict and answer of the read of a written text, its answer a value."""
    if fmt in ("rational", "complex"):
        answer = production_answer(fmt, options, text)
        if "refused" in answer:
            return "refused", answer["refused"]
        return "accepted", value_read(fmt, answer["accepted"])
    return read(fmt, options, text)


def held_decimal(value: dict, options: dict) -> dict:
    """The decimal a read of a decimal's written text gives: the same, but a zero of no power of
    ten above 0 and its places clamped at 6,176, and, under refuse_exponent, a power of ten above
    0 written out."""
    unscaled, exponent = int(value["unscaled"]), int(value["exponent"])
    if unscaled == 0:
        exponent = min(max(exponent, ETINY), 0)
    elif exponent > 0 and options.get(NO_EXPONENT):
        unscaled, exponent = unscaled * 10**exponent, 0
    return {"exponent": str(exponent), "unscaled": str(unscaled)}


def as_read(fmt: str, value, options: dict):
    """The value the read of a value's written text gives: the value, but the one NaN for every NaN,
    and a decimal as ``held_decimal`` gives it, each part of a complex alike."""
    if fmt in FLOAT_WRITES:
        quiet = "7ff8000000000000" if fmt == "binary64" else "7fc00000"
        return quiet if float_spelling(fmt, value, {}) == ".nan" else value
    if fmt == "decimal":
        return held_decimal(value, options)
    if fmt == "complex":
        return {k: held_decimal(v, options) for k, v in value.items()}
    return value


def write_value(fmt: str, value, options: dict) -> tuple:
    """The answer of a write of ``value`` by ``fmt`` under ``options``, by the rule of a write: the
    read of the text it would write judges it, in the read's order, a length first. Its answer is
    ``("written", text)``, ``("reason", name)``, or ``("constraint", name, count)``, the count of
    the text where the constraint bounds a length. Raises ``Unruled`` where the text turns on a
    point the owner has yet to rule. A text read back gives the value as ``as_read`` holds it."""
    try:
        text = spelling(fmt, value, options)
    except Unwritten as refusal:
        return "reason", refusal.args[0]
    verdict, answer = read_written(fmt, options, text)
    if verdict == "accepted":
        if answer != as_read(fmt, value, options):
            raise SystemExit(f"{value} of {fmt} under {options}: {text!r} read back as {answer}")
        return "written", text
    if "reason" in answer:
        return "reason", answer["reason"]
    count = answer.get("count")
    if answer["constraint"] in LENGTHS and count != len(text):
        raise SystemExit(f"{value} of {fmt} under {options}: a length counted {count}")
    return "constraint", answer["constraint"], count


def production_answer(fmt: str, options: dict, text: str) -> dict:
    """The answer of ``number``, ``rational`` or ``complex``: ``{"refused": ...}`` for the text's
    length first, then for its form, or ``{"accepted": form}``."""
    refused = length_refusal(options, text)
    if refused:
        return {"refused": refused}
    g = grammar(options)
    refused = g.judge(fmt, text)
    if refused:
        return {"refused": refused}
    if fmt == "number":
        return {"accepted": number_form(g, text)}
    return {"accepted": rational_form(text) if fmt == "rational" else complex_form(g, text)}


def limited(fmt: str, options: dict, text: str) -> bool:
    """Whether a case is refused for the greatest length, of its text or of the value it builds."""
    if fmt in TYPED:
        verdict, answer = read(fmt, options, text)
        return verdict == "refused" and is_too_long(answer)
    return fmt != "scan" and is_too_long(length_refusal(options, text))


# The constraints on the value an integer read judges: the bounds, the step and the size; and
# integer's max_length where the text is within it and the value's digits written out broke it, a
# refusal that holds no count. A length the text breaks is a constraint on the text.
ON_THE_VALUE = (*BOUNDS, SIZE)


def on_the_value(case: dict) -> bool:
    """Whether a case of an integer read is refused for a constraint on the value."""
    refused = case.get("refused", {})
    if refused.get("constraint") in ON_THE_VALUE:
        return True
    return refused.get("constraint") == TOO_LONG and "count" not in refused


def value_of_refused(case: dict) -> int | None:
    """The value of a case of an integer read refused for a constraint on the value: the text read
    again with the case's options, leaving out each that names one; None where that read too is
    refused, or the case is of no such refusal."""
    if case["format"] not in INTEGER_READS or not on_the_value(case) or "input" not in case:
        return None
    # The read again leaves out the constraints on the value, and integer's max_length where it is
    # the one broken, which then holds its default.
    left_out = (
        (*ON_THE_VALUE, TOO_LONG) if case["refused"]["constraint"] == TOO_LONG else ON_THE_VALUE
    )
    options = {k: v for k, v in case.get("options", {}).items() if k not in left_out}
    verdict, answer = read(case["format"], options, lc.as_text(case["input"]))
    return int(answer) if verdict == "accepted" else None


def hold_writes(cases: list[dict]) -> list[str]:
    """The contract's rules of a write again, held over the integer reads, which stop the writer
    where a case breaks one; answers the ids of the spellings out of bounds.

    - A case refused for a constraint on the value read: its value written again under all the
      case's options is refused for the case's constraint, or for a length the case sets, and for
      nothing else; never for a length held by its default (A value written again past a default
      length).
    - An accepted case whose ``written`` breaks a bound of its own, a length or a run of digits, set
      or by default, which the text read keeps: a spelling out of bounds, whose write of the value
      read is refused for that bound."""
    spelt = []
    for case in cases:
        fmt, options = case["format"], case.get("options", {})
        if fmt not in INTEGER_READS:
            continue
        value = value_of_refused(case)
        if value is not None:
            answer = write(fmt, value, options)
            broken = case["refused"]["constraint"]
            bound = options.get(TOO_LONG, MAX_LENGTH)
            if (
                answer[0] != "constraint"
                or not (answer[1] == broken or (answer[1] in LENGTHS and answer[1] in options))
                or (broken == TOO_LONG and answer[1] == TOO_LONG and not answer[2] > bound)
            ):
                raise SystemExit(
                    f"{case['id']}: refused for {broken}, and its value written again under its"
                    f" options answers {answer[:2]}: state that write as a value case of its own"
                )
        if "accepted" in case:
            answer = write(fmt, int(case["accepted"]), options)
            if answer[0] != "written":
                spelt.append(case["id"])
            elif answer[1] != case["written"]:
                raise SystemExit(f"{case['id']}: written {case['written']!r}, its write {answer}")
    return [*spelt, *hold_value_writes(cases)]


def hold_value_writes(cases: list[dict]) -> list[str]:
    """``hold_writes``'s rules over the reads of the other formats that write, a float's, a
    decimal's and a complex's: the bounds and the step are a decimal's constraints on the value,
    and the bounds a float's, whose step judges the text's exact value and so is a constraint on
    the text (ltr8-io/ltr8-number#93); a rule every read holds, as decimal's exponent, is read again
    by none, and a complex has no bound. Answers the ids of their spellings out of bounds."""
    spelt = []
    for case in cases:
        fmt, options = case["format"], case.get("options", {})
        if fmt not in WRITTEN_FORMATS or "input" not in case:
            continue
        text = lc.as_text(case["input"])
        broken = case.get("refused", {}).get("constraint")
        on_value = BOUNDS if fmt == "decimal" else () if fmt == "complex" else FLOAT_BOUNDS
        if broken in on_value:
            kept = {k: v for k, v in options.items() if k not in BOUNDS}
            verdict, answer = read(fmt, kept, text)
            if verdict == "accepted":
                written = write_value(fmt, answer, options)
                if written[0] != "constraint" or not (
                    written[1] == broken or (written[1] in LENGTHS and written[1] in options)
                ):
                    raise SystemExit(
                        f"{case['id']}: refused for {broken}, and its value written again under"
                        f" its options answers {written[:2]}"
                    )
        if "accepted" in case:
            answer = write_value(fmt, value_read(fmt, case["accepted"]), options)
            if answer[0] != "written":
                spelt.append(case["id"])
            elif answer[1] != case["written"]:
                raise SystemExit(f"{case['id']}: written {case['written']!r}, its write {answer}")
    return spelt


# The cases.

# The family the length limit is asked in. A case of any other that the default would refuse states
# the upper bound, unless that would refuse it too.
LIMIT_FAMILY = "choice-length-limit"
# The family of a decimal's exponent, which asks the default limit of an integer beside it.
EXPONENT_FAMILY = "choice-decimal-exponent"
# The families of ltr8-io/ltr8-number#71's two switches. The first asks the default maximum length
# too, its leading zeros counted.
ZEROS_FAMILY, NO_EXPONENT_FAMILY = "choice-leading-zeros", "choice-refuse-exponent"
# The family of ltr8-io/ltr8-number#72's bounds asks the default too, a bound beside it.
# The family of the size of ltr8-io/ltr8-number#84 asks it too, beside the digits of an integer.
SIZE_FAMILY = "choice-integer-size"
ASKS_LIMIT = (LIMIT_FAMILY, EXPONENT_FAMILY, ZEROS_FAMILY, "choice-digit-bounds", SIZE_FAMILY)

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
        # The writes of a value that turn on a point the owner has yet to rule, stated as no case.
        self.unruled: list[tuple] = []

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
        if builds(options, fmt):
            raise SystemExit(f"{options}: options that build a parser")
        case = {"id": self.next_id(family, group), "format": fmt, "options": options}
        cases.append({**case, "refused": {"options": True}})

    def case(self, cases, family, group, fmt, text, options=None, keep_false=()) -> dict:
        options = {k: v for k, v in (options or {}).items() if v is not False or k in keep_false}
        if not builds(options) and fmt not in WIDTHS:
            raise SystemExit(f"{text[:40]!r}: a case read under options that build no parser")
        if not builds(options, fmt):
            # A bound of a read of a float that rounds to an infinity, or bounds that leave no value
            # of its width once rounded: the read is no case, and its options make no parser.
            self.refused(cases, family, group, fmt, options)
            return cases[-1]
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
            if verdict == "accepted" and fmt in INTEGER_READS:
                case["written"] = integer_text(int(answer))
            elif verdict == "accepted" and fmt in WRITTEN_FORMATS:
                case["written"] = spelling(fmt, answer, options)
        elif fmt == "scan":
            case.update(scan_of(g, text))
        else:
            case.update(production_answer(fmt, options, text))
            if fmt in WRITTEN_FORMATS and "accepted" in case:
                case["written"] = spelling(fmt, value_read(fmt, case["accepted"]), options)
            refused = case.get("refused")
            if (
                fmt == "number"
                and not options
                and not length_refusal(options, text)
                and (refused is None) != (RFC_8259.fullmatch(text) is not None)
            ):
                raise SystemExit(f"{text!r}: the grammar and RFC 8259's expression disagree")
        self.add(cases, family, case)
        return case

    def value(self, cases, family, group, fmt, value, options=None) -> dict | None:
        """A case of a format's write: the value, and the text written or the refusal; None, and
        no case, where the write turns on a point the owner has yet to rule."""
        options = options or {}
        writes = fmt in INTEGER_READS or fmt in VALUE_FORMATS
        if not writes or not builds(options, fmt if fmt in TYPED else None):
            raise SystemExit(f"{value} of {fmt} under {options}: no write of the format")
        try:
            if fmt in INTEGER_READS:
                answer = write(fmt, value, options)
            else:
                answer = write_value(fmt, value, options)
        except Unruled as point:
            self.unruled.append((fmt, point.args[0], value, options))
            return None
        case = {"id": self.next_id(family, group), "format": fmt}
        if options:
            case["options"] = options
        case["value"] = str(value) if fmt in INTEGER_READS else value
        if answer[0] == "written":
            case["written"] = answer[1]
        elif answer[0] == "reason":
            case["refused"] = {"reason": answer[1]}
        elif answer[2] is None:
            case["refused"] = {"constraint": answer[1]}
        else:
            case["refused"] = {"constraint": answer[1], "count": answer[2]}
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
        scanned = scan_of(g, text)
        if fmt == "scan" and "accepted" in scanned:
            case["accepted"] = scanned["accepted"]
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
    anchors_72()
    choice_leading_zeros(w)
    choice_refuse_exponent(w)
    complete(w.families)
    choice_digit_bounds(w)
    rfc_9651(w)
    choice_decimal_text(w)
    complete_72(w.families)
    anchors_84()
    choice_integer_size(w)
    integer_writing(w)
    value_writing(w)
    hold_writes([c for f in w.families for c in f.cases])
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
                 ".i", ".n", ".", "-.", ".nanx", ".infx", ".infinityx"]:  # fmt: skip
        w.case(cases, "choice-special-values", "on", "number", text, {"allow_special_values": True})
    special_refusals(w, cases)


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
        " magnitude, an imaginary alone or a real alone, with every switch off and every one on,"
        " and a real alone under each switch that changes a magnitude.",
    )
    texts = ["3+4i", "3-4j", "4i", "-2.5j", "-3.5-2e1j", "0.5-0.25i", "0.5i", "0e3j", "3 4i", "3,4i",
             "3+4", "3+i", "i", "+4i", "-.5-.5j", ".5i", "1e+5i", "1e+5+1e-5i", "1_0+2i", "3+4_0i",
             "3+.5i", "1.5-2e1j", "00i", "3+04i", "3++4i", "3+4ii", "3+4k", "1e5", "3-", "-",
             "1.e1i", "3e+4-5E-6j"]  # fmt: skip
    for options, group in [(JSON, "strict"), (ALL_ON, "all-on")]:
        for text in texts:
            w.case(cases, "choice-complex", group, "complex", text, options)
    real_alone(w, cases)


# A real alone is a complex number of no imaginary part: an integer or a decimal as number reads
# it under the same switches, and no based integer, hexadecimal float, special value or rational.
# Each text is read beside it as number, which a caller asks first to tell a number from the rest.
REAL_TEXTS = ["42", "-42", "+42", "0", "-0", "3.14", "-3.14", "+3.14", "0.0", "1e5", "1E-5",
              "-2.5e+3", "1.5e3", ".5", "-.5", "+.5e1", "1_000", "1_000.5", "1e1_0", "042", "00",
              "-007.50", "1234", "1.2345", "1.", "1e", "1e+", "-", "+", "", ".", "1_", "_1",
              "0x1F", "-0x1F", "0b1", "0o7", "0x1p3", ".inf", "-.inf", ".nan", "1/2", "3+", "3+4",
              "3-4", "3i4", "1.5.5", "42 ", " 42", "42,", "4i", "-4i", "+4i", "3+4i", "42+0i",
              "\u0664\u0662"]  # fmt: skip


def real_alone(w: Writer, cases: list[dict]) -> None:
    name = "choice-complex"
    settings = [("strict", JSON), ("plus-sign", {"allow_plus_sign": True}),
                ("leading-point", {"allow_leading_point": True}), ("separators", SEP),
                ("zeros", LZ), ("no-exponent", NE), ("zeros-no-exponent", {**LZ, **NE}),
                ("all-on", ALL_ON), ("bounds", {INTEGER_DIGITS: 3, FRACTION_DIGITS: 2})]  # fmt: skip
    for setting, options in settings:
        for text in REAL_TEXTS:
            case = w.case(cases, name, f"real.{setting}", "complex", text, options)
            # A number of no prefix and no special value, with no bound on its digits, is a
            # complex number too, a real alone, and a real alone is such a number.
            free = unbounded(grammar(options))
            number = free.judge("number", text) is None
            kind = number_form(free, text)["kind"] if number else None
            accepted = case.get("accepted", {})
            real = "real" in accepted and "imaginary" not in accepted
            if real != (kind in ("integer", "float")):
                raise SystemExit(f"complex {text!r} under {options}: {accepted}, a number's {kind}")
            if real and accepted["real"] != sign_of(text)[1]:
                raise SystemExit(f"complex {text!r} under {options}: the real is not as written")
            w.case(cases, name, f"real.{setting}.number", "number", text, options)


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
        "The bounds and the step: a decimal's and an integer's judged on the exact value a text"
        " writes, and a float's bounds rounded to its width and judging the float the text rounds"
        " to, its step the exact value; the lower bound first, then the upper, then the step, and"
        " options that build no parser.",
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
                if builds(options, target):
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

# A text and the float it rounds to on two sides of a bound, or the bound at one of them: the float
# is judged against the bound rounded to the width, and the text by the step (ltr8-io/ltr8-number#93).
# The float nearest 0.1 is above 0.1 in each format, and no multiple of it.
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
        " float: refused for refuse_overflow by a hexadecimal float always, and by the others without"
        " allow_special_values, whatever that option is; with the switch, the infinity it rounds to"
        " in a binary64 and a binary32, or its refusal under the option; either side of"
        " the point halfway to the next power of two; the zeros and the special values, which the"
        " option does not refuse; and the bounds, each rounded to the read's width, one that rounds"
        " to an infinity making no parser.",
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
        for bounds, sign in overflow_order(half):
            add("order", sign + past_half, {**refuse, **bounds})
        for bounds in [{"max": "0.5"}, {"min": "2"}, {"multiple_of": "3"}, {"max": "1"}]:
            add("order", one, {**refuse, **bounds})

        if target not in HEX_FLOATS:
            # A hexadecimal float is no number, and no overflow.
            add("order", "0x1p9999", refuse)
            add("order", "0x1p9999", {**ALL_ON, **refuse})

        # A bound is rounded to the width: one past the greatest float rounds to it, or to an infinity,
        # and then makes no parser (ltr8-io/ltr8-number#93).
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

        # With allow_special_values the read reads an infinity, and the option alone refuses the
        # overflow; without it the overflow is refused whatever the option, given false among them.
        for option, group in [(SV, "special-read"), ({**SV, **refuse}, "special-refused")]:
            for text, sign in itertools.product(under + over, ("", "-")):
                needs = based if re.fullmatch("0x[0-9a-f]*", text) else {}
                add(group, sign + text, {**needs, **option})
        for text, sign in itertools.product((under[1], at_half, past_half), ("", "-")):
            w.case(cases, name, f"{target}.refuse-false", target, sign + text,
                   {"refuse_overflow": False}, keep_false=("refuse_overflow",))  # fmt: skip
        # The switch with the option given false: the option is off, and a read of a number answers
        # the infinity; a hexadecimal float reads none, and refuses.
        for text, sign in itertools.product(over, ("", "-")):
            needs = based if re.fullmatch("0x[0-9a-f]*", text) else {}
            w.case(cases, name, f"{target}.special-false", target, sign + text,
                   {**needs, **SV, "refuse_overflow": False}, keep_false=("refuse_overflow",))  # fmt: skip
        for text, sign in itertools.product(ZEROS[target], ("", "-")):
            add("zero-unset", sign + text, JSON)
        # Without the switch the overflow is judged before the bounds, as under the option; with
        # it, a bound judges the float, an infinity among them.
        for given in (JSON, SV):
            group = "order-unset" if given is JSON else "order-special"
            for bounds, sign in overflow_order(half):
                add(group, sign + past_half, {**given, **bounds})
        for text in (less, same, more):
            add("past-bound-special", text, {**SV, "max": bound})
            add("past-bound-special", "-" + text, {**SV, "min": "-" + bound})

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

    # A long run of digits with no exponent overflows as an exponent does, and one that does not is
    # read: the switch refuse_exponent moves nothing of it.
    for target, runs in [("binary64", ("1" + "0" * 309, "1" + "0" * 308)),
                         ("binary32", ("1" + "0" * 39, "1" + "0" * 38))]:  # fmt: skip
        for text, given in itertools.product(runs, (NE, {**NE, **SV})):
            w.case(cases, name, f"{target}.no-exponent", target, text, given)
            w.case(cases, name, f"{target}.no-exponent", target, "-" + text, given)
    # A binary exponent with a plus, which the grammar reads under no switch, past the greatest
    # float: refused for the overflow with the switch and without.
    for target, text in [("hex-float", "0x1p+1024"), ("hex-float32", "0x1p+128")]:
        for given, sign in itertools.product((JSON, SV), ("", "-")):
            w.case(cases, name, f"{target}.signed-exponent", target, sign + text, given)


def overflow_order(half: str) -> list[tuple[dict, str]]:
    """The bounds the overflow is judged before, each with the sign of a text past it."""
    return [({"max": "10"}, ""), ({"exclusive_max": half}, ""), ({"min": "0"}, "-"),
            ({"exclusive_min": "-" + half}, "-"), ({"multiple_of": "7"}, ""),
            ({"min": "1e8192"}, ""), ({"max": "1e8192"}, "")]  # fmt: skip


def choice_binary64_text(w: Writer) -> None:
    cases = w.family(
        "choice-binary64-text",
        "The special binary64 values written in the grammar's own"
        " spelling, .nan, .inf and -.inf, which allow_special_values reads back with every other"
        " switch off or on.",
    )
    for value, text in [(float("nan"), ".nan"), (float("inf"), ".inf"), (float("-inf"), "-.inf")]:
        cases.append(
            {
                "id": w.next_id("choice-binary64-text", "special"),
                "format": "binary64-text",
                "value": bits(value),
                "written": text,
            }
        )
        assert grammar(SV).matches("number", text)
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
                         ({"max": "10"}, "1e700000000"),
                         # Its value is written in 129 code points: past the default length, so the
                         # case sets one that takes it, and integer-writing states the write.
                         ({"min": "0", "max_length": MAX_LENGTH + 1}, "-1e127"),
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
    # The length before the overflow where allow_special_values is off, and the overflow refused
    # where the length admits the text.
    for fmt, text in [("binary64", "1e999"), ("binary32", "1e999"), ("hex-float", "0x1p9999"),
                      ("hex-float32", "0x1p9999")]:  # fmt: skip
        for options in [{"max_length": len(text) - 1}, {"min_length": len(text) + 1},
                        {"max_length": len(text)}]:  # fmt: skip
            add("overflow-unset", fmt, text, options)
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
    # A special value whole to a read that holds none, of ltr8-io/ltr8-number#90: refused for its
    # length past the limit, with the switch and without it, and for what it is at the limit.
    for fmt in ("rational", "complex", *HEX_FLOATS):
        for given in (JSON, SV):
            for text, limit in [(".infinity", 8), (".infinity", 9), ("-.inf", 4), (".nan", 3)]:
                add("special", fmt, text, {**given, "max_length": limit})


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


# A float's bound rounded to its width (ltr8-io/ltr8-number#93), each edge with the texts beside it:
# a bound that rounds to zero, a zero of each sign, a bound halfway between two floats, one of the
# subnormals, the greatest finite float and one past it that rounds to it, one that rounds to an
# infinity, bounds that leave no float between them, an infinity and a NaN under a bound, the
# overflow beside one, and the step, which judges the exact value still.
H64, H64_UP = (
    "1.00000000000000011102230246251565404236316680908203125",
    "1.00000000000000033306690738754696212708950042724609375",
)
# Just above the point halfway between 1 and the next binary32: once rounded, that next binary32;
# rounded to a binary64 first, the point itself, and then 1.
H32, H32_ONCE = "1.000000059604644775390625", "1.0000000596046447753906251"
# Just below the point halfway between 1 + 2^-23 and 1 + 2^-22: once rounded, the first; rounded
# twice, the point itself, a binary64, and then the even one, the second.
H32_LOW_TWICE = "1.0000001788139343261718749"
G64, G64_PAST, G64_INF = (
    "1.7976931348623157e308",
    "1.7976931348623158e308",
    "1.7976931348623159e308",
)
G32, G32_PAST, G32_INF = "3.4028234663852886e38", "3.4028235e38", "3.4028236e38"
# Two bounds that each round to 1 and hold no multiple of 1 between them exactly; and 2 - 2^-53,
# halfway between 2 and the float below it, which rounds to 2.
Q1_LOW, Q1_HIGH = "0.9999999999999999999", "0.99999999999999999995"
F_SIZE = {"size": {"bits": 8, "signed": False}}
T2 = "1.99999999999999988897769753748434595763683319091796875"
ROUNDED_EDGES = {
    "binary64": [
        ({"exclusive_min": "1"}, ["1.00000000000000000000000001", "1.0000000000000002"]),
        ({"min": "1"}, ["0.99999999999999999999999999"]),
        ({"min": "1e-400"}, ["0", "-0", "2e-400", "-2e-400", "5e-324"]),
        ({"exclusive_min": "1e-400"}, ["0", "2e-400", "5e-324"]),
        ({"max": "-1e-400"}, ["0", "-0", "-2e-400", "5e-324"]),
        ({"exclusive_max": "-1e-400"}, ["-0", "0", "-5e-324"]),
        ({"exclusive_min": "-0"}, ["0", "-0", "5e-324"]),
        ({"min": "0"}, ["-0", "-2e-400"]),
        ({"max": "-0"}, ["0", "2e-400"]),
        ({"exclusive_max": "0"}, ["-0", "-5e-324"]),
        ({"exclusive_max": H64}, ["1", "0.9999999999999999"]),
        ({"max": H64}, ["1.0000000000000002", "1"]),
        ({"max": H64_UP}, ["1.0000000000000004", "1.0000000000000007"]),
        ({"exclusive_min": H64_UP}, ["1.0000000000000004", "1.0000000000000007"]),
        ({"min": "3e-324"}, ["2.5e-324", "2.4e-324", "4e-324"]),
        ({"exclusive_max": "7.5e-324"}, ["9.8e-324", "5e-324"]),
        ({"max": G64}, ["1.7976931348623158e308", G64]),
        ({"exclusive_max": G64}, [G64, "1.7976931348623156e308"]),
        ({"max": G64_PAST}, [G64, "1.7976931348623158e308"]),
        ({"max": G64_INF}, ["1"]), ({"min": "-" + G64_INF}, ["1"]), ({"exclusive_max": "1e309"}, ["1"]),
        ({"exclusive_min": "1", "exclusive_max": "1.0000000000000002"}, ["1"]),
        ({"exclusive_min": "1", "max": "1.00000000000000000001"}, ["1"]),
        ({"min": "1", "max": "1.00000000000000000001"}, ["1", "1.00000000000000000002"]),
        ({**SV, "max": G64}, ["1e999", ".inf", "-.inf"]),
        ({**SV, "exclusive_min": G64}, ["1e999", ".inf", G64]),
        ({**SV, "max": G64_PAST}, [".inf", "1e999"]),
        ({**SV, "min": "-" + G64_PAST}, ["-.inf", "-1e999"]),
        ({**SV, "min": "1e-400"}, [".nan", "-.inf"]),
        ({"max": G64}, ["1e999"]),
        ({**SV, "refuse_overflow": True, "max": G64}, ["1e999"]),
        ({"multiple_of": "1"}, ["1.00000000000000000000000001", "1"]),
        ({"exclusive_min": "-1.0000000000000002", "exclusive_max": "-1"}, ["-1"]),
        ({"exclusive_min": "-1.0000000000000004", "exclusive_max": "-1"}, ["-1.0000000000000002", "-1"]),
        ({"exclusive_min": "0", "exclusive_max": "5e-324"}, ["5e-324"]),
        ({"exclusive_min": "-5e-324", "exclusive_max": "0"}, ["-0"]),
        ({"exclusive_min": "0", "max": "5e-324"}, ["5e-324", "0"]),
        ({"min": "-5e-324", "exclusive_max": "-0"}, ["-5e-324", "-0"]),
        # An exclusive bound at the greatest float, where the read reads no infinity.
        ({"exclusive_min": G64}, ["1e999", G64]),
        ({"exclusive_max": "-" + G64}, ["-1e999", "-" + G64]),
        # A step's multiple judged by its float within the rounded bounds, at each end of them.
        ({"min": Q1_LOW, "max": Q1_HIGH, "multiple_of": "1"}, ["1", "0.99999999999999999999"]),
        ({"min": "1.99999999999999999999", "max": "2.00000000000000000001", "multiple_of": T2}, [T2]),
        ({"min": "1.0000000000000002", "max": "1.0000000000000002", "multiple_of": H64}, ["1"]),
        ({"min": "0.99999999999999999999", "max": "1.00000000000000000001", "multiple_of": H64}, [H64]),
        ({"min": "1.0000000000000002", "max": "1.0000000000000002", "multiple_of": H64_UP}, ["1"]),
        ({"exclusive_min": "1", "exclusive_max": "1.0000000000000004", "multiple_of": "1.0000000000000002"},
         ["1.0000000000000002"]),
        ({"exclusive_min": "0.99999999999999999999", "max": "1.5", "multiple_of": "1"}, ["1"]),
        # Two texts of one float that the step parts: the first a multiple, the float's own text not.
        ({"multiple_of": "3"}, ["9007199254740993", "9007199254740992"]),
        ({"min": "-2.00000000000000000001", "max": "-1.99999999999999999999", "multiple_of": T2}, ["-" + T2]),
        # Exact bounds out of order that round to one float.
        ({"min": "1.00000000000000000002", "max": "1.00000000000000000001"}, ["1"]),
        # A read of a float takes a size and reads as with none: its bounds and its step so too.
        ({**F_SIZE, "min": "1.00000000000000000002", "max": "1.00000000000000000001"}, ["1"]),
        ({**F_SIZE, "min": Q1_LOW, "max": Q1_HIGH, "multiple_of": "1"}, ["1"]),
        ({**F_SIZE, "exclusive_min": "0.99999999999999999999", "max": "1.5", "multiple_of": "1"}, ["1"]),
        # A step with one bound: a parser that reads nothing.
        ({"min": G64, "multiple_of": "1e300"}, [G64, "1.79769314e308"]),
    ],
    "binary32": [
        ({"exclusive_min": "1"}, ["1.00000001", "1.0000001"]),
        ({"min": "1"}, ["0.99999999"]),
        ({"min": "1e-50"}, ["0", "-0", "2e-50"]),
        ({"exclusive_min": "1e-50"}, ["0", "2e-50", "1.5e-45"]),
        ({"exclusive_min": "-0"}, ["0", "-0"]),
        ({"min": "0"}, ["-0"]),
        ({"exclusive_max": H32}, ["1", "0.99999994"]),
        ({"min": "1e-45"}, ["8e-46", "7e-46", "1.4e-45"]),
        ({"max": G32}, ["3.4028235e38", G32]),
        ({"max": G32_PAST}, ["3.4028234e38", "3.4028235e38"]),
        ({"max": G32_INF}, ["1"]), ({"min": "-" + G32_INF}, ["1"]),
        ({"exclusive_min": "1", "exclusive_max": "1.0000001"}, ["1"]),
        ({**SV, "max": G32_PAST}, ["1e39", ".inf"]),
        ({**SV, "exclusive_min": G32_PAST}, ["1e39", G32]),
        ({**SV, "max": "-1e-50"}, [".nan", "-0", "0"]),
        ({"max": G32}, ["1e39"]),
        ({"multiple_of": "1"}, ["1.00000001"]),
        ({"max": H32_ONCE}, ["1.00000006", "1"]),
        ({"exclusive_min": G32}, ["1e39", G32]),
        ({"exclusive_max": "-" + G32}, ["-1e39", "-" + G32]),
        ({"min": "0.999999999", "max": "0.9999999999", "multiple_of": "1"}, ["1"]),
        ({**F_SIZE, "min": "0.999999999", "max": "0.9999999999", "multiple_of": "1"}, ["1"]),
        # A lower bound that a binary32 rounded twice moves past the text: 1 + 2^-23 exactly.
        ({"min": H32_LOW_TWICE}, ["1.00000011920928955078125"]),
    ],
    "hex-float": [
        ({"exclusive_min": "1"}, ["0x1.00000000000000001p0", "0x1.0000000000001p0"]),
        ({"min": "1"}, ["0x0.ffffffffffffffffp0"]),
        ({"min": "1e-400"}, ["0x0p0", "-0x0p0", "0x1p-1200"]),
        ({"exclusive_min": "1e-400"}, ["0x0p0", "0x1p-1200", "0x1p-1074"]),
        ({"exclusive_min": "-0"}, ["0x0p0", "-0x0p0"]),
        ({"min": "0"}, ["-0x0p0"]),
        ({"exclusive_max": H64}, ["0x1p0", "0x1.fffffffffffffp-1"]),
        ({"min": "3e-324"}, ["0x1.2p-1075", "0x1p-1076", "0x1p-1074"]),
        ({"max": G64}, ["0x1.fffffffffffff7p1023", "0x1.fffffffffffffp1023"]),
        ({"max": G64_PAST}, ["0x1.fffffffffffffp1023"]),
        ({"max": G64_INF}, ["0x1p0"]),
        ({"exclusive_min": "1", "exclusive_max": "1.0000000000000002"}, ["0x1p0"]),
        ({**SV, "max": G64}, ["0x1p1024"]),
        ({"max": G64}, ["0x1p1024"]),
        ({"multiple_of": "1"}, ["0x1.00000000000000001p0"]),
        ({"exclusive_min": G64}, ["0x1p1024", "0x1.fffffffffffffp1023"]),
        ({"exclusive_max": "-" + G64}, ["-0x1p1024", "-0x1.fffffffffffffp1023"]),
        ({"min": Q1_LOW, "max": Q1_HIGH, "multiple_of": "1"}, ["0x1p0"]),
    ],
    "hex-float32": [
        ({"exclusive_min": "1"}, ["0x1.000001p0", "0x1.000002p0"]),
        ({"min": "1"}, ["0x0.ffffff8p0"]),
        ({"min": "1e-50"}, ["0x0p0", "-0x0p0", "0x1p-160"]),
        ({"exclusive_min": "1e-50"}, ["0x0p0", "0x1p-160", "0x1p-149"]),
        ({"exclusive_min": "-0"}, ["0x0p0", "-0x0p0"]),
        ({"min": "0"}, ["-0x0p0"]),
        ({"exclusive_max": H32}, ["0x1p0", "0x1.fffffep-1"]),
        ({"min": "1e-45"}, ["0x1.2p-150", "0x1p-151", "0x1p-149"]),
        ({"max": G32}, ["0x1.fffffefp127", "0x1.fffffep127"]),
        ({"max": G32_PAST}, ["0x1.fffffep127"]),
        ({"max": G32_INF}, ["0x1p0"]),
        ({"exclusive_min": "1", "exclusive_max": "1.0000001"}, ["0x1p0"]),
        ({**SV, "max": G32}, ["0x1p128"]),
        ({"multiple_of": "1"}, ["0x1.000001p0"]),
        ({"max": H32_ONCE}, ["0x1.000002p0"]),
        ({"exclusive_min": G32}, ["0x1p128", "0x1.fffffep127"]),
        ({"exclusive_max": "-" + G32}, ["-0x1p128", "-0x1.fffffep127"]),
        ({"min": "0.999999999", "max": "0.9999999999", "multiple_of": "1"}, ["0x1p0"]),
    ],
}  # fmt: skip


# The edges of a float's bound rounded to its width, by hand.
ROUNDED_ANCHORS = [
    ("binary64", "1.00000000000000000000000001", {"exclusive_min": "1"}, ("exclusive_min", None)),
    ("binary64", "0.99999999999999999999999999", {"min": "1"}, None),
    ("binary64", "0", {"min": "1e-400"}, None),
    ("binary64", "2e-400", {"exclusive_min": "1e-400"}, ("exclusive_min", None)),
    ("binary64", "5e-324", {"exclusive_min": "1e-400"}, None),
    ("binary64", "0", {"exclusive_min": "-0"}, ("exclusive_min", None)),
    ("binary64", "-0", {"min": "0"}, None),
    ("binary64", "0", {"max": "-0"}, None),
    ("binary64", "-0", {"exclusive_max": "0"}, ("exclusive_max", None)),
    ("binary64", "1", {"exclusive_max": H64}, ("exclusive_max", None)),
    ("binary64", "1.0000000000000004", {"max": H64_UP}, None),
    ("binary64", "1.0000000000000004", {"exclusive_min": H64_UP}, ("exclusive_min", None)),
    ("binary64", "2.5e-324", {"min": "3e-324"}, None),
    ("binary64", "2.4e-324", {"min": "3e-324"}, ("min", None)),
    ("binary64", "1.7976931348623158e308", {"max": G64}, None),
    ("binary64", G64, {"max": G64_PAST}, None),
    ("binary64", "1", {"max": G64_INF}, ("options", None)),
    ("binary64", "1", {"exclusive_min": "1", "exclusive_max": "1.0000000000000002"}, ("options", None)),
    ("binary64", "1", {"min": "1", "max": "1.00000000000000000001"}, None),
    ("binary64", "-1", {"exclusive_min": "-1.0000000000000002", "exclusive_max": "-1"}, ("options", None)),
    ("binary64", "-1.0000000000000002", {"exclusive_min": "-1.0000000000000004", "exclusive_max": "-1"}, None),
    ("binary64", "5e-324", {"exclusive_min": "0", "exclusive_max": "5e-324"}, ("options", None)),
    ("binary64", "5e-324", {"exclusive_min": "0", "max": "5e-324"}, None),
    ("binary64", "-0", {"min": "-5e-324", "exclusive_max": "-0"}, ("exclusive_max", None)),
    ("binary64", "1e999", {**SV, "max": G64_PAST}, ("max", None)),
    ("binary64", ".inf", {**SV, "exclusive_min": G64}, None),
    ("binary64", ".nan", {**SV, "min": "1e-400"}, ("NAN", 0)),
    ("binary64", "1e999", {"max": G64}, ("refuse_overflow", None)),
    ("binary64", "1.00000000000000000000000001", {"multiple_of": "1"}, ("multiple_of", None)),
    ("binary32", "1.00000001", {"exclusive_min": "1"}, ("exclusive_min", None)),
    ("binary32", "8e-46", {"min": "1e-45"}, None),
    ("binary32", "3.4028235e38", {"max": G32}, None),
    ("binary32", "1.00000006", {"max": H32_ONCE}, None),
    ("hex-float32", "0x1.000002p0", {"max": H32_ONCE}, None),
    ("binary32", "1", {"max": G32_INF}, ("options", None)),
    ("binary64", "1", {"max": G32_INF}, None),
    ("binary32", "1", {"exclusive_min": "1", "exclusive_max": "1.0000001"}, ("options", None)),
    ("binary64", "1.00000005", {"exclusive_min": "1", "exclusive_max": "1.0000001"}, None),
    ("hex-float", "0x1.00000000000000001p0", {"exclusive_min": "1"}, ("exclusive_min", None)),
    ("hex-float", "0x1.2p-1075", {"min": "3e-324"}, None),
    ("hex-float", "0x1p1024", {**SV, "max": G64}, ("refuse_overflow", None)),
    ("hex-float32", "0x1.000001p0", {"exclusive_min": "1"}, ("exclusive_min", None)),
    ("binary64", "1e999", {"exclusive_min": G64}, ("refuse_overflow", None)),
    ("binary64", G64, {"exclusive_min": G64}, ("exclusive_min", None)),
    ("hex-float", "0x1p1024", {"exclusive_min": G64}, ("refuse_overflow", None)),
    ("binary32", "-" + G32, {"exclusive_max": "-" + G32}, ("exclusive_max", None)),
    ("hex-float32", "-0x1p128", {"exclusive_max": "-" + G32}, ("refuse_overflow", None)),
    ("binary64", "1", {"min": Q1_LOW, "max": Q1_HIGH, "multiple_of": "1"}, None),
    ("decimal", "1", {"min": Q1_LOW, "max": Q1_HIGH}, ("max", None)),
    ("binary64", T2, {"min": "1.99999999999999999999", "max": "2.00000000000000000001", "multiple_of": T2}, None),
    ("binary64", "1", {"min": "1.0000000000000002", "max": "1.0000000000000002", "multiple_of": H64}, ("options", None)),
    ("binary64", H64, {"min": "0.99999999999999999999", "max": "1.00000000000000000001", "multiple_of": H64}, None),
    ("binary64", "1", {"min": "1.0000000000000002", "max": "1.0000000000000002", "multiple_of": H64_UP}, ("options", None)),
    ("binary64", "1.0000000000000002", {"exclusive_min": "1", "exclusive_max": "1.0000000000000004", "multiple_of": "1.0000000000000002"}, None),
    ("binary64", "1", {"exclusive_min": "0.99999999999999999999", "max": "1.5", "multiple_of": "1"}, ("options", None)),
    ("binary32", "1", {"min": "0.999999999", "max": "0.9999999999", "multiple_of": "1"}, None),
    ("binary64", "-" + T2, {"min": "-2.00000000000000000001", "max": "-1.99999999999999999999", "multiple_of": T2}, None),
    ("binary64", "9007199254740993", {"multiple_of": "3"}, None),
    ("binary64", "1", {**F_SIZE, "min": "1.00000000000000000002", "max": "1.00000000000000000001"}, None),
    ("binary64", "1", {**F_SIZE, "min": Q1_LOW, "max": Q1_HIGH, "multiple_of": "1"}, None),
    ("binary64", "1", {**F_SIZE, "exclusive_min": "0.99999999999999999999", "max": "1.5", "multiple_of": "1"}, ("options", None)),
    ("binary64", G64, {"min": G64, "multiple_of": "1e300"}, ("multiple_of", None)),
    ("binary64", "1.79769314e308", {"min": G64, "multiple_of": "1e300"}, ("refuse_overflow", None)),
    ("binary64", "1", {"min": "1.00000000000000000002", "max": "1.00000000000000000001"}, None),
    ("decimal", "1", {"min": "1.00000000000000000002", "max": "1.00000000000000000001"}, ("options", None)),
    ("binary64", "9007199254740992", {"multiple_of": "3"}, ("multiple_of", None)),
    ("hex-float32", "0x1.fffffefp127", {"max": G32}, None),
    ("hex-float32", "0x1p0", {"max": G32_INF}, ("options", None)),
    ("binary64", "1e-400", {"exclusive_min": "0"}, ("exclusive_min", None)),
    ("binary64", "-1e999", {**SV, "max": "10"}, None),
    ("binary64", "1e999", {**SV, "exclusive_min": G64}, None),
    ("hex-float", "0x1p1100", {"max": G64}, ("refuse_overflow", None)),
    ("binary64", "1", {"max": "1e400"}, ("options", None)),
    ("decimal", "1", {"max": "1e400"}, None),
    ("binary64", "0.30000000000000001", {"max": "0.3"}, None),
    ("decimal", "0.30000000000000001", {"max": "0.3"}, ("max", None)),
    ("binary64", "1", {"min": "1e-8193"}, ("options", None)),
    ("binary64", "1.7976931348623158e308", {"max": G64_PAST}, None),
    ("decimal", "1.00000000000000000000000001", {"exclusive_min": "1"}, None),
    ("decimal", "1", {"max": G64_INF}, None),
    ("integer", "1", {"exclusive_min": "0", "exclusive_max": "2"}, None),
]  # fmt: skip


def at_a_bound(w: Writer) -> None:
    name = "at-a-bound"
    cases = w.family(
        name,
        "A value equal to its bound and the values beside it, of each sign and about zero, under"
        " each of the four bounds, in every typed read; and a float's bound rounded to its width,"
        " at each edge of it, after the rest.",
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
    for fmt, edges in ROUNDED_EDGES.items():
        for options, texts in edges:
            for text in texts:
                w.case(cases, name, f"{fmt}.rounded", fmt, text, options)
    # The text written of each value read whose step judges that text and refuses it, read under
    # the same options: refused for the step, so that a reader knows the write of the value read is
    # refused without working the step out.
    for case in list(cases):
        if case["format"] in FLOAT_WRITES and "accepted" in case:
            options = case.get("options", {})
            answer = write_value(case["format"], case["accepted"], options)
            if answer[:2] == ("constraint", "multiple_of"):
                partner = w.case(cases, name, f"{case['format']}.step-written", case["format"],
                                 case["written"], options)  # fmt: skip
                if partner.get("refused") != {"constraint": "multiple_of"}:
                    raise SystemExit(f"{partner['id']}: the text written is not refused its step")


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


# A special value the grammar does not admit, refused NAN or INFINITY at its start where the switch
# would read it, and as before where it would not: each spelling, signed and not, the near misses,
# under the settings that move the sign, the point and the digits, and with the switch on beside.
OTHER_SWITCHES = {s: True for s in SWITCHES if s != SPECIAL}
SPECIAL_OFF = [("strict", JSON), ("plus-sign", PLUS), ("leading-point", LP),
               ("plus-sign-leading-point", {**PLUS, **LP}), ("others-on", OTHER_SWITCHES),
               ("zeros-no-exponent", {**LZ, **NE}),
               ("bounds", {INTEGER_DIGITS: 3, FRACTION_DIGITS: 2})]  # fmt: skip
SPECIAL_ON = [("plus-sign", {**SV, **PLUS}), ("leading-point", {**SV, **LP}), ("all-on", ALL_ON)]
SPECIAL_TEXTS = [".nan", ".inf", ".infinity", "-.inf", "-.infinity", "+.inf", "+.infinity", "-.nan",
                 "+.nan", ".NaN", ".NAN", ".Inf", ".INF", ".Infinity", "nan", "inf", ".n", ".na",
                 ".nann", ".nanx", ".i", ".in", ".infin", ".infinit", ".infx", ".infinityy",
                 "..inf", ". inf", "-.", ".", "-.5", ".5", ".5e3"]  # fmt: skip
SPECIAL_SCANS = [".nan", ".nan,", ".nanx", ".inf", ".inf]", ".infx", ".infi", ".infin,",
                 ".infinity}", ".infinityx", "-.inf,", "+.inf,", "-.nan,", ".na", ".NaN,", ".5,",
                 "-.5]"]  # fmt: skip
SPECIAL_TYPED = [".nan", ".inf", "-.inf", ".infinity", "+.inf", "-.nan", ".infx"]
SPECIAL_PRODUCTIONS = {
    "rational": [".nan", ".inf", "-.inf", ".nan/1", "1/.inf", ".inf/2"],
    "complex": [".infi", ".nanj", "-.infi", "1+.infi", ".inf", ".5i"],
}
# The length before the form, and the form before what a typed read makes of a number.
SPECIAL_ORDER = [
    ("number", ".infinity", {"min_length": 10}), ("number", ".nan", {"min_length": 5}),
    ("scan", ".infinity", {"max_length": 4}), ("int64", ".nan", {"max": "10"}),
    ("binary64", ".inf", {"max": "10"}), ("binary64", "-.inf", {"refuse_overflow": True}),
    ("binary32", ".nan", {"min": "0"}), ("decimal", ".inf", {"multiple_of": "1"}),
    ("integer", ".inf", {"allow_integral_decimals": True}), ("int64", ".infinity", {"min_length": 10}),
]  # fmt: skip


def special_refusals(w: Writer, cases: list[dict]) -> None:
    name = "choice-special-values"
    for setting, options in SPECIAL_OFF:
        for text in SPECIAL_TEXTS + SPACED:
            w.case(cases, name, f"off.number.{setting}", "number", text, options)
    for setting, options in SPECIAL_ON:
        for text in SPECIAL_TEXTS + SPACED:
            w.case(cases, name, f"on.number.{setting}", "number", text, options)
    for setting, options in SPECIAL_OFF:
        for text in SPECIAL_SCANS:
            w.case(cases, name, f"off.scan.{setting}", "scan", text, options)
    for setting, options in [("strict", SV), *SPECIAL_ON]:
        for text in SPECIAL_SCANS:
            w.case(cases, name, f"on.scan.{setting}", "scan", text, options)
    for fmt in ("int64", "integer", "decimal", "binary64", "binary32", *HEX_FLOATS):
        for setting, options in [("strict", JSON), ("plus-sign", PLUS), ("on", SV),
                                 ("all-on", ALL_ON)]:  # fmt: skip
            for text in SPECIAL_TYPED:
                w.case(cases, name, f"{fmt}.{setting}", fmt, text, options)
    for fmt, texts in SPECIAL_PRODUCTIONS.items():
        for setting, options in [("strict", JSON), ("leading-point", LP), ("on", SV),
                                 ("all-on", ALL_ON)]:  # fmt: skip
            for text in texts:
                w.case(cases, name, f"{fmt}.{setting}", fmt, text, options)
    for setting, given in [("off", JSON), ("on", SV)]:
        for fmt, text, options in SPECIAL_ORDER:
            w.case(cases, name, f"order.{setting}", fmt, text, {**options, **given})
    for fmt in ("binary64", "binary32"):
        for text, options in NAN_BOUNDED:
            w.case(cases, name, f"nan-bounded.{fmt}", fmt, text, options)
    for fmt in ("int64", "integer", "decimal", *HEX_FLOATS):
        for text, options in NAN_BOUNDED[:2]:
            w.case(cases, name, f"nan-bounded.{fmt}", fmt, text, options)
    named(w, cases)


# A special value whole to rational, complex and the hexadecimal floats, of ltr8-io/ltr8-number#90:
# none holds one, and each refuses one that number's grammar would read whole, with the switch on and
# every other option as it is, NAN or INFINITY with the switch off and SPECIAL_VALUE with it on, at
# its start; every other text as before. Each spelling and near miss of number's groups, under the
# same settings; a special value as a part; the length first; the form before refuse_overflow, the
# bounds and the step, as a typed read that holds no special value answers.
NAMED = ("rational", "complex", *HEX_FLOATS)
# A special value beside whitespace is no special value whole, nor is one with a separator in it.
SPACED = [".inf ", " .inf", ".nan\n"]
NAMED_TEXTS = [".nan", ".inf", ".infinity", "-.inf", "-.infinity", "+.inf", "+.infinity", "-.nan",
               "+.nan", ".NaN", ".in", ".infinit", ".nanx", ".infinityy", *SPACED, ".i_nf"]  # fmt: skip
NAMED_PARTS = {
    "rational": [".inf/2", ".nan/1", "-.inf/2", ".infinity/1", "1/.inf", "1/.nan"],
    "complex": [".inf+1i", "-.inf-1i", "1+.nani", "1-.infinityj", ".infi", ".nanj", ".inf+.infi"],
    "hex-float": [".infp0", ".nanp0", "0x.infp0", "-0x.nanp0", "0x1p.inf"],
}
# The family's max_length is raised where it would refuse (Writer.case): a special value past one is
# stated in choice-length-limit, the group special.
NAMED_LENGTHS = [(".infinity", {"min_length": 10}), (".nan", {"max_length": 4}),
                 ("-.inf", {"min_length": 5})]  # fmt: skip
NAMED_BOUNDED = [
    (".nan", {"min": "0"}), (".nan", {"max": "10"}), (".nan", {"multiple_of": "1"}),
    (".inf", {"max": "10"}), ("-.inf", {"min": "0"}), (".infinity", {"exclusive_max": "10"}),
    (".inf", {"min": "-10", "max": "10", "multiple_of": "1"}), ("-.inf", {"refuse_overflow": True}),
    (".nan", {"max": "10", "refuse_overflow": True}), (".nan", {"min": "0", "min_length": 5}),
]  # fmt: skip


def named(w: Writer, cases: list[dict]) -> None:
    name = "choice-special-values"
    for fmt in NAMED:
        for setting, options in SPECIAL_OFF:
            for text in NAMED_TEXTS:
                w.case(cases, name, f"named.{fmt}.off.{setting}", fmt, text, options)
        for setting, options in [("strict", SV), *SPECIAL_ON]:
            for text in NAMED_TEXTS:
                w.case(cases, name, f"named.{fmt}.on.{setting}", fmt, text, options)
        for setting, options in [("strict", JSON), ("leading-point", LP), ("on", SV),
                                 ("all-on", ALL_ON)]:  # fmt: skip
            for text in NAMED_PARTS["hex-float" if fmt in HEX_FLOATS else fmt]:
                w.case(cases, name, f"named.{fmt}.parts.{setting}", fmt, text, options)
        held = NAMED_LENGTHS + (NAMED_BOUNDED if fmt in HEX_FLOATS else [])
        for setting, given in [("off", JSON), ("on", SV)]:
            for text, options in held:
                w.case(cases, name, f"named.{fmt}.order.{setting}", fmt, text, {**options, **given})
        # The switch given false: the read with it off, and the capability marked.
        plain = {"rational": "1/2", "complex": "1+2i"}.get(fmt, "0x1p0")
        for text in [*NAMED_TEXTS[:5], plain]:
            w.case(cases, name, f"named.{fmt}.false", fmt, text, {SPECIAL: False}, (SPECIAL,))


# A NaN under a bound or a step, to each typed read: a float refuses it NAN at its start, as without
# allow_special_values, and compares it with nothing; the length is judged first, and the bounds on
# digits, refuse_overflow and the switches move nothing of it. An infinity is compared, as before.
NAN_BOUNDED = [
    (".nan", {**SV, "min": "0"}), (".nan", {"min": "0"}), (".nan", {**SV, "exclusive_min": "0"}),
    (".nan", {**SV, "max": "10"}), (".nan", {**SV, "exclusive_max": "10"}),
    (".nan", {**SV, "multiple_of": "1"}),
    (".nan", {**SV, "min": "-10", "max": "10", "multiple_of": "1"}), (".nan", SV),
    (".nan", {**SV, "min": "0", "min_length": 5}),
    (".nan", {**SV, "max": "10", INTEGER_DIGITS: 1, FRACTION_DIGITS: 1}),
    (".nan", {**SV, "max": "10", "refuse_overflow": True}),
    (".nan", {**SV, **LP, "min": "0"}), (".nan", {**SV, **PLUS, "min": "0"}),
    (".nan", {**ALL_ON, **LZ, **NE, "multiple_of": "1"}),
    ("-.nan", {**SV, "min": "0"}), ("+.nan", {**SV, **PLUS, "min": "0"}),
    (".NaN", {**SV, "min": "0"}), (".nanx", {**SV, "min": "0"}),
    (".inf", {**SV, "min": "0"}), (".inf", {**SV, "max": "10"}), ("-.inf", {**SV, "min": "0"}),
    (".infinity", {**SV, "exclusive_max": "10"}), (".inf", {**SV, "multiple_of": "1"}),
]  # fmt: skip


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
    *(SPECIAL_ANCHORS := [
        # A special value the switch would read, refused for itself at its start, its sign's.
        ("number", ".nan", JSON, ("NAN", 0)), ("number", ".inf", JSON, ("INFINITY", 0)),
        ("number", ".infinity", JSON, ("INFINITY", 0)), ("number", "-.inf", JSON, ("INFINITY", 0)),
        ("number", "-.infinity", LP, ("INFINITY", 0)), ("number", ".inf", LP, ("INFINITY", 0)),
        ("number", "+.inf", PLUS, ("INFINITY", 0)), ("number", ".nan", {**LP, **PLUS}, ("NAN", 0)),
        ("number", ".inf", {**LZ, **NE}, ("INFINITY", 0)),
        ("number", ".nan", {INTEGER_DIGITS: 3}, ("NAN", 0)),
        # What the switch would not read either stays as it is.
        ("number", "+.inf", JSON, ("CHARACTER", 0)), ("number", "+.inf", LP, ("CHARACTER", 0)),
        ("number", "-.nan", JSON, ("CHARACTER", 1)), ("number", "-.nan", LP, ("CHARACTER", 2)),
        ("number", "+.nan", PLUS, ("CHARACTER", 1)), ("number", ".NaN", JSON, ("CHARACTER", 0)),
        ("number", ".INF", LP, ("CHARACTER", 1)), ("number", ".in", JSON, ("CHARACTER", 0)),
        ("number", ".nanx", JSON, ("CHARACTER", 0)), ("number", ".infinit", LP, ("CHARACTER", 1)),
        ("number", ".5", LP, None), ("number", ".nan", SV, None), ("number", "-.inf", SV, None),
        ("number", ".nanx", SV, ("CHARACTER", 4)),
        # A scan that would end after one is refused for it.
        ("scan", ".nan,", JSON, ("NAN", 0)), ("scan", ".infx", JSON, ("INFINITY", 0)),
        ("scan", "-.inf]", LP, ("INFINITY", 0)), ("scan", ".nanx", JSON, ("NAN", 0)),
        ("scan", ".infin,", JSON, ("CHARACTER", 0)), ("scan", ".infin,", SV, ("CHARACTER", 6)),
        ("scan", "+.inf,", JSON, ("CHARACTER", 0)), ("scan", ".nan,", SV, ("end", 4)),
        ("scan", ".5,", LP, ("end", 2)),
        # A typed read of a number refuses as number does; with the switch, as before.
        ("int64", ".nan", JSON, ("NAN", 0)), ("int64", ".nan", SV, ("SPECIAL_VALUE", 0)),
        ("decimal", "-.inf", JSON, ("INFINITY", 0)), ("binary64", ".inf", JSON, ("INFINITY", 0)),
        ("binary32", ".nan", JSON, ("NAN", 0)), ("binary64", ".inf", SV, None),
        ("int64", ".infinity", {"min_length": 10}, ("min_length", None)),
        # No other production holds a special value, and each names one that number would read
        # whole, NAN or INFINITY with the switch off and SPECIAL_VALUE with it on, at its start.
        ("hex-float", ".inf", JSON, ("INFINITY", 0)), ("hex-float", ".inf", SV, ("SPECIAL_VALUE", 0)),
        ("hex-float32", ".nan", JSON, ("NAN", 0)), ("rational", ".nan", JSON, ("NAN", 0)),
        ("rational", ".nan", SV, ("SPECIAL_VALUE", 0)), ("complex", ".infi", LP, ("CHARACTER", 1)),
        ("complex", ".infi", SV, ("CHARACTER", 0)),
        # The table of ltr8-io/ltr8-number#90.
        ("complex", ".nan", JSON, ("NAN", 0)), ("rational", "-.inf", JSON, ("INFINITY", 0)),
        ("hex-float", ".infinity", JSON, ("INFINITY", 0)),
        ("complex", ".nan", SV, ("SPECIAL_VALUE", 0)),
        ("hex-float32", ".inf", SV, ("SPECIAL_VALUE", 0)),
        ("complex", ".nanx", JSON, ("CHARACTER", 0)), ("complex", ".inf+1i", JSON, ("CHARACTER", 0)),
        # Each spelling, signed each way, under the sign and the point.
        ("rational", "-.infinity", JSON, ("INFINITY", 0)), ("complex", "-.inf", LP, ("INFINITY", 0)),
        ("complex", ".infinity", LP, ("INFINITY", 0)), ("hex-float", "+.inf", PLUS, ("INFINITY", 0)),
        ("hex-float32", "+.infinity", {**PLUS, **SV}, ("SPECIAL_VALUE", 0)),
        ("rational", ".nan", {**LP, **PLUS}, ("NAN", 0)),
        ("complex", ".inf", {**LZ, **NE}, ("INFINITY", 0)),
        ("rational", ".nan", {INTEGER_DIGITS: 3}, ("NAN", 0)),
        ("complex", "-.infinity", ALL_ON, ("SPECIAL_VALUE", 0)),
        # What number's grammar with the switch would not read whole stays as it is.
        ("rational", "+.inf", JSON, ("CHARACTER", 0)), ("complex", "+.inf", LP, ("CHARACTER", 0)),
        ("hex-float", "+.inf", SV, ("CHARACTER", 0)), ("rational", "-.nan", JSON, ("CHARACTER", 1)),
        ("complex", "-.nan", LP, ("CHARACTER", 2)), ("hex-float", "-.nan", SV, ("CHARACTER", 1)),
        ("complex", "+.nan", {**PLUS, **SV}, ("CHARACTER", 1)),
        ("rational", ".NaN", JSON, ("CHARACTER", 0)), ("complex", ".INF", LP, ("CHARACTER", 1)),
        ("hex-float32", ".in", JSON, ("CHARACTER", 0)), ("complex", ".infinit", LP, ("CHARACTER", 1)),
        ("rational", ".nanx", SV, ("CHARACTER", 0)), ("hex-float", ".infx", SV, ("CHARACTER", 0)),
        # A special value beside whitespace, or with a separator in it, is none whole.
        ("complex", ".inf ", JSON, ("CHARACTER", 0)), ("rational", " .inf", SV, ("CHARACTER", 0)),
        ("hex-float", ".nan\n", JSON, ("CHARACTER", 0)), ("complex", ".inf ", LP, ("CHARACTER", 1)),
        ("rational", ".i_nf", SEP, ("CHARACTER", 0)), ("number", ".inf ", JSON, ("CHARACTER", 0)),
        ("number", ".inf ", SV, ("CHARACTER", 4)), ("number", " .inf", SV, ("CHARACTER", 0)),
        # A special value as a part is no special value whole.
        ("complex", "1+.nani", JSON, ("CHARACTER", 2)), ("complex", "1+.nani", SV, ("CHARACTER", 2)),
        ("complex", ".inf+1i", SV, ("CHARACTER", 0)), ("rational", ".inf/2", JSON, ("CHARACTER", 0)),
        ("rational", "1/.inf", SV, ("CHARACTER", 2)), ("hex-float", "0x.infp0", SV, ("CHARACTER", 3)),
        # The length first; then the form, before refuse_overflow, the bounds and the step.
        ("rational", ".infinity", {"min_length": 10}, ("min_length", None)),
        ("rational", ".nan", {**SV, "max_length": 3}, ("max_length", None)),
        ("complex", ".infinity", {**SV, "max_length": 8}, ("max_length", None)),
        ("complex", "-.inf", {"min_length": 6}, ("min_length", None)),
        ("complex", ".nan", {"max_length": 4}, ("NAN", 0)),
        ("hex-float", ".infinity", {"min_length": 10}, ("min_length", None)),
        ("hex-float32", ".infinity", {**SV, "max_length": 8}, ("max_length", None)),
        ("hex-float", ".nan", {"max_length": 4}, ("NAN", 0)),
        ("hex-float32", ".nan", {"min": "0"}, ("NAN", 0)),
        ("hex-float", ".inf", {**SV, "max": "10"}, ("SPECIAL_VALUE", 0)),
        ("hex-float32", "-.inf", {"multiple_of": "1"}, ("INFINITY", 0)),
        ("hex-float", "-.inf", {**SV, "refuse_overflow": True}, ("SPECIAL_VALUE", 0)),
        ("integer", ".inf", {**SV, "max": "10"}, ("SPECIAL_VALUE", 0)),
        ("integer", ".inf", {"max": "10"}, ("INFINITY", 0)),
    ]),
    # A NaN under a bound or a step is refused NAN at its start by a float, and compared with
    # nothing; after the length, whatever else is set. An infinity is compared.
    ("binary64", ".nan", {**SV, "min": "0"}, ("NAN", 0)),
    ("binary32", ".nan", {**SV, "max": "-1e30"}, ("NAN", 0)),
    ("binary64", ".nan", {**SV, "multiple_of": "1"}, ("NAN", 0)),
    ("binary32", ".nan", {**SV, "exclusive_min": "0", "exclusive_max": "1"}, ("NAN", 0)),
    ("binary64", ".nan", {**SV, "max": "10", "refuse_overflow": True}, ("NAN", 0)),
    ("binary64", ".nan", {**SV, "max": "10", INTEGER_DIGITS: 1}, ("NAN", 0)),
    ("binary64", ".nan", {**SV, "min": "0", "min_length": 5}, ("min_length", None)),
    ("binary32", ".nan", {**SV, "multiple_of": "1", "min_length": 6}, ("min_length", None)),
    ("binary64", ".nan", SV, None), ("binary32", ".nan", SV, None),
    ("binary64", "-.nan", {**SV, "min": "0"}, ("CHARACTER", 2)),
    ("binary32", "+.nan", {**SV, **PLUS, "min": "0"}, ("CHARACTER", 2)),
    ("binary64", ".NaN", {**SV, "max": "10"}, ("CHARACTER", 1)),
    ("binary32", ".nanx", {**SV, "min": "0"}, ("CHARACTER", 4)),
    ("int64", ".nan", {**SV, "min": "0"}, ("SPECIAL_VALUE", 0)),
    ("integer", ".nan", {**SV, "max": "10"}, ("SPECIAL_VALUE", 0)),
    ("decimal", ".nan", {**SV, "multiple_of": "1"}, ("SPECIAL_VALUE", 0)),
    ("hex-float", ".nan", {**SV, "min": "0"}, ("SPECIAL_VALUE", 0)),
    ("binary64", ".inf", {**SV, "min": "0"}, None),
    ("binary64", ".inf", {**SV, "max": "10"}, ("max", None)),
    ("binary32", "-.inf", {**SV, "min": "0"}, ("min", None)),
    ("binary64", "-.inf", {**SV, "max": "10"}, None),
    *(OVERFLOW_ANCHORS := [
        # A read that reads no infinity refuses a finite text that rounds to one, the option set
        # or not; with allow_special_values it reads the infinity, and the option alone refuses it.
        ("binary64", "1e999", JSON, ("refuse_overflow", None)),
        ("binary64", "-1e999", JSON, ("refuse_overflow", None)),
        ("binary64", "1e999", SV, None), ("binary64", "-1e999", SV, None),
        ("binary64", "1e999", {**SV, "refuse_overflow": True}, ("refuse_overflow", None)),
        ("binary64", "1e999", {"refuse_overflow": False}, ("refuse_overflow", None)),
        ("binary32", "1e40", JSON, ("refuse_overflow", None)), ("binary32", "1e40", SV, None),
        ("binary64", "1e308", JSON, None), ("binary32", "3.4028235e38", JSON, None),
        ("binary64", ".inf", JSON, ("INFINITY", 0)), ("binary64", "1e-400", JSON, None),
        ("binary32", "-1e-46", JSON, None), ("binary64", "0e99999999999", JSON, None),
        # The point halfway, one below it, which rounds to the greatest float, and one above it.
        ("binary64", HALF64, {"max_length": UPPER}, ("refuse_overflow", None)),
        ("binary64", below(HALF64), {"max_length": UPPER}, None),
        ("binary64", "-" + HALF64, {**SV, "max_length": UPPER}, None),
        ("binary32", HALF32, JSON, ("refuse_overflow", None)), ("binary32", below(HALF32), JSON, None),
        ("binary32", "-" + HALF32 + ".000000000000000000001", JSON, ("refuse_overflow", None)),
        ("hex-float", "0x1.fffffffffffff8p1023", JSON, ("refuse_overflow", None)),
        ("hex-float", "0x1.fffffffffffffp1023", JSON, None),
        ("hex-float32", "-0x1p128", JSON, ("refuse_overflow", None)),
        ("hex-float32", "0x1.fffffep127", JSON, None),
        # A hexadecimal float reads no infinity under any switch, so it refuses the overflow always.
        ("hex-float", "0x1p1024", SV, ("refuse_overflow", None)),
        ("hex-float", "-0x1p1024", {**SV, "refuse_overflow": False}, ("refuse_overflow", None)),
        ("hex-float32", "0x1p128", {**ALL_ON, "max_length": UPPER}, ("refuse_overflow", None)),
        ("hex-float", "0x1p1100", {**SV, "max": "1e300"}, ("refuse_overflow", None)),
        ("hex-float", "0x1p1100", {**SV, "max": "10"}, ("refuse_overflow", None)),
        ("hex-float", "0x1.fffffffffffffp1023", SV, None),
        ("hex-float32", "-0x1p+128", SV, ("refuse_overflow", None)),
        # The option given false with the switch: the infinity is read.
        ("binary64", "1e999", {**SV, "refuse_overflow": False}, None),
        ("binary32", "-1e40", {**SV, "refuse_overflow": False}, None),
        # The length before the overflow, in each format, without the switch.
        ("binary32", "1e40", {"min_length": 5}, ("min_length", None)),
        ("hex-float", "0x1p1024", {"max_length": 7}, ("max_length", None)),
        ("hex-float32", "0x1p128", {"min_length": 8}, ("min_length", None)),
        # The length and the form come first, and the overflow before the bounds and the step.
        ("binary64", "1e999", {"min_length": 6}, ("min_length", None)),
        ("binary64", "1e999x", JSON, ("CHARACTER", 5)), ("binary64", "0x1p9999", JSON, ("CHARACTER", 1)),
        ("binary64", "1e999", {"max": "10"}, ("refuse_overflow", None)),
        ("binary64", "-1e999", {"min": "0"}, ("refuse_overflow", None)),
        ("binary32", "1e60", {"multiple_of": "3"}, ("refuse_overflow", None)),
        ("binary64", "1e999", {**SV, "max": "10"}, ("max", None)),
        ("binary64", "1e999", {**SV, "exclusive_min": "1e300"}, None),
        # A float's bound is rounded once to its width (ltr8-io/ltr8-number#93), and the float the
        # text rounds to is judged against it.
        *ROUNDED_ANCHORS,
        # No exponent: a long run of digits overflows as an exponent does.
        ("binary64", "1" + "0" * 309, {**NE, "max_length": UPPER}, ("refuse_overflow", None)),
        ("binary64", "1" + "0" * 308, {**NE, "max_length": UPPER}, None),
        ("binary32", "1" + "0" * 39, {**NE, **SV}, None),
    ]),
]  # fmt: skip
# The values the issue gives, and the texts of the issue's table, held by issue_table() as well.
ANCHOR_VALUES = [("042", "42"), ("00", "0"), ("0_42", "42")]


def anchors() -> None:
    """Stops the writer unless each anchor, and each cell of the issue's table, is what the hub
    states; run before any family is made."""
    for fmt, text, options, stated in ANCHORS:
        g = grammar(options)
        if fmt == "scan":
            answer = scan_of(g, text)
            refused = answer.get("refused")
            got = (
                (refused["reason"], refused["index"])
                if refused
                else ("end", answer["accepted"]["end"])
            )
        elif fmt in TYPED and not builds(options, fmt):
            # Options that make no parser of the read: the anchor states ("options", None).
            got = ("options", None)
        elif fmt in TYPED:
            verdict, answer = read(fmt, options, text)
            refusal = (
                answer.get("reason") or answer.get("constraint") if verdict == "refused" else None
            )
            got = refusal and (refusal, answer.get("index"))
        else:
            refused = production_answer(fmt, options, text).get("refused")
            got = refused and (
                refused.get("reason") or refused.get("constraint"),
                refused.get("index"),
            )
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


# The three bounds of ltr8-io/ltr8-number#72 on a number's digits as written, the RFC 9651 grammar
# and writer, and the writer of an exact decimal to a number of places, decimal-text.

BOUNDS_FAMILY, RFC_9651_FAMILY, WRITER_FAMILY = (
    "choice-digit-bounds",
    "rfc-9651",
    "choice-decimal-text",
)
WRITER = "decimal-text"
# The writer's options. Two share their names with the grammar's bounds, and hold the written text.
MOST_PLACES, LEAST_PLACES, ROUNDING, MOST_WHOLE = (
    "max_fraction_digits",
    "min_fraction_digits",
    "rounding",
    "max_integer_digits",
)
ROUNDINGS = ("half_even", "half_away_from_zero")
RFC_GRAMMAR = {**LZ, **NE, INTEGER_DIGITS: 15, DECIMAL_DIGITS: 12, FRACTION_DIGITS: 3}
RFC_WRITER = {MOST_PLACES: 3, LEAST_PLACES: 1, ROUNDING: "half_even", MOST_WHOLE: 12}
# The formats that read a text under a grammar, each of which takes the bounds as options.
GRAMMAR_FORMATS = ("number", "scan", "rational", "complex", *HEX_FLOATS, "binary32", *TARGETS)


# The writer, two ways.


def writes(options: dict) -> bool:
    """Whether a writer is made with the options."""
    most = options.get(MOST_PLACES)
    if most is not None and not 0 <= most <= UPPER:
        return False
    if not 0 <= options.get(LEAST_PLACES, 0) <= (UPPER if most is None else most):
        return False
    if options.get(ROUNDING, "half_even") not in ROUNDINGS:
        return False
    whole = options.get(MOST_WHOLE)
    return whole is None or 1 <= whole <= UPPER


# The longest text the writer is asked to write in full. A value of a vast exponent is refused, or
# rounds to a few places, and is never written out.
LONGEST_WRITTEN = 100_000


def rounded(unscaled: int, exponent: int, options: dict) -> tuple[int, int]:
    """The value rounded to ``max_fraction_digits`` places, as an integer and the power of ten it
    is scaled by, in integers alone. No power of ten past the value's own digits is computed: a
    value whose digits all lie more than one place below the last place kept is below half a unit
    of it, whatever its exponent."""
    most = options.get(MOST_PLACES)
    if most is None or exponent >= -most:
        return unscaled, exponent
    shift = -exponent - most
    if shift > len(str(abs(unscaled))):
        return 0, -most
    unit = 10**shift
    q, r = divmod(abs(unscaled), unit)
    away = options.get(ROUNDING, "half_even") == "half_away_from_zero"
    if 2 * r > unit or (2 * r == unit and (away or q % 2 == 1)):
        q += 1
    return (-q if unscaled < 0 else q), -most


def whole_digits(unscaled: int, exponent: int) -> int:
    """The digits before the point of a value, from its digits and its exponent alone."""
    return 0 if unscaled == 0 else max(len(str(abs(unscaled))) + exponent, 0)


def write_text(unscaled: int, exponent: int, options: dict) -> str | None:
    """The text the writer writes, or None where ``max_integer_digits`` refuses the value."""
    q, e = rounded(unscaled, exponent, options)
    if MOST_WHOLE in options and whole_digits(q, e) > options[MOST_WHOLE]:
        return None
    digits = str(abs(q))
    if q == 0:
        whole, fraction = "0", ""
    elif e >= 0:
        if len(digits) + e > LONGEST_WRITTEN:
            raise SystemExit(f"{unscaled}e{exponent} under {options}: a text too long to write")
        whole, fraction = digits + "0" * e, ""
    else:
        if -e > LONGEST_WRITTEN:
            raise SystemExit(f"{unscaled}e{exponent} under {options}: a text too long to write")
        whole = digits[:e] or "0"
        fraction = digits[e:].rjust(-e, "0")
    fraction = fraction.rstrip("0").ljust(options.get(LEAST_PLACES, 0), "0")
    return ("-" if q < 0 else "") + whole + ("." + fraction if fraction else "")


# A context of Python's decimal for every value the case format can state: the exponents of the
# host's own limits, and a precision above every rounded value's digits.
EXACT = decimal.Context(prec=20000, Emax=decimal.MAX_EMAX, Emin=decimal.MIN_EMIN)


def write_by_decimal(unscaled: int, exponent: int, options: dict) -> str | None:
    """The same text by Python's ``decimal``: the value made from its sign, digits and exponent,
    with no arithmetic; ``quantize`` under a context of its own; the digits before the point
    judged by ``adjusted``; and ``format`` with ``f``."""
    digits = tuple(int(d) for d in str(abs(unscaled)))
    value = Decimal((int(unscaled < 0), digits, exponent))
    most = options.get(MOST_PLACES)
    if most is not None and exponent < -most:
        mode = {"half_even": decimal.ROUND_HALF_EVEN, "half_away_from_zero": decimal.ROUND_HALF_UP}
        value = value.quantize(Decimal((0, (1,), -most)), mode[options.get(ROUNDING, "half_even")],
                               EXACT)  # fmt: skip
    if MOST_WHOLE in options and not value.is_zero() and value.adjusted() >= options[MOST_WHOLE]:
        return None
    if not value.is_zero() and max(value.adjusted(), -value.as_tuple().exponent) > LONGEST_WRITTEN:
        raise SystemExit(f"{unscaled}e{exponent} under {options}: a text too long to write")
    text = format(value.copy_abs(), "f")
    whole, _, fraction = text.partition(".")
    fraction = fraction.rstrip("0")
    fraction += "0" * (options.get(LEAST_PLACES, 0) - len(fraction))
    sign = "-" if value < 0 else ""
    return sign + whole + ("." + fraction if fraction else "")


def spelled_once(unscaled: int, exponent: int) -> tuple[str, int]:
    """A number as its digits with no zero after them and its exponent: one spelling of each."""
    if unscaled == 0:
        return "0", 0
    digits = str(unscaled)
    kept = digits.rstrip("0")
    return kept, exponent + len(digits) - len(kept)


def read_back(text: str, unscaled: int, exponent: int, options: dict) -> None:
    """Stops the writer unless a text written is a number of RFC 8259 that ``number`` reads, with
    no switch, to the number written: the value rounded."""
    if not RFC_8259.fullmatch(text) or grammar(JSON).judge("number", text) is not None:
        raise SystemExit(f"{text[:40]!r}: written, and no number of RFC 8259")
    back, scale = decimal_value(text)
    if spelled_once(back, -scale) != spelled_once(*rounded(unscaled, exponent, options)):
        raise SystemExit(f"{text[:40]!r}: reads back to another number than {unscaled}e{exponent}")


def value_case(
    w: Writer, cases: list, family: str, group: str, unscaled: int, exponent: int, options: dict
) -> dict:
    """A case of the writer: the value, and the text written or the refusal."""
    if not writes(options):
        raise SystemExit(f"{options}: options that make no writer")
    case = {"id": w.next_id(family, group), "format": WRITER}
    if options:
        case["options"] = options
    case["value"] = {"exponent": str(exponent), "unscaled": str(unscaled)}
    text = write_text(unscaled, exponent, options)
    if text != write_by_decimal(unscaled, exponent, options):
        raise SystemExit(f"{unscaled}e{exponent} under {options}: the two writes differ")
    if text is None:
        case["refused"] = {"constraint": MOST_WHOLE}
    else:
        read_back(text, unscaled, exponent, options)
        case["written"] = text
    w.add(cases, family, case)
    return case


def no_writer(w: Writer, cases: list, family: str, group: str, options: dict) -> None:
    if writes(options):
        raise SystemExit(f"{options}: options that make a writer")
    cases.append(
        {
            "id": w.next_id(family, group),
            "format": WRITER,
            "options": options,
            "refused": {"options": True},
        }
    )


# A third reading of a bound, by counting digits: of a text the grammar of the same switches reads
# with no bound, where the first bound it breaks stops it.

NUMERAL = re.compile(r"([+-]?)([0-9_]*)(?:(\.)([0-9_]*))?(?:([eE])[+-]?[0-9_]+)?")


def counted(text: str, options: dict) -> dict | None:
    """The refusal of a number by its bounds alone, or None: the index just after the last digit
    a bound admits, or the point or the exponent's letter where a decimal's digits before it pass
    their bound and the integer's do not. A based integer and a special value hold no bound."""
    whole, before, after = bounds_of(options)
    m = NUMERAL.fullmatch(text)
    if m is None:
        return None
    sign, integer, point, fraction, letter = m.groups()
    decimal_form = bool(point or letter)

    def past(start: int, run: str, most: int | None) -> int | None:
        """The index after the ``most``-th digit of a run that holds more, or None."""
        if most is None or run.count("_") == len(run) or len(run.replace("_", "")) <= most:
            return None
        seen = 0
        for k, c in enumerate(run):
            seen += c != "_"
            if seen == most:
                return start + k + 1
        return None

    start = len(sign)
    j = past(start, integer, whole)
    if j is not None:
        return {"reason": "CHARACTER", "index": j}
    if decimal_form and before is not None and len(integer.replace("_", "")) > before:
        return {"reason": "CHARACTER", "index": start + len(integer)}
    if point:
        j = past(start + len(integer) + 1, fraction, after)
        if j is not None:
            return {"reason": "CHARACTER", "index": j}
    return None


def held_to_count(fmt: str, text: str, options: dict, answer: dict) -> None:
    """Stops the writer where a case of ``number``, ``scan`` or a typed read of a number under a
    bound answers otherwise than ``counted`` says, of a text or a prefix that the grammar of no
    bound reads: a typed read refuses for the bound where it does, and otherwise answers as with no
    bound."""
    free = unbounded(grammar(options))
    if fmt in TYPED and fmt not in HEX_FLOATS:
        if length_refusal(options, text) or free.judge("number", text) is not None:
            return
        wanted = counted(text, options)
        unbound = {k: v for k, v in options.items() if k not in DIGIT_BOUNDS}
        expected = {"refused": wanted} if wanted else dict([read(fmt, unbound, text)])
        got = {k: answer[k] for k in ("accepted", "refused") if k in answer}
        if got != expected:
            raise SystemExit(f"{fmt} {text!r} under {options}: {got}, counted {expected}")
        return
    if fmt == "number" and not length_refusal(options, text) and free.judge("number", text) is None:
        wanted = counted(text, options)
        got = answer.get("refused")
        if got != wanted:
            raise SystemExit(f"number {text!r} under {options}: {got}, counted {wanted}")
    if fmt == "scan":
        free_scan = scan_of(free, text)
        if "accepted" in free_scan:
            end = free_scan["accepted"]["end"]
            wanted = counted(text[:end], options)
            expected = {"refused": wanted} if wanted else {"accepted": {"end": end}}
            got = {k: answer[k] for k in ("accepted", "refused") if k in answer}
            if got != expected:
                raise SystemExit(f"scan {text!r} under {options}: {got}, counted {expected}")


def held_unbound(fmt: str, text: str, options: dict, answer: dict) -> None:
    """Stops the writer where a bound changes the answer of a production it does not hold."""
    free = {k: v for k, v in options.items() if k not in DIGIT_BOUNDS}
    if fmt in TYPED:
        theirs = dict([read(fmt, free, text)])
    else:
        refused = grammar(free).judge(fmt, text)
        theirs = {"refused": refused} if refused else {"accepted": None}
    mine = {k: answer[k] for k in ("accepted", "refused") if k in answer}
    if fmt not in TYPED and "accepted" in mine:
        mine = {"accepted": None}
    if mine != theirs:
        raise SystemExit(f"{fmt} {text!r} under {options}: a bound changed {theirs} to {mine}")


# The bounds, set alone and together.
BOUND_SETS = [
    ("integer-1", {INTEGER_DIGITS: 1}),
    ("integer-3", {INTEGER_DIGITS: 3}),
    ("decimal-2", {DECIMAL_DIGITS: 2}),
    ("fraction-1", {FRACTION_DIGITS: 1}),
    ("fraction-3", {FRACTION_DIGITS: 3}),
    ("integer-3-decimal-2", {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}),
    ("integer-3-decimal-3", {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 3}),
    ("integer-3-fraction-2", {INTEGER_DIGITS: 3, FRACTION_DIGITS: 2}),
    ("decimal-2-fraction-2", {DECIMAL_DIGITS: 2, FRACTION_DIGITS: 2}),
    ("all", {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2, FRACTION_DIGITS: 2}),
]
# The switches beside them: none, the two of #71 together, and those with the five on.
GRID_SWITCHES = [("json", JSON), ("both", {**LZ, **NE}), ("all-on-both", {**ALL_ON, **LZ, **NE})]
# Each of the two of #71 alone, over the texts it changes.
ALONE_SWITCHES = [("zeros", LZ), ("no-exponent", NE), ("all-on", ALL_ON)]
# Texts at, below and past each bound of BOUND_SETS: integers, decimals, and their parts with
# leading and trailing zeros, separators, a sign, a prefix, an exponent, a leading point, a special
# value, and what may follow a number.
BOUND_TEXTS = [
    "1", "12", "123", "1234", "12345", "-123", "-1234", "+123", "+1234", "0", "00", "000", "0000",
    "0012", "00123", "-0123", "1_2", "1_23", "12_3", "1_2_3", "1_234", "123_4", "1_", "12_", "123_",
    "1.5", "12.5", "123.5", "-12.5", "1.25", "1.255", "1.2555", "12.34", "123.456", "0.1", "0.10",
    "0.100", "0.1000", "00.5", "000.5", "1.5_5", "1.55_5", "1_2.5", "12_3.5", ".5", ".55", ".555",
    ".5555", "-.55", "1e5", "12e5", "123e5", "1234e5", "1e12345", "12.5e-3", "1.255e1", "1.2555e1",
    "1E5", "123E+5", "12.", "123.", "1234.", "1.", "123,", "1234,", "12.5,", "1.255,", "1.2555,",
    "123x", "1234x", "12.5.4", "123.x", "1.5.4", "0x1234", "-0x1234", "0b11111", "0o1234",
    "0x1_234", ".inf", "-.inf", ".nan", ".infinity", "", "-", "1234567",
]  # fmt: skip
# The texts each of #71's switches changes, read under each alone.
ALONE_TEXTS = ["0012", "00123", "0000", "00.5", "000.5", "0.100", "123e5", "1234e5", "12e5",
               "1e5", "12.5e-3", "1.2555e1", "+123", "1_234", ".5555", "0x1234", "123",
               "1234"]  # fmt: skip
# The typed reads: values a bound holds and those it parts, with what the read makes of them.
TYPED_BOUND_TEXTS = {
    "int64": ["123", "1234", "-1234", "0012", "12.0", "123.0", "1e2", "123e1", "1.25e2", "0x1234",
              "9223372036854775807", ".inf"],
    "integer": ["123", "1234", "12.0", "123e1", "1e3", "1.255e3", "0012"],
    "binary64": ["123", "1234", "1.25", "1.255", "12e300", "123e300", ".inf", "0012.5", "0x1234"],
    "binary32": ["123", "1234", "1.25", "1.255", "12e30", "123e300", ".nan"],
    "decimal": ["123", "1234", "1.25", "1.255", "1.250", "12e6144", "123e6144", "1e-6176",
                "0.001", "0012.50", "0x1234"],
    "hex-float": ["0x1234p0", "0x12345.6789p1", "0x1.2345p-3", "-0x1234p0"],
    "hex-float32": ["0x1234p0", "0x12345.6789p1", "0x1.2345p-3"],
}  # fmt: skip
TYPED_BOUND_SETS = [BOUND_SETS[1], BOUND_SETS[3], BOUND_SETS[9]]
# What no bound holds: a rational, a complex number and a hexadecimal float.
UNHELD_TEXTS = {
    "rational": ["1234/5678", "12345/1", "-123/4567", "0001/0002", "1_234/5_678", "1/23456"],
    "complex": ["1234.5678i", "12345+67890i", "1.2345e5i", ".12345i", "123+.4567j", "0012.5i"],
    "hex-float": ["0x1234.5678p1", "0x12345p0", "-0x.12345p-1"],
    "hex-float32": ["0x1234.5678p1", "0x12345p0"],
}  # fmt: skip
# The order of a typed read's refusals: a bound is of the form, judged after the length and before
# what the read makes of a number.
BOUND_ORDER = [
    ("int64", "1234", {INTEGER_DIGITS: 3, "max": "10"}),
    ("int64", "99999999999999999999", {INTEGER_DIGITS: 19}),
    ("int64", "12.5", {DECIMAL_DIGITS: 1, "allow_integral_decimals": True}),
    ("int64", "12.5", {DECIMAL_DIGITS: 2}),
    ("integer", "1234e200", {DECIMAL_DIGITS: 3, "allow_integral_decimals": True}),
    ("integer", "1e200", {DECIMAL_DIGITS: 3, "allow_integral_decimals": True}),
    ("decimal", "1234e6144", {DECIMAL_DIGITS: 3}),
    ("decimal", "1e6145", {DECIMAL_DIGITS: 3}),
    ("decimal", "1.2345", {FRACTION_DIGITS: 3, "min": "5"}),
    ("binary64", "1234e400", {DECIMAL_DIGITS: 3, "refuse_overflow": True}),
    ("binary64", "1e400", {DECIMAL_DIGITS: 3, "refuse_overflow": True}),
    ("binary32", "1.2345", {FRACTION_DIGITS: 3, "multiple_of": "7"}),
    ("number", "1234", {INTEGER_DIGITS: 3, "max_length": 3}),
    ("number", "1234", {INTEGER_DIGITS: 3, "min_length": 5}),
    ("int64", "1234", {INTEGER_DIGITS: 3, "max_length": 3}),
    ("decimal", "1.2345", {FRACTION_DIGITS: 3, "min_length": 7}),
]
# A separator after the last digit a bound admits, under that bound and allow_separators alone.
SEPARATOR_TEXTS = [
    ({**SEP, INTEGER_DIGITS: 3}, ["123_", "123_x", "123_4", "123_,"]),
    ({**SEP, FRACTION_DIGITS: 2}, ["1.55_", "1.55_x", "1.55_5"]),
]
# Separators within each run a bound holds, the run at its bound and one past it.
SEPARATOR_RUNS = [
    ({**SEP, DECIMAL_DIGITS: 2, FRACTION_DIGITS: 2},
     ["1_2.3_4", "1_2.3_4_5", "1_2_3.4", "12.3_4", "1_2.34", "1_2e5", "1_2_3e5", "1_2",
      "1_2.3_4_"]),
    ({**SEP, INTEGER_DIGITS: 3}, ["1_2_3", "1_2_3_4", "12_3", "1_23_4", "1_2_3.4", "1_2_3_4.5"]),
    ({**SEP, INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2, FRACTION_DIGITS: 2},
     ["1_2_3", "1_2_3_4", "1_2.3_4", "1_2_3.4", "1_2.3_4_5", "0.1_2", "0.1_2_3"]),
    ({**SEP, **LZ, INTEGER_DIGITS: 3}, ["0_0_1", "0_0_0_1", "0_01"]),
]  # fmt: skip
# Options on the bounds that build no grammar, in each format and in number and scan.
BAD_BOUNDS = [{INTEGER_DIGITS: -1}, {INTEGER_DIGITS: 1025}, {DECIMAL_DIGITS: -1},
              {DECIMAL_DIGITS: 1025}, {FRACTION_DIGITS: -1}, {FRACTION_DIGITS: 1025},
              {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 4}, {INTEGER_DIGITS: 1, DECIMAL_DIGITS: 1024},
              {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 4, FRACTION_DIGITS: 3}]  # fmt: skip


def choice_digit_bounds(w: Writer) -> None:
    name = BOUNDS_FAMILY
    cases = w.family(
        name,
        "Texts at, below and past each of max_integer_digits, max_decimal_integer_digits and"
        " max_fraction_digits, set alone and together, beside the switches of"
        " ltr8-io/ltr8-number#71 and the five: digits counted as written, leading and trailing"
        " zeros among them, and no separator, sign, prefix or exponent's digit; a scan, which a"
        " bound refuses and does not end early; every typed read; what no bound holds; the order"
        " of the refusals; a bound of 1,024; the options that build no grammar; and a separator"
        " after the last digit a bound admits; and separators within each run a bound holds, at the"
        " bound and one past it.",
    )

    def add(group: str, fmt: str, text: str, options: dict) -> None:
        case = w.case(cases, name, group, fmt, text, options)
        if fmt in ("number", "scan"):
            held_to_count(fmt, text, case.get("options", {}), case)

    for switch, on in GRID_SWITCHES:
        for bound, given in BOUND_SETS:
            for text in BOUND_TEXTS:
                for fmt in ("number", "scan"):
                    add(f"{fmt}.{bound}.{switch}", fmt, text, {**on, **given})
    for switch, on in ALONE_SWITCHES:
        for bound, given in BOUND_SETS:
            for text in ALONE_TEXTS:
                for fmt in ("number", "scan"):
                    add(f"{fmt}.{bound}.{switch}", fmt, text, {**on, **given})
    for fmt, texts in TYPED_BOUND_TEXTS.items():
        for bound, given in TYPED_BOUND_SETS:
            for switch, on in (GRID_SWITCHES[0], GRID_SWITCHES[2]):
                for text in texts:
                    options = {**on, **given}
                    case = w.case(cases, name, f"{fmt}.{bound}.{switch}", fmt, text, options)
                    if fmt in HEX_FLOATS:
                        held_unbound(fmt, text, case.get("options", {}), case)
                    else:
                        held_to_count(fmt, text, case.get("options", {}), case)
    for fmt, texts in UNHELD_TEXTS.items():
        for _bound, given in (BOUND_SETS[1], BOUND_SETS[9]):
            for _switch, on in (GRID_SWITCHES[0], GRID_SWITCHES[2]):
                for text in texts:
                    case = w.case(cases, name, f"unheld.{fmt}", fmt, text, {**on, **given})
                    held_unbound(fmt, text, case.get("options", {}), case)
    for fmt, text, options in BOUND_ORDER:
        case = w.case(cases, name, "order", fmt, text, options)
        held_to_count(fmt, text, case.get("options", {}), case)
    # A bound of 1,024 at its figure and one past it, where the length admits the text, and a scan,
    # which no length holds.
    long_text = "1" * UPPER
    for fmt in ("number", "scan", "decimal", "integer"):
        for text in (long_text, long_text + "1"):
            add("length", fmt, text, {INTEGER_DIGITS: UPPER, "max_length": UPPER})
    for text in ("0." + "1" * (UPPER - 2), "." + "1" * (UPPER - 1)):
        for fmt in ("number", "scan"):
            add("length", fmt, text, {**ALL_ON, FRACTION_DIGITS: UPPER - 2, "max_length": UPPER})
    add("length", "scan", "1" * (UPPER + 5), {INTEGER_DIGITS: UPPER})
    add("length", "number", "1" * 200, {INTEGER_DIGITS: 3})
    # A bound of 0, one a format, each with no other option, and the others in number and scan.
    for fmt in GRAMMAR_FORMATS:
        for bound in DIGIT_BOUNDS:
            w.refused(cases, name, "options.zero", fmt, {bound: 0})
    for options in BAD_BOUNDS:
        for fmt in ("number", "scan"):
            w.refused(cases, name, "options", fmt, options)
    # A separator after the last digit a bound admits, with a digit after it, with another
    # character, and at the end: a scan refuses at the separator in each (The choices).
    for options, texts in SEPARATOR_TEXTS:
        for text in texts:
            for fmt in ("number", "scan"):
                add("separator", fmt, text, options)
    # A separator within a run a bound holds, on both sides of each bound: it counts as no digit.
    for options, texts in SEPARATOR_RUNS:
        for text in texts:
            for fmt in ("number", "scan"):
                add("separator-run", fmt, text, options)


# The issue's table of RFC 9651's grammar, with the hub's scan and number for each text, written by
# hand: ("end", E) a scan's end, None a number read, and (reason, index) a refusal.
ISSUE_72_TABLE = [
    ("123456789012345", ("end", 15), None),
    ("1234567890123456", ("CHARACTER", 15), ("CHARACTER", 15)),
    ("0000000000000001", ("CHARACTER", 15), ("CHARACTER", 15)),
    ("-000000000000001", ("end", 16), None),
    ("1234567890123456, 1", ("CHARACTER", 15), ("CHARACTER", 15)),
    ("123456789012.123", ("end", 16), None),
    ("1234567890123.0", ("CHARACTER", 13), ("CHARACTER", 13)),
    ("1234567890123.", ("CHARACTER", 13), ("CHARACTER", 13)),
    ("1.1234", ("CHARACTER", 5), ("CHARACTER", 5)),
    ("-1.1234", ("CHARACTER", 6), ("CHARACTER", 6)),
    ("1.230", ("end", 5), None),
    ("1.", ("END", 2), ("END", 2)),
    ("1..4", ("CHARACTER", 2), ("CHARACTER", 2)),
    ("- 42", ("CHARACTER", 1), ("CHARACTER", 1)),
    ("1.5.4", ("end", 3), ("CHARACTER", 3)),
]
# The issue's table of the writer, under RFC 9651's setting unless a row gives its own options:
# the value's unscaled integer and exponent, and the text, or None where it is refused.
ISSUE_72_WRITES = [
    (1, 3, RFC_WRITER, "1000.0"),
    (1, -6, RFC_WRITER, "0.0"),
    (150, -2, RFC_WRITER, "1.5"),
    (0, -1, RFC_WRITER, "0.0"),
    (15, -4, RFC_WRITER, "0.002"),
    (25, -4, RFC_WRITER, "0.002"),
    (25, -4, {**RFC_WRITER, ROUNDING: "half_away_from_zero"}, "0.003"),
    (-15, -4, RFC_WRITER, "-0.002"),
    (-5, -4, RFC_WRITER, "0.0"),
    (-5, -4, {**RFC_WRITER, ROUNDING: "half_away_from_zero"}, "-0.001"),
    (99995, -4, RFC_WRITER, "10.0"),
    (20005, -4, RFC_WRITER, "2.0"),
    (999999999999999, -3, RFC_WRITER, "999999999999.999"),
    (9999999999999996, -4, RFC_WRITER, None),
    (10000000000001, -1, RFC_WRITER, None),
    (1, 6144, RFC_WRITER, None),
    (1, 3, {}, "1000"),
    (1, -7, {}, "0.0000001"),
]
# The working group's number.json, httpwg/structured-field-tests at d2631437: each test's raw text,
# its name, its header type, and the verdict the file states for it, copied by hand: the exact
# value expected, of the item or of a list's first member, or None where it must fail.
WORKING_GROUP_NUMBERS = [
    ("42", "basic integer", "item", "42"),
    ("0", "zero integer", "item", "0"),
    ("-0", "negative zero", "item", "0"),
    ("--0", "double negative zero", "item", None),
    ("-42", "negative integer", "item", "-42"),
    ("042", "leading 0 integer", "item", "42"),
    ("-042", "leading 0 negative integer", "item", "-42"),
    ("00", "leading 0 zero", "item", "0"),
    ("2,3", "comma", "item", None),
    ("-a23", "negative non-DIGIT first character", "item", None),
    ("4-2", "sign out of place", "item", None),
    ("- 42", "whitespace after sign", "item", None),
    ("123456789012345", "long integer", "item", "123456789012345"),
    ("123456789012345, 1", "long integer followed by comma", "list", "123456789012345"),
    ("-123456789012345", "long negative integer", "item", "-123456789012345"),
    ("1234567890123456", "too long integer", "item", None),
    ("1234567890123456, 1", "too long integer followed by comma", "list", None),
    ("-1234567890123456", "negative too long integer", "item", None),
    ("0000000000000001", "too long integer with leading zeros", "item", None),
    ("-0000000000000001", "negative too long integer with leading zeros", "item", None),
    ("0777777777777775, 1", "too long integer with leading zeros followed by comma", "list", None),
    ("000000000000001", "15 digit integer with leading zeros", "item", "1"),
    ("-000000000000001", "15 digit negative integer with leading zeros", "item", "-1"),
    ("1.23", "simple decimal", "item", "1.23"),
    ("-1.23", "negative decimal", "item", "-1.23"),
    ("1. 23", "decimal, whitespace after decimal", "item", None),
    ("1 .23", "decimal, whitespace before decimal", "item", None),
    ("- 1.23", "negative decimal, whitespace after sign", "item", None),
    ("123456789012.123, 1.1", "decimal, followed by comma", "list", "123456789012.123"),
    ("123456789012.1", "tricky precision decimal", "item", "123456789012.1"),
    ("1.5.4", "double decimal decimal", "item", None),
    ("1..4", "adjacent double decimal decimal", "item", None),
    ("1.123", "decimal with three fractional digits", "item", "1.123"),
    ("-1.123", "negative decimal with three fractional digits", "item", "-1.123"),
    ("1.", "decimal with zero fractional digits", "item", None),
    ("1.1234", "decimal with four fractional digits", "item", None),
    ("-1.1234", "negative decimal with four fractional digits", "item", None),
    ("1234567890123.0", "decimal with thirteen integer digits", "item", None),
    ("-1234567890123.0", "negative decimal with thirteen integer digits", "item", None),
    ("1234567890123.", "decimal with thirteen integer digits and no fractional digits", "item",
     None),
    ("-1234567890123.", "negative decimal with thirteen integer digits and no fractional digits",
     "item", None),
    ("1.20", "decimal with 1 significant digit and 1 insignificant digit", "item", "1.2"),
    ("1.200", "decimal with 1 significant digit and 2 insignificant digits", "item", "1.2"),
    ("1.230", "decimal with 2 significant digits and 1 insignificant digit", "item", "1.23"),
]  # fmt: skip
# The working group's serialisation-tests/number.json at the same commit, its decimals: the value
# as the file writes it, the test's name, and the text it states, or None where it must fail. Its
# two integers, past RFC 9651's range of an Integer, are no decimal and are not carried.
WORKING_GROUP_WRITES = [
    ("1000000000000.1", "too big positive decimal - serialize", None),
    ("-1000000000000.1", "too big negative decimal - serialize", None),
    ("999999999999.9996", "decimal rounds up to too many integer digits - serialize", None),
    ("999999999999.999", "decimal with 12 integer digits and no rounding - serialize",
     "999999999999.999"),
    ("0.0015", "round positive odd decimal - serialize", "0.002"),
    ("0.0025", "round positive even decimal - serialize", "0.002"),
    ("-0.0015", "round negative odd decimal - serialize", "-0.002"),
    ("-0.0025", "round negative even decimal - serialize", "-0.002"),
    ("9.9995", "decimal round up to integer part - serialize", "10.0"),
    ("0.5015", "round tie to even, below the midpoint as a float - serialize", "0.502"),
    ("-0.5015", "round negative tie to even, below the midpoint as a float - serialize", "-0.502"),
    ("0.5035", "round tie to even, second below-midpoint witness - serialize", "0.504"),
    ("2.0005", "round tie to even, above the midpoint as a float - serialize", "2.0"),
    ("-0.0001", "negative decimal rounds to zero - serialize", "0.0"),
    ("-0.0005", "negative midpoint decimal rounds tie to even zero - serialize", "0.0"),
]  # fmt: skip


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def value_of(text: str) -> tuple[int, int]:
    """The unscaled integer and the exponent of a decimal as written."""
    unscaled, scale = decimal_value(text)
    return unscaled, -scale


def held_to_working_group(name: str, kind: str, verdict, number: dict, scan: dict) -> None:
    """Stops the writer where a case made from one of the working group's tests answers otherwise
    than the file's verdict: an item expected read whole, by ``number``, to that value; a list's
    first member scanned, and read to it; a test that must fail refused, by ``number`` of an item
    and by ``scan`` of a list."""
    if verdict is None:
        fine = "refused" in (number if kind == "item" else scan)
    elif kind == "item":
        form = number.get("accepted", {})
        fine = "accepted" in scan and scan["accepted"]["end"] == len(lc.as_text(number["input"]))
        fine = fine and form_value(form) == Decimal(verdict)
    else:
        fine = "accepted" in scan
        if fine:
            end = scan["accepted"]["end"]
            text = lc.as_text(scan["input"])[:end]
            fine = form_value(number_form(grammar(RFC_GRAMMAR), text)) == Decimal(verdict)
    if not fine:
        raise SystemExit(f"the working group's {name!r} is {verdict}: {number}, {scan}")


def form_value(form: dict) -> Decimal | None:
    if form.get("kind") == "integer":
        return Decimal(form["value"])
    if form.get("kind") == "float":
        return Decimal(form["unscaled"]).scaleb(-form["scale"])
    return None


def rfc_9651(w: Writer) -> None:
    name = RFC_9651_FAMILY
    cases = w.family(
        name,
        "RFC 9651's grammar of an Integer and a Decimal, allow_leading_zeros, refuse_exponent and"
        " the bounds 15, 12 and 3, over the working group's number.json and the table of"
        " ltr8-io/ltr8-number#72, and the writer of RFC 9651's setting over the working group's"
        " decimals of serialisation-tests/number.json and the issue's table of writes.",
    )
    for i, (text, scanned, parsed) in enumerate(ISSUE_72_TABLE, 1):
        for fmt, stated in (("scan", scanned), ("number", parsed)):
            case = w.case(cases, name, f"issue.{i}", fmt, text, RFC_GRAMMAR)
            held_to_count(fmt, text, RFC_GRAMMAR, case)
            refused = case.get("refused")
            got = (
                (refused["reason"], refused["index"])
                if refused
                else ("end", case["accepted"]["end"])
                if fmt == "scan"
                else None
            )
            if got != stated:
                raise SystemExit(f"#72's table, {fmt} {text!r}: {got}, not {stated}")
    for text, test, kind, verdict in WORKING_GROUP_NUMBERS:
        group = f"number-json.{slug(test)}"
        number = w.case(cases, name, group, "number", text, RFC_GRAMMAR)
        scan = w.case(cases, name, group, "scan", text, RFC_GRAMMAR)
        held_to_count("number", text, RFC_GRAMMAR, number)
        held_to_count("scan", text, RFC_GRAMMAR, scan)
        held_to_working_group(test, kind, verdict, number, scan)
        if verdict is not None and kind == "item":
            fmt = "decimal" if "." in verdict else "int64"
            typed = w.case(cases, name, group, fmt, text, RFC_GRAMMAR)
            held_to_count(fmt, text, RFC_GRAMMAR, typed)
            got = typed["accepted"]
            value = (
                Decimal(got)
                if fmt == "int64"
                else Decimal(got["unscaled"]).scaleb(int(got["exponent"]))
            )
            if value != Decimal(verdict):
                raise SystemExit(f"the working group's {test!r}: read as {value}, not {verdict}")
    for i, (unscaled, exponent, options, text) in enumerate(ISSUE_72_WRITES, 1):
        case = value_case(w, cases, name, f"issue-writes.{i}", unscaled, exponent, options)
        if case.get("written") != text:
            raise SystemExit(f"#72's table of writes, {unscaled}e{exponent}: {case}")
    for value, test, verdict in WORKING_GROUP_WRITES:
        unscaled, exponent = value_of(value)
        case = value_case(w, cases, name, f"serialisation.{slug(test)}", unscaled, exponent,
                          RFC_WRITER)  # fmt: skip
        if case.get("written") != verdict:
            raise SystemExit(f"the working group's {test!r} is {verdict}: {case}")


# The writer's values: ties and their neighbours, of either sign and each parity, to 0, 1 and 3
# places; zeros; values a minimum of places pads; the digits before the point at their bound and
# past it; many places; trailing zeros; and large values.
def tie_values(places: int) -> list[tuple[int, int]]:
    """Values at a tie of ``places`` places, just below it and just above it, of an even and an
    odd last digit kept, and of either sign: each as an unscaled integer and an exponent. The
    digits kept are 12 or 13, at ``places`` places."""
    out = []
    for kept in (12, 13):
        for digits, extra in ((kept * 10 + 5, 1), (kept * 100 + 49, 2), (kept * 100 + 51, 2)):
            for sign in (1, -1):
                out.append((sign * digits, -(places + extra)))
    return out


WRITER_SETTINGS = [
    ("rfc", RFC_WRITER),
    ("rfc-away", {**RFC_WRITER, ROUNDING: "half_away_from_zero"}),
]
ZERO_VALUES = [(0, 0), (0, -1), (0, -5), (0, 3), (-4, -4), (-5, -4), (-6, -4), (4, -4), (5, -4),
               (6, -4), (-1, -10), (-49, -2), (-5, -1)]  # fmt: skip
PAD_VALUES = [(1, 0), (15, -1), (12345, -4), (0, 0), (100, -2), (1, -1), (1, 3)]
WHOLE_VALUES = [(999999999999999, -3), (9999999999999994, -4), (9999999999999995, -4),
                (9999999999999996, -4), (999999999999, 0), (1000000000000, 0),
                (-999999999999999, -3), (-9999999999999996, -4), (10000000000001, -1),
                (1, 12), (1, 11), (1, 6144), (-1, 6144), (1, 13), (1, -6176),
                (123456789, -6000)]  # fmt: skip
PLACES_VALUES = [(1, -100), (123456789, -60), (-1, -300), (10**40 + 1, -40), (7, -1030)]
TRAILING_VALUES = [(150, -2), (1500, -3), (1000, -3), (100, 0), (10, 1), (-2500, -3), (120, -1)]
LARGE_VALUES = [(1, 3), (12345, 20), (-12345, 20), (1, 300), (-99, 200)]
WRITER_REFUSED_OPTIONS = [
    {MOST_PLACES: -1}, {MOST_PLACES: 1025}, {LEAST_PLACES: -1}, {LEAST_PLACES: 1025},
    {MOST_PLACES: 1, LEAST_PLACES: 2}, {MOST_PLACES: 0, LEAST_PLACES: 1}, {MOST_WHOLE: 0},
    {MOST_WHOLE: -1}, {MOST_WHOLE: 1025}, {**RFC_WRITER, LEAST_PLACES: 4},
]  # fmt: skip


# The largest scale the case format's value states, the negated least exponent: -(2^31 - 1), the
# least exponent of the Java's BigDecimal, whose scale is an int. Every other host holds more.
LARGEST_SCALE = 2**31 - 1
VAST_SCALES = [10**4, 10**6, 10**9, LARGEST_SCALE]
# Far below half a unit of the last place kept, at each vast scale: a digit, many digits, zero.
BELOW_VALUES = [1, -1, 0, 4, -4, 123456789, -987654321, int("9" * 300), -int("9" * 300)]
# The positive exponents, to 2^31, the greatest the value states, the Java's least scale negated.
# 2^31 is past an int32, and marks the capability exponent_past_int32; 2^31 - 1 is the greatest
# exponent every port's public surface builds, and marks none.
POSITIVE_SCALES = [13, 10**4, 10**9, 2**31, 2**31 - 1]
# The places beside RFC 9651's three that a tie, a near tie and a boundary are asked at.
PLACE_SETTINGS = [
    (f"places-{places}{suffix}", {MOST_PLACES: places, ROUNDING: mode})
    for places in (0, UPPER)
    for suffix, mode in (("", "half_even"), ("-away", "half_away_from_zero"))
]
# Trailing zeros of a vast precision: 1 and 1.5 written with 3,000 zeros, and 10^2000.
TRAILING_VAST = [(10**3000, -3000), (15 * 10**3000, -3001), (10**3000, -1000),
                 (10**3000, -3003), (10**3000, -3004), (-(10**3000), -3004)]  # fmt: skip
ZERO_POSITIVE_OPTIONS = [{MOST_WHOLE: 1}, {MOST_WHOLE: 1, MOST_PLACES: 3, LEAST_PLACES: 2},
                         {MOST_WHOLE: 1, MOST_PLACES: 0}, {}, RFC_WRITER,
                         {MOST_PLACES: 3, LEAST_PLACES: 3}]  # fmt: skip


def tie_values_vast(places: int = 3) -> list[tuple[int, int]]:
    """Exact ties of a number of places, three unless given, at a precision of 2,001 and 3,001
    digits: the digits kept are 0, 1, 2 or 12, of each parity, and then a 5 and zeros alone; of
    either sign."""
    out = []
    for zeros in (2000, 3000):
        for kept in ("", "1", "2", "12"):
            digits = int(kept + "5" + "0" * zeros)
            for sign in (1, -1):
                out.append((sign * digits, -(zeros + 1 + places)))
    return out


def near_tie_values(places: int = 3) -> list[tuple[int, int]]:
    """One unit of the last digit above and below a tie, 2,001 digits down, of either sign."""
    out = []
    for kept in ("", "1"):
        for tail in ("5" + "0" * 1999 + "1", "4" + "9" * 2000):
            for sign in (1, -1):
                out.append((sign * int(kept + tail), -(len(tail) + places)))
    return out


def boundary_values(places: int = 3) -> list[tuple[int, int]]:
    """Values whose scale less the places, three unless given, is their precision and one either
    side, so that the rounding looks at the first digit, a digit beyond it, or none: short and of
    2,001 digits."""
    out = []
    for digits in ("5", "4", "6", "49", "51", "5" + "0" * 2000, "4" + "9" * 2000, "9" * 2001):
        for delta in (-1, 0, 1):
            for sign in (1, -1):
                out.append((sign * int(digits), -(len(digits) + places + delta)))
    return out


def choice_decimal_text(w: Writer) -> None:
    name = WRITER_FAMILY
    cases = w.family(
        name,
        "An exact decimal written as plain text to a number of places: each rounding at a tie and"
        " beside it, of either sign and each parity, to 0, 1 and 3 places; zeros, signed and"
        " rounded to; min_fraction_digits 0, 1 and 3; max_integer_digits at its figure, one past"
        " it after rounding and far past it; many places and large values under no option;"
        " trailing zeros dropped; options given at their defaults; the options that make no"
        " writer; and values of a vast scale, to the largest the value states, far below half a"
        " unit; at a tie, one digit either side of it far down, and where the places dropped equal"
        " the precision, at 0, 3 and 1,024 places; of a vast positive exponent;"
        " trailing zeros of a vast precision; and a zero of a positive exponent.",
    )

    def add(group: str, unscaled: int, exponent: int, options: dict) -> None:
        value_case(w, cases, name, group, unscaled, exponent, options)

    for places in (0, 1, 3):
        for mode in ROUNDINGS:
            options = {MOST_PLACES: places, ROUNDING: mode}
            for unscaled, exponent in tie_values(places):
                add(f"ties.{mode.replace('_', '-')}.{places}", unscaled, exponent, options)
    for setting, options in WRITER_SETTINGS:
        for unscaled, exponent in ZERO_VALUES:
            add(f"zeros.{setting}", unscaled, exponent, options)
    for least in (0, 1, 3):
        for options in ({LEAST_PLACES: least}, {MOST_PLACES: 3, LEAST_PLACES: least}):
            group = f"least.{least}" + (".most-3" if MOST_PLACES in options else "")
            for unscaled, exponent in PAD_VALUES:
                add(group, unscaled, exponent, options)
    for setting, options in WRITER_SETTINGS:
        for unscaled, exponent in WHOLE_VALUES:
            add(f"whole.{setting}", unscaled, exponent, options)
    for unscaled, exponent in [(1, 1023), (1, 1024), (-1, 1023), (-1, 1024)]:
        add("whole.upper", unscaled, exponent, {MOST_WHOLE: UPPER})
    for unscaled, exponent in [(1, 0), (12, 0), (123, -1), (9, 0), (95, -1), (-95, -1)]:
        add("whole.one", unscaled, exponent, {MOST_WHOLE: 1, MOST_PLACES: 0})
    for unscaled, exponent in PLACES_VALUES:
        add("places", unscaled, exponent, {})
    add("places", 7, -1030, {MOST_PLACES: UPPER})
    add("places", 7, -1024, {MOST_PLACES: UPPER, LEAST_PLACES: UPPER})
    add("places", 7, -1, {LEAST_PLACES: UPPER})
    for unscaled, exponent in TRAILING_VALUES:
        add("trailing", unscaled, exponent, {})
        add("trailing", unscaled, exponent, RFC_WRITER)
    for unscaled, exponent in LARGE_VALUES:
        add("large", unscaled, exponent, {})
    # Options given at their defaults, which answer as unset.
    for unscaled, exponent in [(25, -4), (15, -4), (150, -2), (1, 3)]:
        add("defaults", unscaled, exponent, {MOST_PLACES: 3, ROUNDING: "half_even"})
        add("defaults", unscaled, exponent, {LEAST_PLACES: 0})
        add("defaults", unscaled, exponent, {ROUNDING: "half_away_from_zero"})
    for options in WRITER_REFUSED_OPTIONS:
        no_writer(w, cases, name, "options", options)
    # A vast scale, to the largest the case format's value states. These cases are large on
    # purpose: a writer that computes a power of ten of the scale does not finish them.
    for setting, options in WRITER_SETTINGS:
        for exponent in VAST_SCALES:
            for unscaled in BELOW_VALUES:
                add(f"vast-below.{setting}", unscaled, -exponent, options)
    for options in ({MOST_PLACES: 0}, {MOST_PLACES: UPPER, LEAST_PLACES: 2}):
        for exponent in VAST_SCALES:
            for unscaled in (1, -1):
                add("vast-below.places", unscaled, -exponent, options)
    for setting, options in WRITER_SETTINGS:
        for unscaled, exponent in tie_values_vast():
            add(f"vast-tie.{setting}", unscaled, exponent, options)
        for unscaled, exponent in near_tie_values():
            add(f"vast-near.{setting}", unscaled, exponent, options)
        for unscaled, exponent in boundary_values():
            add(f"vast-boundary.{setting}", unscaled, exponent, options)
        for exponent in POSITIVE_SCALES:
            for unscaled in (1, -1, 999, 0):
                add(f"vast-positive.{setting}", unscaled, exponent, options)
    for unscaled, exponent in TRAILING_VAST:
        for options in ({}, RFC_WRITER, {MOST_PLACES: UPPER, LEAST_PLACES: 3}, {MOST_PLACES: 3}):
            add("vast-trailing", unscaled, exponent, options)
    for options in ZERO_POSITIVE_OPTIONS:
        for exponent in (1, 5, 1000, 10**9, 2**31):
            add("zero-positive", 0, exponent, options)
    for options in ZERO_POSITIVE_OPTIONS:
        add("zero-positive", 0, 2**31 - 1, options)
    for setting, options in PLACE_SETTINGS:
        places = options[MOST_PLACES]
        for unscaled, exponent in tie_values_vast(places):
            add(f"vast-tie.{setting}", unscaled, exponent, options)
        for unscaled, exponent in near_tie_values(places):
            add(f"vast-near.{setting}", unscaled, exponent, options)
        for unscaled, exponent in boundary_values(places):
            add(f"vast-boundary.{setting}", unscaled, exponent, options)


# Anchors of #72, written by hand: the issue's two tables, and a text for each other ruled point
# that would move were it read otherwise.
BOUND_ANCHORS = [
    # (text, options, the scan's answer, the number's answer)
    *((text, RFC_GRAMMAR, scanned, parsed) for text, scanned, parsed in ISSUE_72_TABLE),
    ("1234", {INTEGER_DIGITS: 3}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("123", {INTEGER_DIGITS: 3}, ("end", 3), None),
    ("0012", {**LZ, INTEGER_DIGITS: 3}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("1.250", {FRACTION_DIGITS: 2}, ("CHARACTER", 4), ("CHARACTER", 4)),
    ("1_234", {**SEP, INTEGER_DIGITS: 3}, ("CHARACTER", 4), ("CHARACTER", 4)),
    ("1_23", {**SEP, INTEGER_DIGITS: 3}, ("end", 4), None),
    ("123_4", {**SEP, INTEGER_DIGITS: 3}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("-123", {INTEGER_DIGITS: 3}, ("end", 4), None),
    ("0x1234", {**RADIX, INTEGER_DIGITS: 3}, ("end", 6), None),
    ("1e12345", {DECIMAL_DIGITS: 1}, ("end", 7), None),
    ("123e5", {DECIMAL_DIGITS: 2}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("123e5", {**NE, DECIMAL_DIGITS: 2}, ("end", 3), ("CHARACTER", 3)),
    ("123.5", {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("123", {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}, ("end", 3), None),
    ("1234.5", {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("123.5", {DECIMAL_DIGITS: 2}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("1234", {DECIMAL_DIGITS: 2}, ("end", 4), None),
    (".5555", {"allow_leading_point": True, INTEGER_DIGITS: 1, FRACTION_DIGITS: 3},
     ("CHARACTER", 4), ("CHARACTER", 4)),
    ("1234,", {INTEGER_DIGITS: 3}, ("CHARACTER", 3), ("CHARACTER", 3)),
    ("123,", {INTEGER_DIGITS: 3}, ("end", 3), ("CHARACTER", 3)),
    ("1234", {}, ("end", 4), None),
]  # fmt: skip
UNHELD_ANCHORS = [
    ("rational", "1234/5678", {INTEGER_DIGITS: 1}),
    ("complex", "1234.5678i", {INTEGER_DIGITS: 1, FRACTION_DIGITS: 1}),
    ("hex-float", "0x1234.5678p1", {INTEGER_DIGITS: 1, FRACTION_DIGITS: 1}),
]


# The assessor's table of ltr8-io/ltr8-number#72's writer at a vast scale, under RFC 9651's setting,
# and a zero of a positive exponent, written by hand: the value, and the text under half_even and
# half_away_from_zero, None where it is refused.
VAST_ANCHORS = [
    (1, -(10**9), RFC_WRITER, "0.0", "0.0"),
    (-1, -(10**9), RFC_WRITER, "0.0", "0.0"),
    (0, -(10**9), RFC_WRITER, "0.0", "0.0"),
    (int("5" + "0" * 2000), -2004, RFC_WRITER, "0.0", "0.001"),
    (-int("5" + "0" * 2000), -2004, RFC_WRITER, "0.0", "-0.001"),
    (int("5" + "0" * 1999 + "1"), -2004, RFC_WRITER, "0.001", "0.001"),
    (int("4" + "9" * 2000), -2004, RFC_WRITER, "0.0", "0.0"),
    (1, 10**9, RFC_WRITER, None, None),
    (10**3000, -3000, {}, "1", "1"),
    (0, 5, {MOST_WHOLE: 1}, "0", "0"),
    (1, -LARGEST_SCALE, RFC_WRITER, "0.0", "0.0"),
    (0, 2**31, {MOST_WHOLE: 1, MOST_PLACES: 3, LEAST_PLACES: 2}, "0.00", "0.00"),
]


def anchors_72() -> None:
    """Stops the writer unless each anchor of #72 is what the hub states; run before any family is
    made."""
    for text, options, scanned, parsed in BOUND_ANCHORS:
        g = grammar(options)
        got = scan_of(g, text)
        got = ("end", got["accepted"]["end"]) if "accepted" in got else (
            got["refused"]["reason"], got["refused"]["index"])  # fmt: skip
        refused = g.judge("number", text)
        number = refused and (refused["reason"], refused["index"])
        if (got, number) != (scanned, parsed):
            raise SystemExit(f"the anchor {text!r} under {options}: {got}, {number}")
    for fmt, text, options in UNHELD_ANCHORS:
        if grammar(options).judge(fmt, text) is not None:
            raise SystemExit(f"the anchor {fmt} {text!r} under {options}: a bound holds it")
    for unscaled, exponent, options, text in ISSUE_72_WRITES:
        got = write_text(unscaled, exponent, options)
        if got != text:
            raise SystemExit(f"the anchor {unscaled}e{exponent} under {options}: {got}")
    for unscaled, exponent, options, even, away in VAST_ANCHORS:
        for mode, text in (("half_even", even), ("half_away_from_zero", away)):
            given = {**options, ROUNDING: mode}
            for derive in (write_text, write_by_decimal):
                if derive(unscaled, exponent, given) != text:
                    raise SystemExit(f"the anchor {unscaled % 1000}e{exponent} under {given}")
    for value, test, verdict in WORKING_GROUP_WRITES:
        if write_text(*value_of(value), RFC_WRITER) != verdict:
            raise SystemExit(f"the anchor of the working group's {test!r}")


# What the families of #72 must hold, so that a class dropped from them stops the writer.

SWITCH_NAMES = {
    (False, False, False): "json",
    (True, False, False): "zeros",
    (False, True, False): "no-exponent",
    (True, True, False): "both",
    (False, False, True): "all-on",
    (True, True, True): "all-on-both",
}
BOUND_KEYS = [
    (INTEGER_DIGITS,), (DECIMAL_DIGITS,), (FRACTION_DIGITS,), (INTEGER_DIGITS, DECIMAL_DIGITS),
    (INTEGER_DIGITS, FRACTION_DIGITS), (DECIMAL_DIGITS, FRACTION_DIGITS), DIGIT_BOUNDS,
]  # fmt: skip


def relation(count: int, most: int) -> str:
    return ("within" if count < most else "at" if count == most else
            "past" if count == most + 1 else "far")  # fmt: skip


def separator_run_classes(fmt: str, text: str, options: dict, verdict: str) -> set[tuple]:
    """Each run of a text that holds a separator against the bound on it: at or past it."""
    whole, before, after = bounds_of(options)
    m = NUMERAL.match(text)
    _sign, integer, point, fraction, letter = m.groups()
    decimal_form = bool(point or letter)
    runs = [("decimal" if decimal_form else "integer", integer, before if decimal_form else whole)]
    if point:
        runs.append(("fraction", fraction, after))
    found = {("separator-run-text", fmt, tuple(sorted(options)), text)}
    for part, run, most in runs:
        if most is not None and "_" in run:
            found.add(
                ("separator-run", fmt, part, relation(len(run.replace("_", "")), most), verdict)
            )
    return found


def bound_classes(family: lc.Family) -> set[tuple]:
    """The classes of the family of the bounds: each set of bounds and each setting of the switches
    in number and scan; each bound at, within, one past and far past its figure; what is counted
    and what is not; where a scan is parted; the typed reads, the order, the length and the
    options."""
    found: set[tuple] = set()
    for case in family.cases:
        options, fmt = case.get("options", {}), case["format"]
        verdict = ("accepted" if "accepted" in case else
                   case["refused"].get("reason") or case["refused"].get("constraint")
                   or "options")  # fmt: skip
        group = case["id"].split(".")[1]
        if "input" not in case:
            given = [b for b in DIGIT_BOUNDS if b in options]
            if group == "options" and case["id"].split(".")[2] == "zero":
                found.add(("zero", fmt, given[0]))
            else:
                found.add(("bad", fmt, tuple(sorted(options.items()))))
            continue
        text = lc.as_text(case["input"])
        keys = tuple(b for b in DIGIT_BOUNDS if b in options)
        five = all(options.get(s) for s in SWITCHES)
        switches = SWITCH_NAMES.get(
            (bool(options.get(LEADING_ZEROS)), bool(options.get(NO_EXPONENT)), five)
        )
        found.add(("verdict", fmt, group, verdict))
        if group == "separator-run":
            found |= separator_run_classes(fmt, text, options, verdict)
        if fmt not in ("number", "scan") or group not in ("number", "scan"):
            if group in ("unheld",) or fmt in TYPED:
                found.add(("read", group, fmt, verdict))
            continue
        found.add(("set", fmt, keys))
        found.add(("switches", fmt, switches))
        body = text.lstrip("+-")[:2]
        if body in ("0x", "0o", "0b", ".i", ".n"):
            if verdict == "accepted" and len(text) > 4:
                found.add(("counted", fmt, "prefix" if body[0] == "0" else "special"))
            continue
        m = NUMERAL.match(text)
        if not m[0]:
            continue
        sign, integer, point, fraction, letter = m.groups()
        whole, before, after = bounds_of(options)
        decimal_form = bool(point or letter)
        digits = len(integer.replace("_", ""))
        if decimal_form and before is not None and integer:
            label = "decimal" if DECIMAL_DIGITS in options else "decimal-by-integer"
            found.add(("relation", fmt, label, relation(digits, before), verdict))
        elif not decimal_form and whole is not None and integer:
            found.add(("relation", fmt, "integer", relation(digits, whole), verdict))
        if point and after is not None and fraction:
            places = len(fraction.replace("_", ""))
            found.add(("relation", fmt, "fraction", relation(places, after), verdict))
        if integer.startswith("0") and digits > 1 and verdict == "CHARACTER":
            found.add(("counted", fmt, "leading-zeros"))
        if fraction and fraction.endswith("0") and verdict == "CHARACTER" and after:
            found.add(("counted", fmt, "trailing-zeros"))
        if "_" in integer and whole and digits <= whole < len(integer) and verdict == "accepted":
            found.add(("counted", fmt, "separators"))
        if sign and whole and digits == whole and verdict == "accepted":
            found.add(("counted", fmt, "sign"))
        if letter and verdict == "accepted" and len(text) - text.lower().index("e") > 3:
            found.add(("counted", fmt, "exponent-digits"))
        if not integer and point and verdict == "accepted":
            found.add(("counted", fmt, "leading-point"))
        refused = case.get("refused", {})
        if fmt == "scan" and refused.get("reason") == "CHARACTER":
            free = scan_of(unbounded(grammar(options)), text)
            if "accepted" in free or free["refused"]["index"] > refused["index"]:
                c = text[refused["index"]]
                kind = ("digit" if c.isdigit() else "separator" if c == "_" else
                        "point" if c == "." else "letter" if c in "eE" else "other")  # fmt: skip
                found.add(("parted", kind))
        if fmt == "scan" and verdict == "accepted" and case["accepted"]["end"] < len(text):
            found.add(("ends-before", text[case["accepted"]["end"]] in ",x."))
    return found


def writer_classes(family: lc.Family) -> set[tuple]:
    """The classes of the writer's family: each tie and its neighbours by rounding, places,
    parity and sign; zeros; padding; the digits before the point against their bound; many places;
    trailing zeros; large values; options at their defaults and options that make no writer."""
    found: set[tuple] = set()
    for case in family.cases:
        options = case.get("options", {})
        group = case["id"].split(".")[1]
        if "value" not in case:
            found.add(("options", tuple(sorted(options))))
            continue
        unscaled, exponent = int(case["value"]["unscaled"]), int(case["value"]["exponent"])
        written = case.get("written")
        found.add(("verdict", group, "written" if written is not None else "refused"))
        if group == "ties":
            most = options[MOST_PLACES]
            unit = 10 ** (-exponent - most)
            q, r = divmod(abs(unscaled), unit)
            where = "at" if 2 * r == unit else "below" if 2 * r < unit else "above"
            found.add(("tie", options[ROUNDING], most, where, q % 2, unscaled < 0))
        if group == "zeros":
            kind = ("zero" if unscaled == 0 else "to-zero" if written in ("0", "0.0") else
                    "negative" if written.startswith("-") else "positive")  # fmt: skip
            found.add(("zero", options.get(ROUNDING), kind, unscaled < 0))
        if group == "least":
            least = options[LEAST_PLACES]
            places = len(written.partition(".")[2])
            unpadded = {k: v for k, v in options.items() if k != LEAST_PLACES}
            natural = len(write_text(unscaled, exponent, unpadded).partition(".")[2])
            found.add(("least", least, MOST_PLACES in options, places > natural))
        if group == "whole":
            most = options[MOST_WHOLE]
            digits = max(len(str(abs(unscaled))) + exponent, 0) if unscaled else 0
            plain = relation(digits, most)
            found.add(("whole", plain, written is None, unscaled < 0))
        if group == "places":
            found.add(("places", MOST_PLACES in options, len(written) > 100))
        if group == "trailing":
            found.add(("trailing", bool(options), written.endswith("0")))
        if group == "large":
            found.add(("large", len(written) > 100, written.startswith("-")))
        if group == "defaults":
            found.add(("defaults", tuple(sorted(options.items()))))
        sign = (unscaled > 0) - (unscaled < 0)
        mode = options.get(ROUNDING)
        if group == "vast-below":
            found.add(("vast-below", -exponent, sign, mode or "places", written))
        if group in ("vast-tie", "vast-near", "vast-boundary"):
            where = place_of(unscaled, exponent, options)
            if options[MOST_PLACES] == 3:
                found.add((group, mode, sign, *where))
            else:
                found.add((group, options[MOST_PLACES], mode, sign, *where))
        if group == "vast-positive":
            found.add(("vast-positive", exponent, sign, mode, written is None))
        if group == "vast-trailing":
            found.add(("vast-trailing", tuple(sorted(options)), exponent, sign))
        if group == "zero-positive":
            found.add(("zero-positive", tuple(sorted(options.items())), exponent, written))
    return found


def place_of(unscaled: int, exponent: int, options: dict) -> tuple:
    """Where a value lies against a tie of its last place kept, by its digits as written: the
    shift less the precision, the tail at, above or below half, and the parity of the digit kept,
    and whether its precision is vast."""
    digits = str(abs(unscaled))
    shift = -exponent - options[MOST_PLACES]
    if shift > len(digits):
        tail, kept = "below", "0"
    else:
        rest, kept = digits[len(digits) - shift :], digits[: len(digits) - shift] or "0"
        half = "5" + "0" * (shift - 1)
        tail = "at" if rest == half else "above" if rest > half else "below"
    return (shift - len(digits), tail, int(kept[-1]) % 2, len(digits) > 1000)


def needed_72() -> dict[str, set[tuple]]:
    """The classes the families of #72 must hold, named here apart from the lists that make the
    cases."""
    bounds: set[tuple] = set()
    for fmt in ("number", "scan"):
        bounds |= {("set", fmt, keys) for keys in BOUND_KEYS}
        bounds |= {("switches", fmt, s) for s in SWITCH_NAMES.values()}
        for label in ("integer", "decimal", "decimal-by-integer", "fraction"):
            bounds |= {("relation", fmt, label, "within", "accepted")}
            bounds |= {("relation", fmt, label, "at", "accepted")}
            bounds |= {("relation", fmt, label, "past", "CHARACTER")}
        bounds |= {("relation", fmt, "integer", "far", "CHARACTER")}
        for what in ("leading-zeros", "trailing-zeros", "separators", "sign", "exponent-digits",
                     "leading-point", "prefix", "special"):  # fmt: skip
            bounds.add(("counted", fmt, what))
    bounds |= {("parted", kind) for kind in ("digit", "separator", "point", "letter")}
    bounds |= {("ends-before", True)}
    for fmt in ("int64", "integer", "binary64", "binary32", "decimal"):
        bounds |= {("read", fmt, fmt, "CHARACTER"), ("read", fmt, fmt, "accepted")}
    bounds |= {("read", fmt, fmt, "accepted") for fmt in HEX_FLOATS}
    bounds |= {("read", "unheld", fmt, "accepted") for fmt in ("rational", "complex", *HEX_FLOATS)}
    bounds |= {
        ("read", "order", fmt, v)
        for fmt, v in [("int64", "CHARACTER"), ("int64", "max_length"), ("integer", "CHARACTER"),
                       ("integer", "max_length"), ("decimal", "CHARACTER"),
                       ("decimal", "exponent"), ("decimal", "min_length"),
                       ("binary64", "CHARACTER"), ("binary64", "refuse_overflow"),
                       ("binary32", "CHARACTER")]
    }  # fmt: skip
    bounds |= {("verdict", "number", "order", v) for v in ("max_length", "min_length")}
    bounds |= {("verdict", f, "length", v) for f in ("number", "scan") for v in ("accepted",)}
    bounds |= {("verdict", "number", "length", "max_length"), ("verdict", "scan", "length",
                                                                "CHARACTER")}  # fmt: skip
    bounds |= {("zero", fmt, b) for fmt in GRAMMAR_FORMATS for b in DIGIT_BOUNDS}
    for options in (
        {INTEGER_DIGITS: -1}, {INTEGER_DIGITS: 1025}, {DECIMAL_DIGITS: -1}, {DECIMAL_DIGITS: 1025},
        {FRACTION_DIGITS: -1}, {FRACTION_DIGITS: 1025}, {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 4},
    ):  # fmt: skip
        bounds |= {("bad", fmt, tuple(sorted(options.items()))) for fmt in ("number", "scan")}
    writer: set[tuple] = set()
    writer |= {
        ("tie", mode, places, where, parity, negative)
        for mode in ROUNDINGS
        for places in (0, 1, 3)
        for where in ("at", "below", "above")
        for parity in (0, 1)
        for negative in (False, True)
    }
    writer |= {
        ("zero", mode, kind, negative)
        for mode in ROUNDINGS
        for kind, negative in [("zero", False), ("to-zero", True), ("to-zero", False),
                               ("negative", True), ("positive", False)]
    }  # fmt: skip
    writer |= {("least", n, most, True) for n in (1, 3) for most in (False, True)}
    writer |= {("least", n, most, False) for n in (0, 1) for most in (False, True)}
    writer |= {("whole", rel, refused, False) for rel, refused in
               [("within", False), ("at", False), ("past", True), ("far", True)]}  # fmt: skip
    writer |= {("whole", "at", True, False), ("whole", "at", True, True)}  # past after rounding
    writer |= {("places", False, True), ("places", True, False), ("places", True, True)}
    writer |= {("trailing", False, False), ("trailing", True, False), ("trailing", False, True)}
    writer |= {("large", True, False), ("large", False, True)}
    writer |= {("defaults", tuple(sorted({MOST_PLACES: 3, ROUNDING: "half_even"}.items()))),
               ("defaults", ((LEAST_PLACES, 0),))}  # fmt: skip
    writer |= {
        ("options", tuple(sorted(o)))
        for o in ({MOST_PLACES: 0}, {LEAST_PLACES: 0}, {MOST_WHOLE: 0},
                  {MOST_PLACES: 0, LEAST_PLACES: 0})
    }  # fmt: skip
    writer |= needed_vast()
    separated = {
        (
            "allow_separators",
            DECIMAL_DIGITS,
            FRACTION_DIGITS,
        ): "1_2.3_4 1_2.3_4_5 1_2_3.4 12.3_4 1_2.34 1_2e5 1_2_3e5 1_2 1_2.3_4_",
        ("allow_separators", INTEGER_DIGITS): "1_2_3 1_2_3_4 12_3 1_23_4 1_2_3.4 1_2_3_4.5",
        (
            "allow_separators",
            INTEGER_DIGITS,
            DECIMAL_DIGITS,
            FRACTION_DIGITS,
        ): "1_2_3 1_2_3_4 1_2.3_4 1_2_3.4 1_2.3_4_5 0.1_2 0.1_2_3",
        ("allow_separators", LEADING_ZEROS, INTEGER_DIGITS): "0_0_1 0_0_0_1 0_01",
    }
    bounds |= {
        ("separator-run-text", fmt, tuple(sorted(keys)), text)
        for keys, texts in separated.items()
        for text in texts.split()
        for fmt in ("number", "scan")
    }
    bounds |= {
        ("separator-run", fmt, part, rel, verdict)
        for fmt in ("number", "scan")
        for part in ("integer", "decimal", "fraction")
        for rel, verdict in (("at", "accepted"), ("past", "CHARACTER"))
    }
    return {BOUNDS_FAMILY: bounds, WRITER_FAMILY: writer}


def needed_vast() -> set[tuple]:
    """The classes of the writer at a vast scale and of a zero of a positive exponent, named
    apart from the lists that make them."""
    out: set[tuple] = set()
    for scale in (10**4, 10**6, 10**9, 2**31 - 1):
        for mode in ROUNDINGS:
            out |= {("vast-below", scale, 1, mode, "0.0"), ("vast-below", scale, -1, mode, "0.0"),
                    ("vast-below", scale, 0, mode, "0.0")}  # fmt: skip
        out |= {("vast-below", scale, 1, "places", "0"), ("vast-below", scale, -1, "places", "0"),
                ("vast-below", scale, 1, "places", "0.00")}  # fmt: skip
    # Where each lies, by the shift less the precision, the tail against half and the parity of
    # the digit kept, short and vast.
    places = {
        True: [(-1, "below", 1), (-1, "above", 0), (-1, "above", 1), (0, "at", 0),
               (0, "below", 0), (0, "above", 0), (1, "below", 0)],
        False: [(-1, "above", 0), (-1, "below", 1), (0, "at", 0), (0, "above", 0),
                (0, "below", 0), (1, "below", 0)],
    }  # fmt: skip
    for mode in ROUNDINGS:
        for sign in (1, -1):
            out.add(("vast-tie", mode, sign, 0, "at", 0, True))
            out.add(("vast-tie", mode, sign, -1, "at", 1, True))
            out.add(("vast-tie", mode, sign, -2, "at", 0, True))
            for tail in ("above", "below"):
                out.add(("vast-near", mode, sign, 0, tail, 0, True))
                out.add(("vast-near", mode, sign, -1, tail, 1, True))
            for most in (3, 0, 1024):
                given = (mode, sign) if most == 3 else (most, mode, sign)
                out.add(("vast-tie", *given, 0, "at", 0, True))
                out.add(("vast-tie", *given, -1, "at", 1, True))
                for tail in ("above", "below"):
                    out.add(("vast-near", *given, 0, tail, 0, True))
                for vast, where in places.items():
                    for delta, tail, parity in where:
                        out.add(("vast-boundary", *given, delta, tail, parity, vast))
            for exponent in (10**9, 2**31, 2**31 - 1):
                out.add(("vast-positive", exponent, sign, mode, True))
                out.add(("vast-positive", exponent, 0, mode, False))
    for options in ((), (MOST_PLACES, LEAST_PLACES), (MOST_PLACES,)):
        out.add(("vast-trailing", options, -3000, 1))
    out.add(("vast-trailing", (), -1000, 1))
    out.add(("vast-trailing", (), -3004, -1))
    for options, written in [({MOST_WHOLE: 1}, "0"),
                             ({MOST_WHOLE: 1, MOST_PLACES: 3, LEAST_PLACES: 2}, "0.00"),
                             ({MOST_WHOLE: 1, MOST_PLACES: 0}, "0"), ({}, "0")]:  # fmt: skip
        for exponent in (5, 10**9, 2**31, 2**31 - 1):
            out.add(("zero-positive", tuple(sorted(options.items())), exponent, written))
    return out


def complete_72(families: list[lc.Family]) -> None:
    """Stops the writer where a family of #72 is missing, or a class it must hold, or where the
    working group's tests or the issue's tables are not all carried."""
    by_name = {f.name: f for f in families}
    for name in (BOUNDS_FAMILY, RFC_9651_FAMILY, WRITER_FAMILY):
        if name not in by_name:
            raise SystemExit(f"the family {name} is missing")
    have = {
        BOUNDS_FAMILY: bound_classes(by_name[BOUNDS_FAMILY]),
        WRITER_FAMILY: writer_classes(by_name[WRITER_FAMILY]),
    }
    for name, wanted in needed_72().items():
        missing = wanted - have[name]
        if missing:
            raise SystemExit(
                f"{name}: {len(missing)} classes missing, {sorted(missing, key=str)[:5]}"
            )
    groups = {case["id"].rsplit(".", 1)[0] for case in by_name[RFC_9651_FAMILY].cases}
    for prefix, count in (("number-json", 44), ("serialisation", 15), ("issue", 15),
                          ("issue-writes", 18)):  # fmt: skip
        found = sum(g.split(".")[1] == prefix for g in groups)
        if found != count:
            raise SystemExit(f"{RFC_9651_FAMILY}: {found} groups of {prefix}, not {count}")


# The size of an integer, and the read to an unsigned integer of 64 bits, of ltr8-io/ltr8-number#84.


def size_of(bits: int, signed: bool) -> dict:
    """The options of a size alone."""
    return {SIZE: {"bits": bits, "signed": signed}}


U1, S1, U8, S8 = size_of(1, False), size_of(1, True), size_of(8, False), size_of(8, True)
S32, U64, S64 = size_of(32, True), size_of(64, False), size_of(64, True)
U3401, S3401 = size_of(SIZE_CEILING, False), size_of(SIZE_CEILING, True)
# The sizes whose ends and the integers one past them each integer read is asked, signed and not.
EDGE_BITS = (1, 8, 16, 32, 63, 64, 65, 128, 256, SIZE_CEILING)


def hexed(value: int) -> str:
    """An integer as a based integer of radix 16, its sign before the prefix."""
    return ("-" if value < 0 else "") + "0x" + format(abs(value), "x")


def size_edges(bits: int, signed: bool) -> list[int]:
    """One below the least integer of a size, the least, the greatest, and one above it."""
    lo, hi = size_range(size_of(bits, signed))
    return [lo - 1, lo, hi, hi + 1]


# Texts read to uint64 with no size: each end of its range and one past it, those of int64 beside
# them, integral decimals, exponents far past it, based integers of each radix, and the refusals.
UINT64_TEXTS = ["0", "-0", "1", "-1", "42", "9223372036854775807", "9223372036854775808",
                "18446744073709551615", "18446744073709551616", "-9223372036854775808",
                "1" + "0" * 30, "1.0", "1.5", "-.5", "1e3", "100e-2", "1e19", "1e20",
                "1.8446744073709551615e19", "1.8446744073709551616e19", "-1e0", "-0.0",
                "18446744073709551615.0", "1e2147483648", "-1e2147483648", "0xffff_ffff_ffff_ffff",
                "0x1_0000_0000_0000_0000", "-0x1", "-0x0", "0o" + format(ULONG_MAX, "o"),
                "0o" + format(ULONG_MAX + 1, "o"), "0b" + "1" * 64, "0b1" + "0" * 64, ".nan",
                ".inf", "+1", "", "x", "01", "1."]  # fmt: skip
UINT64_BOUNDS = [{"min": "0"}, {"min": "1"}, {"max": "10"}, {"multiple_of": "3"}, {"min": "-1"},
                 {"exclusive_max": str(ULONG_MAX + 1)}]  # fmt: skip
UINT64_BOUND_TEXTS = ["0", "1", "9", "10", "11", "-1", str(ULONG_MAX), str(ULONG_MAX + 1)]
# The order of a size's refusal: each text breaks the size and one neighbour of it in the order, and
# beside it stands the neighbour alone, or the size alone.
SIZE_ORDER = [
    # The length of the text, its form and the bounds on digits come first.
    ("int64", "300", {**U8, "min_length": 4}), ("integer", "1000", {**S8, "max_length": 3}),
    ("uint64", "1000", {**U8, "max_length": 3}), ("int64", "1234", {**S8, INTEGER_DIGITS: 3}),
    ("uint64", "1234", {**U8, INTEGER_DIGITS: 4}), ("integer", "01000", S8),
    ("int64", ".nan", U8), ("uint64", ".inf", S8), ("integer", "-.inf", U8),
    # Then SPECIAL_VALUE and DECIMAL.
    ("integer", ".inf", {**S8, **SV}), ("uint64", "-.inf", {**U8, **SV}),
    ("int64", ".nan", {**S8, **SV}), ("int64", "1e3", S8), ("int64", "1e3", {**S8, **INTEGRAL}),
    ("integer", "1000.5", {**S8, **INTEGRAL}), ("uint64", "-1.5", {**U8, **INTEGRAL}),
    ("uint64", "1.5", {**U8, **INTEGRAL}),
    # After the size: an integer's max_length on its value's digits.
    ("integer", "1e128", INTEGRAL), ("integer", "1e128", {**S64, **INTEGRAL}),
    ("integer", "1e700000000", {**S64, **INTEGRAL}), ("integer", "1e200", {**U3401, **INTEGRAL}),
    ("integer", "-1e200", {**S3401, **INTEGRAL}),
    ("integer", "1e1100", {**U3401, **INTEGRAL, "max_length": UPPER}),
    ("integer", "1e127", {**U3401, **INTEGRAL}),
    # RANGE.
    ("int64", "9223372036854775808", S32), ("int64", "9223372036854775808", U64),
    ("int64", "-1", U64), ("int64", "1e19", {**S32, **INTEGRAL}),
    ("int64", "1e19", {**U64, **INTEGRAL}), ("int64", "1e700000000", {**U64, **INTEGRAL}),
    ("uint64", "18446744073709551616", S64), ("uint64", "18446744073709551616", U64),
    ("uint64", "-1", S8), ("uint64", "-129", S8), ("uint64", "1e20", {**U64, **INTEGRAL}),
    ("uint64", "1e2147483648", {**U64, **INTEGRAL}),
    ("int64", "9223372036854775808", size_of(128, True)),
    ("uint64", "18446744073709551616", size_of(65, False)),
    # The bounds and the step.
    ("int64", "-200", {**S8, "min": "-100"}), ("int64", "-101", {**S8, "min": "-100"}),
    ("integer", "-200", {**S8, "exclusive_min": "-100"}),
    ("integer", "-100", {**S8, "exclusive_min": "-100"}),
    ("uint64", "300", {**U8, "max": "100"}), ("uint64", "101", {**U8, "max": "100"}),
    ("int64", "256", {**U8, "exclusive_max": "100"}), ("int64", "100", {**U8, "exclusive_max": "100"}),
    ("integer", "301", {**U8, "multiple_of": "2"}), ("integer", "201", {**U8, "multiple_of": "2"}),
    ("uint64", "-1", {**U8, "min": "0", "max": "100", "multiple_of": "7"}),
    ("int64", "300", {**U8, "min": "0", "max": "100", "multiple_of": "7"}),
    # The value's digits, not those written.
    ("int64", "0000000000000000000000001", {**U8, **LZ}),
    ("integer", "0000000000000000000000256", {**U8, **LZ}),
    ("uint64", "000000000000000000000000255", {**U8, **LZ}),
]  # fmt: skip
# Based integers at each end of a size of 8 bits and past it, under allow_radix_prefixes.
SIZE_BASED = ["0xff", "0x7f", "0x80", "-0x80", "-0x81", "0x100", "-0x1", "-0x0", "0b11111111",
              "-0b10000000", "-0b10000001", "0o377", "0o400", "0o177", "0x0"]  # fmt: skip
# Integral decimals at the same ends, under allow_integral_decimals.
SIZE_INTEGRAL = ["255.0", "2.55e2", "25500e-2", "256.0", "-128.0", "-1.28e2", "-129.0", "127.000",
                 "1.27e2", "1.28e2", "-0.0", "0e5", "-1e0", "2.555e2"]  # fmt: skip
# The other switches that write a number at the same ends.
SIZE_SPELLED = [("+255", PLUS), ("+256", PLUS), ("+127", PLUS), ("2_5_5", SEP), ("2_5_6", SEP),
                ("-1_2_8", SEP), ("000255", LZ), ("000256", LZ), ("-000128", LZ),
                ("-000129", LZ)]  # fmt: skip
# The reads that take a size and read as with none.
SIZE_NONE_TEXTS = ["300", "-1", "1.5", "256", "-129", "1e3", "0", "255"]
SIZE_NONE_HEX = ["0x1p9", "-0x1p0", "0x1.8p0", "0x1.fep7"]
SIZE_NONE_OTHER = [
    ("binary64", ".nan", {**SV, **U8}), ("binary32", ".nan", {**SV, **S8}),
    ("binary64", ".inf", {**SV, **U8}), ("binary64", "-.inf", {**SV, **U8}),
    ("binary64", ".nan", {**SV, **U8, "max": "100"}), ("binary32", ".nan", {**SV, **U8, "min": "0"}),
    ("binary64", "300", {**U8, "max": "100"}), ("decimal", "-1", {**U8, "min": "0"}),
    ("decimal", "300", {**U8, "multiple_of": "7"}), ("binary32", "1e40", U8),
    ("decimal", "1e6145", U8), ("binary64", "1e999", {**U8, "refuse_overflow": True}),
    ("decimal", "0x100", {**U8, **RADIX}), ("binary64", "-0x81", {**S8, **RADIX}),
]  # fmt: skip
# The texts of the ends of a size beside the default length: the unsigned upper end has 128 digits
# at 425 bits and 129 at 426; the signed lower end, with its sign, 128 code points at 422 bits and 129
# at 423; the signed upper end 128 digits at 426 bits and 129 at 427.
SIZE_LENGTH_EDGES = [
    ("integer", str(2**425 - 1), size_of(425, False)), ("integer", str(2**426 - 1), size_of(426, False)),
    ("integer", str(-(2**421)), size_of(422, True)), ("integer", str(-(2**422)), size_of(423, True)),
    ("integer", str(2**425 - 1), size_of(426, True)), ("integer", str(2**426 - 1), size_of(427, True)),
    ("integer", str(2**426 - 1), {**size_of(426, False), "max_length": 129}),
    ("integer", str(-(2**422)), {**size_of(423, True), "max_length": 129}),
]  # fmt: skip
# Texts read under bounds within a size that leave a fraction and no integer.
FRACTION_RANGE_TEXTS = [("int64", "254"), ("int64", "255"), ("uint64", "254"), ("decimal", "254.5")]
# Options that make no parser: a size of no bits or past the ceiling, a bound outside the size's
# range, whichever its kind, and bounds and a size that leave no value or no multiple of the step.
NO_SIZE_PARSER = [
    size_of(0, False), size_of(0, True), size_of(-1, False), size_of(-1, True), size_of(-64, True),
    size_of(SIZE_CEILING + 1, False), size_of(SIZE_CEILING + 1, True), size_of(4096, False),
    size_of(INT_MAX, True),
    {**U8, "min": "-1"}, {**U8, "exclusive_min": "-1"}, {**U8, "max": "256"},
    {**U8, "exclusive_max": "256"}, {**U8, "min": "-0.5"}, {**U8, "max": "255.5"},
    {**S8, "min": "-129"}, {**S8, "max": "128"}, {**S8, "exclusive_max": "128"},
    {**U64, "max": str(ULONG_MAX + 1)}, {**S64, "min": str(LONG_MIN - 1)},
    {**U3401, "max": str(2**SIZE_CEILING)}, {**S3401, "min": str(-(2 ** (SIZE_CEILING - 1)) - 1)},
    {**U8, "exclusive_max": "0"}, {**U8, "exclusive_min": "255"},
    {**U8, "min": "1", "multiple_of": "256"}, {**U8, "min": "201", "multiple_of": "100"},
    {**S8, "max": "-1", "multiple_of": "200"}, {**U1, "exclusive_min": "0", "multiple_of": "2"},
    # A bound written with an exponent, at a size's end and past it.
    {**U8, "max": "2.56e2"}, {**U8, "min": "-1e0"},
]  # fmt: skip
# Options of a size that make a parser: each edge of the rules above, on its other side.
SIZE_PARSER = [
    U1, S1, U3401, S3401, {**U8, "min": "0", "max": "255"}, {**S8, "min": "-128", "max": "127"},
    {**U8, "multiple_of": "256"}, {**U8, "min": "200", "multiple_of": "100"},
    {**U8, "exclusive_max": "255"}, {**U8, "exclusive_min": "254"}, {**U8, "max": "10.5"},
    {**U64, "max": str(ULONG_MAX)}, {**U3401, "max": str(2**SIZE_CEILING - 1)},
    {**S3401, "min": str(-(2 ** (SIZE_CEILING - 1)))}, {**S8, "multiple_of": "1000"},
    {**S8, "max": "-1", "multiple_of": "100"},
    # A bound written with an exponent at a size's end, and bounds within a size that leave a
    # fraction and no integer, which make a parser, as they do with no size.
    {**U8, "max": "2.55e2"}, {**U8, "exclusive_min": "254", "exclusive_max": "255"},
    {**U8, "min": "254.25", "max": "254.75"},
]  # fmt: skip


def choice_integer_size(w: Writer) -> None:
    f = SIZE_FAMILY
    cases = w.family(
        f,
        "An integer's size, of bits and signedness, judged by the integer reads alone: each end of"
        " a size and one past it, signed and unsigned, from 1 bit to the ceiling of 3,401; based"
        " integers, integral decimals and the other switches at those ends; the order of its"
        " refusal against the length, the form, SPECIAL_VALUE, DECIMAL, an integer's digits,"
        " RANGE, the bounds and the step; the other reads, which read as with none; options that"
        " make no parser; and the read to an unsigned integer of 64 bits, with no size and under"
        " one.",
    )
    for fmt in INTEGER_READS:
        for signed, bits in itertools.product((False, True), EDGE_BITS):
            size = size_of(bits, signed)
            group = f"{fmt}.{'signed' if signed else 'unsigned'}-{bits}"
            edges = size_edges(bits, signed)
            if bits < SIZE_CEILING:
                for value in edges:
                    w.case(cases, f, group, fmt, str(value), size)
                continue
            # At the ceiling the ends have 1,024 digits, and a signed size's lower end its sign too,
            # which the length refuses: each is read as a based integer as well.
            for value in edges:
                w.case(cases, f, group, fmt, str(value), {**size, "max_length": UPPER})
            for value in edges:
                w.case(cases, f, group, fmt, hexed(value), {**size, **RADIX, "max_length": UPPER})
    for options, group in [(ALL_ON, "all-on"), ({**ALL_ON, **INTEGRAL}, "integral"),
                           (JSON, "strict")]:  # fmt: skip
        for text in UINT64_TEXTS:
            if group == "strict" and not RFC_8259.fullmatch(text) and text not in ("", "+1"):
                continue
            w.case(cases, f, f"uint64.{group}", UINT64, text, options)
    for bounds in UINT64_BOUNDS:
        for text in UINT64_BOUND_TEXTS:
            w.case(cases, f, "uint64.bounds", UINT64, text, bounds)
    for text in ("000018446744073709551615", "000018446744073709551616", "-00"):
        w.case(cases, f, "uint64.leading-zeros", UINT64, text, LZ)
    for fmt, text, options in SIZE_ORDER:
        w.case(cases, f, "order", fmt, text, options)
    for fmt in INTEGER_READS:
        for name, size in [("unsigned-8", U8), ("signed-8", S8)]:
            for text in SIZE_BASED:
                w.case(cases, f, f"{fmt}.based.{name}", fmt, text, {**size, **RADIX})
            for text in SIZE_INTEGRAL:
                w.case(cases, f, f"{fmt}.integral.{name}", fmt, text, {**size, **INTEGRAL})
            for text, switch in SIZE_SPELLED:
                w.case(cases, f, f"{fmt}.spelled.{name}", fmt, text, {**size, **switch})
    for fmt in ("decimal", "binary64", "binary32", *HEX_FLOATS):
        for name, size in [("unsigned-8", U8), ("signed-8", S8)]:
            for text in SIZE_NONE_HEX if fmt in HEX_FLOATS else SIZE_NONE_TEXTS:
                w.case(cases, f, f"{fmt}.no-size.{name}", fmt, text, size)
    for fmt, text, options in SIZE_NONE_OTHER:
        w.case(cases, f, "no-size", fmt, text, options)
    for fmt in TYPED:
        for options in NO_SIZE_PARSER:
            w.refused(cases, f, f"{fmt}.options", fmt, options)
    for fmt in (*INTEGER_READS, "decimal", "binary64"):
        for options in SIZE_PARSER:
            w.case(cases, f, f"{fmt}.parser", fmt, "200", options)
    # A minus sign before a zero is no negative value: every size holds it.
    for fmt in INTEGER_READS:
        for size in (U8, U1):
            w.case(cases, f, f"{fmt}.minus-zero", fmt, "-0", size)
    # The ends whose text first passes the default length, 128 code points.
    for fmt, text, size in SIZE_LENGTH_EDGES:
        w.case(cases, f, "length-edges", fmt, text, size)
    # Bounds within a size that leave a fraction and no integer: a parser is made.
    for options in SIZE_PARSER[-2:]:
        for fmt, text in FRACTION_RANGE_TEXTS:
            w.case(cases, f, "fraction-range", fmt, text, options)
    # A NaN to uint64 under a bound, with the switch and without it, as of int64.
    for options in ({**SV, "max": "100"}, {**SV, "min": "0"}, {"max": "100"}, {**SV, **U8}):
        w.case(cases, f, "uint64.nan-bounded", UINT64, ".nan", options)


# Anchors of the size, held before its family is made: each answer that the cases README states of
# a size, read under the options beside it. A string is the value read, a dict a decimal's, and
# (reason or constraint, index) a refusal.
SIZE_ANCHORS = [
    # The text is no bit pattern: the size judges the value.
    ("int64", "0xff", {**S8, **RADIX}, (SIZE, None)), ("uint64", "0xff", {**U8, **RADIX}, "255"),
    ("integer", "-1", U8, (SIZE, None)), ("int64", "-0", U8, "0"), ("int64", "-1", S1, "-1"),
    ("int64", "0", S1, "0"), ("int64", "1", S1, (SIZE, None)), ("int64", "1", U1, "1"),
    ("int64", "2", U1, (SIZE, None)), ("int64", "0", U1, "0"), ("int64", "-1", U1, (SIZE, None)),
    ("int64", "-128", S8, "-128"), ("int64", "127", S8, "127"),
    ("int64", "-129", S8, (SIZE, None)), ("int64", "128", S8, (SIZE, None)),
    ("uint64", "255", U8, "255"), ("uint64", "256", U8, (SIZE, None)),
    # The other reads take it and read as with none.
    ("decimal", "300", U8, {"exponent": "0", "unscaled": "300"}),
    ("decimal", "-1", U8, {"exponent": "0", "unscaled": "-1"}),
    ("binary64", "300", U8, "4072c00000000000"), ("binary64", "-1", U8, "bff0000000000000"),
    ("binary32", "300", U8, "43960000"), ("binary32", "-1", U8, "bf800000"),
    ("hex-float", "0x1p9", U8, "4080000000000000"),
    ("binary64", ".nan", {**SV, **U8}, "7ff8000000000000"),
    ("binary32", ".nan", {**SV, **U8}, "7fc00000"),
    # The order.
    ("int64", "1000", {**S8, "max_length": 3}, ("max_length", None)),
    ("int64", "1234", {**S8, INTEGER_DIGITS: 3}, ("CHARACTER", 3)),
    ("integer", ".inf", {**S8, **SV}, ("SPECIAL_VALUE", 0)),
    ("integer", ".inf", {**U3401, **SV}, ("SPECIAL_VALUE", 0)),
    ("int64", "1e3", S8, ("DECIMAL", 1)), ("int64", "1e3", {**S8, **INTEGRAL}, (SIZE, None)),
    ("int64", "1000.5", {**S8, **INTEGRAL}, ("DECIMAL", 4)),
    ("integer", "1e128", {**S64, **INTEGRAL}, (SIZE, None)),
    ("integer", "1e128", INTEGRAL, ("max_length", None)),
    ("integer", "1e200", {**U3401, **INTEGRAL}, ("max_length", None)),
    ("int64", "9223372036854775808", S32, (SIZE, None)),
    ("int64", "9223372036854775808", U64, ("RANGE", 0)), ("uint64", "-1", S8, ("RANGE", 0)),
    ("uint64", "-129", S8, (SIZE, None)), ("int64", "300", {**U8, "max": "100"}, (SIZE, None)),
    ("int64", "101", {**U8, "max": "100"}, ("max", None)),
    # A refusal from the value's digits, and the value's digits, not those written.
    ("integer", "1e700000000", {**S64, **INTEGRAL}, (SIZE, None)),
    ("int64", "0000000000000000000000001", {**U8, **LZ}, "1"),
    # A type narrower than the size.
    ("int64", "9223372036854775808", size_of(128, True), ("RANGE", 0)),
    # The ceiling: the signed size's lower end is past the length as decimal text.
    ("integer", "-" + str(2**3400), {**S3401, "max_length": UPPER}, ("max_length", None)),
    ("integer", "-0x1" + "0" * 850, {**S3401, **RADIX, "max_length": UPPER}, str(-(2**3400))),
    # uint64 with no size.
    ("uint64", "-1", JSON, ("RANGE", 0)), ("uint64", "-0", JSON, "0"),
    ("uint64", "-0x0", RADIX, "0"), ("uint64", "1e20", INTEGRAL, ("RANGE", 0)),
    ("uint64", "1e2147483648", INTEGRAL, ("RANGE", 0)),
    ("uint64", "18446744073709551615", JSON, "18446744073709551615"),
    ("uint64", "18446744073709551616", JSON, ("RANGE", 0)),
    # A NaN to uint64 under a bound.
    ("uint64", ".nan", {**SV, "max": "100"}, ("SPECIAL_VALUE", 0)),
    ("uint64", ".nan", {"max": "100"}, ("NAN", 0)),
    # A minus sign before a zero, under an unsigned size.
    ("int64", "-0", U1, "0"), ("integer", "-0", U8, "0"), ("uint64", "-0", U1, "0"),
    # The ends beside the default length of 128 code points.
    ("integer", str(2**425 - 1), size_of(425, False), str(2**425 - 1)),
    ("integer", str(2**426 - 1), size_of(426, False), ("max_length", None)),
    ("integer", str(-(2**421)), size_of(422, True), str(-(2**421))),
    ("integer", str(-(2**422)), size_of(423, True), ("max_length", None)),
    ("integer", str(2**425 - 1), size_of(426, True), str(2**425 - 1)),
    ("integer", str(2**426 - 1), size_of(427, True), ("max_length", None)),
    # Bounds within a size that leave a fraction and no integer.
    ("int64", "254", {**U8, "exclusive_min": "254", "exclusive_max": "255"}, ("exclusive_min", None)),
    ("int64", "255", {**U8, "exclusive_min": "254", "exclusive_max": "255"}, ("exclusive_max", None)),
]  # fmt: skip
# Options of a size, and whether they make a parser, as the cases README states.
SIZE_BUILD_ANCHORS = [
    (size_of(0, False), False), (size_of(-1, True), False), (size_of(1, True), True),
    (size_of(3401, True), True), (size_of(3401, False), True), (size_of(3402, False), False),
    (size_of(3402, True), False), ({**U8, "min": "-1"}, False), ({**U8, "max": "256"}, False),
    ({**U8, "exclusive_max": "256"}, False), ({**U8, "max": "255"}, True),
    ({**U8, "exclusive_max": "0"}, False), ({**U8, "exclusive_min": "255"}, False),
    ({**U8, "min": "201", "multiple_of": "100"}, False),
    ({**U8, "min": "200", "multiple_of": "100"}, True), ({**U8, "multiple_of": "256"}, True),
    ({**S8, "multiple_of": "1000"}, True), (size_of(INT_MAX, True), False),
    ({**U8, "max": "2.55e2"}, True), ({**U8, "max": "2.56e2"}, False), ({**U8, "min": "-1e0"}, False),
    ({**U8, "exclusive_min": "254", "exclusive_max": "255"}, True),
    ({**U8, "min": "254.25", "max": "254.75"}, True),
    ({**U8, "exclusive_max": "256"}, False), ({**U8, "exclusive_min": "-1"}, False),
]  # fmt: skip


WRITING_FAMILY = "integer-writing"


def integer_writing(w: Writer) -> None:
    """The writes of int64, uint64 and integer: each value written as RFC 8259's int, under no
    option and under each that bears on a write, at each edge and one past it, and the order of
    the refusals."""
    f = WRITING_FAMILY
    cases = w.family(
        f,
        "The writes of int64, uint64 and integer, of a value to its text: zero, one, each end of"
        " int64's and uint64's range, and integers of 1,024 digits and more; the same text under"
        " each switch, which a write uses none of; under min_length and max_length, at each edge"
        " and one past it, the count the code points of the text it would write, a sign among"
        " them; under max_integer_digits, at its edge and one past it, refused CHARACTER, and the"
        " two other bounds on a run of digits, which no integer's text has; under a size and the"
        " bounds and the step, at each edge and one past it; the order of the refusals, a length"
        " first, then a run of digits, a size, the bounds and the step; and values written past"
        " the default length that a refused read states no value of.",
    )
    ends = {"int64": (LONG_MIN, LONG_MAX), UINT64: (0, ULONG_MAX), "integer": (LONG_MIN, ULONG_MAX)}
    for fmt in INTEGER_READS:
        lo, hi = ends[fmt]
        values = [0, 1, 42, 1000, hi]
        values += [-1, -42, -1000, lo] if lo < 0 else []
        for value in values:
            w.value(cases, f, f"{fmt}.plain", fmt, value)
        for switch in (*GRAMMAR_SWITCHES, "allow_integral_decimals"):
            for value in [0, 1000, -1000] if lo < 0 else [0, 1000]:
                w.value(cases, f, f"{fmt}.switch", fmt, value, {switch: True})
        every = dict.fromkeys((*GRAMMAR_SWITCHES, "allow_integral_decimals"), True)
        w.value(cases, f, f"{fmt}.switch", fmt, 1000, every)
        for value, options in [(7, {"min_length": 1}), (7, {"min_length": 2}), (42, {"min_length": 2}),
                               (100, {"min_length": 4}), (1000, {"min_length": 4}),
                               (12345, {"max_length": 5}), (123456, {"max_length": 5}),
                               (1, {"max_length": 1}), (10, {"max_length": 1}),
                               (7, {"min_length": 1, "max_length": 1})]:  # fmt: skip
            w.value(cases, f, f"{fmt}.length", fmt, value, options)
            if lo < 0:
                w.value(cases, f, f"{fmt}.length", fmt, -value, options)
        for value, bound in [(9, 1), (10, 1), (999, 3), (1000, 3), (hi, 19), (hi, 20)]:
            w.value(cases, f, f"{fmt}.digits", fmt, value, {INTEGER_DIGITS: bound})
            if lo < 0:
                w.value(cases, f, f"{fmt}.digits", fmt, -value, {INTEGER_DIGITS: bound})
        for options in [{DECIMAL_DIGITS: 1}, {FRACTION_DIGITS: 1},
                        {INTEGER_DIGITS: 4, DECIMAL_DIGITS: 1, FRACTION_DIGITS: 1}]:  # fmt: skip
            w.value(cases, f, f"{fmt}.digits", fmt, 1000, options)
        for bits, signed in [(8, True), (8, False), (1, False), (64, True), (64, False)]:
            size = {SIZE: {"bits": bits, "signed": signed}}
            least, most = size_range(size)
            for value in (least - 1, least, most, most + 1):
                if ends[fmt][0] <= value <= ends[fmt][1]:
                    w.value(cases, f, f"{fmt}.size", fmt, value, size)
        for bound, values in [({"min": "0"}, (-1, 0)), ({"exclusive_min": "0"}, (0, 1)),
                              ({"max": "10"}, (10, 11)), ({"exclusive_max": "10"}, (9, 10)),
                              ({"multiple_of": "3"}, (9, 10)),
                              ({"min": "-5", "max": "5", "multiple_of": "5"}, (-5, 0, 5, 6))]:  # fmt: skip
            for value in values:
                if lo <= value:
                    w.value(cases, f, f"{fmt}.bound", fmt, value, bound)
        if lo == 0:
            # A value below a min, which -1 is to the signed formats.
            for value in (0, 1):
                w.value(cases, f, f"{fmt}.bound", fmt, value, {"min": "1"})
        # The order: a length, a run of digits, a size, the bounds and the step. Each case's value
        # breaks two of them, and is refused for the first.
        for value, options in [
            (1000, {"max_length": 3, INTEGER_DIGITS: 3}),
            (1000, {INTEGER_DIGITS: 3, SIZE: {"bits": 8, "signed": False}}),
            (1000, {SIZE: {"bits": 8, "signed": False}, "max": "10"}),
            (1000, {"max": "10", "multiple_of": "3"}),
            (1000, {"max_length": 3, "max": "10"}),
            (5, {"min_length": 2, "max": "3"}),
            (5, {"min_length": 2, SIZE: {"bits": 2, "signed": False}}),
            (5, {"min_length": 2, "multiple_of": "3"}),
        ]:
            w.value(cases, f, f"{fmt}.order", fmt, value, options)
    # integer's values of many digits: at the default length and past it, a sign counted, and at
    # the upper bound. 10^155 is the least power of ten whose fewest digits, reckoned from its bits,
    # are one short of its text's.
    for value, options in [(10**127, {}), (-(10**127), {}), (10**128, {}), (10**155 - 1, {}),
                           (10**155, {}), (-(10**155), {}), (10**200, {}),
                           (10**127, {"max_length": MAX_LENGTH + 1}),
                           (-(10**127), {"max_length": MAX_LENGTH + 1}),
                           (10**1023, {"max_length": UPPER}), (-(10**1023), {"max_length": UPPER}),
                           (10**1024, {"max_length": UPPER}), (2**3400, {"max_length": UPPER}),
                           (2**3401, {"max_length": UPPER}),
                           (10**1023, {"max_length": UPPER, INTEGER_DIGITS: UPPER}),
                           (10**1024, {"max_length": UPPER, INTEGER_DIGITS: UPPER})]:  # fmt: skip
        w.value(cases, f, "integer.long", "integer", value, options)
    # The value of choice-length-limit.integer-bound.4, -1e127 refused for min, written under its
    # options but the length it sets: refused for the default length first.
    w.value(cases, f, "integer.long", "integer", -(10**127), {**INTEGRAL, "min": "0"})


def f64(x: float) -> str:
    return struct.pack(">d", x).hex()


def f32(x: float) -> str:
    return struct.pack(">f", x).hex()


def dec(unscaled: int, exponent: int) -> dict:
    return {"exponent": str(exponent), "unscaled": str(unscaled)}


def cpx(real: tuple[int, int], imaginary: tuple[int, int]) -> dict:
    return {"imaginary": dec(*imaginary), "real": dec(*real)}


def terms(numerator: int, denominator: int) -> dict:
    return {"denominator": str(denominator), "numerator": str(numerator)}


WRITING_FAMILY = "value-writing"
# The NaNs a value may hold, each written .nan: the one NaN of the values, one of another payload,
# and one of the sign bit.
NANS = {
    "binary64": ("7ff8000000000000", "7ff0000000000001", "fff8000000000000"),
    "binary32": ("7fc00000", "7f800001", "ffc00000"),
}
FLOAT_VALUES = {
    "binary64": [0.0, -0.0, 0.1, 1.5, -1.5, 100.0, 2.0**53, 1.2345678901234568e20, 1e20, 1e21,
                 1e-6, 1e-7, 1.23e-7, 5e-324, 2.2250738585072014e-308, 1.7976931348623157e308,
                 4.35, 1e23, 9007199254740993.0],
    "binary32": [0.0, -0.0, 0.1, 1.5, -1.5, 100.0, 16777216.0, 1e20, 1e21, 9.999999e20, 1e-6,
                 1e-7, 9.999999e-7, 1.4e-45, 2.8e-45, 1.17549435e-38, 3.4028235e38, 4.35, 1e10],
}  # fmt: skip


def value_writing(w: Writer) -> list[str]:
    """The family of the writes of a value of binary64, binary32, decimal, complex and rational:
    the spelling of each, the specials and the NaNs, the lengths at each edge, the bounds on runs
    of digits, the bounds and the step, refuse_exponent, decimal's exponent and zeros, the joining
    of a complex, and a rational's terms. Answers the ids of the rational cases whose terms are not
    their lowest."""
    f = WRITING_FAMILY
    cases = w.family(
        f,
        "The write of a value of each format that writes one but the integers: a float's fewest "
        "digits in ECMAScript's layout, -0 kept, a NaN of any sign or payload written .nan, and a "
        "binary32's own digits; a decimal's scientific string, its scale kept where a read gives "
        "it back; a complex's two parts always; a rational's terms as given. Each under each "
        "length at its edge and one past it, the bounds on runs of digits, the bounds and the "
        "step, and refuse_exponent, and the specials with and without allow_special_values.",
    )

    def add(fmt: str, group: str, value, options=None) -> None:
        w.value(cases, f, f"{fmt}.{group}", fmt, value, options)

    for fmt in FLOAT_WRITES:
        pack = f64 if fmt == "binary64" else f32
        for x in FLOAT_VALUES[fmt]:
            add(fmt, "plain", pack(x))
        for x in (math.inf, -math.inf):
            add(fmt, "special", pack(x))
            add(fmt, "special", pack(x), {SPECIAL: True})
            add(fmt, "special", pack(x), {SPECIAL: True, "max": "10"})
            add(fmt, "special", pack(x), {SPECIAL: True, "min": "-10"})
        for nan in NANS[fmt]:
            add(fmt, "special", nan)
            add(fmt, "special", nan, {SPECIAL: True})
            add(fmt, "special", nan, {SPECIAL: True, "min": "0"})
        # The lengths: 1e+21 is five code points, -1.5 four.
        for x, n in ((1e21, 5), (-1.5, 4)):
            for options in ({"max_length": n}, {"max_length": n - 1}, {"min_length": n},
                            {"min_length": n + 1}):  # fmt: skip
                add(fmt, "length", pack(x), options)
        # refuse_exponent: the plain layout, and its length.
        for x in (1e21, 1e-7, 1.23e-7, 3.4028235e38 if fmt == "binary32" else 1e300):
            add(fmt, "no-exponent", pack(x), {NO_EXPONENT: True})
        tiny = 1.4e-45 if fmt == "binary32" else 5e-324
        add(fmt, "no-exponent", pack(tiny), {NO_EXPONENT: True})
        add(fmt, "no-exponent", pack(tiny), {NO_EXPONENT: True, "max_length": UPPER})
        # The bounds on runs of digits, at each edge.
        for x, options in (
            (123.0, {INTEGER_DIGITS: 3}),
            (1234.0, {INTEGER_DIGITS: 3}),
            (1.5, {FRACTION_DIGITS: 1}),
            (1.25, {FRACTION_DIGITS: 1}),
            (12.5, {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}),
            (123.5, {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}),
            (1.25e30, {FRACTION_DIGITS: 1}),
            (1.25e30, {FRACTION_DIGITS: 2}),
        ):
            add(fmt, "digits", pack(x), options)
        # The bounds and the step, at each edge; the step judges the text's exact value.
        for options, values in (
            ({"min": "1"}, (1.0, 0.5)),
            ({"exclusive_min": "1"}, (1.5, 1.0)),
            ({"max": "10"}, (10.0, 10.5)),
            ({"exclusive_max": "10"}, (9.5, 10.0)),
            ({"multiple_of": "0.5"}, (1.5, 0.75)),
            ({"multiple_of": "0.1"}, (0.1, 0.3, 0.15)),
            ({"min": "-5", "max": "5", "multiple_of": "5"}, (-5.0, 0.0, 5.0, 6.0)),
        ):
            for x in values:
                add(fmt, "bound", pack(x), options)
        # The order: a length, then a run of digits, then a bound, then the step.
        add(fmt, "order", pack(1234.0), {"max_length": 3, INTEGER_DIGITS: 3, "max": "10"})
        add(fmt, "order", pack(1234.0), {INTEGER_DIGITS: 3, "max": "10"})
        add(fmt, "order", pack(1234.0), {"max": "10", "multiple_of": "7"})

    # decimal: the scientific string, its scale kept where a read gives it back.
    for value in ((1, 3), (1, 20), (123, -9), (10000, -2), (12345, -10), (0, 0), (0, -2),
                  (0, -7), (0, ETINY), (5, 0), (-150, -2), (12, -7), (123, 3), (1, -6), (1, -7),
                  (-1, -7), (1, EMAX), (1, ETINY), (9, EMAX), (10**33 + 1, -6143)):  # fmt: skip
        add("decimal", "plain", dec(*value))
    for value in ((1, EMAX + 1), (10, EMAX), (1, ETINY - 1), (-1, ETINY - 1)):
        add("decimal", "exponent", dec(*value))
    for options in ({"max_length": 6}, {"max_length": 5}, {"min_length": 6}, {"min_length": 7}):
        add("decimal", "length", dec(-1250, -2), options)
    add("decimal", "length", dec(1, ETINY), {"max_length": 7})
    add("decimal", "length", dec(1, ETINY), {"max_length": 6})
    for value in ((123, -9), (1, -7), (-150, -2), (1, ETINY), (0, -9), (1, 3), (123, 3)):
        add("decimal", "no-exponent", dec(*value), {NO_EXPONENT: True})
    add("decimal", "no-exponent", dec(1, ETINY), {NO_EXPONENT: True, "max_length": UPPER})
    for value, options in (
        ((123, 0), {INTEGER_DIGITS: 3}),
        ((1234, 0), {INTEGER_DIGITS: 3}),
        ((15, -1), {FRACTION_DIGITS: 1}),
        ((150, -2), {FRACTION_DIGITS: 1}),
        ((125, -1), {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}),
        ((1235, -1), {INTEGER_DIGITS: 3, DECIMAL_DIGITS: 2}),
        ((125, 30), {FRACTION_DIGITS: 1}),
        ((125, 30), {FRACTION_DIGITS: 2}),
    ):
        add("decimal", "digits", dec(*value), options)
    for options, values in (
        ({"min": "1"}, ((100, -2), (5, -1))),
        ({"exclusive_min": "1"}, ((15, -1), (10, -1))),
        ({"max": "10"}, ((1, 1), (1001, -2))),
        ({"exclusive_max": "10"}, ((95, -1), (100, -1))),
        ({"multiple_of": "0.5"}, ((150, -2), (75, -2))),
        ({"min": "-5", "max": "5", "multiple_of": "5"}, ((-5, 0), (0, 0), (5, 0), (6, 0))),
    ):
        for value in values:
            add("decimal", "bound", dec(*value), options)
    add("decimal", "order", dec(1234, 0), {"max_length": 3, INTEGER_DIGITS: 3, "max": "10"})
    add("decimal", "order", dec(1234, 0), {INTEGER_DIGITS: 3, "max": "10"})
    add("decimal", "order", dec(1, EMAX + 1), {"max_length": 3})
    add("decimal", "order", dec(1, EMAX + 1), {"max": "10"})
    # A zero no read gives: of a power of ten above 0, written 0; below the clamp, at the clamp.
    for value, options in (((0, 3), None), ((0, 3), {NO_EXPONENT: True}), ((0, ETINY - 1), None),
                           ((0, ETINY - 1), {NO_EXPONENT: True, "max_length": UPPER}),
                           ((0, ETINY - 1), {NO_EXPONENT: True})):  # fmt: skip
        add("decimal", "zero", dec(*value), options)

    # complex: both parts always, the imaginary part's sign between them, and i.
    for real, imaginary in (((42, 0), (0, 0)), ((0, 0), (-2, 0)), ((0, 0), (1, 0)),
                            ((1, 3), (150, -9)), ((0, -2), (0, 0)), ((3, 0), (-4, 0)),
                            ((0, 0), (1, 21)), ((123, -9), (-4, 0)), ((-15, -1), (25, -1)),
                            ((1, EMAX), (1, ETINY)), ((0, 3), (0, ETINY - 1))):  # fmt: skip
        add("complex", "plain", cpx(real, imaginary))
    for options in ({"max_length": 5}, {"max_length": 4}, {"min_length": 5}, {"min_length": 6}):
        add("complex", "length", cpx((42, 0), (0, 0)), options)
    for real, imaginary in (((1, -7), (0, 0)), ((0, 0), (123, -9)), ((15, -1), (-2, 0)),
                            ((1, 3), (-1, 3))):  # fmt: skip
        add("complex", "no-exponent", cpx(real, imaginary), {NO_EXPONENT: True})
    add("complex", "no-exponent", cpx((1, ETINY), (0, 0)), {NO_EXPONENT: True})

    # rational: the terms as given.
    for value in ((1, 2), (-1, 2), (0, 1), (3, 1), (7, 3), (-(10**40) - 1, 10**40)):
        add("rational", "plain", terms(*value))
    for options in ({"max_length": 4}, {"max_length": 3}, {"min_length": 4}, {"min_length": 5}):
        add("rational", "length", terms(-1, 2), options)
    return rational_terms(w, cases)


def rational_terms(w: Writer, cases: list[dict]) -> list[str]:
    """The writes of the terms of each accepted read of a rational whose terms are not its lowest,
    the sign on the numerator, 0/1 for zero, as a port that holds them as read writes them: the
    same terms once each, in the order of their first read. Answers the ids of the cases."""
    seen, ids = [], []
    for family in w.families:
        for case in family.cases:
            if case["format"] == "rational" and "accepted" in case:
                value = rational_value(case["accepted"])
                if not in_lowest_terms(value) and value not in seen:
                    seen.append(value)
    for value in seen:
        made = w.value(cases, WRITING_FAMILY, "rational.terms", "rational", value)
        ids.append(made["id"])
    return ids


def anchors_84() -> None:
    """Stops the writer unless each anchor of the size is what the cases README states, and each
    figure the README gives of its ends."""
    for fmt, text, options, stated in SIZE_ANCHORS:
        verdict, answer = read(fmt, options, text)
        if verdict == "accepted":
            got = answer
        else:
            got = (answer.get("reason") or answer.get("constraint"), answer.get("index"))
        if got != stated:
            raise SystemExit(f"the anchor {fmt} {text!r} under {options}: {got}, not {stated}")
    for options, made in SIZE_BUILD_ANCHORS:
        if builds(options) != made:
            raise SystemExit(f"the anchor {options}: a parser made is {not made}")
    figures = [
        (len(str(2**SIZE_CEILING)), UPPER), (len(str(2 ** (SIZE_CEILING + 1))), UPPER + 1),
        (len("-" + str(2 ** (SIZE_CEILING - 1))), UPPER + 1), (len("-0x1" + "0" * 850), 854),
        (hexed(-(2 ** (SIZE_CEILING - 1))), "-0x1" + "0" * 850),
        (len(str(2**425 - 1)), MAX_LENGTH), (len(str(2**426 - 1)), MAX_LENGTH + 1),
        (len("-" + str(2**421)), MAX_LENGTH), (len("-" + str(2**422)), MAX_LENGTH + 1),
        (len(str(ULONG_MAX)), 20),
    ]  # fmt: skip
    for got, stated in figures:
        if got != stated:
            raise SystemExit(f"a figure of the size is {got}, not {stated}")


# The choices of #72 that the issue leaves open, each met within a family: the cases that another
# reading, named in each function, would answer otherwise.


def whole_range(case: dict) -> bool:
    """The options of a writer refused only for a max_integer_digits of 0 or past 1,024: the cases
    that a reading admitting 0, or one with no upper bound, would answer otherwise."""
    options = case.get("options", {})
    if case["format"] != WRITER or "value" in case or MOST_WHOLE not in options:
        return False
    rest = {k: v for k, v in options.items() if k != MOST_WHOLE}
    return writes(rest) and (options[MOST_WHOLE] == 0 or options[MOST_WHOLE] > UPPER)


def least_range(case: dict) -> bool:
    """A writer's min_fraction_digits with no max_fraction_digits: written where it is above 0,
    which a reading of "0 to max_fraction_digits" as 0 where that is unset refuses; and refused
    only for being past 1,024, which a reading with no upper bound admits."""
    options = case.get("options", {})
    if case["format"] != WRITER or MOST_PLACES in options or LEAST_PLACES not in options:
        return False
    if "value" in case:
        return options[LEAST_PLACES] > 0
    rest = {k: v for k, v in options.items() if k != LEAST_PLACES}
    return writes(rest) and options[LEAST_PLACES] > UPPER


def scan_at_trailing_separator(case: dict) -> bool:
    """A scan refused at a separator after the last digit a bound admits, with no digit after the
    separator: a reading that applies the exception only between two digits, and before a point or
    an exponent's letter, ends the scan before the separator."""
    refused, options = case.get("refused", {}), case.get("options", {})
    if case["format"] != "scan" or refused.get("reason") != "CHARACTER":
        return False
    if not any(b in options for b in DIGIT_BOUNDS):
        return False
    text, k = lc.as_text(case["input"]), refused["index"]
    if text[k] != "_" or (k + 1 < len(text) and text[k + 1] in DIGITS):
        return False
    return grammar(options).matches("number", text[:k])


CHOICES = {
    "writer-integer-digits": whole_range,
    "writer-least-places": least_range,
    "scan-trailing-separator": scan_at_trailing_separator,
}


def choices(suite: list[lc.Family]) -> dict[str, list[str]]:
    """The ids of the cases that rest on each choice, in the suite's order."""
    return {
        name: [c["id"] for f in suite for c in f.cases if rests(c)]
        for name, rests in CHOICES.items()
    }


if __name__ == "__main__":
    lc.main_write(HERE, families)
