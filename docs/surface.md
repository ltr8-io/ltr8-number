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

## The grammar

| Question | Java | TypeScript |
|---|---|---|
| A grammar made from the five switches | `NumberGrammar.builder()` ... `.build()` | `numberGrammar(options)` |
| The five switches | `allowPlusSign`, `allowLeadingPoint`, `allowSeparators`, `allowRadixPrefixes`, `allowSpecialValues` | the same five names, fields of `NumberGrammarOptions` |
| The grammar of every switch off | `NumberGrammar.JSON` | `JSON_NUMBER_GRAMMAR` |

## The formats of a text

| Question | Java | TypeScript |
|---|---|---|
| `number`: a raising read | `parse` | `grammar.parse` |
| `number`: a read that answers nothing where it refuses | `tryParse` | `grammar.tryParse` |
| `number`: whether | `isValid` | `grammar.isValid` |
| `rational`: raising, answering nothing, whether | `parseRational`, `tryParseRational`, `isRational` | `grammar.parseRational`, `grammar.tryParseRational`, `grammar.isRational` |
| `complex`: raising, answering nothing, whether | `parseComplex`, `tryParseComplex`, `isComplex` | `grammar.parseComplex`, `grammar.tryParseComplex`, `grammar.isComplex` |
| `hex-float`: a raising read | | `grammar.parseHexFloat`, with `hexFloatFormToNumber` |
| `hex-float`: a read that answers nothing where it refuses | | `grammar.tryParseHexFloat` |
| `hex-float`: whether | `isHexFloat`; its value is `Double.parseDouble`'s, the JDK's | `grammar.isHexFloat` |
| `binary32`: a read | | |
| `scan`: where the number opening a text ends | `scan(text, begin, end)`: the end, or the complement of the index it refuses at | `grammar.scan(text, from)`, `grammar.tryScan` |
| A read of a range of a larger text | an overload `(text, begin, end)` of every entry point | `scan`'s `from` alone |
| Why and where a text is refused, answered without raising | `NumberRefusal<T>`, given to a typed read of a range | |

## The typed reads

| Question | Java | TypeScript |
|---|---|---|
| A parser made from a grammar and options | `NumberParser.builder(grammar)` ... `.build()` | `numberParser(options)` |
| Whether a decimal that is an integer reads as one | `allowIntegralDecimals` | `allowIntegralDecimals` |
| The bounds and the step | `min`, `exclusiveMin`, `max`, `exclusiveMax`, `multipleOf` | the same five names |
| Options that make no parser | `IllegalArgumentException` from `build()` | `RangeError` from `numberParser`; `numberOptionViolations(options)` |
| `int64` | `parseLong` | `parseInt64`, `tryParseInt64` |
| `integer` | `parseBigInteger` | `parseBigInt`, `tryParseBigInt` |
| `binary64` | `parseDouble` | `parseNumber`, `tryParseNumber` |
| `decimal` | `parseBigDecimal` | `parseDecimal`, `tryParseDecimal` |
| The judgement of a value by the options | | `parser.violation(value)` |

## A refusal

| Question | Java | TypeScript |
|---|---|---|
| A text refused | `NumberSyntaxException` | `NumberSyntaxError` |
| Why, and where | `reason()`, `index()` | `reason`, `index` |
| The reasons | `CHARACTER`, `END`, `DECIMAL`, `SPECIAL_VALUE`, `RANGE` | the same five, as strings |
| A value the options refuse | `NumberConstraintException` | `NumberConstraintError` |
| Which option | `constraint()`: the option's name in upper case | `constraint`, the option's name |

## The values

| Question | Java | TypeScript |
|---|---|---|
| The form of a `number` | `NumberForm`: `IntegerForm`, `BasedIntegerForm`, `FloatForm`, `SpecialValueForm` | `NumberForm`, the same four, told apart by `kind` |
| The form of a `rational` | `RationalForm` | `RationalForm` |
| The form of a `complex` | `ComplexForm` | `ComplexForm` |
| The integer a form is | `NumberForms.toBigInteger(form)` | `numberFormToBigInt(form)` |
| The decimal a float form is | `NumberForms.toBigDecimal(form)` | `numberFormToDecimal(form)` |
| An exact decimal | `java.math.BigDecimal`, the JDK's | `Decimal`: `{ unscaled, exponent }` |
| An exact fraction | `Rational` | `Rational` |
| An exact complex number | `Complex` | `Complex` |

## A write

| Question | Java | TypeScript |
|---|---|---|
| `binary64-text`: a binary64 written as a token the grammar reads | `NumberForms.floatToken(value)` | `floatText(value)` |
