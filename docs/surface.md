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

## The grammar

| Question | Java | TypeScript | Rust | Go |
|---|---|---|---|---|
| A grammar made from the five switches | `NumberGrammar.builder()` ... `.build()` | `numberGrammar(options)` | `NumberGrammar::builder()` ... `.build()` | `NewGrammar(GrammarOptions{...})`, and an `error` |
| The five switches | `allowPlusSign`, `allowLeadingPoint`, `allowSeparators`, `allowRadixPrefixes`, `allowSpecialValues` | the same five names, fields of `NumberGrammarOptions` | `allow_plus_sign`, `allow_leading_point`, `allow_separators`, `allow_radix_prefixes`, `allow_special_values` | `AllowPlusSign`, `AllowLeadingPoint`, `AllowSeparators`, `AllowRadixPrefixes`, `AllowSpecialValues`, fields of `GrammarOptions` |
| The grammar of every switch off | `NumberGrammar.JSON` | `JSON_NUMBER_GRAMMAR` | `NumberGrammar::JSON` | `Grammar{}`, the zero value |
| The greatest length of a text, in octets of its UTF-8, 128 unless it is set and 1,024 at most, which `integer` and `decimal` hold on their value's digits too | `maxLength` | `maxLength`, a field of `NumberGrammarOptions` | `max_length` | `MaxLength`, a field of `GrammarOptions`, whose 0 is one not set |
| The least length of a text, in the same octets | `minLength` | `minLength`, a field of `NumberGrammarOptions` | `min_length` | `MinLength`, a field of `GrammarOptions` |

## The formats of a text

| Question | Java | TypeScript | Rust | Go |
|---|---|---|---|---|
| `number`: a raising read | `parse` | `grammar.parse` | `grammar.parse`, a `Result` | `grammar.Parse`, the form and an `error` |
| `number`: a read that answers nothing where it refuses | `tryParse` | `grammar.tryParse` | `.ok()` of the `Result`, the language's | |
| `number`: whether | `isValid` | `grammar.isValid` | `.is_ok()` of the `Result`, the language's | `grammar.Valid` |
| `rational`: raising, answering nothing, whether | `parseRational`, `tryParseRational`, `isRational` | `grammar.parseRational`, `grammar.tryParseRational`, `grammar.isRational` | `grammar.parse_rational`, and the language's `.ok()` and `.is_ok()` | `grammar.ParseRational` |
| `complex`: raising, answering nothing, whether | `parseComplex`, `tryParseComplex`, `isComplex` | `grammar.parseComplex`, `grammar.tryParseComplex`, `grammar.isComplex` | `grammar.parse_complex`, and the same two | `grammar.ParseComplex` |
| `hex-float`: whether a text has the form, whatever its value | `isHexFloat` | `grammar.isHexFloat` | | |
| `scan`: where the number opening a text ends | `scan(text, begin, end)`: the end, or the complement of the index it refuses at | `grammar.scan(text, from)`, `grammar.tryScan` | `grammar.scan(text)`: the end, in a `Result` | `grammar.Scan(text)`, and `grammar.ScanBytes(text)` of a `[]byte`: the end, and an `error` |
| A read of a range of a larger text | an overload `(text, begin, end)` of every entry point | `scan`'s `from` alone | a slice of the text or of its bytes, whose start an index counts from | a slice of the text, whose start an index counts from |
| Why and where a text is refused, answered without raising | | `grammar.refusal`, `grammar.rationalRefusal`, `grammar.complexRefusal`, `grammar.scanRefusal` | the `Err` of every read | the `error` of every read |

## The typed reads

| Question | Java | TypeScript | Rust | Go |
|---|---|---|---|---|
| A parser made from a grammar and options | `NumberParser.builder(grammar)` ... `.build()` | `numberParser(options)` | `NumberParser::builder(grammar)` ... `.build()`; `NumberParser::new(grammar)` of no option | `NewParser(grammar, ParserOptions{...})`, and an `error`; `Parser{}` of no option |
| Whether a decimal that is an integer reads as one | `allowIntegralDecimals` | `allowIntegralDecimals` | `allow_integral_decimals` | `AllowIntegralDecimals`, a field of `ParserOptions` |
| Whether a text that rounds to an infinity is refused, for the four reads of a float | `refuseOverflow` | `refuseOverflow` | `refuse_overflow` | `RefuseOverflow`, a field of `ParserOptions` |
| The bounds and the step | `min`, `exclusiveMin`, `max`, `exclusiveMax`, `multipleOf` | the same five names | `min`, `exclusive_min`, `max`, `exclusive_max`, `multiple_of`, each given a `NumberBound`: an integer, a `BigInt` or a `BigDecimal` | `Min`, `ExclusiveMin`, `Max`, `ExclusiveMax`, `MultipleOf`, each a `*Decimal` |
| Options that make no parser | `IllegalArgumentException` from `build()` | `RangeError` from `numberParser`; `numberOptionViolations(options)` | `BuildError` from `build()` | the `error` of `NewParser` |
| `int64` | `parseLong` | `parseInt64`, `tryParseInt64` | `parser.parse::<i64>` | `parser.ParseInt64` |
| `integer` | `parseBigInteger` | `parseBigInt`, `tryParseBigInt` | `parser.parse::<BigInt>` | `parser.ParseBigInt`, a `*big.Int` |
| `binary64` | `parseDouble` | `parseNumber`, `tryParseNumber` | `parser.parse::<f64>` | `parser.ParseFloat64`, a `float64` |
| `binary32` | `parseBinary32`, a `float` | `parseBinary32`, `tryParseBinary32`, a `number` | `parser.parse_binary32`, an `f32` | `parser.ParseFloat32`, a `float32` |
| `hex-float` | `parseHexFloat`, a `double` | `parseHexFloat`, `tryParseHexFloat`, a `number` | `parser.parse_hex_float`, an `f64` | `parser.ParseHexFloat`, a `float64` |
| `hex-float32` | `parseHexFloat32`, a `float` | `parseHexFloat32`, `tryParseHexFloat32`, a `number` | `parser.parse_hex_float32`, an `f32` | `parser.ParseHexFloat32`, a `float32` |
| `decimal` | `parseBigDecimal` | `parseDecimal`, `tryParseDecimal` | `parser.parse::<BigDecimal>` | `parser.ParseDecimal`, a `Decimal` |
| An integer of -(2^53 - 1) to 2^53 - 1, which the suite has no format for | | `parseSafeInteger`, `tryParseSafeInteger` | | |
| Why and where a text is refused, answered without raising | `NumberRefusal<T>`, given to a typed read of a range | `parser.int64Refusal`, `parser.bigIntRefusal`, `parser.numberRefusal`, `parser.binary32Refusal`, `parser.hexFloatRefusal`, `parser.hexFloat32Refusal`, `parser.decimalRefusal`, `parser.safeIntegerRefusal` | the `Err` of every read | the `error` of every read |
| The judgement of a value by the options | | `parser.violation(value)` | | |

No port reads to a binary128 or a binary256, `float128` and `float256`, and that is a decision on
what the library is for: [`conformance/cases/README.md`](../conformance/cases/README.md), A float,
has the reasons. The form of a `number` holds a text past the greatest binary64 whole. `decimal`
gives its exact value, of 1,024 digits written out at most, which does not cover the range of
either.

## A refusal

| Question | Java | TypeScript | Rust | Go |
|---|---|---|---|---|
| A text refused | `NumberSyntaxException` | `NumberSyntaxError` | `NumberError::Syntax` | `*ParseError` |
| Why, and where | `reason()`, `index()` | `reason`, `index` | `reason`, `index` | `Reason`, `Index` |
| The reasons | `CHARACTER`, `END`, `DECIMAL`, `SPECIAL_VALUE`, `RANGE` | the same five, as strings | `Reason`: `Character`, `End`, `Decimal`, `SpecialValue`, `Range` | `ReasonCharacter`, `ReasonEnd`, `ReasonDecimal`, `ReasonSpecialValue`, `ReasonRange`, whose text is the suite's |
| A value the options refuse, or a text of a length they refuse | `NumberConstraintException` | `NumberConstraintError` | `NumberError::Constraint` | `*ConstraintError` |
| Which option | `constraint()`: the option's name in upper case, `EXCLUSIVE_MIN`, `MIN_LENGTH`, `MAX_LENGTH` | `constraint`, the same names, as strings | `constraint`, a `Constraint`: the option's name in the language's case, `ExclusiveMin`, `MinLength`, `MaxLength` | `Constraint`, whose text is the field's name: `ExclusiveMin`, `MinLength`, `MaxLength` |
| The length allowed, and what it counted | | | `limit`, a `Limit`: `Bytes` of the text, or `Digits` of an integer | `Limit`, and `Digits` where it counts those of the value |

## The values

| Question | Java | TypeScript | Rust | Go |
|---|---|---|---|---|
| The form of a `number` | `NumberForm`: `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` | `NumberForm`, the same four, told apart by `kind` | `NumberForm`, of `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` | `Form`, told apart by `Kind()` |
| The form of a `rational` | `RationalForm` | `RationalForm` | `RationalForm` | `RationalForm` |
| The form of a `complex` | `ComplexForm` | `ComplexForm` | `ComplexForm` | `ComplexForm` |
| The integer a form is | `NumberForms.toBigInteger(form)` | `numberFormToBigInt(form)` | `form.to::<BigInt>()` or `form.to::<i64>()`, a `Result` | `form.BigInt()` or `form.Int64()`, and an `error` |
| The decimal a float form is | `NumberForms.toBigDecimal(form)` | `numberFormToDecimal(form)` | `form.to::<BigDecimal>()`, a `Result` | `form.Decimal()`, and an `error` |
| The binary64 nearest a form, an infinity past the greatest | | `numberFormToNumber(form)` | `form.to::<f64>()`, a `Result`; `form.to_f64()` of a `SpecialValueForm`, which always has one | `form.Float64()`, and an `error` |
| An exact decimal | `java.math.BigDecimal`, the JDK's | `Decimal`: `{ unscaled, exponent }` | `BigDecimal`, the `bigdecimal` crate's, exported with it | `Decimal`, made by `NewDecimal` or `NewDecimalFromBigInt` |
| An exact fraction | `Rational` | `Rational` | | `*big.Rat`, the standard library's |
| The fraction a `rational`'s form is | | `rationalFormToRational(form)` | | `form.Rat()` |
| Whether two fractions are the same number | `equals`, and `compareTo` for their order | `compareRationals(a, b)`, 0 where they are | | `Cmp`, the standard library's |
| An exact complex number | `Complex` | `Complex` | | |
| The complex number a `complex`'s form is | | `complexFormToComplex(form)` | | |

## A write

| Question | Java | TypeScript | Rust | Go |
|---|---|---|---|---|
| `binary64-text`: a binary64 written as a token the grammar reads | `NumberForms.floatToken(value)` | `floatText(value)` | `float_text(value)` | `FormatFloat64(value)` |
| An exact decimal written as text | `toString()`, the JDK's | `decimalText(value)` | `Display`, the crate's | `decimal.String()`, and as a JSON number |
