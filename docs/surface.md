# The questions, and what each port calls them

A port is the same questions in its language's idiom. This is the map: a row is a question asked
of every port, and a column is a port's name for it. An empty cell says the port has no such entry
point. A name a port adds or changes is added or changed here in the same change. Before a port's
first version its names are free; after it, a rename is a major version.

The questions of a read are those of the case format's contract, Judging a case: a read that
raises a refusal, one that answers nothing where it refuses, one that answers whether, a read of a
range of a larger text, the making of a parser from options, the judgement of a value by the
options, why and where a text is refused answered without raising, and a write. A name that is the
platform's own is marked so.

The Rust has one read for each question, which answers a `Result` and raises nothing. Its text is
anything that gives its bytes, a `str` or bytes that may be no UTF-8, and an index counts bytes.

The Go has one read for each question too, which answers an `error` beside the value. Its text is a
`string`, and an index counts bytes.

The Python's read raises, and one whose name begins `try_` answers `None` in place of a refusal. Its
text is a `str`, and an index counts code points, from the start of the whole text where a part of
it is read.

## The grammar

| Question | Java | TypeScript | Rust | Go | Python |
|---|---|---|---|---|---|
| A grammar made from the switches | `NumberGrammar.builder()` ... `.build()` | `numberGrammar(options)` | `NumberGrammar::builder()` ... `.build()` | `NewGrammar(GrammarOptions{...})`, and an `error` | `NumberGrammar(...)`, every option by keyword |
| The five switches | `allowPlusSign`, `allowLeadingPoint`, `allowSeparators`, `allowRadixPrefixes`, `allowSpecialValues` | the same five names, fields of `NumberGrammarOptions` | `allow_plus_sign`, `allow_leading_point`, `allow_separators`, `allow_radix_prefixes`, `allow_special_values` | `AllowPlusSign`, `AllowLeadingPoint`, `AllowSeparators`, `AllowRadixPrefixes`, `AllowSpecialValues`, fields of `GrammarOptions` | `allow_plus_sign`, `allow_leading_point`, `allow_separators`, `allow_radix_prefixes`, `allow_special_values` |
| The two switches of ltr8-io/ltr8-number#71, `allow_leading_zeros` and `refuse_exponent` (below) | `allowLeadingZeros`, `refuseExponent`, on the builder | `allowLeadingZeros`, `refuseExponent`, fields of `NumberGrammarOptions` | `allow_leading_zeros`, `refuse_exponent` | `AllowLeadingZeros`, `RefuseExponent`, fields of `GrammarOptions` | `allow_leading_zeros`, `refuse_exponent` |
| The three bounds on digits of ltr8-io/ltr8-number#72, `max_integer_digits`, `max_decimal_integer_digits` and `max_fraction_digits` (below) | `maxIntegerDigits`, `maxDecimalIntegerDigits`, `maxFractionDigits`, on the builder | the same names, fields of `NumberGrammarOptions` | `max_integer_digits`, `max_decimal_integer_digits`, `max_fraction_digits`, on the builder | `MaxIntegerDigits`, `MaxDecimalIntegerDigits`, `MaxFractionDigits`, fields of `GrammarOptions`, whose 0 is one not set | `max_integer_digits`, `max_decimal_integer_digits`, `max_fraction_digits`, by keyword |
| The grammar of every switch off | `NumberGrammar.JSON` | `JSON_NUMBER_GRAMMAR` | `NumberGrammar::JSON` | `Grammar{}`, the zero value | `NumberGrammar()` |
| The greatest length of a text, in code points, 128 unless it is set and 1,024 at most, which `integer` holds on its value's digits too | `maxLength` | `maxLength`, a field of `NumberGrammarOptions` | `max_length` | `MaxLength`, a field of `GrammarOptions`, whose 0 is one not set | `max_length` |
| The least length of a text, in the same code points | `minLength` | `minLength`, a field of `NumberGrammarOptions` | `min_length` | `MinLength`, a field of `GrammarOptions` | `min_length` |
| The default and the greatest maximum length, as the library answers them | `maxLength()` of each of the five formats, 128 where it is not set, and `maxLengthCeiling()`, 1,024, a `long` | | | `DefaultMaxLength`, 128, and `MaxLengthLimit`, 1,024, as constants | |

Every switch is off unless it is set, and off is RFC 8259's reading. `allow_leading_zeros` admits
leading zeros, which RFC 8259 refuses, and `refuse_exponent` refuses an exponent, which RFC 8259
admits. [`conformance/cases/README.md`](../conformance/cases/README.md), The grammar, states what
each reads, and the suite's capabilities of the same names let a port without one decline its cases.
The names in the table are those each port is to give them. The Java has both switches on its
`main`, not released, as `allowLeadingZeros(boolean)` and `refuseExponent(boolean)` on
`NumberGrammar.builder()` (ltr8-io/ltr8-number-java#29). The TypeScript has both on its `main`, not
released, as fields of `NumberGrammarOptions`, which every format's options extend
(ltr8-io/ltr8-number-typescript#24). The Python has both on its `main`, not released, as
`allow_leading_zeros` and `refuse_exponent`, options by keyword of `NumberGrammar` and of every
format (ltr8-io/ltr8-number-python#21). No other port has them.

### What is ruled of the two switches

The owner, 2026-12-22: "ltr8-number should have an option for accepting leading zeros. and
datetime should have a epoch seconds reader. So its also a question of providing lenient options to
parsers."

The owner, 2026-12-22, of every option of the family: "I accept the allow_ vs refuse_ naming. I
also agree they become syntax refusals."

The owner, 2026-12-22, on the five points that ltr8-io/ltr8-number#71 proposed: "on ltr8-number
recommendations. 1 allow_leading_zeros accept and allow denominator too.  2. refuse_exponent.
agree. 3. agree.  4. agree. 5. accept."

The issue's comment of that day reads the answer so, and this hub holds that reading:

1. `allow_leading_zeros` is accepted, and reaches the denominator of a rational too, a denominator
   of zero still refused.
2. `refuse_exponent` is agreed, and removes the decimal `exponent`, of `e` and `E`, alone: a
   hex-float's `binary-exp` is not reached.
3. No new reason: a text refused only because a switch is off, or because `refuse_exponent` is on,
   is refused with the grammar's own reason and index.
4. `00x1F` is refused, `CHARACTER` at 2, under `allow_leading_zeros` with `allow_radix_prefixes`;
   `00b1`, `00o7` and the signed forms alike.
5. No bound on the digits of a part here. RFC 9651's Decimal, its bounds among it, is
   ltr8-io/ltr8-number#72.

The owner ruled the reason and the index of a denominator of zeros alone under
`allow_leading_zeros` on 2026-12-22, saying of that detail:

> do parsers reject at start or end for things that are rejected. I think the preference should be
> at the start where the exact position is not specific.

By the ruling, a denominator whose run of digits is whole and holds no digit but zero is refused
`CHARACTER` at its first character: `1/0`, `1/00` and `1/00x` are each `CHARACTER` at 2, as they
are with the switch off.

The ruling leaves a run the grammar does not finish, a separator with no digit after it, where the
exact position is specific. This hub reads it so: such a run is refused where the grammar stops,
as any other text, and that is judged before the zeros, so that with `allow_separators` `1/00_` is
`END` at 5. The cases README states the rule and this reading, under Leading zeros, and a number
with no exponent.

### The bounds on digits, and the writer

ltr8-io/ltr8-number#72 proposes three bounds of the grammar on a number's digits as written, and a
writer of an exact decimal to a number of places (A write, below). The names in the tables are the
issue's, those each port is to give them. The Java has the bounds and the writer on its `main`, not
released, by the tables' names (ltr8-io/ltr8-number-java#30, merged at `23a81ee`, which asks the
suite at this hub's `205f6a3`): `maxIntegerDigits`, `maxDecimalIntegerDigits` and
`maxFractionDigits` on `NumberGrammar.builder()`, each 1 to 1,024; `DecimalWriter`, with
`DecimalRounding`; and the constraint `NumberConstraintException.Constraint.MAX_INTEGER_DIGITS`. The
TypeScript has them on its `main`, not released, by the same names
(ltr8-io/ltr8-number-typescript#24): the three bounds among `NumberGrammarOptions`, each 1 to 1,024;
`decimalWriter(options)`, with `DecimalRounding`; and the constraint `'MAX_INTEGER_DIGITS'`. The
Python has them on its `main`, not released, by the same names in its own case
(ltr8-io/ltr8-number-python#21): `max_integer_digits`, `max_decimal_integer_digits` and
`max_fraction_digits`, options by keyword of `NumberGrammar` and of every format; `DecimalWriter`,
whose `rounding` is of the type `Rounding`; and the constraint `'MAX_INTEGER_DIGITS'`. No other
port has a bound or the writer, or either switch of #71.
[`conformance/cases/README.md`](../conformance/cases/README.md), The bounds on digits and Writing,
states what each reads and writes, and the capabilities `digit_bounds` and `decimal_writer` let a
port without them decline their cases.

The owner, 2026-12-22, on the points that ltr8-io/ltr8-number#72 proposed: "On number #72
rulings. 1. agree with recommended. 2. agree syntax. 3. agree character. 4. not sure.. scan can
end on first refusal? 5. agree.  6. agree. 7. agree. 8. agree. 9.agree. 10 agree."

Of point 4, the owner then said, of the reply that a scan refuses at a bound:

> "Refuse. Returning a wrong number silently is the worst thing a parsing library can do"
> completely agree.

The words in quotation marks are the manager's reply to that question, and not the owner's.

Of point 11, the version: "the next version will include all fixes with the version number to be
determined when ready." This hub reads those words, on point 11 as the issue's comment names it,
so: the next version holds #71 and #72, and no number is set for it here.

Point 12 is ltr8-io/ltr8-number#74, value bounds, and no part of this.

This hub reads the ten points so, as the issue proposed them:

1. The library holds RFC 9651's digit bounds, as three bounds of the grammar, each unset unless
   given and each a count of digits as written.
2. A bound is refused as syntax, with a reason and an index.
3. The reason is `CHARACTER`, at the first character past the bound, and no new reason.
4. `scan` refuses at a bound, and does not end before it.
5. The bounds hold `number` and `scan` alone, and not `rational`, `complex`, `hex-float`, a based
   integer or a special value.
6. The value stays as the library reads it: an Integer by `int64`, and a Decimal by `decimal`.
7. The library adds a writer of an exact decimal to places, plain and never with an exponent, with
   `max_fraction_digits`, `min_fraction_digits`, `rounding` and `max_integer_digits`, its text
   stated by the suite in the format `decimal-text`.
8. The roundings are `half_even`, the default, and `half_away_from_zero`.
9. The writer refuses past `max_integer_digits` with the constraint of that name, its figure as
   data and no index.
10. The writer takes no binary float, and each port's README says to convert a float through its
    shortest text.

### What stays open

Nothing here is decided by the Java's merge, and each of these is the owner's:

- Two points raised on ltr8-io/ltr8-number#72 since its rulings, each stated there as open: what a
  writer with `max_integer_digits` unset does with a value of a vast positive exponent, whose text
  has that many digits; and whether the Go's surface gains a constructor of a wider exponent than
  an `int32` (A write, below).
- ltr8-io/ltr8-number#74, the two constraints on the digits of a number's value.
- ltr8-io/ltr8-number#78, what the writer does with a value of more places than it writes: rounds
  it, refuses it, or leaves it to the caller. The owner gave leave to raise it, and nothing in it
  is ruled. It is proposed to be settled before any port releases the writer.
- Whether the grammar states a form that admits NaN apart from the infinities, as the Java's
  `FloatFormat` does on its `main`, not released, by `allowNan` and `allowInfinity`. The grammar
  has the one switch `allow_special_values`, and the reasons `NAN` and `INFINITY` serve either form.
- The version. The owner, on #72: "the next version will include all fixes with the version number
  to be determined when ready." No number is set for it here, and the Java sets none.

#71 and #72 stay open until their fix is released, as an issue of code does. Every port has both
on its `main`, not released.

What the issue leaves unstated, this hub has chosen, and the cases README lists it under The
choices: the range of the writer's `max_integer_digits`, that of `min_fraction_digits` with
`max_fraction_digits` unset, and a scan at a separator after the last digit a bound admits.

## The formats of a text

| Question | Java | TypeScript | Rust | Go | Python |
|---|---|---|---|---|---|
| `number`: a raising read | `parse` | `grammar.parse` | `grammar.parse`, a `Result` | `grammar.Parse`, the form and an `error` | `grammar.parse` |
| `number`: a read that answers nothing where it refuses | `tryParse` | `grammar.tryParse` | `.ok()` of the `Result`, the language's | | `grammar.try_parse`, which answers `None` |
| `number`: whether | `isValid` | `grammar.isValid` | `.is_ok()` of the `Result`, the language's | `grammar.Valid` | `grammar.is_valid` |
| `rational`: raising, answering nothing, whether | `parseRational`, `tryParseRational`, `isRational` | `grammar.parseRational`, `grammar.tryParseRational`, `grammar.isRational` | `grammar.parse_rational`, and the language's `.ok()` and `.is_ok()` | `grammar.ParseRational` | `grammar.parse_rational`, `grammar.try_parse_rational` |
| `complex`: raising, answering nothing, whether | `parseComplex`, `tryParseComplex`, `isComplex` | `grammar.parseComplex`, `grammar.tryParseComplex`, `grammar.isComplex` | `grammar.parse_complex`, and the same two | `grammar.ParseComplex` | `grammar.parse_complex`, `grammar.try_parse_complex` |
| `hex-float`: whether a text has the form, whatever its value | `isHexFloat` | `grammar.isHexFloat` | | | |
| `scan`: where the number opening a text ends | `scan(text, begin, end)`: the end, or the complement of the index it refuses at | `grammar.scan(text, from)`, `grammar.tryScan` | `grammar.scan(text)`: the end, in a `Result` | `grammar.Scan(text)`, and `grammar.ScanBytes(text)` of a `[]byte`: the end, and an `error` | `grammar.scan`, `grammar.try_scan`: the end, as an index into the whole text |
| A read of a range of a larger text | an overload `(text, begin, end)` of every entry point | `from` and `to` of every read of the grammar and of each format, an index counting from the whole text's start, on its `main`, not released; at 1.0.0 `scan`'s `from` alone | a slice of the text or of its bytes, whose start an index counts from | a slice of the text, whose start an index counts from | `pos` and `endpos` of every read, as the standard library's `re` takes them; an index counts from the whole text's start |
| Why and where a text is refused, answered without raising |  | none on its `main`, not released, but the error each read throws; at 1.0.0 `grammar.refusal`, `grammar.rationalRefusal`, `grammar.complexRefusal`, `grammar.scanRefusal`, the same data | the `Err` of every read | the `error` of every read |  |

### A real alone

A `complex` reads a real number alone, `42` or `3.14`, as a complex number whose imaginary part is
zero, by the owner's ruling. The manager asked whether a switch should admit it, off where unset to
keep the released reading. The owner:

> "Should a bare real be a complex" agree that it should read it. I think just update the hub to
> allow it. If the only reason for a switch if for current compatibility.. then no switch is
> required and its a fault in the library.

The words in quotation marks are the question, as the owner quoted it.

So no option admits it, and every port reads it. That a released port refuses it is a fault of that
port, fixed in its next version, with the change to its form below. No version is set here.
[`conformance/cases/README.md`](../conformance/cases/README.md), A real alone, states what it is: an
integer or a decimal as `number` reads it under the same switches, and no based integer, hexadecimal
float, special value or rational. Its form is `real`, and `real_sign` where the text opens with a
sign, and its exact value has an imaginary part of 0, exponent 0. Each port's `isComplex`, or its
read that answers whether, answers true for `42`. A caller who asks which kind a text is asks
`number` first where no bound on digits is set; with a bound, a text that `number` refuses and
`complex` reads as a real alone is a number past its bound (the cases README, A real alone).

Point 5 of the ruling on ltr8-io/ltr8-number#72 has the bounds on digits hold `number` and `scan`
alone, and was agreed when every `complex` had a unit. The manager asked the owner whether the
bounds should now hold a real alone read as a `complex`, and recommended leaving them on `number`
and `scan` alone for now. The owner:

> agree.. leave it as is for now.

So, for now, the bounds on digits hold `number` and `scan` alone and no `complex`, a real alone
included: under a `max_integer_digits` of 3, `number` refuses `1234`, `CHARACTER` at 3, and
`complex` reads it as a real alone. The cases README's advice stands with it. It is looked at again
if a caller needs the parts of a complex bounded, and then the consistent rule would be to bound
every magnitude of a complex, not a real alone only.

The cases README now states the zero of a part not written, unscaled 0 and exponent 0, of no
sign, for either part, and so for the real part of an imaginary alone, which every port already
reads. No case states a conversion, so each port is to check its own against it.

The names in the table above are unchanged. The type of the form changes. A real alone has no
imaginary part, and its form holds none, but every port's form at its released 1.0.0 has one
always, the Go's by its documentation alone; the `main` of the Java, of the TypeScript and of the
Python, not released, has made it optional.
The owner ruled:

> any breaking changes should be made at this stage and just recorded. make imaginary optional.

So the imaginary part of a complex form is optional in every port, as the real part is, and in the
way the real part is:

| Port | The imaginary part today | The imaginary part it becomes | The real part, as it is |
|---|---|---|---|
| Java | `String imaginaryMagnitude`, a component of `record ComplexForm`, at 1.0.0; its `main`, not released, has the `Optional<String>` it becomes | `Optional<String> imaginaryMagnitude` | `Optional<String> realMagnitude` |
| TypeScript | `readonly imaginaryMagnitude: string`, of `interface ComplexForm`, at 1.0.0; its `main`, not released, has the optional field it becomes | `readonly imaginaryMagnitude?: string` | `readonly realMagnitude?: string` |
| Rust | `ComplexForm::imaginary(&self) -> &'t str` | `imaginary(&self) -> Option<&'t str>` | `real(&self) -> Option<&'t str>` |
| Go | `ComplexForm.Imaginary() string` | `Imaginary() string`, the empty string where no imaginary part is written | `Real() string`, the empty string where no real part is written |
| Python | `ComplexForm.imag: str`, at 1.0.0; its `main`, not released, has the `str \| None` it becomes | `imag: str \| None` | `real: str \| None` |

It breaks a caller's source. In the Java, the TypeScript and the Rust, a caller's source that takes
the part as it is typed today no longer compiles. In the Python, a caller's code still loads, but a
type checker refuses code that takes `imag` for a `str`, and that code fails on a real alone. In
the Go, the signature is unchanged and the source compiles, but `Imaginary()` may now be empty. The
rule this document opens with makes a rename after a port's first version a major version; by the
owner's ruling this break is made now, and recorded: here, and in each port's `CHANGELOG.md` when
the port makes it.

## The typed reads

| Question | Java | TypeScript | Rust | Go | Python |
|---|---|---|---|---|---|
| A parser made from a grammar and options | `IntegerFormat.builder()`, `DecimalFormat.builder()` or `FloatFormat.builder()` ... `.readRefusal(r)` ... `.build()`, each of the grammar's switches on its own builder, and of no `NumberGrammar` | `integerFormat(options)`, `decimalFormat(options)` or `floatFormat(options)`, each of the grammar's switches and lengths among its options, and of no `NumberGrammar`; `STANDARD_INTEGER_FORMAT`, `STANDARD_DECIMAL_FORMAT` and `STANDARD_FLOAT_FORMAT` of no option | `NumberParser::builder(grammar)` ... `.build()`; `NumberParser::new(grammar)` of no option | `NewParser(grammar, ParserOptions{...})`, and an `error`; `Parser{}` of no option | `IntegerFormat(...)`, `DecimalFormat(...)`, `FloatFormat(...)`, `RationalFormat(...)` or `ComplexFormat(...)`, the grammar's options and the format's own by keyword, `read_refusal` and `write_refusal` among them, and of no `NumberGrammar`; `IntegerFormat.STANDARD` and the same of each, of no option |
| Whether a decimal that is an integer reads as one | `allowIntegralDecimals`, of `IntegerFormat` | `allowIntegralDecimals`, of `integerFormat` | `allow_integral_decimals` | `AllowIntegralDecimals`, a field of `ParserOptions` | `allow_integral_decimals`, of `IntegerFormat` |
| Whether a text that rounds to an infinity is refused, for the reads of a `number` to a float, where `allow_special_values` is set; without it, and always for a hexadecimal float, it is refused whatever this is (below) | `refuseOverflow`, of `FloatFormat` | `refuseOverflow`, of `floatFormat` | `refuse_overflow` | `RefuseOverflow`, a field of `ParserOptions` | `refuse_overflow`, of `FloatFormat` |
| The bounds and the step | `min`, `exclusiveMin`, `max`, `exclusiveMax`, `multipleOf`, each in the format's own type; `FloatFormat` has no `multipleOf` | the same five names, fields of `NumberConstraintOptions`, which each format's options extend: a `Decimal` or a `bigint` of `integerFormat` and `decimalFormat`, and a `number` too of `floatFormat` | `min`, `exclusive_min`, `max`, `exclusive_max`, `multiple_of`, each given a `NumberBound`: an integer, a `BigInt` or a `BigDecimal` | `Min`, `ExclusiveMin`, `Max`, `ExclusiveMax`, `MultipleOf`, each a `*Decimal` | `min`, `exclusive_min`, `max`, `exclusive_max`, `multiple_of`, each an `int` or a `Decimal` |
| Options that make no parser | `IllegalArgumentException` from `build()` | `RangeError` from the format's factory; `numberOptionViolations(options)`, a list of `NumberOptionViolation`, each of a `NumberOptionRule`, `'OUT_OF_RANGE'` or `'CONFLICT'`, which judges the bounds, the size and the width, and not the grammar's options | `BuildError` from `build()` | the `error` of `NewParser` | `ValueError`, or `TypeError` for a wrong type |
| `int64` | `IntegerFormat.readLong` | `readInt64`, `tryReadInt64`, of `integerFormat`, a `bigint` | `parser.parse::<i64>` | `parser.ParseInt64` | `IntegerFormat.read_int64`, `try_read_int64`, an `int` |
| `uint64`, of ltr8-io/ltr8-number#84, which the Java, the TypeScript and the Python have on their `main`, not released, and no other port yet; the other names are suggestions (The size of an integer, and an unsigned read) | `IntegerFormat.readUnsignedLong`, a `long` of the raw bits | `readUint64`, `tryReadUint64`, of `integerFormat`, a `bigint` | `parser.parse::<u64>` | `parser.ParseUint64`, a `uint64` | `IntegerFormat.read_uint64`, `try_read_uint64`, an `int` |
| `integer` | `IntegerFormat.readBigInteger` | `read`, `tryRead`, of `integerFormat`, a `bigint` | `parser.parse::<BigInt>` | `parser.ParseBigInt`, a `*big.Int` | `IntegerFormat.read`, `try_read`, an `int` |
| `binary64` | `FloatFormat.readDouble` | `read`, `tryRead`, of `floatFormat`, a `number` | `parser.parse::<f64>` | `parser.ParseFloat64`, a `float64` | `FloatFormat.read`, `try_read`, a `float` |
| `binary32` | `FloatFormat.readFloat` of a format of `Width.BINARY32`, a `float` | `read`, `tryRead`, of a `floatFormat` of `width: 'BINARY32'`, a `number` | `parser.parse::<f32>`, an `f32` | `parser.ParseFloat32`, a `float32` | `read`, `try_read`, of a `FloatFormat` of `width="binary32"`, a `float` |
| `hex-float` | `FloatFormat.readDouble` under `allowHexFloats`, a `double`, which reads a `number` too; a format of `allowHexFloats` and `allowRadixPrefixes` both is not built | `readHexFloat`, `tryReadHexFloat`, of `floatFormat`, a `number` | `parser.parse_hex_float`, an `f64` | `parser.ParseHexFloat`, a `float64` | `FloatFormat.read_hex_float`, `try_read_hex_float`, a `float` |
| `hex-float32` | `FloatFormat.readFloat` of `Width.BINARY32` under `allowHexFloats`, a `float`, which reads a `number` too; a format of `allowHexFloats` and `allowRadixPrefixes` both is not built | `readHexFloat`, `tryReadHexFloat`, of a `floatFormat` of `width: 'BINARY32'`, a `number` | `parser.parse_hex_float32`, an `f32` | `parser.ParseHexFloat32`, a `float32` | `read_hex_float`, `try_read_hex_float`, of a `FloatFormat` of `width="binary32"`, a `float` |
| `decimal` | `DecimalFormat.readBigDecimal` | `read`, `tryRead`, of `decimalFormat`, a `Decimal` | `parser.parse::<BigDecimal>` | `parser.ParseDecimal`, a `Decimal` | `DecimalFormat.read`, `try_read`, a `Decimal` |
| `rational` and `complex`: the terms or the parts handed to a caller's value function, called only where the text is read | `readValue(text, value)` and `tryReadValue`, an `Optional`, of `RationalFormat`, given a `RationalValue`, and of `ComplexFormat`, given a `ComplexValue`; where the function answers null, each throws a `NullPointerException` whose message is `the value function answered null` | `readValue(text, value)` and `tryReadValue` of `rationalFormat` and `complexFormat`; where the function answers `null` or `undefined`, each throws a `TypeError` | `read_value` and `try_read_value` of `RationalFormat` and `ComplexFormat`, a `Result` and an `Option` of the function's own type | `ParseRationalValue` and `TryParseRationalValue`, `ParseComplexValue` and `TryParseComplexValue`, the function's value and an `error` or a `bool` | `read_value` and `try_read_value` of `RationalFormat` and `ComplexFormat`; where the function answers `None`, each raises a `TypeError` |
| An integer of -(2^53 - 1) to 2^53 - 1, which the suite has no format for |  | `readSafeInteger`, `tryReadSafeInteger`, of `integerFormat`, a `number` |  |  |  |
| Why and where a text is refused, answered without raising | none: each format's own `ReadRefusal`, given to its builder by `readRefusal`, `ReadRefusal.throwing()` until given, answers the exception the read throws, handed the text, the range, the format and why, by `syntax`, `length`, `bound` and `limit` among its methods | none: each format's own `readRefusal`, an object of methods, the library's `INTEGER_READ_REFUSAL` and the rest until given, answers the error the read throws, handed the text, the range, the format and why, by `syntax`, `length`, `bound` and `limit` among its methods | the `Err` of every read | the `error` of every read | none: each format's own `ReadRefusal`, given as `read_refusal`, the format's `DEFAULT_READ_REFUSAL` until given, answers the exception the read raises, handed the text, the range, the format and why, by `syntax` and `length`, and by `size`, `bound`, `constraint` and `limit` of the formats that have them |
| The judgement of a value by the options |  | none on its `main`; `parser.violation(value)` at 1.0.0 |  |  |  |

The Java's column is its `main`'s, not released. Its 1.0.0 reads by `NumberParser`, `parseLong` and
the rest, and binds a `NumberRefusal` by the type a read answers; its `main` holds both
package-private. The TypeScript's column is its `main`'s, not released, too
(ltr8-io/ltr8-number-typescript#24). Its 1.0.0 reads by `numberParser(options)`, with
`parseSafeInteger`, `parseInt64`, `parseBigInt`, `parseDecimal`, `parseNumber`, `parseBinary32`,
`parseHexFloat` and `parseHexFloat32`, a `tryParse...` and a `...Refusal` of each, whose refusal is
frozen data, and `parser.violation(value)`; its `main` has none of them. The Python's column is its
`main`'s, not released, too (ltr8-io/ltr8-number-python#21). Its 1.0.0 reads by
`NumberParser(grammar, ...)`, with `parse_int`, `parse_int64`, `parse_decimal`, `parse_float`,
`parse_float32`, `parse_hex_float` and `parse_hex_float32`, and a `try_parse_...` of each; its
`main` has none of them.

A value function may not answer null (ltr8-io-standards `docs/project-model.md`, A format, The
reads). So in the Java, the TypeScript and the Python a try read through one answers its none,
an empty `Optional`, `undefined` or `None`, only of a text refused, and the function is not called
for it. The Rust and the Go tell a value from a refusal by their types.

No port reads to a binary128 or a binary256, `float128` and `float256`, and that is a decision on
what the library is for: [`conformance/cases/README.md`](../conformance/cases/README.md), A float,
has the reasons. The form of a `number` holds a text past the greatest binary64 whole. `decimal`
gives its exact value, its exponent held to decimal128's: that covers the range of a binary128,
and not that of a binary256.

### The size of an integer, and an unsigned read

ltr8-io/ltr8-number#84 proposes two things in every port: a size of an integer, one option of two
parts, `bits` and `signed`; and a read and a write of an unsigned 64-bit value to a host type. The
owner, of the issue:

> the issue #84 looks good and I agree with the limits.

The manager then asked: "Do you take the recommendation on all twelve points of issue 84, including
points 6 and 10?" The owner:

> yes.. take the recommendation on all twelve points

This hub reads the twelve points so, as the issue recommended them:

1. One option, `size`, of `bits` and `signed`, unset where not given. The names below are
   suggestions, settled in each port's pull request.
2. The integer reads alone judge it, `int64`, `uint64` and `integer`; a parser's other reads take
   it and read as with none.
3. A value outside the size is refused as a constraint of its own, `SIZE`.
4. The refusal carries the bits as its figure, and the signedness in a field of its own, and names
   no end.
5. The order: after the text's refusals, `SPECIAL_VALUE` and `DECIMAL`; before an `integer`'s
   `max_length` on its value's digits, `RANGE`, the bounds and the step.
6. No parser is made for `bits` of 0 or below, `bits` past the ceiling, a bound outside the size's
   range, or no multiple of the step within both.
7. The ceiling is 3,401 bits, signed and unsigned: 2^3401 has 1,024 digits, a bound's most.
8. A refusal made early, from the value's digits, is still `SIZE`.
9. Every port reads and writes an unsigned 64-bit value to a host type by a read and a write of its
   own name, and the suite has a format `uint64`. The Java answers a `long` of the raw bits, stated
   in [`differences.md`](differences.md). No size changes what a signed read or write answers.
10. The figure of an unsigned read's `RANGE` at its upper end, where a limit's figure is a signed
    64-bit integer, is its raw bits, -1.
11. A read to a host type narrower than the size meets `RANGE`, as with no size, and building the
    parser refuses nothing for it.
12. The suite's cases and capabilities as the issue gives them, the size an object of two keys in
    a case's `options`.

These points leave nine readings unstated, and the hub made each. They are listed at the end of
[`conformance/cases/README.md`](../conformance/cases/README.md), The size of an integer. Readings 1
and 2 go past the letter of point 6: an exclusive bound one past a size's end makes no parser, and
nor do bounds that leave no value inside the size. The owner kept both on 2026-12-27, in a comment
on ltr8-io/ltr8-number#84 (https://github.com/ltr8-io/ltr8-number/issues/84#issuecomment-8113357141). Readings 3 to 9 are this hub's own, and the owner has not ruled
on them.

[`conformance/cases/README.md`](../conformance/cases/README.md), The size of an integer and Typed
reads, states what each reads, and the capabilities `size` and `uint64` let a port without them
decline their cases. Every port has both on its `main`, not released, and declares neither.
`SIZE` is a new constraint, and `uint64` a new read, so
each port adds them in its next minor version, released by every port together, and not in a patch
(this hub's `CLAUDE.md`, Versions). No version is set here.

The names the issue suggests, each settled in that port's pull request:

| Question | Java | TypeScript | Rust | Go | Python |
|---|---|---|---|---|---|
| The size, of `bits` and `signed` | `size(int bits, boolean signed)` on the parser's builder, or `size(IntegerSize)`, with `IntegerSize.signed(64)` and `IntegerSize.unsigned(64)` | `size: { bits: 64, signed: false }`, a field of `IntegerFormatOptions` | `.size(IntegerSize { bits: 64, signed: false })` on `NumberParser::builder(grammar)` | `Size IntegerSize`, a field of `ParserOptions`, of `Bits` and `Signed`, whose `Bits` of 0 is one not set, as `MaxLength`'s 0 is | `size=IntegerSize(bits=64, signed=False)` by keyword, an immutable and hashable class of two slots |
| `uint64`: the read | `readUnsignedLong`, after the JDK's `Long.parseUnsignedLong`, a `long` of the raw bits; and `readUnsignedInt`, an `int` of them | `readUint64`, `tryReadUint64`, of `integerFormat`, a `bigint` of 0 to 2^64 - 1 | `parser.parse::<u64>`, `FromNumber` implemented for `u64` | `parser.ParseUint64`, a `uint64` | `IntegerFormat.read_uint64`, `try_read_uint64`, an `int` of 0 to 2^64 - 1 |
| An unsigned write, where the port writes an integer | `writeUnsigned(StringBuilder, long)` and `writeUnsigned(StringBuilder, int)`, after `Long.toUnsignedString` | `write(value)` of `integerFormat`, a `bigint`, writes the value | the write of a `u64` | the write of a `uint64` | `write(value)` of `IntegerFormat`, an `int`, writes the value |

A value outside the size is refused with the port's constraint refusal, named as every constraint
is, for its option in the port's casing: `SIZE` in the Java's. Its figure is the bits, where a
length's figure is today: `bound()` in the Java, `bound` in the TypeScript, the Rust and the Python,
and `Bound` in the Go. The signedness is a field each port adds beside it, named in its pull
request: `signed()` in the Java, and `signed` in the TypeScript and the Python, on their `main`. The
refusal names no end, since the value's sign, which the caller holds in its text, says which: a
negative value is past the lower end, and any other past the upper.

The figure of `uint64`'s `RANGE` is the end of its range the value is past, 0 or 2^64 - 1. The
upper end has no place in a figure that is a signed 64-bit integer, the Java's `long bound()`, the
Rust's `i64` and the Go's `int64`, and there it is the end's raw bits, -1. The TypeScript's
`bigint` and the Python's `int` hold the end itself, `2n**64n - 1n` and 2^64 - 1. The index is the
number's first character, as `int64`'s is.

The suite states reads, and none of its formats writes an integer, so no case states a write. What
a write answers:

- An unsigned write writes the number its bits hold: the Java's `writeUnsigned` of the `long` -1
  writes `18446744073709551615`, as the JDK's `Long.toUnsignedString(-1L)` does.
- No size changes what a signed read or write answers, but to refuse a value outside it for `SIZE`.
  On the Java's `main`, not released, `IntegerFormat.write(StringBuilder, -1L)` writes `-1`, or is
  refused as `SIZE` under an unsigned size; it never writes `18446744073709551615`. A `long` of -1
  written as that because of a builder's setting would be a wrong number, and silent. A raw-bits
  write is asked for by its own name at the call.
- A write under a size, where a port's configured parser writes as well as reads, refuses a value
  outside the size as a read does. Whether a library's configured object writes is open, on
  ltr8-io/ltr8-io-standards#99.

An unsigned value of 8 or 16 bits is held as itself by a wider signed type, and one of 32 by a
64-bit type, so in the Java a read of a `short`, an `int` or a `long` serves them. Narrower reads,
signed and unsigned, stay each port's own: the suite has no format for them.

## A refusal

| Question | Java | TypeScript | Rust | Go | Python |
|---|---|---|---|---|---|
| A text refused | `NumberSyntaxException` | `NumberSyntaxError` | `NumberParserError::Syntax` | `*SyntaxError` | `NumberSyntaxError` |
| Why, and where | `reason()`, `index()` | `reason`, `index` | `reason`, `index` | `Reason`, `Index` | `reason`, `index` |
| The reasons | `CHARACTER`, `END`, `DECIMAL`, `SPECIAL_VALUE` | the first four, as strings; `'RANGE'` is a limit | `Reason`: `Character`, `End`, `Decimal`, `SpecialValue`; `Range` is a limit | `ReasonCharacter`, `ReasonEnd`, `ReasonDecimal`, `ReasonSpecialValue`, whose text is the suite's; `RANGE` is a limit | the first four, as strings, whose type is `Reason`; `RANGE` is a limit |
| The two reasons of a special value the switches leave out, and `NAN` of a NaN under a bound (below) | `NAN`, `INFINITY` | `'NAN'`, `'INFINITY'` | `Reason::Nan`, `Reason::Infinity` | `ReasonNaN`, `ReasonInfinity`, whose text is `NAN`, `INFINITY` | `NAN`, `INFINITY`, of `Reason` |
| A value the options refuse, or a text of a length they refuse | `NumberConstraintException` | `NumberConstraintError` | `NumberParserError::Length` of a length, `::Size` of a size, `::MaxIntegerDigits` of the writer, and `::Constraint` of a bound, the step and `refuse_overflow` | `*ConstraintError` | `NumberConstraintError` |
| Which option | `constraint()`: the option's name in upper case, `EXCLUSIVE_MIN`, `MIN_LENGTH`, `MAX_LENGTH`, `REFUSE_OVERFLOW`, and the bounds | `constraint`, the same names, as strings; `'REFUSE_OVERFLOW'` is a constraint, and `'EXPONENT'` is a limit | `constraint`, a `Constraint`: the option's name in the language's case, `ExclusiveMin`, `MinLength`, `MaxLength`, `RefuseOverflow`; `Exponent` is a limit | `Constraint`, whose text is the field's name: `ExclusiveMin`, `MinLength`, `MaxLength`, `RefuseOverflow`; `Exponent` is a limit | `constraint`: the option's name in upper case, as a string, `EXCLUSIVE_MIN`, `MIN_LENGTH`, `MAX_LENGTH`, `REFUSE_OVERFLOW`, whose type is `Constraint`; `EXPONENT` is a limit |
| The figure of the option broken, and what a length counted | `bound()`, a `long`: the `minLength` or `maxLength` of a length, a size's bits, and the writer's `maxIntegerDigits`; -1 for a bound, the step and a switch. `count()`, the code points of the text a length refused, -1 for every other constraint and for an integer whose digits written out broke `maxLength`; and `signed()`, of a size | `error.bound?`, a `number`: the figure of a length, a size's bits, and the writer's `maxIntegerDigits`; absent for a bound, the step and a switch. `error.count?`, the code points of the text a length refused, absent for every other constraint and for an integer whose digits written out broke `maxLength`; and `error.signed?`, of a size | `Length { constraint, count, bound }`: `bound` the length in force, a `u64`, and `count` the code points, an `Option<u64>`, `None` where the digits of an integer written out broke `max_length`; `Size { bits, signed }`; `MaxIntegerDigits { bound }`; and `Constraint { constraint }`, of no figure | `Bound`, an `int64`: the figure of a length, a size's bits, and the figure of `MaxIntegerDigits`; -1 for every other constraint. `Count`, the code points of the text a length refused, -1 for every other constraint and where `Digits` is set, which says the bound counts the digits of an integer's value; and `Signed`, of a size | `error.bound`, an `int`: the figure of a length, a size's bits, and the writer's `max_integer_digits`; `None` for a bound, the step and a switch. `error.count`, the code points of the text a length refused, `None` for every other constraint and for an `int` whose digits written out broke `max_length`; and `error.signed`, of a size |
| A value past a limit no option moves | `NumberLimitException`, an `IllegalArgumentException` through the base | `NumberLimitError`, a `RangeError` | `NumberParserError::Limit` | `*LimitError` | `NumberLimitError`, a `NumberParserError` |
| Which limit, its figure and where | `limit()`: `EXPONENT`, `RANGE`, `WIDTH`; `long bound()`; `index()` | `error.limit`: `'EXPONENT'` or `'RANGE'`; `error.bound`, a `bigint`; `error.index?`, absent for none | `NumberParserError::Limit { limit, bound, index }`: `limit`, a `Limit`, `Exponent`, `Range` or `Width`; `bound`, an `i64`; `index`, an `Option<usize>` | `Limit`: `LimitExponent`, `LimitRange`, `LimitWidth`, whose text is `EXPONENT`, `RANGE`, `WIDTH`; `Bound`, an `int64`; `Index` | `limit`, `EXPONENT` or `RANGE`, whose type is `Limit`; `bound`, an `int`; `index`, an `int` or `None` |
| The figure and the index of each | `EXPONENT`: -6,176 or 6,144, and index -1; `RANGE`: the end of the read type's range the value is past, `Long.MIN_VALUE` or `Long.MAX_VALUE` of a `long`, and the number's first character; `WIDTH`: 32, and the number's first character | `'EXPONENT'`: `-6176n` or `6144n`, and no index; `'RANGE'`: `-(2n**63n)` or `2n**63n - 1n` by the sign, and the number's first character; of `readSafeInteger`, `'RANGE'` with `-(2n**53n - 1n)` or `2n**53n - 1n`, and the number's first character | `Exponent`: -6,176 or 6,144, and no index; `Range`: `i64::MIN` or `i64::MAX` by the sign, and the number's first byte, 0; `Width`: 32, and the number's first byte, 0 | `LimitExponent`: -6,176 or 6,144, and index -1; `LimitRange`: `math.MinInt64` or `math.MaxInt64` by the sign, and the number's first byte; `LimitWidth`: 32, and the number's first byte | `EXPONENT`: -6,176 or 6,144, and index `None`; `RANGE`: -2^63 or 2^63 - 1 by the sign, and the number's first character |
| A caller's own refusal of a limit, and what it is handed | `limit` of a format's `ReadRefusal`, of `IntegerFormat`, `DecimalFormat`, `FloatFormat` and `ComplexFormat`, handed the text, the range, the format, the `Limit`, its figure as a `long`, and the `int` index the exception names; and of a `WriteRefusal`, of `DecimalFormat` and `ComplexFormat`, handed the text, the format, the limit, its figure and the index, -1 | `limit` of a format's `readRefusal`, of the integer, the decimal and the complex formats, handed the text, the range, the format, the limit, its figure as a `bigint`, and the index the error holds, a `number` of the integer's and `number \| undefined` of the others'; and of a `writeRefusal`, of the decimal and the complex formats, handed the text, the format, the limit, its figure and the index, `undefined` | none: no read or write takes a caller's refusal, and the error carries the figure and the index | `Limit` of a format's `ReadRefusal`, a field of its options, of `IntegerFormat`, `DecimalFormat`, `FloatFormat` and `ComplexFormat`, handed the text, the range, the format, the limit, its `Bound` and its `Index`, an `int`; and of a `WriteRefusal`, of `DecimalFormat` and `ComplexFormat`, handed the text, the format, the limit, its figure and the index, -1 | `limit` of a format's `ReadRefusal`, of `IntegerFormat`, `DecimalFormat` and `ComplexFormat`, handed the text, `pos`, `endpos`, the format, the limit, its figure and the index the error holds, an `int` of the integer's and `int \| None` of the others'; and of a `WriteRefusal`, of `DecimalFormat` and `ComplexFormat`, handed the text, the format, the limit, its figure and the index, `None`; the library's own `DEFAULT_READ_REFUSAL` and `DEFAULT_WRITE_REFUSAL` take the index too |
| Every refusal of a parse | `NumberParserException`, sealed and abstract, an `IllegalArgumentException`: the syntax, constraint and limit kinds, and no other | `NumberParserError`, the type `NumberSyntaxError \| NumberConstraintError \| NumberLimitError`, and `isNumberParserError(e)`, a guard that stands for catching the base: `instanceof` narrows over the union, and a later minor version may add a kind, so a caller keeps a default arm | `NumberParserError`, the enum of `Syntax`, `Length`, `Size`, `Constraint`, `MaxIntegerDigits`, `Limit` and `Unwritable`, `#[non_exhaustive]`, so a `match` on it has an arm for the rest | `ParserError`, an interface that `*SyntaxError`, `*ConstraintError` and `*LimitError` alone implement, the target of `errors.As`; a type switch over it has a `default` | `NumberParserError`, a `ValueError`: a `NumberSyntaxError`, a `NumberConstraintError` or a `NumberLimitError`, and no other |

In every port, `refuse_overflow` is refused as a constraint of its own name, and `RANGE` and
`EXPONENT` as limits, by the owner's rule of 2026-12-16 (ltr8-io-standards `docs/limits.md`). A
later version may add a kind of refusal, as it may a reason, so a caller keeps a default arm.

The Java, the Rust and the Go have a third limit, `WIDTH`, of a read to a 32-bit float through a
float format of binary64: the Java's `readFloat` of a `FloatFormat` of `Width.BINARY64`, the Rust's
`read_f32` and `read_hex_float32` of a `FloatFormat` of `Width::Binary64`, and the Go's
`ParseFloat32` and `ParseHexFloat32` of a `FloatFormat` of `WidthBinary64`. Each reads the text to
the binary64 nearest it, and refuses it where no 32-bit float holds that value exactly: `0.1` is
refused, and `0.5` is read. The Java and the Rust judge it before the bounds, and the Go after them
([`differences.md`](differences.md)). The figure is 32, and the index the number's first character:
1 of `0.1` read from 1 to 4 of `x0.1` in the Java and the Go, and 0 in the Rust, whose read takes a
slice. The TypeScript and the Python have no read to a 32-bit float, and so no such limit. No case
states it: the suite's `binary32` reads to the nearest binary32, and has no read of this kind.

Every `limit` hook is handed the limit, its figure and an index, of a read and of a write, and the
port's none where the limit names no place: -1 in the Java and the Go, `undefined` in the
TypeScript and `None` in the Python, of `EXPONENT` (ltr8-io-standards `docs/project-model.md`, A
format, Refusals). A constraint's figure is the option's, where it is a whole number, and none for
a bound or the step, held in the value's own type, and for a switch (ltr8-io-standards
`docs/limits.md`, What a port answers). The Java's formats answer their ceiling by
`maxLengthCeiling()`: a `MAX_LENGTH` refusal whose `bound()` is that ceiling cannot be moved by the
option (ltr8-io-standards `docs/length-limits.md`).

### A special value the switches leave out

The manager told the owner: "A refused NaN or infinity arrives as plain syntax, so the caller
re-parses to say which it was. A distinct reason is a hub vocabulary change." The owner answered:
"add the distinct reason.. have an agent prepare a hub pr."

This hub reads the ruling so, and [`conformance/cases/README.md`](../conformance/cases/README.md),
Refusals of the grammar and `scan`, states it:

1. Two reasons, `NAN` and `INFINITY`, so that the reason alone tells a NaN from an infinity. Each
   names what the text is, as `DECIMAL` and `SPECIAL_VALUE` do. Neither holds the sign.
2. The index is the special value's first character, its sign where it has one: 0 of the text
   read. Its fault is of the whole value, so the refusal points at its start, as `RANGE` does.
3. The reasons are given where the switch is off and the grammar with it on, every other option as
   it is, would read the text as a special value: `number` of the whole text, and a scan that
   would end after one. A text that only begins like one, or goes on past one, a text the switch
   would refuse too, as `-.nan` and `+.inf` without `allow_plus_sign`, and a text of another case,
   as `.NaN`, are refused as before.
4. Every typed read of a number gives them, the floats among them. `SPECIAL_VALUE` stays the reason
   of a special value the grammar reads, to `int64`, `integer` or `decimal`. `rational`, `complex`,
   `hex-float` and `hex-float32` hold no special value, and name one as the other reads do, by
   ltr8-io/ltr8-number#90 (A special value to a read that holds none, below).
5. The grammar keeps the one switch, `allow_special_values`. The two reasons serve a form that
   admits NaN apart from the infinities as well, should one be added: its NaN refused would be
   `NAN` and its infinity refused `INFINITY`. Whether the hub states such a form is open, and is the
   owner's.

The names in the table are those each port gives the two reasons. Every port gives them on its
`main`, not released, whose pin holds them; its next minor version releases them.

### A special value to a read that holds none

`rational`, `complex`, `hex-float` and `hex-float32` hold no special value under any switch. The
suite before ltr8-io/ltr8-number#90 asks them to refuse one as `CHARACTER`, at the end of their own
production's longest prefix, where `number` and its typed reads name it: there `.nan` is `NAN` at 0
to `number` and to `integer`, and `CHARACTER` at 0 to `complex`, with the switch or without it. So
one text is refused for two reasons, by which read is asked. The manager asked the owner whether to
raise ltr8-io/ltr8-number#90, to name a special value as `NAN`, `INFINITY` or `SPECIAL_VALUE` in
the rational, complex and hex-float reads too. The owner:

> yes.. raise the hub issue and start the hub changes.

This hub reads the issue so, and [`conformance/cases/README.md`](../conformance/cases/README.md),
Refusals of the grammar, states it:

1. A text that is, whole, a `special` that the grammar of `number` would read with
   `allow_special_values` on and every other option as it is, is refused by each of the four `NAN`
   or `INFINITY` where the switch is off, and `SPECIAL_VALUE` where it is on, as `integer` refuses
   it. The index is the special value's first character, its sign where it has one: 0, or the
   range's start.
2. Every other text is refused as before: a text that only begins like one, goes on past one, the
   switch would refuse too, or is of another case, and a special value as a part, `.inf+1i`,
   `1+.nani` and `.inf/2`.
3. No read gains a value. The length is judged first. To the hexadecimal floats the form is judged
   before `refuse_overflow`, the bounds and the step, as to `integer`. So a special value whole is
   refused for what it is and never for `refuse_overflow`, and a finite text that rounds to an
   infinity is refused for `refuse_overflow` under every switch (A finite text that rounds to an
   infinity, below): the switch changes only the reason a special value whole is refused for.
4. No name is new: the reasons are those of the table above. `scan` is of `number`, and does not
   change.

It changes answers that every port released at 1.0.0, so each port gives them in its next minor
version, released by every port together, once it moves its pin past the commit that holds them.
No version is set here. What each port answers today is in [`differences.md`](differences.md),
Capability declarations.

Two questions the issue left to the hub, and the hub's answer to each, for the owner:

- A port whose read of one of the four has no switch for the special values. The Java's
  `RationalFormat` and `ComplexFormat` on its `main` build their grammar with no such switch, and
  the formats are the surface a port's reader is to ask. So the hub adds a capability of its own in
  this change, `special_values_switch`: a case of one of the four formats whose options give
  `allow_special_values` marks it, and a port whose read of that format has no switch for the
  special values lacks it. Such a read answers as with the switch off, is asked every case of the
  four whose options do not give the switch, and skips the 1,848 cases the capability marks
  ([`conformance/cases/README.md`](../conformance/cases/README.md), The capabilities). The reads
  that would declare it are in [`differences.md`](differences.md), Capability declarations.
- Other reads that end in `CHARACTER` at or after a special value's start, listed and not changed.
  Each index is the same under no switch, `allow_special_values`, `allow_plus_sign` and
  `allow_separators`, unless it is said otherwise:
  - a scan where a scan with the switch on would refuse too: `.infin,` and `.infi` at 0 without
    the switch, and `.infin,` at 6 with it;
  - a text that opens with a special value and goes on, to `number` and every typed read: `.infx`,
    `.nanx` and `.infe5` at 0, at 1 under `allow_leading_point`, and at 4 with
    `allow_special_values`;
  - a special value after another character: ` .inf` and `x.inf` at 0 to every read, and `..inf`
    at 0, but at 1 to `number` under `allow_leading_point` or `allow_special_values`, and to
    `complex` under `allow_leading_point`;
  - a special value as a part of a `rational`: `.inf/2` at 0 and `1/.inf` at 2, under every
    setting;
  - a special value as a part of a `complex`: `.inf+1i` at 0 and `1+.nani` at 2, and at 1 and 3
    under `allow_leading_point`;
  - a special value as a part of a `hex-float`: `0x1p.inf` at 4;
  - a special value as a part of a `number`: `1e.inf` at 2 to `number` and `complex`, at 1 to
    `rational`, and at 0 to `hex-float`; and `0x.inf` under `allow_radix_prefixes`, with the switch
    or without it, at 2 to `number` and `integer`, at 1 to `rational` and `complex`, and at 3 to
    `hex-float`;
  - one under a sign the grammar refuses: `+.inf` at 0 without `allow_plus_sign`; and `-.nan`, to
    `number` at 1, and at 2 under `allow_leading_point` or `allow_special_values`, to `complex` at
    1, and at 2 under `allow_leading_point`, and to `rational`, `hex-float` and `hex-float32` at 1
    under every setting.

### A NaN under a bound

A NaN is neither below a minimum nor above a maximum, nor a multiple of a step, so no bound is
true or false of it. So a read of a float with `allow_special_values` and a bound or a step refuses
a NaN as a NaN, and compares it with nothing. The owner, on being shown a NaN refused for whichever
bound was set:

> I don't care about breaking the ports. I consider this a bug right now that needs to be fixed. a
> NaN should not be compared and really if bounds are set then the format should refuse NaN right?

That "refuse" is the read's refusal, with the reason `NAN`, and not options that make no parser, is
the manager's reading. A parser with `allow_special_values` and a `min` still reads `.inf`, so the
options do not contradict each other; only the NaN has no place under a bound.
[`conformance/cases/README.md`](../conformance/cases/README.md), The options, states it:

1. Where any of `min`, `exclusive_min`, `max`, `exclusive_max` or `multiple_of` is set, `binary64`
   and `binary32` refuse a NaN `NAN` at the number's start, as the same read answers with the
   switch off. A NaN is never compared with a bound or a step.
2. It is refused with the text's other refusals of its form: after the length, and before
   `refuse_overflow`, the bounds and the step. The bounds on digits hold no special value.
3. An infinity is compared: it breaks the bound on its side, and is no multiple.
4. `int64`, `integer` and `decimal` refuse `.nan` with the switch `SPECIAL_VALUE`, and so do
   `hex-float` and `hex-float32`, which hold no special value (A special value to a read that holds
   none, above). A NaN with no bound and no step is read.
5. The rule is of `.nan`, the one text the grammar reads as a NaN. A text the grammar with the
   switch refuses is refused as it is with no bound: `-.nan` is `CHARACTER` at 2, as with the
   switch and no bound, and not `CHARACTER` at 1, as without the switch.
6. `number`, `scan`, `rational` and `complex` take no bound. No format of the suite writes under a
   bound, so no case states a write of a NaN by one.

The names are those of the table above: no new reason, constraint or option. Every port released
the old answer at 1.0.0, so this changes a released answer in all five, each in its next minor
version. Every port gives it on its `main`, not released, whose pin holds the change.

The judgement of a value. The TypeScript's 1.0.0 has `parser.violation(value)`, which judges `NaN`
as `.nan` is read, and answers the first bound set, so it compares a NaN. No case states what it
answers for a NaN, since the contract asks no judgement of a case refused with a reason, and no
constraint names a NaN. Its `main`, not released, has no judgement of a value
(ltr8-io/ltr8-number-typescript#24): under a bound or a step, a float format's `write` of a NaN
judges the text `.nan` as its read does and refuses it `NAN`, and its `isWritable` answers false.

### A finite text that rounds to an infinity

A read that does not read an infinity does not answer one. So a read of a float that reads no
infinity refuses a finite text that rounds to one, for the constraint `refuse_overflow`, whatever
that option is: the parser of no option refuses `1e999` and `-1e999`, and its `binary32` refuses
`1e40`, as it refuses `.inf`. The manager recommended it, and the owner
agreed, of ltr8-io/ltr8-number#89:

> "Recommendation: a float format that does not read an infinity refuses a finite text that rounds to one" agree.

[`conformance/cases/README.md`](../conformance/cases/README.md), A float and The options, states
it:

1. `binary64` and `binary32` without `allow_special_values` refuse a finite text that rounds to an
   infinity for `refuse_overflow`, the option unset, `true` or `false`. With the switch, the text
   reads as the infinity of its sign, and is refused for `refuse_overflow` only where that is set.
2. `hex-float` and `hex-float32` read no infinity under any switch, since their grammar holds no
   special value. So they refuse such a text for `refuse_overflow` always: `0x1p1024` to
   `hex-float` is `refuse_overflow` with `allow_special_values` or without it, whatever
   `refuse_overflow` is given. That is the manager's reading of the owner's words above, and no
   ruling of its own: a hexadecimal float that reads no infinity is a read that does not read one.
   A port whose one read of a float takes a hexadecimal float by a switch beside the special
   values, as the Java's `FloatFormat` does with `allowHexFloats` and `allowInfinity`, reads an
   infinity, and there a hexadecimal text that overflows reads as one by the same rule.
3. A text that rounds to a finite value or a zero is read, the one below the point halfway among
   them, which rounds to the greatest finite float. A special value is no overflow: to `hex-float`
   and `hex-float32`, `.inf` is refused by its form, `INFINITY` at 0 without the switch and
   `SPECIAL_VALUE` at 0 with it, under `refuse_overflow` or without it (A special value to a read
   that holds none, above).
4. The order is the length, the form, the overflow, then the bounds and the step. So `1e999` under
   a `max` of 10 is refused for `refuse_overflow` without the switch, and for `max` with it, and
   `0x1p1100` under it for `refuse_overflow` by `hex-float` under any switch.
5. The constraint keeps its name, `refuse_overflow`, though the case may not set the option: the
   option has a default, off, which a read that reads no infinity overrides. Against the other
   course, a reason of the syntax kind, `INFINITY` at the number's start: the text is of the
   grammar, and it is its value that is refused. The case format allows it, since a constraint names
   an option that the case sets or that has a default. A reader asks no judgement of a value on such
   a case, since no read of the port gives the value.
6. A port's conversion of a form to its nearest float takes no option and reads every special
   value, so it answers an infinity past the greatest float. No format of the suite reads a part of
   a `complex` to a float.

The names are those of the table above: no new reason, constraint or option. Every port's `main`
holds the rule. Every port's released 1.0.0 refuses the overflow only where its option is set, and
its option is off unless set, so the parser of no option reads `1e999` as an infinity, and
`0x1p1024` too, with `allow_special_values` or without it.

| Port | Where the overflow is refused, at its `main` | Its hexadecimal float, at its `main` |
|---|---|---|
| Java | `NumberParser.java` lines 368 and 424, at `3dc0331`: `overflowRefused(grammar.infinity) && !special && ...isInfinite(value)`, where `overflowRefused(read)`, line 137, is the builder's `refuseOverflow` or a read that reads no infinity; its `FloatFormat` reads through such a parser, built of its grammar at line 204, so a format without `allowInfinity` refuses an overflow whatever `refuseOverflow` is. This is the rule | `parseHexFloat` and `parseHexFloat32`, lines 456 and 495, test `overflowRefused(hexInfinity && grammar.infinity)`, at lines 464 and 502, and so refuse the overflow under every switch; `FloatFormat` alone sets the package-private `hexInfinity`, line 204, so that a hexadecimal float under `allowHexFloats` and `allowInfinity` reads as an infinity |
| TypeScript | `src/floatFormat.ts` line 353, at `3760d2c`, not released: `finite && !Number.isFinite(value) && (!readsInfinity \|\| refuseOverflow)`, in `judgedFloat`, line 347, whose `readsInfinity` is the switch `allowSpecialValues` for a `number`, line 399. This is the rule. Its 1.0.0, `src/parser.ts` line 409: `by.refuseOverflow && !Number.isFinite(value)` | `judgedHex`, line 405, of `readHexFloat`, calls `judgedFloat` with `readsInfinity` false, at line 412, and so refuses the overflow under every switch. Its 1.0.0's `readHexadecimal`, `src/parser.ts` line 438, tests the same `overflows`, at line 450, and answers the infinity without the option |
| Rust | `src/format.rs` line 827, at `e7a9489`, not released: `value.is_infinite() && (!self.grammar.special_values \|\| self.refuse_overflow)`, in the `FloatFormat`'s read of a number. This is the rule. Its 1.0.0, `src/read.rs` line 107: `refuse && value.is_infinite()`, the builder's `refuse_overflow` false unless given | `judged_hex`, line 857, of `read_hex_float` and `read_hex_float32`, refuses `value.is_infinite()`, at line 863, and so refuses the overflow under every switch. Its 1.0.0's `hex_float`, `src/parser.rs` line 130, called the same `check_overflow` with `self.refuse_overflow` |
| Go | `float.go` line 164, at `75714b2`, not released: `math.IsInf(value, 0) && p.kind != KindInfinity && (hexFloat \|\| !f.readsInfinity())`, whose `readsInfinity`, line 151, is the switch `AllowSpecialValues` with `RefuseOverflow` unset. This is the rule. Its 1.0.0, `parser.go` line 216: `p.refuseOverflow && math.IsInf(value, 0) && f.Kind() != KindInfinity` | `ParseHexFloat` and `ParseHexFloat32` of a `FloatFormat` pass `hexFloat` true to the same test, and so refuse the overflow under every switch. Its 1.0.0's `ParseHexFloat` and `ParseHexFloat32`, `parser.go` lines 199 and 205, read through the same test at line 216 |
| Python | `src/ltr8/number/_float_format.py` line 388, at `4b082c8`, not released: `math.isinf(value) and (self._overflow or not grammar.allow_special_values)`, in `_judged`, line 375. This is the rule. Before ltr8-io/ltr8-number-python#21, `src/ltr8/number/_parser.py` line 311, at `4569d15`: `self._refuse_overflow and math.isinf(value)`, the option `False` unless given (line 104) | `_hex`, line 395, of `read_hex_float`, refuses `math.isinf(value)`, at line 400, and so refuses the overflow under every switch. Before that change, `_hex_float`, `_parser.py` line 291, read through the same `_nearest`, at line 298, and so the same test at line 311 |

Every port released that answer at 1.0.0, so this changes a released answer in all five, each in its
next minor version. Every port gives it on its `main`, not released, whose pin holds the change.
In the Java it also closes the exception to the rule that a format writes what it reads: a format
that reads no infinity no longer reads one from `-1e999`.

### A float's bound

A bound of a read of a float is rounded once to the read's width when the parser is made, and the
float the text rounds to is judged against it. The issue, ltr8-io/ltr8-number#93, asked whether
the suite moves to it. Asked "Do you want the suite moved to judge a float's bound after rounding,
in every language, as a recorded break in 1.1.0?", the owner answered:

> yes.. the Java reading is the right approach for every language.

[`conformance/cases/README.md`](../conformance/cases/README.md), A float's bound, states it:

1. `min`, `exclusive_min`, `max` and `exclusive_max` of `binary64`, `binary32`, `hex-float` and
   `hex-float32` are each rounded once to the read's width, to the nearest value, ties to the even
   one, and judge the float the text rounds to. Under an `exclusive_min` of 1,
   `1.00000000000000000000000001` is refused for `exclusive_min`.
2. A bound that rounds to an infinity makes no parser of the read. This is the manager's reading,
   point 5 of the issue, and not a ruling of the owner's.
3. Bounds that once rounded leave no float between them make no parser of the read: the coherence
   rule of the options, on the rounded bounds. This is the writer's reading of the rule, as the
   Java's `FloatFormat` builds.
4. Two bounds are ordered as they round, not as they are written: a `min` of
   `1.00000000000000000002` with a `max` of `1.00000000000000000001`, both 1 to `binary64`, makes a
   parser that reads `1`. This is the manager's reading of the owner's ruling, and not a ruling of
   the owner's. The Java's `FloatFormat` builds it so.
5. Two zeros are equal as bounds, as IEEE 754 compares them. A bound that rounds to a zero is a
   zero, and one among the subnormals a subnormal.
6. `multiple_of` judges the exact value still. The ruling names the four bounds alone. So two texts
   of one float may part on the step, and a value read as a multiple may be one whose own text is
   none: under a `multiple_of` of 3, `9007199254740993` is read, as the binary64 whose text is
   `9007199254740992`, which is refused. Whether the step is to judge the float is a question for
   the owner, and the suite does not move it.
7. A step with two bounds makes no parser where no multiple of it has a float within the rounded
   bounds. This is the manager's reading, and not a ruling of the owner's. With one bound the range
   is not judged so: a `min` of the greatest float with a `multiple_of` of `1e300` makes a parser
   that reads nothing, as a parser elsewhere in the suite may admit nothing.
8. The size of a bound, 1,024 digits and a power of ten of -8,192 to 8,192, holds for a read of a
   float as for every read.
9. `decimal`, `int64`, `uint64` and `integer` judge the exact value, and no case of theirs changes.

The names are those of the table above: no new reason, constraint or option. What each port does at
its `main`:

| Port | How a float's bound is judged, at its `main` |
|---|---|
| Java | `FloatFormat.java`, at `3dc0331`: each bound rounded once to the width by `rounded`, line 1292, at `build()`, line 1342, which refuses a bound that rounds to an infinity and bounds that leave no value of the width; the float judged by `judge`, line 888. This is the rule. Its `FloatFormat` takes no `multipleOf`. The package-private `NumberParser`, given the read's width, judges the float against each bound rounded once too, lines 374, 430, 470 and 508, and the suite's runner asks the float cases of it, and of `FloatFormat` where its builder takes the case's options |
| TypeScript | `src/floatFormat.ts`, at `3760d2c`, not released: each bound rounded once to the width by `roundedBound` (`src/constraints.ts`, line 239) in `floatBounds`, line 277, when the format is made, and `floatFormat` refuses a bound that rounds to an infinity and bounds that leave no float of the width; the float judged in `judgedFloat`, lines 365 and 371, and the step against the text's exact value. This is the rule, but that a binary32's bound is rounded twice ([`differences.md`](differences.md)). Its 1.0.0, `src/parser.ts`: the exact value of the text's form, `judge(by.constraints, writtenForm(form))` at line 432, and of a hexadecimal float, `judgeBinary` at line 453 |
| Rust | `src/parser.rs`, at `1ca287a`: `self.broken(&form.exact())`, lines 102 and 133 |
| Go | `parser.go`, at `44f8f96`: `check`, line 245, of the text's exact value |
| Python | `src/ltr8/number/_bounds.py`, at `4b082c8`, not released: each bound rounded once to the width by `nearest` when the format is made, lines 215 to 224, which refuses a bound that rounds to an infinity; the float judged by `judge_float`, line 302, and the step against the text's exact value. This is the rule. Before ltr8-io/ltr8-number-python#21, `src/ltr8/number/_parser.py`, at `4569d15`: `self._bounds.check` of the exact magnitude, line 306 |

The Java's `FloatFormat` is unreleased, and its released 1.0.0 judges the exact value, as the
released 1.0.0 of each other port does. The TypeScript's float format is on its `main`, not
released, too, and so is the Python's `FloatFormat`. So this changes a released answer in all five,
each in its next minor version, once it moves its pin past the commit that holds the change: a break
recorded in each port's `CHANGELOG.md`.

## The values

| Question | Java | TypeScript | Rust | Go | Python |
|---|---|---|---|---|---|
| The form of a `number` | `NumberForm`: `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` | `NumberForm`, the same four, told apart by `kind` | `NumberForm`, of `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` | `Form`, told apart by `Kind()` | `NumberForm`, of `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` |
| The form of a `rational` | `RationalForm` | `RationalForm` | `RationalForm` | `RationalForm` | `RationalForm` |
| The form of a `complex` | `ComplexForm` | `ComplexForm` | `ComplexForm` | `ComplexForm` | `ComplexForm` |
| The integer a form is | `NumberForms.toBigInteger(form)` | `numberFormToBigInt(form)` | `form.to::<BigInt>()` or `form.to::<i64>()`, a `Result` | `form.BigInt()` or `form.Int64()`, and an `error` | `form.value`, of an `IntegerForm` and a `BasedIntegerForm` |
| The decimal a float form is | `NumberForms.toBigDecimal(form)` | `numberFormToDecimal(form)` | `form.to::<BigDecimal>()`, a `Result` | `form.Decimal()`, and an `error` | `form.to_decimal()`, of an `IntegerForm` and a `BasedIntegerForm` too |
| The binary64 nearest a form, an infinity past the greatest | | `numberFormToNumber(form)` | `form.to::<f64>()`, a `Result`; `form.to_f64()` of a `SpecialValueForm`, which always has one | `form.Float64()`, and an `error` | `form.to_float()`, of every form |
| The binary32 nearest a form, an infinity past the greatest | | | `form.to::<f32>()`, a `Result` | | |
| An exact decimal | `java.math.BigDecimal`, the JDK's | `Decimal`: `{ unscaled, exponent }` | `BigDecimal`, the `bigdecimal` crate's, exported with it | `Decimal`, made by `NewDecimal` or `NewDecimalFromBigInt`, read by `Unscaled()`, `Exponent()` and `Sign()` | `decimal.Decimal`, the standard library's |
| The exact value of a float form as an integer and a power of ten | | | | | `form.unscaled` and `form.scale`, the count of fraction digits less the exponent |
| Whether two exact decimals are the same number, and their order | `compareTo`, the JDK's, 0 where they are; `equals` compares the scale too | `compareDecimals(a, b)`, 0 where they are | `==` and `Ord`, the crate's | `d.Cmp(other)`, 0 where they are | `==` and `<`, the standard library's |
| An exact decimal of the host's other numbers, and back | the JDK's | `decimalFromBigInt(value)`; `decimalFromNumber(value)`, the decimal a finite `number` is exactly; `decimalToNumber(value)`, the nearest `number`; and `bigintToSafeInteger(value)`, a `RangeError` past -(2^53 - 1) to 2^53 - 1 | the crate's | `NewDecimalFromBigInt` | the standard library's |
| A decimal read by the host's own decoder, which leaves no place for an option | | | | `Decimal.UnmarshalText` and `UnmarshalJSON`, under a `MaxLength` of 1,024 and no other option | |
| An exact fraction | `Rational` | `Rational` | | `*big.Rat`, the standard library's | `fractions.Fraction`, the standard library's |
| The fraction a `rational`'s form is | | `rationalFormToRational(form)` | | `form.Rat()` | `form.to_fraction()` |
| Whether two fractions are the same number | `equals`, and `compareTo` for their order | `compareRationals(a, b)`, 0 where they are | | `Cmp`, the standard library's | `==`, the standard library's |
| An exact complex number | `Complex` | `Complex` | | | `Complex`, of `real` and `imag` |
| The complex number a `complex`'s form is | | `complexFormToComplex(form)` | | | `form.to_complex()` |
| A form's exponent past decimal128's, -6,176 to 6,144: the decimal of a float form, and each part of a complex form | `NumberForms.toBigDecimal` throws `NumberLimitException`: `EXPONENT`, `bound()` -6,176 or 6,144, `index()` -1 | `numberFormToDecimal` and `complexFormToComplex` throw `NumberLimitError`: `'EXPONENT'`, `bound` `-6176n` or `6144n`, no `index` | `form.to::<BigDecimal>()` is `Err(NumberParserError::Limit)`: `Exponent`, `bound` -6,176 or 6,144, `index` `None` | `form.Decimal()` answers a `*LimitError`: `LimitExponent`, `Bound` -6,176 or 6,144, `Index` -1 | `form.to_decimal()` and `form.to_complex()` raise `NumberLimitError`: `'EXPONENT'`, `bound` -6,176 or 6,144, `index` `None` |
| A form of more than 1,024 digits, which no read makes | `NumberForms.toBigDecimal` throws `ArithmeticException` | `numberFormToDecimal` and `complexFormToComplex` throw `RangeError` | no caller can build one: a form is made by a grammar, whose text is 1,024 code points at most | no caller can build one, as in Rust | no caller can build one, as in Rust |

A conversion of a form to an exact value refuses as a read does (the owner, 2026-12-16). Where the
power of ten of a non-zero value's leading digit is outside decimal128's, -6,176 to 6,144, the
conversion refuses with the limit `EXPONENT`, carrying the bound it passed. A conversion has no
text, so the index is the one `EXPONENT` gives in the table of a refusal: -1 in Java and Go, none in
TypeScript, Rust and Python. Two conversions reach it, the decimal of a float form and the complex
number of a complex form, which refuses as a whole when either part does. The others cannot:

- The integer of a form is held by `max_length` or the range of its type, never by an exponent.
- A binary64 or binary32 of a form answers an infinity or a zero, and needs no refusal.
- A fraction's form has no exponent.

A form of more than 1,024 digits is one no read makes, since a text is 1,024 code points at most, so
only a caller who builds a form of their own makes it. It is no limit and has no kind of its own:
the Java throws its `ArithmeticException` and the TypeScript its `RangeError`. The Rust, the Go and
the Python hold no such form, as their forms are made by a grammar alone.

No case states a conversion: the case format holds a text and its read, and a form is no input to a
case (`conformance/cases/README.md`, The exact value of a form). Each port tests these for itself.

## A write

| Question | Java | TypeScript | Rust | Go | Python |
|---|---|---|---|---|---|
| `int64`, `uint64` and `integer`: a value written as its text, under the parser's options | `IntegerFormat.write(sink, long)`, and of a `byte`, a `short` and an `int`; `writeUnsigned(sink, long)` of the raw bits, for `uint64`; `write(sink, BigInteger)`; each appends to a `StringBuilder` | on its `main`, not released: `write(value)` of `integerFormat`, a `bigint`, and `writeSafeInteger(value)` of a safe integer `number`; each answers a `string` |  |  | on its `main`, not released: `write(value)` of `IntegerFormat`, an `int`, which answers a `str` |
| The check of such a write | `IntegerFormat.isWritable(value)`, of each type, and `isWritableUnsigned(bits)` | `isWritable(value)` and `isWritableSafeInteger(value)`, which never throw for the value given |  |  | `is_writable(value)`, which raises a `TypeError` for a value of another type |
| Its refusal | the `NumberConstraintException` of the read, `MIN_LENGTH`, `MAX_LENGTH`, `SIZE` or a bound, and the `NumberSyntaxException` `CHARACTER` of a run past `maxIntegerDigits`; or the builder's `writeRefusal(r)`, an `IntegerFormat.WriteRefusal`, whose `length` is given the constraint, the count and the bound | the `NumberConstraintError` of the read, `MIN_LENGTH`, `MAX_LENGTH`, `SIZE` or a bound, and the `NumberSyntaxError` `CHARACTER` of a run past `maxIntegerDigits`; or the format's `writeRefusal`, an `IntegerWriteRefusal`, whose `length` is given the constraint, the count and the bound; a `TypeError` of a value not of the type |  |  | the `NumberConstraintError` of the read, `MIN_LENGTH`, `MAX_LENGTH`, `SIZE` or a bound, and the `NumberSyntaxError` `CHARACTER` of a run past `max_integer_digits`; or the format's `write_refusal`, an `IntegerFormat.WriteRefusal`, whose `length` is given the format, the constraint, the count and the bound; a `TypeError` of a value not of the type |
| A write of a text: the text appended as it is, where the read admits it | `IntegerFormat.write(sink, String)`, and its check `isWritable(CharSequence)`, which judge the text as `readBigInteger` does: the answers of `integer`, and of no other format (below) | `writeString(text)`, and its check `isWritableString(text)`, which judge the text as the format's `read` does, and answer it as given (below) |  |  | `write_str(text)`, and its check `is_writable_str(text)`, which judge the text as the format's `read` does, and answer it as given |
| `binary64` and `binary32`: a value written as its text, under the format's options | `FloatFormat.write(sink, double)` and `write(sink, float)`, of a format built with `width(Width.BINARY64)` or `width(Width.BINARY32)`; `write(sink, BigDecimal)` of a value the width holds exactly | `write(value)` of a `floatFormat` of `width` `'BINARY64'` or `'BINARY32'`, a `number` |  |  | `write(value)` of a `FloatFormat` of `width` `"binary64"` or `"binary32"`, a `float` |
| `decimal`: a value written as its text | `DecimalFormat.write(sink, BigDecimal)` | `write(value)` of `decimalFormat`, a `Decimal` |  |  | `write(value)` of `DecimalFormat`, a `Decimal` |
| `complex`: a value written as its text | `ComplexFormat.write(sink, Complex)`, and `write(sink, real, imaginary)` of two `BigDecimal` parts or two `long` parts | `write(value)` of `complexFormat`, a `Complex`, and `writeParts(real, imaginary)` of two `Decimal` parts |  |  | `write(value)` of `ComplexFormat`, a `Complex`, and `write_value(real, imag)` of two `Decimal` parts |
| `rational`: a value written as its text, its terms as given | `RationalFormat.write(sink, Rational)`, and `write(sink, numerator, denominator)` of two `BigInteger` terms or two `long` terms | `write(value)` of `rationalFormat`, a `Rational`, and `writeParts(numerator, denominator)` of two `bigint` terms |  |  | `write_value(numerator, denominator)` of `RationalFormat`, of two `int` terms; and `write(value)`, a `Fraction`, whose terms the host holds reduced, and which writes them so |
| The check of each | `isWritable(value)`, of each type | `isWritable(value)`, and `isWritableParts` of a complex and a rational, which never throw for the value given |  |  | `is_writable(value)`, and `is_writable_value` of a complex and a rational, which raise a `TypeError` for a value of another type |
| Its refusal | the format's `WriteRefusal`: `syntax`, `length` given the count, `bound`, and of a float `constraint` and `unwritable`, of a `double` no `float` holds, of a decimal and a complex `limit` | the format's `writeRefusal`: `syntax`, `length` given the count, of a decimal and a float `bound`, of a float `constraint` and `unwritable`, of a `number` no binary32 holds, the library's a `NumberTextError` of `'WIDTH'`, of a decimal and a complex `limit`; a `TypeError` of a value not of the type |  |  | the format's `write_refusal`: `syntax`, `length` given the count, of a decimal and a float `bound`, of a float `constraint` and `unwritable`, of a `float` no binary32 holds, the library's a `NumberTextError` of `'WIDTH'`, a `ValueError` and no `NumberParserError`, of a decimal and a complex `limit`; a `TypeError` of a value not of the type |
| `binary64-text`: a binary64 written as a token the grammar reads | `NumberForms.floatToken(value)` | `floatText(value)` | `float_text(value)` | `FormatFloat64(value)` | `format_float(value)` |
| An exact decimal written as text | `toString()`, the JDK's | `decimalText(value)` | `Display`, the crate's | `decimal.String()`, and `MarshalText`; `MarshalJSON` writes a JSON number | `str(value)`, the standard library's |
| An exact fraction written as text | `toString()` | `rationalText(value)`, its numerator, a slash and its denominator, as they are | | `String()`, the standard library's | `str(value)`, the standard library's |
| `decimal-text`: a writer of an exact decimal to places, made from options, of ltr8-io/ltr8-number#72 | `DecimalWriter.builder()` ... `.build()`, and `writer.write(BigDecimal)` | `decimalWriter(options)`, and `writer.write(value: Decimal)` | `DecimalWriter::builder()` ... `.build()`, and `writer.write(&BigDecimal)`, a `Result` | `NewDecimalWriter(DecimalWriterOptions{...})`, and `w.Write(d)`, a string and an `error` | `DecimalWriter(...)`, every option by keyword, and `writer.write(value)` |
| Its options | `maxFractionDigits`, `minFractionDigits`, `rounding`, `maxIntegerDigits` | the same names | `max_fraction_digits`, `min_fraction_digits`, `rounding`, `max_integer_digits` | `MaxFractionDigits`, a `*int`, since its 0 is a setting; `MinFractionDigits`, `Rounding`, `MaxIntegerDigits`, whose 0 is one not set | `max_fraction_digits`, `min_fraction_digits`, `rounding`, `max_integer_digits` |
| The rounding, a named value | `DecimalRounding.HALF_EVEN`, `HALF_AWAY_FROM_ZERO` | `'HALF_EVEN'`, `'HALF_AWAY_FROM_ZERO'` | `Rounding::HalfEven`, `Rounding::HalfAwayFromZero` | `RoundHalfEven`, `RoundHalfAwayFromZero` | `"half_even"`, `"half_away_from_zero"`, strings, of the type `Rounding` |
| A value past `max_integer_digits`, and its figure | `NumberConstraintException`, `MAX_INTEGER_DIGITS`, `bound()` the figure | `NumberConstraintError`, `'MAX_INTEGER_DIGITS'`, `bound` | `Constraint::MaxIntegerDigits` | `*ConstraintError` of `MaxIntegerDigits` | `NumberConstraintError`, `MAX_INTEGER_DIGITS`, `bound` the figure |

The contract has a port's write of a text asked of every case with `input`, of the parser the case
is asked of, where this document says the write answers for the format
([`conformance/cases/README.md`](../conformance/cases/README.md), A write of a text). In the Java,
the hub's `int64` is `readLong`, `uint64` is `readUnsignedLong` and `integer` is `readBigInteger`,
each of an `IntegerFormat` built with the case's options, and with a size only where the case gives
one. Its `write(sink, String)` judges a text as `readBigInteger` does, whichever read the format is
asked by, so it answers for `integer` alone: at `a0173d8` it gives the answer of each of the 655
cases of `integer` that a format can be built for. Of `int64` and `uint64` it holds no text to the
type's range. A format built with no size writes `18446744073709551615`, which
`choice-integer-size.int64.unsigned-64.3` states is `RANGE` at 0 to `int64`, and parts from 36
cases of `int64` and 46 of `uint64`. A format built with `IntegerSize.signed(64)` or
`IntegerSize.unsigned(64)` refuses each such text for `size`, where the case states `RANGE`, and
gives every other answer of the 440 and 62 cases it can be built for. A reader of the Java asks no
write of a text of `int64` or `uint64`. The Java's `DecimalFormat`, `FloatFormat`,
`RationalFormat` and `ComplexFormat` have a write of a text too, which this document does not say
answers for their formats, so a reader asks none of them. The TypeScript's formats, on its `main`,
not released, each have a `writeString`, which judges a text as the format's `read` does. Its
reader, which reads version 3 of the case format at this hub's `b055eb9`, asks each format's
`writeString` of the cases with `input`, though this document does not say that any of them
answers for a format. The Python's formats, on its `main`, not released, each have a `write_str`,
which judges a text as the format's `read_str` does, and this document does not say that any of
them answers for a format either.

The Java's reader asks the writes of a value of `binary64`, `binary32`, `decimal`, `complex` and
`rational` through each format built with the case's options and a caller's `WriteRefusal`: the
value read of each accepted case and each `value` case. At the Java's `main`, `188d28d`, of the
2,528 writes the suite states of them, 1,976 are asked: the others give an option the Java's format
lacks, a size to a float or a decimal, `multiple_of` to a float, and `allow_special_values` to a
decimal or a complex. Every answer agrees, count included, and each value read and written with
the options that judge left out gives `written`. At `a0173d8`, before ltr8-io/ltr8-number-java#37,
two counts parted: `value-writing.rational.terms.5` and `.9` were refused for `max_length` with a
count of 1,023 and 299 where the suite states 1,024 and 300, the text's code points. The Java's
`FloatFormat` has no step, so no write of a float under one, and none of the four refused for the
step, is asked of it.

The writer's names are the issue's. Its options that make no writer are refused as a parser's are,
and the name of a writer's refusal under a base named for a parser, in the Java, the Rust and the
Go, is for the ports' review to settle, as the issue says. The writer takes an exact decimal and no
binary float. The Java's column is its `main`'s, not released, and it is built by these names: its
options that make no writer are an `IllegalArgumentException`, as a grammar's are, and its refusal
is the `NumberConstraintException` its parser gives, under the sealed `NumberParserException`. The
TypeScript's column is its `main`'s, not released, built by these names too: its options that make
no writer are a `RangeError`, as a format's are, and its refusal is a `NumberConstraintError` of
`'MAX_INTEGER_DIGITS'`, whose `bound` is the figure. The Python's column is its `main`'s, not
released, built by these names in its own case: its options that make no writer are a `ValueError`,
or a `TypeError` for a wrong type, as a format's are, and its refusal is a `NumberConstraintError`
of `'MAX_INTEGER_DIGITS'`, whose `bound` is the figure. The Rust's and the Go's columns are their
`main`'s, not released: the Rust's options that make no writer are a `BuildError`, and its refusal
is `DecimalWriterError::Refused` of the `NumberParserError` of `Constraint::MaxIntegerDigits`; the
Go's options that make no writer are an `error` of `NewDecimalWriter`, and its refusal a
`*ConstraintError` of `ConstraintMaxIntegerDigits`, whose `Bound` is the figure.

A writer answers a value of any scale its host's decimal holds: a value far below half a unit of
the last place kept rounds to zero, and one of a vast positive exponent is refused under
`max_integer_digits`, without a power of ten of the scale built or the digits written out. The
cases `choice-decimal-text.vast-*` and `choice-decimal-text.zero-positive` hold it, to the exponents
-2,147,483,647 and 2,147,483,648 that the case format's value states
([`conformance/cases/README.md`](../conformance/cases/README.md), Writing). The Go's public decimal
takes an exponent of an `int32`, and cannot build the greatest; the cases of it mark the capability
`exponent_past_int32` ([`differences.md`](differences.md)).

The TypeScript's writer, on its `main`, not released, has a fixed limit of its own: it refuses with
a `RangeError`, before any of the text is built, a text longer than 2^29 - 24 characters, the most a
string holds in V8, on every host alike. Such a text is of a vast exponent of either sign: a
positive one with `maxIntegerDigits` unset, or a negative one with `maxFractionDigits` unset. No
case gives such a value. The owner accepted the limit, as [`differences.md`](differences.md)
records.

The Python's writer, on its `main`, not released, has the same fixed limit: it refuses a text longer
than 2^29 - 24 code points with a plain `ValueError`, whose message holds the text's length and the
limit, before any of the text is built, on every host alike. No constraint names it. The manager
chose the limit for this port, for the TypeScript's reason, so that every host writes the same
texts ([`differences.md`](differences.md)).

### The positive infinity

`binary64-text` writes the positive infinity as `.inf`, of ltr8-io/ltr8-number#95, which the owner
agreed to there. [`conformance/cases/README.md`](../conformance/cases/README.md), Writing, states
it: NaN is `.nan`, and the infinities `.inf` and `-.inf`, each read back wherever
`allow_special_values` is set. `.inf` takes no other switch, where `+.inf` takes `allow_plus_sign`
as well. The case `choice-binary64-text.special.2` states `.inf`, under the id it had, since it is
the same question with a corrected answer. A read of `+.inf` is unchanged.

| Port | The positive infinity its helper writes, at its `main` |
|---|---|
| Java | `.inf`: `NumberForms.floatToken`, `src/main/java/io/ltr8/number/NumberForms.java` lines 116 and 125, of a `float` and a `double`, at `a0173d8`, not released; its 1.0.0 writes `+.inf`. Its `FloatFormat` writes `.inf` too |
| TypeScript | `.inf`: `floatText`, `src/values.ts` line 374, at `3760d2c`, not released; its 1.0.0 writes `+.inf`. Its float format writes `.inf` too |
| Rust | `.inf`: `float_text`, `src/write.rs` line 25, at `e7a9489`, not released; its 1.0.0 writes `+.inf`. Its `FloatFormat` writes `.inf` too |
| Go | `.inf`: `FormatFloat64`, `grammar.go` line 380, at `75714b2`, not released; its 1.0.0 writes `+.inf`. Its `FloatFormat` writes `.inf` too |
| Python | `.inf`: `format_float`, `src/ltr8/number/_format.py` line 24, at `4b082c8`, not released; its 1.0.0 writes `+.inf`. Its `FloatFormat` writes `.inf` too |

Every port released `+.inf` at 1.0.0, so this changes a released answer in all five, each in its
next minor version: a change recorded in each port's `CHANGELOG.md`. A caller who compares the
helper's text with `+.inf` compares it with `.inf`. Every port's helper writes it on its `main`.
