# The conformance suite

This directory is the conformance suite of ltr8-number: cases of texts and answers, in JSON, that
every port must answer as stated. Each port has one test, its reader, that reads every file here and
checks every case against the library. This README is everything a reader's author needs. Its first
sections are the contract every ltr8 hub's suite shares, held byte for byte with ltr8-io-standards'
`docs/case-format.md`; the later ones are this hub's formats, options, values, reasons and families.

A port reads the suite at a hub commit it pins. Until the library moves to its ports, the TSON
implementations, which build it first, read this directory from a sibling checkout.

<!-- common: begin -->
## Discovery

The suite is every regular file in this directory whose name ends in `.json`, matched
case-sensitively, and nothing in its subdirectories. There is no manifest and no order: a reader
lists the directory, reads each such file, and runs every case in it. A file of another name, this
README among them, is no part of the suite. Each of these is a fault: an entry whose name ends in
`.json` that is not a regular file, a directory or a symbolic link among them; a suite of no file;
a suite whose files hold no case.

## A file

A file is ASCII alone: every byte is a printable ASCII character (0x20 to 0x7E) or a line feed
(0x0A), and there is no byte order mark. It is strict JSON (RFC 8259): no object holds a key
twice, no number is `NaN` or `Infinity`, and nothing follows the object but its final line feed.
`null` appears nowhere. A reader's JSON parser may keep the last of a repeated key, so a reader is
not asked to catch one: the hub's own checker does, and a port reads a pinned commit that passed
it.

A file is one JSON object with exactly these keys:

- `family`: a string equal to the file's name without `.json`.
- `about`: a string, one sentence ending in `.`, saying what the family aims at.
- `cases`: an array of cases, possibly empty.

The layout of a file is fixed, so that a port's test may read a file, write it back as text of its
own, and compare the two. A file is these lines, each ended by a line feed:

- `{"family": F, "about": A, "cases": [`, where `F` and `A` are the two strings;
- each case, one a line, each line but the last ended by `,` before its line feed;
- `]}`.

Within a line, `, ` separates the members of an object or an array, `: ` follows a key, and there
is no other space outside a string. The keys of a case, and of a refusal, are in the order this
README lists them; the keys of every other object, `options` and each object within a value, are
in ascending order of their names, compared as ASCII. A number is an integer, written in decimal
digits with `-` before a negative one, no leading zero, no fraction and no exponent, and its
magnitude is at most 9007199254740991 (2^53 - 1): a quantity that can be larger is a string, in the
form the hub's README states. In a string, `"` and `\` are written `\"` and `\\`; backspace, form
feed, line feed, carriage return and tab `\b`, `\f`, `\n`, `\r` and `\t`; every other character
below U+0020 or above U+007E `\uXXXX`, in four lower-case hexadecimal digits, a supplementary
character as the two escapes of its UTF-16 surrogate pair; every other character, `/` among them,
as itself. This is what Python's `json.dumps` writes with `ensure_ascii=True` and its default
separators. A reader's JSON parser decodes every escape alike, and judging a case needs none of
this layout.

## A case

A case is a JSON object with these keys, in this order:

- `id`: a string `FAMILY.NAME`, where `FAMILY` is its file's family and `NAME` matches
  `[a-z0-9-]+(\.[a-z0-9-]+)*`. An id is unique in the whole suite and never reused for another
  case. A reader reports a failure by it.
- `format`: a string, the question asked: one of the formats this README's table lists. A format
  reads a text to a value, writes a value as text, or both.
- `options`: absent, or an object of the options the question is asked under, each named and
  valued as this README's table of options says for the format. An option the object does not
  name is unset. Which reads the question is asked of follows from it (Judging a case).
- At most one of:
  - `input`: a text value (below), read by the format.
  - `octets`: a string of lower-case base16 digits, the octets read by a format this README says
    reads octets. It is used only where the octets are no UTF-8 of a text; a text's octets are
    stated as its `input`.
  - `value`: a value, in the shape this README gives the format, written by it.
- Then:
  - with `input` or `octets`, exactly one of `refused` and `accepted`, and `written` beside
    `accepted` exactly when this README says the format writes;
  - with `value`, exactly one of `refused` and `written`;
  - with none of the three, `refused`, holding `options`: the options build no parser.
- `refused`: an object with exactly one of these, in this order:
  - `reason`, a string, one of the format's reasons in this README, and `index`, an integer of
    zero or more. With `input` or `octets`, the port refuses the text with its syntax refusal, of
    that reason, at that index, and `index` is absent exactly where this README says the reason
    names no position. With `value`, the port's writer refuses the value with its refusal of that
    reason, and `index` is absent: a value has no position.
  - `constraint`, a string, the name of the option the value read breaks, as `options` names it,
    or of a rule this README lists for the format: one its parser holds every value to, which no
    option sets. The text is of the format, and the port refuses its value with its constraint
    refusal, naming that option or rule.
  - `options`, the value `true`: building a parser with the case's options is refused.
- `accepted`: the value read, in the shape this README gives the format. A format that asks only
  whether a text is of it reads no value, and its `accepted` is `true`.
- `written`: a text value, the text the format writes for the value: the value read, for a case
  with `input` or `octets`, or `value`.

## Text values

A text value is a sequence of Unicode code points, written in one of two ways:

- a JSON string, whose escapes the reader's JSON parser decodes. A string never holds a lone
  surrogate, escaped or not; a surrogate pair's escapes denote the one supplementary code point
  they encode.
- exactly when the text holds a lone surrogate (a code point from U+D800 to U+DFFF), a JSON array
  of its code points, each an integer from 0 to 1114111 (0x10FFFF). An array never holds a high
  surrogate directly followed by a low one.

"Exactly when" holds both ways: an array that holds no lone surrogate, the empty array among them,
is a fault, and so is a string that holds a lone surrogate. A port whose string type cannot hold a
lone surrogate declares that it lacks the capability `lone_surrogates` (below).

## Indexes and lengths

An index counts the code points of the text read from its start, the first being 0, a
supplementary character counting as one; the end of the text is its length. Where the input is
`octets`, or a port reads a case's `input` as its UTF-8 octets, the index counts octets instead:
the octet index of the code-point index `i` is the length of the UTF-8 encoding of the text's
first `i` code points. A port whose own index counts another unit, UTF-16 units in Java and
JavaScript or octets in Go and Rust, converts it before comparing. The conversion is exact: an
index stands before a character or at the end, never inside one.

A length a format judges a text by, a whole number of quanta or a maximum, counts code points too,
unless this README says otherwise for the format. Most texts are ASCII, where every unit agrees. A
length an option states is another: it counts the value's own unit, which this README names for
the option, and not the text's.

## Judging a case

A case with no `options` is asked of every read the port has for the format: its plain reads and a
parser made with no option. A case with `options` is asked of the parser made with them alone. Of
each, the reader asks the question through every entry point it gives the format: the read that
refuses by raising, each read that answers without raising (an optional, a boolean), and a read of
a range of a larger text where the port has one, the index then counted from the start of the
larger text. It holds each to the case:

- **Refused, with a reason.** The raising read raises the port's syntax refusal for the format,
  whose reason is the case's and whose index is the case's, or has none where the case states
  none. Every other entry point refuses. A port that gives the format no raising read, only a
  boolean or an optional, is held to the verdict alone: the reason, which this README then names
  itself, and the index are checked only where this README says how the port answers them.
- **Refused, with a constraint.** The raising read raises the port's constraint refusal, naming
  the case's option or rule. Every other entry point refuses.
- **Refused, the options.** Building the parser with the case's options is refused. This is a
  verdict alone: a case never states why options admit nothing, and the names a port gives to why
  are its own, in its language's idiom.
- **Accepted.** Every entry point accepts, and the value read equals `accepted` as this README says
  for the format. Where the case holds `written`, the port's writer for the format, given the value
  read, writes exactly that text.
- **A value.** The reader makes the port's value from `value`, as this README says, and writes it:
  the text is exactly `written`, or the writer refuses with the reason `refused` names.

Raising anything else, a refusal of another type or reason, or any abnormal end, fails the case.
A case passes when all of this holds. Where this README allows a port another answer, a rule that
names the port's entry in the hub's `docs/differences.md` and allows that and nothing wider, a
reader holds the port to the rule.

## Capabilities

A capability is a question some cases ask that a port may be unable to ask. A case's content marks
each capability it asks, and there are three kinds:

- `octets`: a case holding `octets`. Reading octets is optional for a port.
- `lone_surrogates`: a case whose `input` or `written` is an array of code points.
- a writer's reason, named as the reason is: a `value` case refused for that reason. A port whose
  value cannot hold what the writer refuses for that reason lacks it.

The hub's README lists each capability a case of its suite marks, under the heading
`## The capabilities`, in a table of one row a capability: its name in backquotes, then the number
of cases it marks. A port declares each capability it lacks, and the hub's `docs/differences.md`
states each port's declarations. A reader is given its port's declarations. It skips exactly the
cases a declaration marks, and judges every other. A declaration that marks no case of the suite
fails the reader, and so does a skip that no declaration marks. No other case is skipped.

## Families

A family's name says the format it asks and what it aims at. A family whose answers rest on a
choice the library makes where its standard leaves one open, or on a place where the library
departs from its standard, is named `choice-…`, and its row in this README's table names the
document that makes the choice. Every other family's answers are the standard's.

A case on which a port and the standard, or the suite's own derivation, disagree is not in the
suite. It is in `../disputed/`, laid out as a family's file, each case holding after its other keys
a `dispute`: a string saying what each side answers and the clause of the standard. No reader reads
that directory; it waits for the owner's ruling, and then moves into the suite or out of the hub.

## When the suite and a reader disagree

A reader fails, as a fault of the suite and not as a case, on anything this README does not
describe:

- in the directory: an entry whose name ends in `.json` that is not a regular file; no file; no
  case in any file;
- in a file: a byte that is neither printable ASCII nor a line feed, or a byte order mark; a breach
  of strict JSON, where the reader's parser can tell; `null`; a `family` that is not the file's
  name;
- a key this README does not name, in a file, a case or a refusal; a key it requires that is
  missing; a case holding two of `input`, `octets` and `value`, or two of `refused`, `accepted` and
  `written` where one is allowed;
- a value of the wrong kind: a number that is no integer, a string holding a lone surrogate, an
  array of code points holding none, an `octets` that is no lower-case base16;
- a format, an option, a reason or a constraint this README does not list for the format;
- an id not of the form `FAMILY.NAME` of its file's family, or an id that appears twice.

A fault in a file fails the reader. Whether it goes on to judge that file's well-formed cases is
its own choice; it judges every other file.

## What a reader reports

A reader reports how many files it read, how many cases it ran, how many passed, how many it
skipped for each capability its port declares, each fault with its file, and, for each case that
failed, its id and what differed: the expected and the actual verdict, reason, index, constraint,
value or text, and the entry point that answered so. It passes only when no case failed and the
suite held no fault.
<!-- common: end -->

## The formats

Every format but `float-token` reads a text under a grammar, and `float-token` writes a `double`.
No accepted case holds `written`.

| Format | Asks | Value |
|---|---|---|
| `number` | the text is a `number` of the grammar, read to its form | a form, below |
| `scan` | where the `number` opening the text ends | `{"end": E}` |
| `rational` | the text is a `rational` | `{"denominator", "numerator", "sign"}` |
| `complex` | the text is a `complex` | `{"imaginary", "imaginary_sign", "real", "real_sign"}` |
| `hex-float` | the text is a `hex-float` | `true` |
| `long` | the `number` read to a signed 64-bit integer | its decimal string |
| `big-integer` | the `number` read to an integer of any size | its decimal string |
| `double` | the `number` read to the nearest IEEE 754 binary64 | its bits |
| `big-decimal` | the `number` read to a decimal, its scale as written | `{"scale", "unscaled"}` |
| `float-token` | a `double` written as a token the grammar reads | `value` is its bits |

### The grammar

With every switch off it is RFC 8259 section 6's `number` and nothing more. Each switch widens it:

```abnf
number       = special / based / [lead] decimal / [lead] natural
lead         = "-" / "+"                    ; "+" only with allow_plus_sign
natural      = "0" / nonzero-digit *(sep DIGIT)
digits       = DIGIT *(sep DIGIT)
sep          = [ "_" ]                       ; "_" only with allow_separators
decimal      = natural "." digits [exponent]
             / "." digits [exponent]         ; only with allow_leading_point
             / natural exponent
exponent     = ("e" / "E") ["-" / "+"] digits
based        = [lead] ("0x" hexdigits / "0o" octdigits / "0b" bindigits)
                                             ; only with allow_radix_prefixes
special      = [lead] (".inf" / ".infinity") / ".nan"
                                             ; only with allow_special_values
hexdigits    = HEXDIG *(sep HEXDIG)          ; octdigits, bindigits alike, over 0-7 and 0-1
rational     = [lead] natural "/" nonzero-digit *(sep DIGIT)
complex      = [lead] magnitude ("-" / "+") magnitude ("i" / "j")
             / [lead] magnitude ("i" / "j")
magnitude    = natural ["." digits] [exponent]
             / "." digits [exponent]         ; only with allow_leading_point
hex-float    = [lead] "0x" hexdigits ["." hexdigits] binary-exp
             / [lead] "0x" "." hexdigits binary-exp
binary-exp   = ("p" / "P") ["-" / "+"] digits
```

The prefixes `0x`, `0o` and `0b` are lower case; the hexadecimal digits are of either case. A
separator stands between two digits of one run, never first, last or doubled, and never beside a
point, a prefix or an exponent's letter. A special value is lower case, and `.nan` takes no sign.
`rational`, `complex` and `hex-float` are read under the same switches, of which only
`allow_plus_sign`, `allow_separators` and `allow_leading_point` change them; `hex-float` needs no
`allow_radix_prefixes`.

### Refusals of the grammar

A text a format's production does not match whole is refused at the end of its longest prefix that
some text of the production begins with. The reason is `END` where that prefix is the whole text,
and otherwise `CHARACTER`, the index naming the character no text of the production continues
with. So `1.` is refused `END` at 2, `1.x` `CHARACTER` at 2, `01` `CHARACTER` at 1, and the empty
text `END` at 0.

`hex-float` answers only whether: its refusal is `{"reason": "SYNTAX"}`, a reason naming no
position.

### `scan`

`scan` reads the longest prefix of the text that some `number` begins with, as a `number` refusal
finds it. Where that prefix is a `number`, the case is accepted, `end` its length, whatever follows
it; otherwise it is refused as `number` refuses that prefix: `CHARACTER` at its end where the text
goes on, `END` where it is the whole text. So `12,` ends at 2 and `01` at 1, while `1.x` is refused
`CHARACTER` at 2, not read as `1`: a scan never gives back a point or an exponent it took.

### Values

Every component is as written, separators kept; every quantity that can pass 2^53 is a string.

- **A `number` form** is an object whose `kind` is one of:
  - `"integer"`: `digits`, and `value`, the integer as a decimal string, `-` before a negative one
    and none before zero;
  - `"based-integer"`: `radix` (16, 8 or 2), `digits` after the prefix, and `value` as above;
  - `"float"`, a decimal with a point or an exponent: `integer`, `fraction`, `exponent` (its
    digits) and `exponent_sign`, each present exactly when written, and the exact value as
    `unscaled` (a decimal string: the digits of `integer` and `fraction` together, signed, `0` for
    every zero) and `scale` (an integer: the count of fraction digits less the exponent), so that
    `-1.50e3` is `unscaled` `-150`, `scale` -1;
  - `"special-value"`: `special`, `"nan"` or `"infinity"`.

  Each kind holds `sign`, `"+"` or `"-"`, exactly when the text opens with one.
- **A `rational`** is `numerator` and `denominator` as written, and `sign` where written.
- **A `complex`** of two parts is `real`, `imaginary_sign` and `imaginary`, and `real_sign` where
  the text opens with a sign; of one part, `imaginary`, and `imaginary_sign` where the text opens
  with a sign. A magnitude is as written, exponent included; the unit, `i` or `j`, is not held.
- **A `long` or `big-integer`** is the integer as a decimal string.
- **A `double`** is the 16 lower-case hexadecimal digits of its IEEE 754 binary64 bits, sign bit
  first: `-0` is `8000000000000000`, and NaN is `7ff8000000000000`.
- **A `big-decimal`** is `unscaled`, a decimal string, and `scale`, an integer: the value is
  `unscaled` times ten to the power of minus `scale`. The scale is as written: `1.50` is 150 and 2,
  `1e3` 1 and -3, an integer of any radix 0. A zero's unscaled value is `0`, signed or not.

### Typed reads

`long`, `big-integer`, `double` and `big-decimal` first read the text as `number`, and refuse it as
`number` does. Then, of a text the grammar reads:

| Reason | What is wrong | `index` |
|---|---|---|
| `SPECIAL_VALUE` | a special value, to `long`, `big-integer` or `big-decimal` | 0 |
| `DECIMAL` | a decimal to `long` or `big-integer`, without `allow_integral_decimals`, or with it where its value is no integer | the point, or the exponent's letter where there is none |
| `RANGE` | a value its type cannot hold | 0 |

- `long` holds -2^63 to 2^63 - 1. With `allow_integral_decimals`, a decimal of more than 19
  integer digits is `RANGE`.
- `big-integer` refuses, as `RANGE`, a decimal whose value needs more than 2^31 - 1 zeros after its
  significant digits, once its bounds are judged.
- `double` rounds to nearest, ties to even, as IEEE 754 does; a value that rounds to an infinity is
  `RANGE`, a special value reads as what it says, and `-0` reads as negative zero. A based integer
  rounds the same way.
- `big-decimal` refuses, as `RANGE`, a scale outside -2^31 to 2^31 - 1.

## The options

Every format reads under five switches, each a boolean, off until given `true`:
`allow_plus_sign`, `allow_leading_point`, `allow_separators`, `allow_radix_prefixes` and
`allow_special_values`. A case states a switch only to turn it on.

`long` and `big-integer` take `allow_integral_decimals`, a boolean: a decimal whose value is an
integer, `1.0`, `1e3`, `100e-2`, is read as that integer.

The typed reads take five bounds, each a decimal string of RFC 8259's form:

| Option | Admits | Constraint |
|---|---|---|
| `min` | values at least this | `min` |
| `exclusive_min` | values above this | `exclusive_min` |
| `max` | values at most this | `max` |
| `exclusive_max` | values below this | `exclusive_max` |
| `multiple_of` | values an integer multiple of this | `multiple_of` |

Each judges the exact value the text writes, not the value read: `0.30000000000000004` is above an
`exclusive_max` of `0.3`, though its `double` is `0.3`'s. A text refused by the grammar or its type
is refused for that first. Of the bounds, the lower is judged first, then the upper, then the step.
NaN breaks every bound and is no multiple; an infinity breaks the bound on its side and is no
multiple.

A parser is not built, and the case is `{"options": true}`, where `min` and `exclusive_min` are
both set, or `max` and `exclusive_max`; where `multiple_of` is not above zero; where the lower
bound is above the upper, or equal to it with either exclusive; or where no multiple of
`multiple_of` lies between them.

## Writing

`float-token` writes a `double`: NaN as `.nan` and the infinities as `+.inf` and `-.inf`, each read
back by the grammar with every switch on. A finite `double` is written in the port's own spelling,
which must read back to the same bits, and is stated by no case.

## The families

| Family | Cases | What it aims at | Answers from |
|---|---:|---|---|
| [`choice-complex`](choice-complex.json) | 64 | The complex form, with every switch off and every one on | the library's grammar, this README |
| [`choice-constraints`](choice-constraints.json) | 624 | Bounds and steps on each typed read, their order, and options that build no parser | the library's options, this README |
| [`choice-float-token`](choice-float-token.json) | 3 | The special doubles written as tokens | YAML 1.2.2 section 10.3.2's spellings, as the library writes them |
| [`choice-hex-float`](choice-hex-float.json) | 60 | C99's hexadecimal floating constant (section 6.4.4.2), narrowed | the library's grammar: lower-case `0x`, no suffix, a sign |
| [`choice-rational`](choice-rational.json) | 50 | The rational form, with every switch off and every one on | the library's grammar, this README |
| [`choice-reads`](choice-reads.json) | 554 | Each typed read: its range, its scale, its refusals, with and without integral decimals | IEEE 754 rounding; the library's types and reasons |
| [`choice-special-values`](choice-special-values.json) | 29 | NaN and the infinities, spelled as YAML 1.2.2's core schema spells them and otherwise | YAML 1.2.2 section 10.3.2, lower case only, with `.infinity` |
| [`choice-switches`](choice-switches.json) | 280 | The texts each switch admits, under no switch, each alone and all | the library's grammar, wider than RFC 8259 |
| [`exact-values`](exact-values.json) | 48 | Forms and exact values: zeros, a long's edges, long runs, every scale | RFC 8259 section 6; Python's `int` |
| [`module-tables`](module-tables.json) | 306 | The texts the Java module's grammar tests state | as each case's format |
| [`refusals`](refusals.json) | 139 | Numbers cut at each place, and broken there by a character | RFC 8259 section 6; this README's index |
| [`rfc-8259`](rfc-8259.json) | 84 | RFC 8259 section 6's number, section 13's examples, and texts it refuses | RFC 8259 sections 6 and 13 |
| [`sampled`](sampled.json) | 300 | Texts joined from a number's pieces, and numerals of every kind, at random | as each case's format |
| [`scans`](scans.json) | 47 | Where a number opening a larger text ends | RFC 8259 section 6; this README's scan |
| [`short-texts`](short-texts.json) | 366 | Every text to two characters over a number's characters | RFC 8259 section 6; the library's grammar |
| Total | 2,954 | | |

Every verdict is computed by `../tools/write_cases.py` from regular expressions it builds from the
ABNF above, and every one under no switch is held to an expression written from RFC 8259 section
6's ABNF alone; a text the two judge apart stops the writer. Every `hex-float` the grammar reads,
Python's `float.fromhex` reads too. Values are Python's `int`, `fractions.Fraction` and `float`,
which rounds as IEEE 754 does. The reason and the index are the writer's, by the rules above;
RFC 8259 names neither.

## Disputed cases

`../disputed/` holds the cases on which a port and this suite differ, out of the suite until the
owner rules, each stating the suite's answer and, in `dispute`, the other. There are none: the
Java module answers every case as stated, and the directory is written when a case is disputed.

## The tools

They are in [`../tools/`](../tools/) and need Python 3.11 or later and nothing else.

```bash
python3 conformance/tools/write_cases.py        # writes the families and the disputed cases
python3 conformance/tools/write_cases.py --check
python3 conformance/tools/check.py              # the contract, the formats, this table, the writer
python3 conformance/tools/check.py --cases DIR  # another directory, without the writer
python3 conformance/tools/ltr8cases.py plant --kind answer --out DIR  # a copy with wrong answers
python3 conformance/tools/ltr8cases.py plant --kind layout --out DIR  # a copy with breaches
ruff check conformance/tools           # the lint, by tools/ruff.toml; it needs ruff
ruff format --check conformance/tools  # the layout, by the same
```

`ltr8cases.py` is ltr8-io-standards' shared code, copied byte for byte; it is changed there and
synced. A new case goes at the end of its group in `write_cases.py`, so that no id moves; a new
family is a new file here, written by the tool, with its row in the table above.
