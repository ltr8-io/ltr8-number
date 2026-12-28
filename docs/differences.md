# Where the ports differ on purpose

A difference between two ports is a defect in one of them unless it is listed here. An entry says
what differs, why, and whether it changes an answer: one that does has a rule in the conformance
suite, named in the entry, so that the suite expects it and nothing else.

Twelve are listed, and five change an answer.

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
- **The Go port reads a `max_length` of 0 as one not set**, and so makes a grammar of the default,
  128. The other ports refuse to make one, since no number has a length of 0. A Go program states
  its options in a struct, whose fields are 0 until they are set, and Go's own packages read a 0
  there as the default. The port cannot tell a 0 that was written from one that was not. A negative
  length is refused, as in every port. The rule is in the same section, over eleven cases.
- **The Go port reads a bound on digits of 0 as one not set**, `MaxIntegerDigits`,
  `MaxDecimalIntegerDigits` and `MaxFractionDigits` of `GrammarOptions` and the writer's
  `MaxIntegerDigits`, for the same reason, and so makes the grammar or the writer as if it were
  unset. The other ports refuse to make one, since each bound is 1 to 1,024. The writer's
  `MaxFractionDigits` of 0 is a setting, rounding to an integer, so it is a `*int` and the Go reads
  it as every port does. These are ltr8-io/ltr8-number#72's, and the Go has none of them yet. The
  Java, the TypeScript and the Python have them on their `main`, not released, and refuse a bound
  of 0. The rule is in the same section, over thirty-four cases.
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
  too: the TypeScript's and the Python's, each on its `main`, not released, write 1 and 3 as `1e+3`.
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
- **The Python's writer of `decimal-text` refuses a text of the same length.** Its `DecimalWriter`,
  on its `main`, not released, refuses with a plain `ValueError`, before any of the text is built, a
  text longer than 2^29 - 24 code points, the TypeScript's limit, on every host alike. Its message
  holds the text's length and the limit, and no constraint names it. The limit is the manager's
  choice for this port, for the TypeScript's reason, so that every host writes the same texts, and
  the owner has not ruled on it. No case gives such a value, so no answer of the suite differs
  ([`surface.md`](surface.md), A write).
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
  is of ltr8-io/ltr8-number#84, and the Java, the TypeScript and the Python have the read on their
  `main`, not released, and no other port yet ([`surface.md`](surface.md), The size of an integer,
  and an unsigned read).
- **The figure of `uint64`'s `RANGE` at its upper end.** A limit's figure is a signed 64-bit
  integer in the Java, the Rust and the Go: `long bound()`, an `i64` and an `int64`, none of which
  holds 2^64 - 1. There the figure of a value past `uint64`'s upper end is the end's raw bits, -1.
  The TypeScript's `bigint` and the Python's `int` hold the end itself. At the lower end every
  port's figure is 0. No case states a figure, so no answer of the suite differs.

A reason a port's write gives only for a host value that no value of the suite's shape can state is
named here, and the port's own tests hold it (`conformance/cases/README.md`, The writer's reasons).
Three are given, each where a format of binary32 is handed a value of the host's binary64 that no
binary32 holds exactly: the TypeScript's float format, on its `main`, not released, refuses such a
`number` through its write refusal's `unwritable`, the library's a `NumberTextError` of `WIDTH`;
the Java's `FloatFormat`, on its `main`, not released, refuses such a `double` through its
`WriteRefusal`'s `unwritable`, the library's a `NumberTextException` of `WIDTH`; and the Python's
`FloatFormat` of `width="binary32"`, on its `main`, not released, refuses such a `float` through its
write refusal's `unwritable`, the library's a `NumberTextError` of `WIDTH`, a `ValueError` and no
`NumberParserError`. None is a writer's reason of the suite.

The Java's own `FloatFormat` judges a float's bound as the suite does since ltr8-io/ltr8-number#93
([`surface.md`](surface.md), A float's bound), and so does the TypeScript's float format, on its
`main`, not released, but for the rounding twice of a binary32's bound above, and the Python's
`FloatFormat`, on its `main`, not released. The Java's released 1.0.0, and the released versions of
the other four ports, judge the text's exact value. That is a change of a released answer in every
port, in its next minor version, and no difference between ports.

`binary64-text` writes the positive infinity as `.inf` since ltr8-io/ltr8-number#95
([`surface.md`](surface.md), The positive infinity). Every port's helper writes `+.inf` at its
released 1.0.0: the Java's `NumberForms.floatToken`, the TypeScript's `floatText`, the Rust's
`float_text`, the Go's `FormatFloat64` and the Python's `format_float`, and each but the Java's, the
TypeScript's and the Python's at its `main` too. Until a port's helper follows, it answers `+.inf`
where the suite states `.inf`. The Java's `floatToken` and `FloatFormat` write `.inf` on its `main`,
and the TypeScript's `floatText` and float format on its, and the Python's `format_float` and
`FloatFormat` on its. That is a change of a released answer in every port, in its next minor
version, and no difference between ports.

## Capability declarations

A port declares each capability of the suite it cannot ask, and its reader skips the cases it
marks: [`conformance/cases/README.md`](../conformance/cases/README.md) lists them.

| Port | Declares it lacks |
|---|---|
| Java | `octets`: every read takes a `CharSequence`, and none takes octets |
| TypeScript | `octets`: every read takes a `string`, and none takes octets |
| Rust | `lone_surrogates`: its text is UTF-8 or bytes, and neither holds one |
| Go | `lone_surrogates`: its text is bytes, and the three that UTF-8 would give a surrogate are no UTF-8 |
| Python | `octets`: every read takes a `str`, and none takes `bytes` |

The reasons `NAN` and `INFINITY` of a special value the switches leave out mark no capability. Their
cases ask a grammar every port has, of a text every port refuses today, so a port gives them once it
reads a commit that holds them, and declares nothing. Nor does a NaN under a bound or a step,
refused `NAN` by a read of a float: its cases ask a read every port has, so a port gives `NAN` once
it reads a commit that holds them, and declares nothing. It is no difference between ports. No
capability of their own marks the cases of a finite text that rounds to an infinity, refused for
`refuse_overflow` by a read without `allow_special_values`; those that give the switch to a
hexadecimal float mark `special_values_switch` (below). They ask a read every port has, so a port
gives the answer once it reads a commit that holds them. Every port but the Java, the TypeScript and
the Python reads such a text as an infinity today, and those three refuse it on their `main`, not
released ([`surface.md`](surface.md), A finite text that rounds to an infinity). It is no difference
between ports.

Nor does the answer itself to a special value whole to `rational`, `complex`, `hex-float` and
`hex-float32`, of ltr8-io/ltr8-number#90, refused `NAN` or `INFINITY` without `allow_special_values`
and `SPECIAL_VALUE` with it ([`surface.md`](surface.md), A special value to a read that holds none).
Every port's reader asks the four through a read made from a grammar of the five switches,
`allow_special_values` among them, so each can give every case's options as stated. Each but the
Java, the TypeScript and the Python answers `CHARACTER` today, at its production's own stop, with
the switch or without it, as the suite it pins asks, and gives the new answers once it reads a
commit that holds them. The Java and the TypeScript give them on their `main`, not released, whose
pins hold them, and the Python on its `main`, not released, whose pin does not:

| Port | `rational` and `complex` | `hex-float` and `hex-float32` |
|---|---|---|
| Java | `NumberGrammar.parseRational` and `parseComplex`; `NumberGrammar.refusal` names a special value whole for every rule (`src/main/java/io/ltr8/number/NumberGrammar.java`, line 397, at `3dc0331`) | `NumberParser.parseHexFloat` and `parseHexFloat32`, by `Rule.HEX_FLOAT` of the same method (`NumberParser.java`, lines 458 and 497) |
| TypeScript | `grammar.parseRational` and `grammar.parseComplex`, and the reads of `rationalFormat` and `complexFormat`, through `judgedRule` (`src/reading.ts`, line 59, at `3760d2c`), which names a special value whole at line 70; at 1.0.0, `CHARACTER`, of the grammar's settings (`src/grammar.ts`, lines 296 to 303) | `readHexFloat` of a float format, through the same `judgedRule` (`src/floatFormat.ts`, line 406); at 1.0.0, `CHARACTER`, by `parser.parseHexFloat` and `parseHexFloat32` (`src/parser.ts`, line 443) |
| Rust | `grammar.parse_rational` and `grammar.parse_complex` (`src/grammar.rs`, lines 72 to 89) | `parser.parse_hex_float` and `parse_hex_float32`, through the grammar's `parse_hex_float` (`src/parser.rs`, line 131) |
| Go | `grammar.ParseRational` and `grammar.ParseComplex` (`grammar.go`, lines 168 to 193) | `parser.ParseHexFloat` and `ParseHexFloat32`, through the grammar's `parse` (`parser.go`, line 211) |
| Python | `grammar.parse_rational` and `grammar.parse_complex`, and the reads of `RationalFormat` and `ComplexFormat`, through `_judge_rational` and `_judge_complex` (`src/ltr8/number/_grammar.py`, lines 401 and 428, at `4b082c8`), which name a special value whole by `_special`, line 369; before ltr8-io/ltr8-number-python#21, `CHARACTER`, by `_read`, which refuses a text no expression matches at its stop (`_grammar.py`, lines 246 to 248, at `4569d15`) | `FloatFormat.read_hex_float`, of the format's width, through `_judge_hex_float` (`_grammar.py`, line 441), which calls the same `_special`; before that change, `CHARACTER`, by `parser.parse_hex_float` and `parse_hex_float32`, through the same `_read` (`src/ltr8/number/_parser.py`, line 293) |

The capability `special_values_switch` marks the cases of the four whose options give
`allow_special_values`, 1,874 of them, those of `choice-overflow` that give the switch to a
hexadecimal float among them, and a port whose read of one of the four has no switch for the special
values declares it. The Java's `RationalFormat` and `ComplexFormat`, on its `main` and not released,
are such reads: each builds its grammar with no switch for the special values
(`RationalFormat.java`, line 864; `ComplexFormat.java`, line 846), and so answers `NAN` or
`INFINITY` under the rule, as with the switch off. The formats are the surface the Java's reader is
to ask; when it asks them for `rational` and `complex`, the Java declares
`special_values_switch` and skips the cases it marks. Its reader asks `NumberGrammar` today, so at
the commit it pins it declares nothing. The Java's `FloatFormat` reads a hexadecimal float under
`allowHexFloats` beside a `number`, and reads `.nan` and the infinities as a `number`, under
`allowNan` and `allowInfinity`: no format of the suite is it, and the Java's `hex-float` and
`hex-float32` are read by `NumberParser`, which has the switch. The Rust and the Go read the four
only through a grammar of the five switches, and declare nothing. The TypeScript's formats, on its
`main`, not released, take the grammar's switches, `allowSpecialValues` among them, so it lacks no
switch for the four and declares nothing. The Python's formats, on its `main`, not released, take
the grammar's switches too, `allow_special_values` among them, so it lacks no switch for the four
either.

The capability `rational_terms` marks the `value` cases of `rational` whose terms are not in their
lowest, 11 of them ([`conformance/cases/README.md`](../conformance/cases/README.md), Writing). A
port whose rational holds its terms reduced writes them reduced, and declares it: Python's
`fractions.Fraction` and Go's `*big.Rat` are such types. No port declares it today. The Java and the
TypeScript write a rational on their `main`, and the `Rational` of each keeps its terms as given.
The Python's `RationalFormat`, on its `main`, not released, reads to a `Fraction`, and its `write`
of a `Fraction` writes the terms the host holds, reduced; but its `write_value`, of a numerator and
a denominator, writes the two terms as given, `6/4` of 6 and 4, so a reader that writes each `value`
case by `write_value` can ask all 21 `value` cases of `rational`, the 11 above among them. The Go
writes no rational on its `main`. A caller of a port that reduces, who must keep the terms as read,
writes the text read.

The capabilities `allow_leading_zeros` and `refuse_exponent` mark the cases of the two switches of
ltr8-io/ltr8-number#71. The capabilities `digit_bounds` and `decimal_writer` mark the cases of the
bounds on digits and of the writer of ltr8-io/ltr8-number#72. The capability `exponent_past_int32`
marks the cases of `decimal-text` whose value's exponent is 2,147,483,648.

The Java has the switches, the bounds and the writer on its `main`, not released. It pins this hub's
`df0ba47`, written to version 3 of the case format, which holds the cases of all five, declares none
of them, and asks every case they mark: a `BigDecimal` builds the exponent 2,147,483,648, with a
scale of -2^31. The TypeScript has them on its `main`, not released, too, and its pin, this hub's
`b055eb9`, holds their cases: it declares none of them, and asks every case they mark. The Python
has them on its `main`, not released, too. The commit of the suite that each port but the Java and
the TypeScript pins holds none of these cases, so none declares any of them. A port whose grammar
lacks a switch, or without the bounds or the writer, declares that capability when it reads a commit
that holds their cases. The Go lacks `exponent_past_int32`, as above, and declares it then too.

The capabilities `write_options`, `write_reasons` and `count` are the case format's, of version 3
(`conformance/cases/README.md`, The capabilities). The suite holds them since it moved to that
version. A port declares `write_options` where its write of `int64`, `uint64` or `integer` takes no
options, `write_reasons` where its write's refusal carries no reason or constraint as data, and
`count` where its refusal for a length carries no count. The Java's reader reads version 3, at this
hub's `df0ba47`, on its `main`, not released, since ltr8-io/ltr8-number-java#38, and declares none
of the three. Its `IntegerFormat` writes under its options and refuses with its read's exceptions,
whose constraint or reason is data, and its own `NumberConstraintException` carries the count, by
`count()`, since that change; its caller's `ReadRefusal` and `WriteRefusal` are each given the count
too. The TypeScript's reader reads version 3 too, at this hub's `b055eb9`, on its `main`, not
released, since ltr8-io/ltr8-number-typescript#25, and declares none of the three. Every other port
pins a commit written to version 2, so none declares them yet. On the Java's
`main` each count is the suite's, since ltr8-io/ltr8-number-java#37: a write of an `integer` too
long for its text to be made is given the text's count, as 156 for 10^155
(`integer-writing.integer.long.5`); and a read refused for `max_length` whose text is within the
bound, where the value's digits written out broke it, is given -1, none, as the case holds none. The
TypeScript's `integerFormat`, on its `main`, not released, writes under its options and refuses with
its read's errors, whose constraint or reason is data, and its `NumberConstraintError` carries
`count`, absent where the value's digits written out broke `maxLength`, and its reader asks its
writes and compares their counts. The Python's `IntegerFormat`, on its `main`, not released,
writes under its options and refuses with its read's errors, whose constraint or reason is data,
and its `NumberConstraintError` carries `count`, `None` where the value's digits written out broke
`max_length`. The Rust's and the Go's `main` has no write of an integer format.

The capabilities `size` and `uint64` mark the cases of the size of an integer and of the read to an
unsigned integer of 64 bits, of ltr8-io/ltr8-number#84. The Java has both on its `main`, not
released, and its pin, `df0ba47`, holds their cases, so it declares neither and asks every case they
mark. The TypeScript has both on its `main`, not released, and its pin, `b055eb9`, holds their
cases, so it declares neither and asks every case they mark. The Python has both on its `main`, not
released. No other port has either. The commit of the suite that each port but the Java and the
TypeScript pins holds none of their cases, so none declares them. A port without them declares each
when it reads a commit that holds their cases.

No capability marks the cases of a real alone read as a `complex`. They ask a read every port has,
of a text every port but the Java, the TypeScript and the Python refuses today, so a port reads them
once it reads a commit that holds them, and declares nothing. The form of a real alone has no
imaginary part, and every port's form but the Java's, the TypeScript's and the Python's has one
always today; each of those three has it optional on its `main`, not released. By the owner's ruling
its imaginary part becomes optional in every port, as the real part is, which breaks a caller's
source in the Java, the TypeScript and the Rust ([`surface.md`](surface.md), A real alone). It is no
difference between ports.
