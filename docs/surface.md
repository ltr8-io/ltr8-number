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

## The grammar

| Question | Java | TypeScript | Rust |
|---|---|---|---|
| A grammar made from the five switches | `NumberGrammar.builder()` ... `.build()` | `numberGrammar(options)` | `NumberGrammar::builder()` ... `.build()` |
| The five switches | `allowPlusSign`, `allowLeadingPoint`, `allowSeparators`, `allowRadixPrefixes`, `allowSpecialValues` | the same five names, fields of `NumberGrammarOptions` | `allow_plus_sign`, `allow_leading_point`, `allow_separators`, `allow_radix_prefixes`, `allow_special_values` |
| The grammar of every switch off | `NumberGrammar.JSON` | `JSON_NUMBER_GRAMMAR` | `NumberGrammar::JSON` |
| The greatest length of a text, in octets of its UTF-8, 128 unless it is set and 1,024 at most, which `integer` holds on its value's digits too | `maxLength` | `maxLength`, a field of `NumberGrammarOptions` | `max_length` |
| The least length of a text, in the same octets | `minLength` | `minLength`, a field of `NumberGrammarOptions` | `min_length` |

## The formats of a text

| Question | Java | TypeScript | Rust |
|---|---|---|---|
| `number`: a raising read | `parse` | `grammar.parse` | `grammar.parse`, a `Result` |
| `number`: a read that answers nothing where it refuses | `tryParse` | `grammar.tryParse` | `.ok()` of the `Result`, the language's |
| `number`: whether | `isValid` | `grammar.isValid` | `.is_ok()` of the `Result`, the language's |
| `rational`: raising, answering nothing, whether | `parseRational`, `tryParseRational`, `isRational` | `grammar.parseRational`, `grammar.tryParseRational`, `grammar.isRational` | `grammar.parse_rational`, and the language's `.ok()` and `.is_ok()` |
| `complex`: raising, answering nothing, whether | `parseComplex`, `tryParseComplex`, `isComplex` | `grammar.parseComplex`, `grammar.tryParseComplex`, `grammar.isComplex` | `grammar.parse_complex`, and the same two |
| `hex-float`: a raising read | `parseHexFloat`, the `double` | `grammar.parseHexFloat`, the form, with `hexFloatFormToNumber` | `grammar.parse_hex_float`, the `f64` |
| `hex-float`: a read that answers nothing where it refuses | `tryParseHexFloat`, the `double` | `grammar.tryParseHexFloat`, the form | `.ok()`, the language's |
| `hex-float`: whether | `isHexFloat` | `grammar.isHexFloat` | `.is_ok()`, the language's |
| `binary32`: a raising read | `parseBinary32`, a `float` | `grammar.parseBinary32`, a `number` | `grammar.parse_binary32`, an `f32` |
| `binary32`: a read that answers nothing where it refuses | | `grammar.tryParseBinary32` | `.ok()`, the language's |
| `binary32`: whether | | `grammar.isBinary32` | `.is_ok()`, the language's |
| `scan`: where the number opening a text ends | `scan(text, begin, end)`: the end, or the complement of the index it refuses at | `grammar.scan(text, from)`, `grammar.tryScan` | `grammar.scan(text)`: the end, in a `Result` |
| A read of a range of a larger text | an overload `(text, begin, end)` of every entry point | `scan`'s `from` alone | a slice of the text or of its bytes, whose start an index counts from |
| Why and where a text is refused, answered without raising | `NumberRefusal<T>`, given to `parseHexFloat` or `parseBinary32` of a range | `grammar.refusal`, `grammar.rationalRefusal`, `grammar.complexRefusal`, `grammar.hexFloatRefusal`, `grammar.binary32Refusal`, `grammar.scanRefusal` | the `Err` of every read |

## The typed reads

| Question | Java | TypeScript | Rust |
|---|---|---|---|
| A parser made from a grammar and options | `NumberParser.builder(grammar)` ... `.build()` | `numberParser(options)` | `NumberParser::builder(grammar)` ... `.build()`; `NumberParser::new(grammar)` of no option |
| Whether a decimal that is an integer reads as one | `allowIntegralDecimals` | `allowIntegralDecimals` | `allow_integral_decimals` |
| The bounds and the step | `min`, `exclusiveMin`, `max`, `exclusiveMax`, `multipleOf` | the same five names | `min`, `exclusive_min`, `max`, `exclusive_max`, `multiple_of`, each given a `NumberBound`: an integer, a `BigInt` or a `BigDecimal` |
| Options that make no parser | `IllegalArgumentException` from `build()` | `RangeError` from `numberParser`; `numberOptionViolations(options)` | `BuildError` from `build()` |
| `int64` | `parseLong` | `parseInt64`, `tryParseInt64` | `parser.parse::<i64>` |
| `integer` | `parseBigInteger` | `parseBigInt`, `tryParseBigInt` | `parser.parse::<BigInt>` |
| `binary64` | `parseDouble` | `parseNumber`, `tryParseNumber` | `parser.parse::<f64>` |
| `decimal` | `parseBigDecimal` | `parseDecimal`, `tryParseDecimal` | `parser.parse::<BigDecimal>` |
| An integer of -(2^53 - 1) to 2^53 - 1, which the suite has no format for | | `parseSafeInteger`, `tryParseSafeInteger` | |
| Why and where a text is refused, answered without raising | `NumberRefusal<T>`, given to a typed read of a range | `parser.int64Refusal`, `parser.bigIntRefusal`, `parser.numberRefusal`, `parser.decimalRefusal`, `parser.safeIntegerRefusal` | the `Err` of every read |
| The judgement of a value by the options | | `parser.violation(value)` | |

## A refusal

| Question | Java | TypeScript | Rust |
|---|---|---|---|
| A text refused | `NumberSyntaxException` | `NumberSyntaxError` | `NumberError::Syntax` |
| Why, and where | `reason()`, `index()` | `reason`, `index` | `reason`, `index` |
| The reasons | `CHARACTER`, `END`, `DECIMAL`, `SPECIAL_VALUE`, `RANGE` | the same five, as strings | `Reason`: `Character`, `End`, `Decimal`, `SpecialValue`, `Range` |
| A value the options refuse, or a text of a length they refuse | `NumberConstraintException` | `NumberConstraintError` | `NumberError::Constraint` |
| Which option | `constraint()`: the option's name in upper case, `EXCLUSIVE_MIN`, `MIN_LENGTH`, `MAX_LENGTH` | `constraint`, the same names, as strings | `constraint`, a `Constraint`: the option's name in the language's case, `ExclusiveMin`, `MinLength`, `MaxLength` |
| The length allowed, and what it counted | | | `limit`, a `Limit`: `Bytes` of the text, or `Digits` of an integer |

## The values

| Question | Java | TypeScript | Rust |
|---|---|---|---|
| The form of a `number` | `NumberForm`: `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` | `NumberForm`, the same four, told apart by `kind` | `NumberForm`, of `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` |
| The form of a `rational` | `RationalForm` | `RationalForm` | `RationalForm` |
| The form of a `complex` | `ComplexForm` | `ComplexForm` | `ComplexForm` |
| The integer a form is | `NumberForms.toBigInteger(form)` | `numberFormToBigInt(form)` | `form.to_bigint()`, of an `IntegerForm` or a `BasedIntegerForm` |
| The decimal a float form is | `NumberForms.toBigDecimal(form)` | `numberFormToDecimal(form)` | `form.to_decimal()`, a `Result` |
| The binary64 a form is | | `numberFormToNumber(form)` | `form.to_f64()`, of a `SpecialValueForm` alone |
| An exact decimal | `java.math.BigDecimal`, the JDK's | `Decimal`: `{ unscaled, exponent }` | `BigDecimal`, the `bigdecimal` crate's, exported with it |
| An exact fraction | `Rational` | `Rational` | `Rational`, in lowest terms |
| The fraction a `rational`'s form is | | `rationalFormToRational(form)` | `form.to_rational()` |
| Whether two fractions are the same number | `equals`, and `compareTo` for their order | `compareRationals(a, b)`, 0 where they are | `==`, the language's |
| An exact complex number | `Complex` | `Complex` | `Complex` |
| The complex number a `complex`'s form is | | `complexFormToComplex(form)` | `form.to_complex()`, a `Result` |

## A write

| Question | Java | TypeScript | Rust |
|---|---|---|---|
| `binary64-text`: a binary64 written as a token the grammar reads | `NumberForms.floatToken(value)` | `floatText(value)` | `float_text(value)` |
