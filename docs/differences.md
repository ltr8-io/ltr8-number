# Where the ports differ on purpose

A difference between two ports is a defect in one of them unless it is listed here. An entry says
what differs, why, and whether it changes an answer: one that does has a rule in the conformance
suite, named in the entry, so that the suite expects it and nothing else.

Fourteen are listed, and five change an answer.

## Ones that change an answer

- **The TypeScript port rounds a binary32 twice.** It reads a text to the nearest binary64 and
  rounds that to the nearest binary32, where the library rounds once from the exact value, of a
  number and of a hexadecimal float alike: a text such as `0x1.000001000000001p0`, just above the
  point halfway between two binary32 values, is first rounded to that point and then to the even
  one. JavaScript's `Math.fround` is its only conversion to a binary32. A text just below the point
  a binary32 overflows at is so read as an infinity, where the other ports read the greatest finite
  value. On the port's `main`, not released, a float format of `width: 'BINARY32'` reads it so by
  `read` where `allowSpecialValues` is set, and refuses it for `REFUSE_OVERFLOW` under
  `refuseOverflow` or without the switch, and by `readHexFloat` always; its 1.0.0's `parseBinary32`
  and `parseHexFloat32` read it as an infinity unless `refuseOverflow` is given. A bound of a
  binary32 read is rounded twice too, to the binary32 nearest the binary64 nearest it, and judges
  the binary32 the text rounds to (`conformance/cases/README.md`, A float's bound). So under a `max`
  of `1.0000000596046447753906251`, just above the point halfway between 1 and the next binary32,
  the bound is 1 in this port and that next binary32 in the others, and `1.00000006`, and
  `0x1.000002p0` to `readHexFloat`, are refused here for `max` and read in the others:
  `at-a-bound.binary32.rounded.34` and `at-a-bound.hex-float32.rounded.25`. Under a `min` of
  `1.0000001788139343261718749`, just below the point halfway between the binary32 after 1 and the
  one after that, the bound is the second here and the first in the others, and
  `1.00000011920928955078125`, the first, is refused here for `min` and read in the others:
  `at-a-bound.binary32.rounded.42`. Where it reads another binary32 than a case states, its write of
  the one it read is not held to the case's `written`. Its step judges the text's exact value, as
  every port's does. The range is judged first: where the overflow is refused, a text just below
  that point that also breaks a bound or the step is refused here for `REFUSE_OVERFLOW`. Under a
  `max` of the greatest binary32, 340282346638528859811704183484516925440, and a `min` of its
  negative, `340282356779733661637539395458142568447` and its negative are refused so here, and read
  in the other ports as the greatest binary32 and its negative, within the bounds. The difference
  holds until the port carries its own conversion. The rule is in
  [`conformance/cases/README.md`](../conformance/cases/README.md), Allowed differences.
- **The Go port reads a `max_length` of 0 in `GrammarOptions` as one not set**, and so makes a
  grammar of the default, 128. The other ports refuse to make one, since no number has a length of
  0. A Go program states a grammar's options in a struct, whose fields are 0 until they are set,
  and Go's own packages read a 0 there as the default. The port cannot tell a 0 that was written
  from one that was not. A negative length is refused, as in every port. The options of each of
  the Go's formats, `IntegerOptions`, `FloatOptions`, `DecimalOptions`, `RationalOptions` and
  `ComplexOptions`, hold the length as a `*int64`, nil where it is not set, and refuse a 0 as every
  port does. So the difference is of the two formats the Go reads through a `Grammar`, `number` and
  `scan`: `choice-length-limit.refused.1` and `.19`. The rule is in the same section.
- **The Go port reads a bound on digits of 0 in `GrammarOptions` as one not set**,
  `MaxIntegerDigits`, `MaxDecimalIntegerDigits` and `MaxFractionDigits`, for the same reason, and so
  makes the grammar as if it were unset. The other ports refuse to make one, since each bound is 1
  to 1,024. Each format's bounds, and the writer's `MaxFractionDigits`, `MinFractionDigits` and
  `MaxIntegerDigits`, are each a `*int64`, nil where it is not set, and the Go refuses a format's
  bound or the writer's `MaxIntegerDigits` of 0 as every port does. So the difference is of
  `number` and `scan` too: `choice-digit-bounds.options.zero.1` to `.6`. The bounds and the writer
  are ltr8-io/ltr8-number#72's, and every port has them on its `main`, not released. The rule is in
  the same section.
- **The Java's `IntegerFormat` takes a bound as a `long` or a `BigInteger`**, which holds no
  exponent: its `min`, `exclusiveMin`, `max`, `exclusiveMax` and `multipleOf` are each an integer
  of the host, written out. So a bound of more than 1,024 digits written out, `1e8192`, `-1e8192`
  or `0.1e8193`, is an integer of 8,193 digits, and the format refuses it at `build()`, where the
  suite's parser takes it as a coefficient and a power of ten. Within 1,024 digits it answers as
  the suite does. A caller of the Java gives a bound as a number it holds, and not as a text. It is
  on the Java's `main`, not released, of ltr8-io/ltr8-number#93, point 1. The rule is in the same
  section, over twenty cases.
- **The Java's `IntegerFormat` takes a zero bound as the bound 0, whatever its exponent.** A
  `BigInteger` 0 has no exponent, so a `min` of `0e8193` and a `max` of `0e-8193` are the bound 0
  to it, and the format is made, where the suite makes no parser for a power of ten past 8,192. Of
  the same host type, ltr8-io/ltr8-number#93, point 2. The rule is in the same section, over four
  cases.

## Ones that change no answer

- **An exact decimal's text is spelled in each port's own way.** In Java, Python and Rust the type
  is the host's or a crate's, and writes itself. The Go and the TypeScript define their own. Each
  writes a number of RFC 8259 that reads back to the same number. The Java, the Go and the Python
  keep the unscaled value and the exponent, the Rust writes out a small power of ten, and the
  TypeScript's `decimalText` never writes an exponent. The Rust drops the places of a zero from
  `bigdecimal` 0.4.8, and keeps them at 0.4.7, the oldest that the port admits.

  | Unscaled, exponent | Java | TypeScript | Rust | Go | Python |
  |---|---|---|---|---|---|
  | 150, -2 | `1.50` | `1.50` | `1.50` | `1.50` | `1.50` |
  | 1, 3 | `1E+3` | `1000` | `1000` | `1e3` | `1E+3` |
  | 1, -7 | `1E-7` | `0.0000001` | `1E-7` | `1e-7` | `1E-7` |
  | 123, -10 | `1.23E-8` | `0.0000000123` | `1.23E-8` | `123e-10` | `1.23E-8` |
  | 12345, 20 | `1.2345E+24` | `1234500000000000000000000` | `12345e+20` | `12345e20` | `1.2345E+24` |
  | 0, -2 | `0.00` | `0.00` | `0`, or `0.00` at 0.4.7 | `0.00` | `0.00` |

  The rule is in [`conformance/cases/README.md`](../conformance/cases/README.md), Writing. The
  writer of `decimal-text`, of ltr8-io/ltr8-number#72, is no part of this: its text is stated by the
  suite, and the same in every port. Nor is a decimal format's write, whose text the suite states
  too: each port's, on its `main`, not released, writes 1 and 3 as `1e+3`.
- **The writer of `decimal-text` takes each port's own exact decimal**: the Java a `BigDecimal`,
  the TypeScript and the Go their `Decimal`, the Rust a `BigDecimal` of `bigdecimal`, and the
  Python a `decimal.Decimal`. Each rounds it exactly, and the text is the same. A caller with a
  binary float converts it through its shortest text first, as the Java's `BigDecimal.valueOf` and
  the Python's `Decimal(repr(x))` do. An exact conversion of the binary value, as the Java's
  `new BigDecimal(double)`, the Python's `Decimal(x)` and the TypeScript's `decimalFromNumber`
  make, rounds another number: `0.0025` is `0.003` by it. No case gives a float. Every figure of a
  case is 1,024 at most. A value's exponent runs from -2,147,483,647 to 2,147,483,648, and each
  host's public type builds every one of them but the Go's (below). The Python rounds under a
  context of its own, since its default of 28 digits cannot round every value the suite gives.
- **The Go's public decimal takes an exponent of an `int32`.** Its `NewDecimal` and
  `NewDecimalFromBigInt` take the exponent as an `int32`, -2,147,483,648 to 2,147,483,647, and its
  `Exponent` answers one, though the decimal holds an `int64` within. So the Go cannot build a
  value of an exponent of 2,147,483,648, which fourteen cases of `decimal-text` give. Those cases
  mark the capability `exponent_past_int32`. The Java's `new BigDecimal(BigInteger, int)` builds
  it, with a scale of -2^31, and the TypeScript's `Decimal`, the Rust's `BigDecimal::new` and the
  Python's `Decimal` of a tuple take wider exponents still. This is the Go as it stands, and no
  ruling: whether its surface gains a constructor of a wider exponent is open, on
  ltr8-io/ltr8-number#72.
- **The TypeScript's writer of `decimal-text` refuses a text longer than a string holds.** Its
  `decimalWriter`, on its `main`, not released, refuses with a `RangeError` of the library's own,
  before any of the text is built, a text longer than 2^29 - 24 characters, the most a string holds
  in V8. Such a text is of a vast exponent of either sign: a positive one with `maxIntegerDigits`
  unset, or a negative one with `maxFractionDigits` unset, which a host would refuse only as it
  built it. The limit is V8's, and holds on every host alike. No case gives such a value, so no
  answer of the suite differs ([`surface.md`](surface.md), A write). The owner, on 2026-12-28:
  "yes.. accept the decimal writer's fixed limit and merge 24."
- **The Python's, the Rust's and the Go's writers of `decimal-text` refuse a text of the same
  length**, longer than 2^29 - 24 code points, before any of the text is built, on every host
  alike. The Python's `DecimalWriter`, on its `main`, not released, refuses it with a plain
  `ValueError`, whose message holds the text's length and the limit. The Rust's `DecimalWriter`, on
  its `main`, not released, refuses it as `DecimalWriterError::TooLong`, which holds the text's
  length, of the limit `DecimalWriter::LONGEST`. The Go's `DecimalWriter`, on its `main`, not
  released, refuses it with a plain `error`, made by `fmt.Errorf`, whose message holds the text's
  length and the limit. No constraint names it in any of the three. The limit is the manager's
  choice for the Python, for the TypeScript's reason, so that every host writes the same texts, and
  the Rust and the Go hold the same figure. No case gives such a value, so no answer of the suite
  differs ([`surface.md`](surface.md), A write).
- **The Java's `FloatFormat` of a hexadecimal float takes no radix prefix.** Its `build()` refuses
  `allowRadixPrefixes` together with `allowHexFloats` with an `IllegalArgumentException`, on its
  `main`, not released: a text of `0x` would be a based integer under the one and a hexadecimal
  float under the other, and the hub states no format of both. The Java's `FloatFormat`,
  `DecimalFormat`, `RationalFormat` and `ComplexFormat` each take `allowRadixPrefixes`, off where
  it is unset: a float and a decimal format read a based integer, and a rational and a complex
  format read nothing more by it, since a based integer is no term of a `rational` and no part of
  a `complex`. The suite's `hex-float` and `hex-float32` read no based integer, so the switch
  changes nothing there, and the Java's reader asks their cases of a format built without it. No
  answer of the suite differs.
- **The Java's `uint64` answers a `long` of the raw bits.** The Java has no unsigned 64-bit type.
  Its read to `uint64` answers a `long` that holds the value's 64 bits, which read as signed are
  another number: `18446744073709551615` is the `long` whose bits are all ones, -1 as a `long`, as
  the JDK's `Long.parseUnsignedLong("18446744073709551615")` answers, and `9223372036854775808` is
  `Long.MIN_VALUE`. What is lost is the signed reading of the `long`. A caller holds it as unsigned
  from then on, with the JDK's unsigned methods, `Long.compareUnsigned` and `Long.divideUnsigned`
  among them, and one who wants the number as such reads `integer`, a `BigInteger`. The Rust and the
  Go answer their own unsigned types, and the TypeScript and the Python the value itself, a `bigint`
  and an `int`, and lose nothing. The answer is the same number in every port: a reader of the Java
  compares the `long`'s unsigned text, as `Long.toUnsignedString` writes it, with the case's. This
  is of ltr8-io/ltr8-number#84, and every port has the read on its `main`, not released
  ([`surface.md`](surface.md), The size of an integer, and an unsigned read).
- **The figure of `uint64`'s `RANGE` at its upper end.** A limit's figure is a signed 64-bit
  integer in the Java, the Rust and the Go: `long bound()`, an `i64` and an `int64`, none of which
  holds 2^64 - 1. There the figure of a value past `uint64`'s upper end is the end's raw bits, -1.
  The TypeScript's `bigint` and the Python's `int` hold the end itself. At the lower end every
  port's figure is 0. No case states a figure, so no answer of the suite differs.
- **The limit `WIDTH` is the Java's, the Rust's and the Go's.** Each has a read to a 32-bit float
  through a float format of binary64, and refuses a text whose binary64 no 32-bit float holds
  exactly as the limit `WIDTH`, of the figure 32 and the number's first character: the Java's
  `readFloat` of a `FloatFormat` of `Width.BINARY64`, a `NumberLimitException`; the Rust's
  `read_f32` and `read_hex_float32` of a `FloatFormat` of `Width::Binary64`,
  `NumberParserError::Limit` of `Limit::Width`; and the Go's `ParseFloat32` and `ParseHexFloat32`
  of a `FloatFormat` of `WidthBinary64`, a `*LimitError` of `LimitWidth`. The TypeScript and the
  Python have no type of a 32-bit float, and no such read, so they have no such limit: a caller
  reads to a binary32 through a format of that width. The three part on when it is judged: the
  Java and the Rust before the bounds, and the Go after them. So under a `max` of `0.05`, `0.1` is
  refused for `WIDTH` by the Java's `readFloat` and the Rust's `read_f32`, and for `Max` by the Go's
  `ParseFloat32`. The suite's `binary32` reads to the nearest binary32, so no case asks such a read,
  and no answer of the suite differs ([`surface.md`](surface.md), A refusal).

A reason a port's write gives only for a host value that no value of the suite's shape can state is
named here, and the port's own tests hold it (`conformance/cases/README.md`, The writer's reasons).
Each port gives `WIDTH`, on its `main`, not released, where a format of binary32 is handed a value
of the host's binary64 that no binary32 holds exactly: the TypeScript's float format refuses such a
`number` through its write refusal's `unwritable`, the library's a `NumberTextError` of `WIDTH`;
the Java's `FloatFormat` refuses such a `double` through its `WriteRefusal`'s `unwritable`, the
library's a `NumberTextException` of `WIDTH`; the Python's `FloatFormat` of `width="binary32"`
refuses such a `float` through its write refusal's `unwritable`, the library's a `NumberTextError`
of `WIDTH`, a `ValueError` and no `NumberParserError`; the Rust's `FloatFormat` of
`Width::Binary32` refuses such an `f64` as `NumberParserError::Unwritable` of
`UnwritableReason::Width`; and the Go's `FloatFormat` of `WidthBinary32` refuses such a `float64`
with a `*TextError` of `TextReasonWidth`, `"WIDTH"`, which is no `ParserError`. The Go gives a
`*TextError` of `TextReasonNil`, `"NIL"`, too, where a write is given a nil pointer, which is no
value. None is a writer's reason of the suite.

Every port's float format, on its `main`, not released, judges a float's bound as the suite does
([`surface.md`](surface.md), A float's bound), the TypeScript's but for the rounding twice of a
binary32's bound above. Every port's released 1.0.0 judges the text's exact value. That is a change
of a released answer in every port, in its next minor version, and no difference between ports.

`binary64-text` writes the positive infinity as `.inf` since ltr8-io/ltr8-number#95
([`surface.md`](surface.md), The positive infinity). Every port's helper writes `+.inf` at its
released 1.0.0: the Java's `NumberForms.floatToken`, the TypeScript's `floatText`, the Rust's
`float_text`, the Go's `FormatFloat64` and the Python's `format_float`. Each of the five, and each
port's float format, writes `.inf` on its `main`, not released. That is a change of a released
answer in every port, in its next minor version, and no difference between ports.

## Capability declarations

A port declares each capability of the suite it cannot ask, and its reader skips the cases it
marks: [`conformance/cases/README.md`](../conformance/cases/README.md) lists them.

| Port | Declares it lacks |
|---|---|
| Java | `octets`: every read takes a `CharSequence`, and none takes octets |
| TypeScript | `octets`: every read takes a `string`, and none takes octets |
| Rust | `lone_surrogates`: its text is UTF-8 or bytes, and neither holds one |
| Go | `lone_surrogates`: its text is bytes, and the three that UTF-8 would give a surrogate are no UTF-8; `exponent_past_int32`: its public decimal takes an exponent of an `int32` (above) |
| Python | `octets`: every read takes a `str`, and none takes `bytes` |

The reasons `NAN` and `INFINITY` of a special value the switches leave out mark no capability. Their
cases ask a grammar every port has, of a text every port refuses, and every port gives them on its
`main`, not released, and declares nothing. Nor does a NaN under a bound or a step, refused `NAN`
by a read of a float: its cases ask a read every port has, and every port gives `NAN` on its
`main`, not released, and declares nothing. It is no difference between ports. No capability of
their own marks the cases of a finite text that rounds to an infinity, refused for
`refuse_overflow` by a read without `allow_special_values`; those that give the switch to a
hexadecimal float mark `special_values_switch` (below). They ask a read every port has. Every port
refuses such a text so on its `main`, not released ([`surface.md`](surface.md), A finite text that
rounds to an infinity). It is no difference between ports.

Nor does the answer itself to a special value whole to `rational`, `complex`, `hex-float` and
`hex-float32`, of ltr8-io/ltr8-number#90, refused `NAN` or `INFINITY` without `allow_special_values`
and `SPECIAL_VALUE` with it ([`surface.md`](surface.md), A special value to a read that holds none).
Every port's reader asks the four through a read that takes the five switches,
`allow_special_values` among them, so each can give every case's options as stated. Every port
gives the new answers on its `main`, not released, and its pin holds them:

| Port | `rational` and `complex` | `hex-float` and `hex-float32` |
|---|---|---|
| Java | `NumberGrammar.parseRational` and `parseComplex`; `NumberGrammar.refusal` names a special value whole for every rule (`src/main/java/io/ltr8/number/NumberGrammar.java`, line 397, at `3dc0331`) | `NumberParser.parseHexFloat` and `parseHexFloat32`, by `Rule.HEX_FLOAT` of the same method (`NumberParser.java`, lines 458 and 497) |
| TypeScript | `grammar.parseRational` and `grammar.parseComplex`, and the reads of `rationalFormat` and `complexFormat`, through `judgedRule` (`src/reading.ts`, line 59, at `3760d2c`), which names a special value whole at line 70; at 1.0.0, `CHARACTER`, of the grammar's settings (`src/grammar.ts`, lines 296 to 303) | `readHexFloat` of a float format, through the same `judgedRule` (`src/floatFormat.ts`, line 406); at 1.0.0, `CHARACTER`, by `parser.parseHexFloat` and `parseHexFloat32` (`src/parser.ts`, line 443) |
| Rust | `RationalFormat::read` and `ComplexFormat::read`, and their `read_value` and `read_str` (`src/terms.rs`, lines 134 and 366, at `e7a9489`) | `FloatFormat::read_hex_float` and `read_hex_float32` (`src/format.rs`, lines 906 and 922) |
| Go | `RationalFormat.Parse` and `ParseRationalValue`, and `ComplexFormat`'s `ParseComplexValue` and `ParseString` (`rational.go` and `complex.go`, at `75714b2`) | `ParseHexFloat` and `ParseHexFloat32` of a `FloatFormat` (`reads.go`, lines 374 and 427) |
| Python | `grammar.parse_rational` and `grammar.parse_complex`, and the reads of `RationalFormat` and `ComplexFormat`, through `_judge_rational` and `_judge_complex` (`src/ltr8/number/_grammar.py`, lines 401 and 428, at `4b082c8`), which name a special value whole by `_special`, line 369; before ltr8-io/ltr8-number-python#21, `CHARACTER`, by `_read`, which refuses a text no expression matches at its stop (`_grammar.py`, lines 246 to 248, at `4569d15`) | `FloatFormat.read_hex_float`, of the format's width, through `_judge_hex_float` (`_grammar.py`, line 441), which calls the same `_special`; before that change, `CHARACTER`, by `parser.parse_hex_float` and `parse_hex_float32`, through the same `_read` (`src/ltr8/number/_parser.py`, line 293) |

The capability `special_values_switch` marks the cases of the four whose options give
`allow_special_values`, 1,874 of them, those of `choice-overflow` that give the switch to a
hexadecimal float among them, and a port whose read of one of the four has no switch for the special
values declares it. The Java's `RationalFormat` and `ComplexFormat`, on its `main` and not released,
are such reads: each builds its grammar with no switch for the special values
(`RationalFormat.java`, line 864; `ComplexFormat.java`, line 846), and so answers `NAN` or
`INFINITY` under the rule, as with the switch off. The Java's reader asks every case of the four
through `NumberGrammar` and `NumberParser`, which have the switch, and asks each format only of the
cases whose options the format takes, so it declares nothing: it asks no case of `rational` or
`complex` that gives `allow_special_values` of the format. The Java's `FloatFormat` reads a
hexadecimal float under `allowHexFloats` beside a `number`, and reads `.nan` and the infinities as
a `number`, under `allowNan` and `allowInfinity`: no format of the suite is it, and the Java's
`hex-float` and `hex-float32` are read by `NumberParser`, which has the switch. The TypeScript's,
the Python's, the Rust's and the Go's formats, on each one's `main`, not released, take the
grammar's switches, the special values' among them, so none lacks a switch for the four, and none
declares it.

The capability `rational_terms` marks the `value` cases of `rational` whose terms are not in their
lowest, 11 of them ([`conformance/cases/README.md`](../conformance/cases/README.md), Writing). A
port that has no write of a rational's two terms as given declares it. No port declares it. The
Java, the TypeScript and the Rust write a rational on their `main`, not released, and the
`Rational` of each keeps its terms as given. The Python's `RationalFormat`, on its `main`, not
released, reads to a `Fraction`, and its `write` of a `Fraction` writes the terms the host holds,
reduced; but its `write_value`, of a numerator and a denominator, writes the two terms as given,
`6/4` of 6 and 4. The Go's `RationalFormat`, on its `main`, not released, reads to a `*big.Rat`,
and its `Append` of one writes the lowest terms the host holds; but its `AppendTerms`, of two
`*big.Int` terms, writes them as given. So a reader that writes each `value` case by the write of
two terms asks all 21 `value` cases of `rational`, the 11 above among them. A caller of a port
whose rational reduces, who must keep the terms as read, writes the text read, or reads the terms
by `read_value` in the Python or `ParseRationalValue` in the Go.

The capabilities `allow_leading_zeros` and `refuse_exponent` mark the cases of the two switches of
ltr8-io/ltr8-number#71. The capabilities `digit_bounds` and `decimal_writer` mark the cases of the
bounds on digits and of the writer of ltr8-io/ltr8-number#72. The capability `exponent_past_int32`
marks the cases of `decimal-text` whose value's exponent is 2,147,483,648.

Every port has the switches, the bounds and the writer on its `main`, not released, and pins this
hub's `2d0f2c2`, written to version 3 of the case format, which holds the cases of all five. The
Java, the TypeScript, the Python and the Rust declare none of them, and ask every case they mark: a
`BigDecimal` builds the exponent 2,147,483,648 in the Java, with a scale of -2^31. The Go declares
`exponent_past_int32` alone, as above, and asks every case of the other four.

The capabilities `write_options`, `write_reasons` and `count` are the case format's, of version 3
(`conformance/cases/README.md`, The capabilities). The suite holds them since it moved to that
version. A port declares `write_options` where its write of `int64`, `uint64` or `integer` takes no
options, `write_reasons` where its write's refusal carries no reason or constraint as data, and
`count` where its refusal for a length carries no count. Every port's reader reads version 3, at
this hub's `2d0f2c2`, on its `main`, not released, and declares none of the three. The readers of
the Python, the Rust and the Go are each a reader shared by the ports of its language, with an
adapter of the port's own; the Java and the TypeScript have a reader of their own. Each port's
integer format writes under its options and refuses with its read's refusals, whose constraint or
reason is data, and each port's refusal for a length carries the count: the Java's
`NumberConstraintException` by `count()`, its caller's `ReadRefusal` and `WriteRefusal` each given
it too; the TypeScript's and the Python's `NumberConstraintError` by `count`; the Rust's
`NumberParserError` and the Go's `*ConstraintError` too. A write of an `integer` too long for its
text to be made is given the text's count, as 156 for 10^155 (`integer-writing.integer.long.5`);
and a read refused for `max_length` whose text is within the bound, where the value's digits
written out broke it, is given none, as the case holds none: -1 in the Java and the Go, absent in
the TypeScript, and `None` in the Python and the Rust.

The capabilities `size` and `uint64` mark the cases of the size of an integer and of the read to an
unsigned integer of 64 bits, of ltr8-io/ltr8-number#84. Every port has both on its `main`, not
released, and its pin, `2d0f2c2`, holds their cases, so none declares either, and each asks every
case they mark.

No capability marks the cases of a real alone read as a `complex`. They ask a read every port has,
and every port reads a real alone on its `main`, not released, and declares nothing. By the owner's
ruling a complex number's imaginary part is optional in every port, as the real part is, which
breaks a caller's source in the Java, the TypeScript and the Rust ([`surface.md`](surface.md), A
real alone). It is no difference between ports.
