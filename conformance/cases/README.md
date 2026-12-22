# The conformance suite

This directory is the conformance suite of ltr8-number: cases of texts and answers, in JSON, that
every port must answer as stated. Each port has one test, its reader, that reads every file here and
checks every case against the library. This README is everything a reader's author needs. Its first
sections are the contract every ltr8 hub's suite shares, held byte for byte with ltr8-io-standards'
`docs/case-format.md`; the later ones are this hub's formats, options, values, reasons and families.

A port reads the suite at a pinned commit of this hub, or a checkout this hub's checker has
passed.

The cases are written to version 2 of the case format.

## The limits

A limit is a refusal that no option moves, by the owner's rule of 2026-12-16
(ltr8-io-standards `docs/limits.md`): its receiver must store the value another way, or use
another reader. A case refused for a limit states its refusal as any other, and a reader maps
this list onto its port's kind of refusal.

| Refusal | Reads | What it holds | Bound |
|---|---|---|---|
| `exponent` | `decimal` | the exponent of a decimal's leading digit, as decimal128 holds it | -6,176 to 6,144 |
| `RANGE` | `int64` | a signed 64-bit integer | -2^63 to 2^63 - 1 |

`max_length` is a constraint, which a caller raises up to its ceiling. A text over a
`max_length` at its ceiling can be moved no further. The digits of an `integer`'s value are held to
the same option, and need no row of their own.

| `max_length` of | Default | Ceiling |
|---|---:|---:|
| `number`, `rational`, `complex`, `hex-float`, `hex-float32`, `binary32`, `binary64`, `int64`, `integer`, `decimal` | 128 | 1,024 |

`refuse_overflow` is a constraint and no limit: the caller turns it off, and a float read answers
an infinity.

<!-- common: begin -->
## The version

This is version 2 of the case format. The version is raised when a reader written to the last one
would misread a case. The hub's README states the version its cases are written to on a line of
its own, before this contract, reading exactly `The cases are written to version N of the case
format.`, and the hub's checker holds that line to the version it checks. A reader states the
versions it reads. It finds that line first, and a suite with no such line, or of a version it
does not read, is refused as a fault whose message names the version found and the versions the
reader reads; no case of it is judged.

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
not asked to catch one: the hub's own checker does, and a port reads a pinned commit, or a checkout
the hub's checker has passed.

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
- `options`: absent, or an object of the options the question is asked under, each named and valued
  as this README's table of options says for the format. An option the object does not name is
  unset, and one this README gives a default then holds it. Which reads the question is asked of
  follows from the object (Judging a case). An option whose value is a list is the set the list
  holds, never a way of saying the option is unset. A list this README says admits what it holds
  admits nothing when it is empty, so no parser is made with it and the case refuses the options; a
  list that excludes what it holds excludes nothing when it is empty, and the parser is made as the
  options are written.
- At most one of:
  - `input`: a text value (below), read by the format.
  - `octets`: a string of lower-case base16 digits, the octets read by a format this README says
    reads octets. It is used only where the octets are no UTF-8 of a text; a text's octets are
    stated as its `input`.
  - `value`: a value, in the shape this README gives the format, written by it. A case that holds
    one holds no `options`, since a write is asked of no parser, unless this README says that the
    format's writer takes them.
- Then:
  - with `input` or `octets`, exactly one of `refused` and `accepted`, and `written` beside
    `accepted` exactly when this README says the format writes;
  - with `value`, exactly one of `refused` and `written`;
  - with none of the three, `refused`, holding `options`: the options build no parser.
- `refused`: an object with exactly one of these, in this order:
  - `reason`, a string, one of the format's reasons in this README, and `index`, an integer of
    zero or more. With `input` or `octets`, the port refuses the text with its syntax refusal, of
    that reason, at that index, and `index` is absent exactly where this README says the reason
    names no position. With `value`, the port's writer refuses the value, and `index` is absent: a
    value has no position. The reason is the case's name for why the value is refused, and a
    port's writer refusal need not carry it as data (Judging a case).
  - beside a `reason` and its `index`, possibly `value`, a text value. A case holds it only where
    this README says that a refusal of the format carries a value, and the value holds nothing made
    of the input, since a refusal holds nothing of it (Judging a case). The index is into the
    caller's own text.
  - `constraint`, a string, the name of the option broken, as `options` names it, which the case
    sets or which has a default; or of a rule this README lists for the format: one its parser
    holds every value to, which no option sets. The port refuses with its constraint refusal,
    naming that option or rule, and no index. What breaks it is the value read, from a text of the
    format, unless this README says that the constraint is on the text: then the text is refused
    for it whether or not it is of the format. A port names a constraint as it names the option or
    the rule, in its own casing: `allow_idn` is `ALLOW_IDN` or `allowIdn`, and nothing else.
  - `options`, the value `true`: building a parser with the case's options is refused.
- `accepted`: the value read, in the shape this README gives the format. A format that answers
  only whether a text is of it reads no value: its `accepted` is `true` where the text is of it
  and `false` where it is not, and its `refused` is only ever the options.
- `written`: a text value, the text the format writes for the value: the value read, for a case
  with `input` or `octets`, or `value`.

## Text values

A text value is a sequence of Unicode code points. Every string in a case is one: an `input`, a
`written`, and any string within a `value`, an `accepted` or an option. Each is written in one of
two ways:

- a JSON string, whose escapes the reader's JSON parser decodes. A string never holds a lone
  surrogate, escaped or not; a surrogate pair's escapes denote the one supplementary code point
  they encode.
- exactly when the text holds a lone surrogate (a code point from U+D800 to U+DFFF), a JSON array
  of its code points, each an integer from 0 to 1114111 (0x10FFFF). An array never holds a high
  surrogate directly followed by a low one.

"Exactly when" holds both ways: an array that holds no lone surrogate, the empty array among them,
is a fault where a text is, and so is a string that holds a lone surrogate. No shape a hub gives a
value holds an array of integers one of which is from 55296 to 57343 (U+D800 to U+DFFF) but as a
text, so a reader tells a text written as an array by its content. A port whose string type
cannot hold a lone surrogate declares that it lacks the capability `lone_surrogates` (below).

A text that holds a lone surrogate has no octets: no UTF-8 encodes it, and it is never read as
octets. An encoder that writes another character in its place, as JavaScript's `TextEncoder` writes
U+FFFD and Java's `String.getBytes` a question mark, gives the octets of another text, so a reader
that reads a case's `input` as its UTF-8 octets asks no such read of such an input.

## Indexes and lengths

An index counts the code points of the text read from its start, the first being 0, a
supplementary character counting as one; the end of the text is its length. Where the input is
`octets`, or a port reads a case's `input` as its UTF-8 octets, the index counts octets instead:
the octet index of the code-point index `i` is the length of the UTF-8 encoding of the text's
first `i` code points. A port whose own index counts another unit, UTF-16 units in Java and
JavaScript or octets in Go and Rust, converts it before comparing. The conversion is exact: an
index stands before a character or at the end, never inside one. A port's index that falls
outside the text, or inside a character, fails the case: the reader never reads it as no index.
A refusal's index is into the text read, the caller's own, whether or not the refusal holds a
`value`.

A length a format judges a text by, a whole number of quanta or a maximum, counts code points too,
unless this README says otherwise for the format. Most texts are ASCII, where every unit agrees. A
length an option states of the value counts the value's own unit, which this README names for the
option.

A length an option states of the text counts its code points too, in every port. A lone surrogate
counts one, and so does a surrogate pair. Where the input is `octets`, each well-formed character of
their UTF-8 counts one, and so does each maximal subpart of an ill-formed sequence (the Unicode
Standard, section 3.9), the one U+FFFD a decoder puts in its place: `E2 82` is one, and `ED A0 80`,
the octets of an encoded surrogate, three.

## Judging a case

A case with no `options` is asked of every read the port has for the format: its plain reads and a
parser made with no option. A case with `options` is asked of the parser made with them alone.
The questions a port may answer for a format are these, and the hub's `docs/surface.md` gives each
port's name for each:

- a read that raises a refusal;
- a read that answers nothing where it refuses, an absent value;
- a read that answers whether the text is of the format;
- a read of octets;
- a read of a range of a larger text, where both a refusal's index and an accepted read's end
  count from the larger text's start;
- the making of a parser from options;
- the judgement of a value by the options, which answers the option or rule it breaks, or none;
- why and where a text is refused, answered without raising;
- a write.

In a language that raises nothing, as Go and Rust, the read that raises a refusal is the one that
returns it as an error. What this contract says of a refusal raised holds of one returned.

A reader asks a case through every one of these its port has. A port that lacks a read of a range
or a refusal answered without raising skips no case for it, and declares nothing; a port that
cannot answer a case at all declares a capability (below). The reader holds each answer to the
case:

- **Refused, with a reason.** The raising read raises the port's syntax refusal for the format,
  whose reason is the case's and whose index is the case's, or has none where the case states
  none. Where this README says that a refusal of the format carries a value, it has the case's, or
  none where the case states none. The refusal answered without raising gives the same. Every other
  read refuses. A port that gives the format no raising read, only a boolean or an absent value, is
  held to the verdict alone.
- **Refused, with a constraint.** The raising read raises the port's constraint refusal, naming the
  case's option or rule, and the refusal answered without raising names the same. Every other read
  refuses. The judgement of the value names the same too. To have the value, the reader reads the
  text again with the case's options, leaving out each that names a constraint on the value. One
  that names a constraint on the text stays, and so does one that says how a text is read. The
  reader then asks the judgement of that value by all the case's options. It asks none where the
  constraint is on the text, since no value is judged, nor where no read of the port gives the
  value, as where each holds the rule that is broken.
- **Refused, the options.** Making the parser with the case's options is refused. This is a
  verdict alone: a case never states why options admit nothing, and the names a port gives to why
  are its own, in its language's idiom.
- **Accepted.** Every read accepts, and the value read equals `accepted` as this README says for
  the format; the judgement of it by the case's options names nothing. Where the case holds
  `written`, the port's writer for the format, given the value read, writes exactly that text. A
  format that answers whether answers `true` or `false` through every read, as `accepted` states.
- **A value.** The reader makes the port's value from `value`, as this README says, and writes it:
  the text is exactly `written`, or the writer refuses. A writer's refusal is held to the verdict
  alone: it is the port's own error, which need not carry the reason as data, and the reader fails
  the case only where the value is written.

What a read's refusal carries, by this contract, is its reason and its index, or its constraint, and
the value of a format whose refusals carry one. A refusal holds nothing of the input, in every port,
and is safe to log. Its message states the reason, the index, counted in the caller's own text, and
a length or a count. No message, field or cause holds a character or an octet of the input, quoted
or otherwise: no field returns the text, and no refusal keeps a host's error as its cause. An
argument the caller gave, a limit, an index or a code point, is outside the rule. A caller that
shows its text quotes it itself, with ltr8-unicode-units' quotation. The words of a message are each
port's own, and no case states them. Raising anything else, a refusal
of another type or reason, or any abnormal end, fails the case. A case passes when all of this
holds. Where this README allows a port another answer, a rule that names the port's entry in the
hub's `docs/differences.md` and allows that and nothing wider, a reader holds the port to the rule.

## Capabilities

A capability is a question some cases ask that a port may be unable to ask. A case's content marks
each capability it asks, and there are four kinds:

- `octets`: a case holding `octets`. Reading octets is optional for a port.
- `lone_surrogates`: a case holding a text written as an array of code points, anywhere.
- a writer's reason, named as the reason is: a `value` case refused for that reason. A port whose
  value cannot hold what the writer refuses for that reason lacks it.
- a capability of the hub's own, which its README states in one sentence: what in a case's content
  marks it, and what a port lacks that cannot ask it.

The hub's README lists each capability a case of its suite marks, under the heading
`## The capabilities`, in a table of one row a capability: its name in backquotes, then the number
of cases it marks. A port declares each capability it lacks, and the hub's `docs/differences.md`
states each port's declarations. A reader is given its port's declarations. It skips exactly the
cases a declaration marks, and judges every other. A declaration that marks no case of the suite
fails the reader, and so does a skip that no declaration marks. No other case is skipped.

## A limit

A limit is a refusal that no option moves (`docs/limits.md` of ltr8-io-standards): its receiver
must store the value another way, or use another reader. The case format has no kind of refusal for
it.

- The hub's README lists its limits under `## The limits`, outside this contract. A table of
  `Refusal`, `Reads`, `What it holds` and `Bound` has a row for each: the reason or constraint in
  backquotes, and the formats it applies to. A hub with no limit says `No refusal of this library
  is a limit.` in its place. A second table, of `` `max_length` of ``, `Default` and `Ceiling`,
  gives the ceiling of each format that holds a `max_length`, eight times its default.
- A case refused for a limit states its refusal as any other: a `reason`, or a `constraint`.
- A reader maps the list onto its port's kind of refusal, and the cases need no other key.
- The hub's checker holds the list to the suite: each reason or constraint is one of each format
  the row reads, and a case of each format is refused with it; each ceiling is eight times its
  default; and each format with a `max_length` has a row.

## Families

A family's name says the format it asks and what it aims at. A family whose answers rest on a
choice the library makes where its standard leaves one open, or on a place where the library
departs from its standard, is named `choice-…`, and its row in this README's table names the
document that makes the choice. Where such a choice is met within a family of the standard's
answers, this README lists it instead, under the heading `## The choices`, in a table of one row a
choice whose last cell names, each in backquotes, the ids of the cases that rest on it; the hub's
checker holds each id to the suite. Every other answer is the standard's.

A case on which a port and the standard, or the suite's own derivation, disagree is not in the
suite. It is in `../disputed/`, laid out as a family's file, each case holding after its other keys
a `dispute`: a string saying what each side answers and the clause of the standard. No reader reads
that directory; it waits for the owner's ruling, and then moves into the suite or out of the hub.

## When the suite and a reader disagree

A reader fails, as a fault of the suite and not as a case, on anything this README does not
describe:

- in the README: no line stating the version, or a version the reader does not read;
- in the directory: an entry whose name ends in `.json` that is not a regular file; no file; no
  case in any file;
- in a file: a byte that is neither printable ASCII nor a line feed, or a byte order mark; a breach
  of strict JSON, where the reader's parser can tell; `null`; a `family` that is not the file's
  name;
- a key this README does not name, in a file, a case or a refusal; a key it requires that is
  missing; a case holding two of `input`, `octets` and `value`, or two of `refused`, `accepted` and
  `written` where one is allowed;
- a value of the wrong kind: a number that is no integer, a string holding a lone surrogate, an
  array of code points holding none where a text is, an `octets` that is no lower-case base16;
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

Every format but `binary64-text` reads a text under a grammar, and `binary64-text` writes a
binary64. No accepted case holds `written`. A format is named by what its value holds.

| Format | Asks | Value |
|---|---|---|
| `number` | the text is a `number` of the grammar, read to its form | a form, below |
| `scan` | where the `number` opening the text ends | `{"end": E}` |
| `rational` | the text is a `rational` | `{"denominator", "numerator", "sign"}` |
| `complex` | the text is a `complex` | `{"imaginary", "imaginary_sign", "real", "real_sign"}` |
| `hex-float` | the `hex-float` read to the nearest binary64 | its bits |
| `hex-float32` | the `hex-float` read to the nearest binary32 | its bits |
| `binary32` | the `number` read to the nearest IEEE 754 binary32 | its bits |
| `int64` | the `number` read to a signed integer of 64 bits | its decimal string |
| `integer` | the `number` read to an integer of any size | its decimal string |
| `binary64` | the `number` read to the nearest IEEE 754 binary64 | its bits |
| `decimal` | the `number` read to a decimal, its digits as written | `{"exponent", "unscaled"}` |
| `binary64-text` | a binary64 written as a token the grammar reads | `value` is its bits |

### The length of a text

Every format that reads a text, `scan` apart, holds its length to two options of the grammar,
before the text is parsed:

| Option | Admits | Where a case does not set it |
|---|---|---|
| `min_length` | a text of at least this length, 0 or more | any length |
| `max_length` | a text of at most this length, 1 to 1,024 | 128 |

The length is the text's code points (Indexes and lengths). Every number is ASCII, so the unit
changes no number's answer, but only why a text beyond ASCII is refused: for its length where its
code points break an option, and otherwise for its form. By default 129 characters of four octets
are refused for `max_length`, and 128 are `CHARACTER` at 0. A read of a range holds the range's
length.

A port whose text is octets may be given some that are no UTF-8. Each maximal subpart counts one,
the octet BF alone and `E2 82`, a character cut short, alike, and no number holds any, so a text of
a length the options admit is refused `CHARACTER` at the first of them, if not before. That holds
for one that continues nothing as for one that begins a character, and the index is its own place.
To `scan` it is a character that no number goes on with: `12` and then the octet BF end at 2, and
`1.` and then BF are `CHARACTER` at 2. `ED A0 80`, the three that UTF-8 would give a surrogate, are
no more than that: they are no lone surrogate, which has no octets (Text values). Such a port
declares that it lacks `lone_surrogates`, and one whose reads take no octets declares that it lacks
`octets`.

A text of the wrong length is refused for that whether or not it is of the format: 128 letters are
refused `CHARACTER` at 0, and 129 for their length. The refusal is a constraint on the text, naming
the option broken.

The default and the upper bound are the library's own and no standard's, and a text past 1,024 is
read under no option.

Where the host calls a read itself and leaves the caller no place for an option, as Go's
`encoding/json` does of a type of the port's own, `max_length` is 1,024. At 128, a caller who raised
the limit could not read back what they wrote, and would have no way to say so. The port's README
says which read it is.

`scan` is held to neither: it builds nothing, and its answer is where the number ends. A caller asks
it whether a text past the limit has a number's form.

A length is not a value: `1e12` is four code points. The limit bounds the work a text costs, and a
`max` the value it names. `integer`, whose value an exponent makes long, holds `max_length` on its
digits too, and `decimal` holds its exponent to decimal128's (Typed reads).

### The grammar

With every switch off it is RFC 8259 section 6's `number` and nothing more. Six switches widen
it, and `refuse_exponent` narrows it:

```abnf
number       = special / based / [lead] decimal / [lead] natural
lead         = "-" / "+"                    ; "+" only with allow_plus_sign
natural      = "0" / nonzero-digit *(sep DIGIT)
             / digits                        ; only with allow_leading_zeros
digits       = DIGIT *(sep DIGIT)
sep          = [ "_" ]                       ; "_" only with allow_separators
decimal      = natural "." digits [exponent]
             / "." digits [exponent]         ; only with allow_leading_point
             / natural exponent
exponent     = ("e" / "E") ["-" / "+"] digits
                                             ; no text with refuse_exponent
based        = [lead] ("0x" hexdigits / "0o" octdigits / "0b" bindigits)
                                             ; only with allow_radix_prefixes
special      = [lead] (".inf" / ".infinity") / ".nan"
                                             ; only with allow_special_values
hexdigits    = HEXDIG *(sep HEXDIG)          ; octdigits, bindigits alike, over 0-7 and 0-1
rational     = [lead] natural "/" denominator
denominator  = nonzero-digit *(sep DIGIT)
             / *("0" sep) nonzero-digit *(sep DIGIT)
                                             ; only with allow_leading_zeros
complex      = [lead] magnitude ("-" / "+") magnitude ("i" / "j")
             / [lead] magnitude ("i" / "j")
magnitude    = natural ["." digits] [exponent]
             / "." digits [exponent]         ; only with allow_leading_point
hex-float    = [lead] "0x" hexdigits ["." hexdigits] binary-exp
             / [lead] "0x" "." hexdigits binary-exp
binary-exp   = ("p" / "P") ["-" / "+"] digits
```

`DIGIT` and `HEXDIG` are RFC 5234's, of ASCII alone. A digit of another script is in no number, and
is refused as any other character that has no place there: a `1` and then U+0661, the Arabic-Indic
one, is `CHARACTER` at 1 to `number`, and a scan of it ends at 1. A host's own test for a digit may
take such a digit, as `\d` does in some.

The prefixes `0x`, `0o` and `0b` are lower case; the hexadecimal digits are of either case. A
separator stands between two digits of one run, never first, last or doubled, and never beside a
point, a prefix or an exponent's letter. A special value is lower case, and `.nan` takes no sign.
`rational`, `complex` and `hex-float` are read under the same switches. `allow_plus_sign` and
`allow_separators` change all three, and `allow_leading_point` changes `complex` alone: `0x.8p1` is
a `hex-float` under no switch, and no `rational` has a point. `hex-float` needs no
`allow_radix_prefixes`. A hexadecimal float has no suffix: `0x1p0f` and `0x1p0d` are refused.

### Leading zeros, and a number with no exponent

The two switches of ltr8-io/ltr8-number#71 change the ABNF only as it shows.

`allow_leading_zeros` makes `natural` any run of digits, wherever it stands: a `number`, a
`decimal`, the numerator of a `rational`, and each `magnitude` of a `complex`. So `042`, `00` and
`-007.50` are read, in decimal and never as octal: `042` is 42. The denominator of a `rational`
takes leading zeros too, and stays above zero: `1/02` and `01/002` are 1 over 2, and with
`allow_separators` so is `1/0_2`. A run of zeros alone is refused by the ABNF as any text it does
not match whole: `1/0` is `END` at 3, `1/00` `END` at 4, and `1/00x` `CHARACTER` at 4 (The
choices). A separator stands between two digits, as everywhere: `0_42` is 42 with
`allow_separators`, and `_00` and `00_` are refused. The digits after a prefix, after a point, of
an exponent and of a `hex-float` took leading zeros already, and the switch changes none of them. A
prefix is `0x`, `0o` or `0b` alone at the start of a `number`, after its sign: so `00x1F` is
refused `CHARACTER` at 2, as are `00b1` and `00o7`, and `-00x1F` at 3, with `allow_radix_prefixes`
or without it. `00x1p0` is no `hex-float`, `CHARACTER` at 1.

`refuse_exponent` reads no `exponent`, of `e` or `E`, in a `decimal` or a `magnitude`. A scan ends
before the letter, and every other read refuses at it: `1e5` is `CHARACTER` at 1, and its scan
ends at 1; `1.5e` is `CHARACTER` at 3, and its scan ends at 3. A `hex-float`'s `binary-exp` is not
`exponent`, and is read under the switch as without it: `0x1p3` is 8. A hexadecimal digit `e` is
no exponent: `0x1e3p0` is 483, and with `allow_radix_prefixes` `0x1e5` is a based integer. A text
the switch refuses is refused before what a typed read makes of a number, so `1e999` is
`CHARACTER` at 1 under `refuse_overflow` too.

Neither switch adds a reason. A text refused only because `allow_leading_zeros` is off, or because
`refuse_exponent` is on, is refused as every other text the grammar does not match, by Refusals of
the grammar: `042` is `CHARACTER` at 1, as `+1` is `CHARACTER` at 0 without `allow_plus_sign`. No
switch bounds the digits of a part, and every leading zero is counted in a text's length.

The table of the issue, of a `scan` and then a read of `number`, each cell of which the writer
derives and checks. Where the issue gives the read alone, the scan beside it is this README's.

| Text | Neither | `allow_leading_zeros` | `refuse_exponent` | Both |
|---|---|---|---|---|
| `042` | ends 1; `CHARACTER` 1 | ends 3; 42 | ends 1; `CHARACTER` 1 | ends 3; 42 |
| `00` | ends 1; `CHARACTER` 1 | ends 2; 0 | ends 1; `CHARACTER` 1 | ends 2; 0 |
| `-007.50` | ends 2; `CHARACTER` 2 | ends 7; -7.50 | ends 2; `CHARACTER` 2 | ends 7; -7.50 |
| `1e5` | ends 3; a float | ends 3; a float | ends 1; `CHARACTER` 1 | ends 1; `CHARACTER` 1 |
| `0e0` | ends 3; a float | ends 3; a float | ends 1; `CHARACTER` 1 | ends 1; `CHARACTER` 1 |
| `1.5e` | `END` 4; `END` 4 | `END` 4; `END` 4 | ends 3; `CHARACTER` 3 | ends 3; `CHARACTER` 3 |
| `-`, `1.` | `END` 1, `END` 2 | the same | the same | the same |

### Refusals of the grammar

A text of a length the options admit that a format's production does not match whole is refused at
the end of its longest prefix that some text of the production begins with. The reason is `END`
where that prefix is the whole text, and otherwise `CHARACTER`, the index naming the character no
text of the production continues with. So `1.` is refused `END` at 2, `1.x` `CHARACTER` at 2, `01`
`CHARACTER` at 1, and the empty text `END` at 0. `hex-float` and `hex-float32` are refused so, each
by the production `hex-float`.

### `scan`

`scan` reads the longest prefix of the text that some `number` begins with, as a `number` refusal
finds it. Where that prefix is a `number`, the case is accepted, `end` its length, whatever follows
it; otherwise it is refused as `number` refuses that prefix: `CHARACTER` at its end where the text
goes on, `END` where it is the whole text. So `12,` ends at 2 and `01` at 1, while `1.x` is refused
`CHARACTER` at 2, not read as `1`: a scan never gives back a point or an exponent it took. Read
from a range of a larger text, both its end and a refusal's index count from the larger text's
start.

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
- **An `int64` or `integer`** is the integer as a decimal string.
- **A `binary64`** is the 16 lower-case hexadecimal digits of its IEEE 754 binary64 bits, sign bit
  first: `-0` is `8000000000000000`, and NaN is `7ff8000000000000`. A port that cannot tell one
  NaN from another holds every NaN as this one; the bits stated bind a port that can.
- **A `binary32`** is the 8 lower-case hexadecimal digits of its IEEE 754 binary32 bits, NaN being
  `7fc00000`.
- **A `hex-float`** is a `binary64`, and **a `hex-float32`** a `binary32`. The text's exact value is
  its significand's digits times two to the power of its exponent less four for each fraction digit.
- **A `decimal`** is `unscaled` and `exponent`, both decimal strings: the value is `unscaled` times
  ten to the power of `exponent`. Both are as written: `1.50` is 150 and -2, `1e3` 1 and 3, an
  integer of any radix 0. A zero's unscaled value is `0`, signed or not. A zero keeps the places
  after its point and no power of ten above 0: `0.00` is 0 and -2, `0.00e1` 0 and -1, and `0e3` 0
  and 0, where its form keeps the 3. That is of a read. A zero that a program makes for itself may
  hold a power of ten above 0, as a bound of `0e8192` does, and a host's own decimal type may.

### The exact value of a form

A port may read a form on to its exact value. No case states that value, so each port tests these
for itself:

- **An integer of a float form** is held to the digits a typed read holds it to (Typed reads), or
  the form is a way round the limit. The limit is that of the grammar that read the form, so that
  the form answers as that grammar's parser does. Where a port's form cannot hold it, as plain data
  a program may build cannot, the limit is 1,024.
- **A decimal of a float form** is held to the exponent `decimal` holds it to, and a zero to the
  same clamp (Typed reads), or the form is a way round the rule. Where a port's form cannot hold the
  grammar that read it, as plain data a program may build cannot, it is held to 1,024 of the digits
  of its integer part and its fraction as well, its leading zeros among them, and no digit of its
  exponent nor one that the form does not hold. So `1e1024` from such a form is read, as `decimal`
  reads it.
- **An exact fraction** is an integer over another, the lower above zero and the sign on the upper,
  so that `-6/4` is -6 over 4 or -3 over 2, and `-0/5` is a zero of no sign. It is the number and
  not the text: a port finds `6/4` and `3/2` equal. Whether it holds the two as written or in lowest
  terms is the port's. The form holds them as written in every port.
- **An exact complex number** is two decimals, each as `decimal` reads its part, and 0 for a real
  part not written. Each part is held as a decimal is. Where either is past that, the whole is
  refused: no part is rounded, left out or made a zero.

A port that refuses here as it refuses a text names what a typed read names: the constraint
`max_length`, or the limit `exponent`. One that answers with its host's refusal of a number gives
that.

### Typed reads

`int64`, `integer`, `decimal`, `binary64`, `binary32`, `hex-float` and `hex-float32` are reads of a
parser, made from a grammar and options. Each first reads the text as `number`, but `hex-float` and
`hex-float32` as `hex-float`, and refuses it for its length or its form. So no read of a `number`
takes a hexadecimal float, under any switch: to `binary64` and `binary32` alike, `0x1p0` is
`CHARACTER` at 1, and at 3 with `allow_radix_prefixes`. Then, of a text the grammar reads:

| Reason | What is wrong | `index` |
|---|---|---|
| `SPECIAL_VALUE` | a special value, to `int64`, `integer` or `decimal` | 0 |
| `DECIMAL` | a decimal to `int64` or `integer`, without `allow_integral_decimals`, or with it where its value is no integer | the point, or the exponent's letter where there is none |
| `RANGE` | a value `int64` cannot hold | 0 |

`RANGE` is a limit and no reason of syntax (The limits). A case states it as a reason, as
`{"reason": "RANGE"}`, at index 0, which the list of limits maps onto a port's limit kind.

- `int64` holds -2^63 to 2^63 - 1. With `allow_integral_decimals`, a decimal whose value is an
  integer outside that range is `RANGE`, and one whose value is no integer is `DECIMAL` however
  many digits it has: `99999999999999999999.5` is `DECIMAL`.
- `integer` holds `max_length` on its value's digits too, those it has when written out with no
  exponent, sign or leading zero. A value of more is refused for `max_length`, whatever the bounds.
  It is judged from the digits and the exponent, before the value is built: after the form,
  `SPECIAL_VALUE` and `DECIMAL`, and before the bounds. Of a decimal read with
  `allow_integral_decimals`, they are the integer's. By default `1e127` is read, `1e128` and
  `1e700000000` are refused, and `0e700000000` is 0. A text with no exponent never has more digits
  than code points, so this refuses none that its own length does not.
- `decimal` holds the exponent of a value's leading digit to IEEE 754 decimal128's, from -6,176 to
  6,144: its subnormal floor, Etiny, to Emax. For `p` digits in `unscaled`, leading zeros apart, it
  is `p - 1` plus `exponent`. A value past either end is refused for the limit `exponent`,
  whatever the bounds. A case states it as `{"constraint": "exponent"}`, which the list of limits
  maps. It is a rule of the format and no option moves it, and judged from the digits and the
  exponent before the value is built: after the length and the form, and before the bounds and the
  step. So `1e6144`, `1e-6176` and `9.99e6144` are read, and `1e6145`, `10e6144`, `1e-6177` and
  `1e9007199254740993` refused, at the default length.
  - A literal's length and its value's size are two bounds. Every host's arbitrary-precision
    decimal holds `1e1024` as a coefficient of 1 and an exponent of 1,024, cheaply: it is writing
    the value out, or arithmetic that aligns two far exponents, that costs, and the range bounds
    both. An integer is written out in full by its host, so its digits are its size.
  - Subnormals are in, so that every finite decimal128 is read. The coefficient's digits are bounded
    by the text's length and not held to decimal128's 34, so the rule is one of magnitude.
  - A zero is always read. It keeps no power of ten above 0, as Values says, and none below
    decimal128's: its places after the point are clamped at 6,176, so `0e-9999` is 0 and -6,176.
  - A based integer is judged by its text alone: `0x` and 126 `f`s are 128 code points and read by
    default, though the value has 152 decimal digits.
  - No `integer` and no `decimal` is `RANGE`.
- The length of the other typed reads is their text's alone, as that of `number` and its form is:
  `1e128` is `RANGE` to `int64`, `binary64` reads it, and `1e-80000000` is 0 to `binary64`.
- `max_length` so names two lengths of an `integer`: the code points of the text, and the digits of
  the value. A port's message is its own, and is true of the one broken: `1e128` is five code
  points, so it does not say that the text is too long.
- In judging order a typed read's refusals are the constraints `min_length` and `max_length`, then
  the limit `exponent` of a `decimal` or the constraint `refuse_overflow` of a float, and then the
  bounds and the step. The form, and `SPECIAL_VALUE`, `DECIMAL` and `RANGE`, are judged after the
  length and before those.
- `RANGE` is judged before the bounds and the step.

### A float

`binary64`, `binary32`, `hex-float` and `hex-float32` answer the float nearest the text's exact
value, ties to even, as IEEE 754 rounds. A decimal of any number of digits, a based integer and a
hexadecimal float are each rounded once. Rounding first to a binary64 and then to a binary32 gives
another answer for some texts, `0x1.000001000000001p0` and `1.0000000596046447753906251` among them.

- **The nearest may be an infinity**, of the text's sign. It is one at or past the point halfway
  between the greatest finite value and the next power of two:

  | Format | The greatest finite value | The point halfway | That point, written |
  |---|---|---|---|
  | `binary64`, `hex-float` | 2^1024 - 2^971 | 2^1024 - 2^970 | `0x1.fffffffffffff8p1023` |
  | `binary32`, `hex-float32` | 2^128 - 2^104 | 2^128 - 2^103 | `0x1.ffffffp127` |

  So `1e999` is an infinity to `binary64`, and `1e40` to `binary32`.
- **The nearest may be a zero**, of the text's sign, at or below half the least float above zero. So
  `1e-400` is 0 and `-0` is negative zero. No option refuses a text for that.
- **With `refuse_overflow`, a finite text that rounds to an infinity is refused for the constraint
  `refuse_overflow`**, as every constraint is named for its option, and no text that rounds to a
  finite value is. It is no `RANGE`: that reason is a value `int64` cannot hold, a limit (The
  limits). It is a constraint on the text's rounding, judged in the read, and no judgement of a
  value names it: a reader that asks a port to judge a value it already has skips the case under
  that rule.
- **A special value is no overflow.** It reads as what it says, with `refuse_overflow` or without,
  where the grammar admits it.
- **The order** is the length, the form, the overflow, and then the bounds and the step. The cases
  state it, and `refuse_overflow` is judged before the other constraints that follow the form:
  with `refuse_overflow`, `1e999` is refused for `refuse_overflow` under a `max` of 10, and without
  it is refused for `max`.
- **A bound and a step judge the exact value, and not the float** (The options). So `1e350` is
  within a `max` of `1e400`, and is an infinity to `binary64`, while `.inf` breaks that `max`. A
  parser whose `max` is past the greatest float may so answer an infinity: a `max` takes the place
  of `refuse_overflow` only where it is below the point halfway, and it holds one side alone,
  `-1e999` being an infinity under a `max` of 10. In the same way `1e-400` is above an
  `exclusive_min` of 0, and is read as 0.

A port may read a form on to its nearest float. No option applies there, so a form past the greatest
float is an infinity. No case asks it, and each port tests it for itself.

The library reads to a binary64 and to a binary32, and to no other format of IEEE 754. A binary128
and a binary256, `float128` and `float256`, are not supported. That is a decision on what the
library is for. Both are rare in data interchange, and call for handling of the caller's own. None
of the languages that the library is written in has a stable built-in type for either.

A caller who needs one has two reads of a `number` to build on:

- `number` gives the form, which holds the text whole, whatever its exponent: the form of `1e4932`
  is its digits and its exponent as written.
- `decimal` gives the exact value, and covers a binary128's range, which goes to about 1.19e4932,
  and not a binary256's: its exponent is held to decimal128's (Typed reads). So `1e4932` is read at
  the default length, and `1e6145` is refused for `exponent`.

A hexadecimal float has no form of its own, and is read to those two floats alone.

## The options

Every format but `binary64-text` reads under seven switches, each a boolean, off until given
`true`: the five `allow_plus_sign`, `allow_leading_point`, `allow_separators`,
`allow_radix_prefixes` and `allow_special_values`, and the two of ltr8-io/ltr8-number#71,
`allow_leading_zeros` and `refuse_exponent`. Off is RFC 8259's reading. A switch given `false` is
the same as one not given, and a case states a switch only to turn it on. Where this README or a
family's `about` says every switch on, or all on, it means the five: the two are on only where a
case names them. Each format also takes `min_length` and `max_length`, each an integer (The length
of a text); `scan` takes them as options of its grammar, and is not held to them.

`int64` and `integer` take `allow_integral_decimals`, a boolean: a decimal whose value is an
integer, `1.0`, `1e3`, `100e-2`, is read as that integer.

`binary64`, `binary32`, `hex-float` and `hex-float32` take `refuse_overflow`, a boolean, off until
given `true`: a finite text that rounds to an infinity is refused for `refuse_overflow` (A float).
It is an option of the parser, as the bounds are, and changes no other read of it.

The typed reads take five bounds, each a decimal string of RFC 8259's form:

| Option | Admits | Constraint |
|---|---|---|
| `min` | values at least this | `min` |
| `exclusive_min` | values above this | `exclusive_min` |
| `max` | values at most this | `max` |
| `exclusive_max` | values below this | `exclusive_max` |
| `multiple_of` | values an integer multiple of this | `multiple_of` |

Each judges the exact value the text writes, not the value read: `0.30000000000000001` is above a
`max` of `0.3`, though its `binary64` is `0.3`'s. Where a port judges a value already read, a reader
gives it the exact value of a float's text, and not the float. A text refused for its length, by the
grammar, by its type or for a `decimal`'s `exponent` is refused for that first: the limit
`exponent` is judged after `max_length` and before `min`. Of the bounds, the lower is judged first,
then the upper, then the step. NaN breaks every bound and is no multiple; an infinity breaks the
bound on its side and is no multiple.

A grammar is not built, and the case is `{"options": true}`, where `min_length` is negative, where
`max_length` is outside 1 to 1,024, or where `min_length` is above `max_length`, set or by default:
for `scan` as for the rest. A `min_length` of 0 admits every length. One that is no integer builds
none either, which no case can state and each port tests for itself.

A port whose type for a length holds no negative cannot be given one, and that is its refusal: its
reader passes the 24 cases of a `min_length` or a `max_length` below zero, as cases run and not
skipped, and asserts their number.

A bound or a step has at most 1,024 digits, those of its unscaled value, the digits as written, and
the power of ten beside them is -8,192 to 8,192: `0.1e8193` is within it.

A parser is not built, and the case is the same, where a bound or the step is past either size;
where `min` and `exclusive_min` are both set, or `max` and `exclusive_max`; where `multiple_of` is
not above zero; where the lower bound is above the upper, or equal to it with either exclusive; or
where no multiple of `multiple_of` lies between them. Whether options are coherent is judged apart
from the read they are given to: a `min` of `1e30` builds a parser whose `int64` read refuses every
text.

## Writing

`binary64-text` writes a binary64: NaN as `.nan` and the infinities as `+.inf` and `-.inf`, each
read back by the grammar with every switch on. A finite binary64 is written in the port's own
spelling, which must read back to the same bits, and is stated by no case.

A port may write an exact decimal as text. No format asks it, and the spelling is the port's own, or
its host's where the type is the host's: 1 and 3 may be `1e3`, `1E+3` or `1000`. The text is a
`number` of RFC 8259 and reads back to the same number, under a `max_length` that admits it. Whether
it reads back to the same `unscaled` and `exponent` is the port's to say. Each port tests this for
itself.

## Allowed differences

A port whose entry in [`../../docs/differences.md`](../../docs/differences.md) says it rounds a
binary32 twice is held, on a `binary32` or a `hex-float32` case that accepts a text, to the binary32
nearest the binary64 nearest the text's exact value, and on every other case as stated. Where the
case sets `refuse_overflow`, and that binary32 is an infinity the text does not say, it is held to
the constraint `refuse_overflow`: `340282356779733661637539395458142568447` is one below the point
halfway, and its nearest binary64 is that point. Its bounds and its step judge the exact value, as
every port's do. The overflow is judged first, so a text that it refuses so and that breaks a bound
or the step as well is `refuse_overflow` to it too. No case states one.

A port whose entry there says that a `max_length` of 0 is one not set makes a grammar of the default
from it. Eleven cases refuse that option, one a format that takes it and each with no other option.
On each, such a port is held to this in place of the refusal: the grammar is made, and the format's
read refuses a text of 129 code points for `max_length` and not one of 128. Of `scan`, which no
length holds, the grammar is made and no more. The eleven are run and not skipped. No port reads a
bound of 0 as one not set.

## The capabilities

| Capability | Cases | A port lacks it where |
|---|---:|---|
| `octets` | 779 | it has no read that takes octets |
| `lone_surrogates` | 7 | its string cannot hold a lone surrogate, or its text is octets |
| `allow_leading_zeros` | 4,572 | its grammar has no switch for leading zeros |
| `refuse_exponent` | 4,572 | its grammar has no switch that refuses an exponent |

A case whose `options` set `allow_leading_zeros` marks the capability of that name, and one whose
`options` set `refuse_exponent` marks that one; a case that sets both marks both. A port whose
grammar lacks the switch declares the capability, and its reader skips the cases it marks. A reader
never asks such a case of a grammar made without the switch: the answer would be the grammar's
with the switch off, and a case that passed so would say nothing of the port. A port that has the
switch declares nothing, and its reader gives the switch to the grammar of every case that sets it.

## The families

| Family | Cases | What it aims at | Answers from |
|---|---:|---|---|
| [`at-a-bound`](at-a-bound.json) | 784 | A value equal to its bound, the texts beside it nearer than a float tells apart, and zero of each sign: of each sign, under each of the four bounds, in every typed read | this README, The options |
| [`choice-binary32`](choice-binary32.json) | 126 | Decimal texts and based integers read to the nearest binary32, rounded once, those that two roundings get wrong among them, and hexadecimal floats, which it refuses | IEEE 754 rounding; the library's grammar |
| [`choice-binary64-text`](choice-binary64-text.json) | 3 | The special binary64 values written as tokens | YAML 1.2.2 section 10.3.2's spellings, as the library writes them |
| [`choice-complex`](choice-complex.json) | 64 | The complex form, with every switch off and every one on | the library's grammar, this README |
| [`choice-constraints`](choice-constraints.json) | 1,607 | Bounds and steps on each typed read, their order, a text and its float either side of a bound, a bound at and past the greatest size it may have, an exponent far past every bound and past decimal128's, a decimal of 1,024 digits written out, a zero under a step of a higher power of ten, a negative based integer at each bound and beside it, an infinity under a bound within the doubles and past them, a value past its type under each, and options that build no parser | the library's options, this README |
| [`choice-decimal-exponent`](choice-decimal-exponent.json) | 97 | The exponent of an exact decimal, held to IEEE 754 decimal128's, subnormals included: each end and one past it, of either sign and of several digits; values of more digits written out than the default length, read at it; exponents past an int64; zeros of any exponent, clamped; the rule under the switches, the length and the bounds, and after the length and the form; and an integer, which keeps its limit on digits written out | IEEE 754 decimal128's exponent range; this README, Typed reads |
| [`choice-hex-float`](choice-hex-float.json) | 84 | C99's hexadecimal floating constant (section 6.4.4.2), narrowed, read to the nearest binary64: halfway points, overflow, underflow, exponents longer than any integer | the library's grammar: lower-case `0x`, no suffix, a sign; IEEE 754 rounding |
| [`choice-leading-zeros`](choice-leading-zeros.json) | 5,748 | Texts with leading zeros and without, under `allow_leading_zeros` and `refuse_exponent` each unset and set, alone and together, beside the five switches: before each kind of part, of each sign, with separators, before a prefix and a special value, beside a digit of another script; each rational's numerator and denominator, a denominator of zeros alone among them; each magnitude of a complex; a hexadecimal float; the edges of each typed read; a length and one past it, every zero counted | the library's grammar and its switch `allow_leading_zeros`, `docs/surface.md`; RFC 8259 section 6 where no switch is on |
| [`choice-hex-float32`](choice-hex-float32.json) | 86 | The same texts, and those at and beside the points a binary32 rounds at, read to the nearest binary32, rounded once | the library's grammar; IEEE 754 rounding |
| [`choice-length-limit`](choice-length-limit.json) | 1,174 | Texts at the length limit and past it, by default, set lower and set higher, to the upper bound, and at, below and past a least length, well formed and malformed; texts beyond ASCII, with characters of each leading octet of UTF-8, whose length is their code points, a lone surrogate one, and octets that are no UTF-8, each maximal subpart one; an integer whose exponent takes it past the limit, and decimals of as many digits written out, large, small and zero; a scan, held to no length; options on the length that build no grammar, those past the upper bound among them | the library's limit, this README |
| [`choice-overflow`](choice-overflow.json) | 498 | A finite text past the greatest float, to each read of a float: an infinity, or `refuse_overflow` under that option, at the point halfway to the next power of two, beside it and far past it, of each sign; the zeros and the special values, which the option does not refuse; the order of the form, the overflow and the bounds; a bound past the greatest float, at the point halfway and at that float | IEEE 754 rounding; the library's options, this README |
| [`choice-rational`](choice-rational.json) | 50 | The rational form, with every switch off and every one on | the library's grammar, this README |
| [`choice-refuse-exponent`](choice-refuse-exponent.json) | 3,396 | Texts with an exponent and without, under `refuse_exponent` and `allow_leading_zeros` each unset and set, alone and together, beside the five switches: an exponent after an integer, a fraction and a leading point, of `e` and `E`, of each sign, with digits and without, at the end and before another character; in each magnitude of a complex; a hexadecimal float's binary exponent and its digit `e`; each typed read, and the order of its refusals | the library's grammar and its switch `refuse_exponent`, `docs/surface.md`; RFC 8259 section 6 where no switch is on |
| [`choice-reads`](choice-reads.json) | 587 | Each typed read but those of a binary32 and of a hexadecimal float: its range, its exponent, one past 64 bits among them, its refusals, with and without integral decimals; decimals of many digits at and beside a halfway point | IEEE 754 rounding; the library's types and reasons |
| [`choice-special-values`](choice-special-values.json) | 29 | NaN and the infinities, spelled as YAML 1.2.2's core schema spells them and otherwise | YAML 1.2.2 section 10.3.2, lower case only, with `.infinity` |
| [`choice-switches`](choice-switches.json) | 280 | The texts each switch admits, under no switch, each alone and all | the library's grammar, wider than RFC 8259 |
| [`exact-values`](exact-values.json) | 48 | Forms and exact values: zeros, the edges of 64 bits, long runs, every scale | RFC 8259 section 6; Python's `int` |
| [`module-tables`](module-tables.json) | 306 | Texts first stated as one port's grammar tests; no port is the reference | as each case's format |
| [`no-utf8`](no-utf8.json) | 611 | Octets that are no UTF-8, read by every format that reads a text: alone, in each place of a text and at its end, beside a whole character beyond ASCII and beside another fault, and where a scan ends at one | RFC 8259 section 6; the library's grammar; this README, The length of a text |
| [`other-digits`](other-digits.json) | 632 | A digit of another script in each place that a digit may stand, in every form and every read of a text: Arabic-Indic, Devanagari and fullwidth digits, and one beyond the BMP; a superscript and a fullwidth letter in some; and where a scan ends at one | RFC 5234 appendix B.1's `DIGIT` and `HEXDIG`; this README's index |
| [`refusals`](refusals.json) | 139 | Numbers cut at each place, and broken there by a character | RFC 8259 section 6; this README's index |
| [`rfc-8259`](rfc-8259.json) | 84 | RFC 8259 section 6's number, section 13's examples, and texts it refuses | RFC 8259 sections 6 and 13 |
| [`sampled`](sampled.json) | 300 | Texts joined from a number's pieces, and numerals of every kind, at random | as each case's format |
| [`scans`](scans.json) | 47 | Where a number opening a larger text ends | RFC 8259 section 6; this README's scan |
| [`short-texts`](short-texts.json) | 366 | Every text to two characters over a number's characters | RFC 8259 section 6; the library's grammar |
| Total | 17,146 | | |

A case of a family other than `choice-length-limit`, `choice-decimal-exponent` and
`choice-leading-zeros`, each of which asks the default maximum length, that the default would refuse
states a `max_length` of 1,024, unless that would refuse it too.

Every verdict is computed by `../tools/write_cases.py` from regular expressions it builds from the
ABNF above, and every one under no switch is held to an expression written from RFC 8259 section
6's ABNF alone; a text the two judge apart stops the writer. Every verdict, reason and index of the
grammar, under every setting of the seven switches, is held as well to a walk of the ABNF written
by hand, which shares nothing with the expressions, and a disagreement stops the writer. The
families of the two switches stop it too where a class of text, a format or a setting of the two is
missing from them, where a cell of ltr8-io/ltr8-number#71's table is not what the writer derives,
and where an accepted value is not the one Python's `decimal.Decimal`, or `int` of a based integer,
reads from the text. Values are Python's `int` and
`fractions.Fraction`. A binary64 and a binary32 are rounded by the writer from the exact value, in
integers; the binary64 of a decimal text is held to Python's `float`, and of a hexadecimal one to
`float.fromhex`, both of which round once, and a binary32 is held to its two neighbours, neither
of which lies nearer the exact value. A disagreement stops the writer. The reason and the index
are the writer's, by the rules above; RFC 8259 names neither.

## The choices

A choice the library makes that no ruling and no standard has settled, met within a family of the
two switches, which are `choice-` families for the switches themselves. The row names every case of
the suite whose answer rests on it: read the other way, the reason or the index would differ.
`check.py` holds the row to the cases `write_cases.py` finds resting on it. It awaits the owner's
ruling, and where it is ruled the other way the cases to change are those it names.

| Choice | Made by | Cases |
|---|---|---|
| The reason and the index of a denominator of zeros alone under `allow_leading_zeros`: the ABNF's, so that `1/0` is `END` at 3, `1/00` `END` at 4 and `1/00x` `CHARACTER` at 4. The other reading refuses such a denominator where the grammar of no switch refuses it, `CHARACTER` at its first zero. The row names each case under the switch whose read stops within or just after a denominator's leading zeros, a nonzero digit not yet read | this README, Leading zeros, and a number with no exponent | `choice-leading-zeros.rational.zeros.json.8`, `choice-leading-zeros.rational.zeros.all-on.8`, `choice-leading-zeros.rational.zeros.json.9`, `choice-leading-zeros.rational.zeros.all-on.9`, `choice-leading-zeros.rational.zeros.json.10`, `choice-leading-zeros.rational.zeros.all-on.10`, `choice-leading-zeros.rational.zeros.json.11`, `choice-leading-zeros.rational.zeros.all-on.11`, `choice-leading-zeros.rational.zeros.json.26`, `choice-leading-zeros.rational.zeros.all-on.26`, `choice-leading-zeros.rational.zeros.json.27`, `choice-leading-zeros.rational.zeros.all-on.27`, `choice-leading-zeros.rational.zeros.json.28`, `choice-leading-zeros.rational.zeros.all-on.28`, `choice-leading-zeros.rational.zeros.json.29`, `choice-leading-zeros.rational.zeros.all-on.29`, `choice-leading-zeros.rational.zeros.all-on.30`, `choice-leading-zeros.rational.zeros.plus-sign.3`, `choice-leading-zeros.rational.zeros.json.31`, `choice-leading-zeros.rational.zeros.all-on.31`, `choice-leading-zeros.rational.zeros.json.32`, `choice-leading-zeros.rational.zeros.json.33`, `choice-leading-zeros.rational.zeros.all-on.33`, `choice-leading-zeros.rational.zeros.separators.2`, `choice-leading-zeros.rational.zeros.json.35`, `choice-leading-zeros.rational.zeros.all-on.35`, `choice-leading-zeros.rational.zeros.separators.4`, `choice-leading-zeros.rational.zeros.json.36`, `choice-leading-zeros.rational.zeros.all-on.36`, `choice-leading-zeros.rational.zeros.separators.5`, `choice-leading-zeros.rational.zeros.json.37`, `choice-leading-zeros.rational.zeros.json.38`, `choice-leading-zeros.rational.zeros.json.39`, `choice-leading-zeros.rational.zeros.all-on.39`, `choice-leading-zeros.rational.zeros.separators.8`, `choice-leading-zeros.rational.zeros.json.40`, `choice-leading-zeros.rational.zeros.all-on.40`, `choice-leading-zeros.rational.zeros.separators.9`, `choice-leading-zeros.rational.zeros.json.41`, `choice-leading-zeros.rational.zeros.all-on.41`, `choice-leading-zeros.rational.zeros.separators.10`, `choice-leading-zeros.rational.zeros.json.45`, `choice-leading-zeros.rational.zeros.all-on.45`, `choice-leading-zeros.rational.zeros.json.46`, `choice-leading-zeros.rational.zeros.all-on.46`, `choice-leading-zeros.rational.zeros.json.47`, `choice-leading-zeros.rational.zeros.all-on.47`, `choice-leading-zeros.rational.zeros.json.48`, `choice-leading-zeros.rational.zeros.all-on.48`, `choice-leading-zeros.rational.zeros.json.50`, `choice-leading-zeros.rational.zeros.all-on.50`, `choice-leading-zeros.rational.zeros.json.51`, `choice-leading-zeros.rational.zeros.all-on.51`, `choice-leading-zeros.rational.zeros.json.53`, `choice-leading-zeros.rational.zeros.all-on.53`, `choice-leading-zeros.rational.zeros.json.55`, `choice-leading-zeros.rational.zeros.all-on.55`, `choice-leading-zeros.rational.zeros.json.59`, `choice-leading-zeros.rational.zeros.all-on.59`, `choice-leading-zeros.rational.zeros.json.64`, `choice-leading-zeros.rational.zeros.all-on.64`, `choice-leading-zeros.rational.zeros.json.65`, `choice-leading-zeros.rational.zeros.all-on.65`, `choice-leading-zeros.rational.zeros.json.69`, `choice-leading-zeros.rational.zeros.all-on.69`, `choice-leading-zeros.rational.both.json.8`, `choice-leading-zeros.rational.both.all-on.8`, `choice-leading-zeros.rational.both.json.9`, `choice-leading-zeros.rational.both.all-on.9`, `choice-leading-zeros.rational.both.json.10`, `choice-leading-zeros.rational.both.all-on.10`, `choice-leading-zeros.rational.both.json.11`, `choice-leading-zeros.rational.both.all-on.11`, `choice-leading-zeros.rational.both.json.26`, `choice-leading-zeros.rational.both.all-on.26`, `choice-leading-zeros.rational.both.json.27`, `choice-leading-zeros.rational.both.all-on.27`, `choice-leading-zeros.rational.both.json.28`, `choice-leading-zeros.rational.both.all-on.28`, `choice-leading-zeros.rational.both.json.29`, `choice-leading-zeros.rational.both.all-on.29`, `choice-leading-zeros.rational.both.all-on.30`, `choice-leading-zeros.rational.both.plus-sign.3`, `choice-leading-zeros.rational.both.json.31`, `choice-leading-zeros.rational.both.all-on.31`, `choice-leading-zeros.rational.both.json.32`, `choice-leading-zeros.rational.both.json.33`, `choice-leading-zeros.rational.both.all-on.33`, `choice-leading-zeros.rational.both.separators.2`, `choice-leading-zeros.rational.both.json.35`, `choice-leading-zeros.rational.both.all-on.35`, `choice-leading-zeros.rational.both.separators.4`, `choice-leading-zeros.rational.both.json.36`, `choice-leading-zeros.rational.both.all-on.36`, `choice-leading-zeros.rational.both.separators.5`, `choice-leading-zeros.rational.both.json.37`, `choice-leading-zeros.rational.both.json.38`, `choice-leading-zeros.rational.both.json.39`, `choice-leading-zeros.rational.both.all-on.39`, `choice-leading-zeros.rational.both.separators.8`, `choice-leading-zeros.rational.both.json.40`, `choice-leading-zeros.rational.both.all-on.40`, `choice-leading-zeros.rational.both.separators.9`, `choice-leading-zeros.rational.both.json.41`, `choice-leading-zeros.rational.both.all-on.41`, `choice-leading-zeros.rational.both.separators.10`, `choice-leading-zeros.rational.both.json.45`, `choice-leading-zeros.rational.both.all-on.45`, `choice-leading-zeros.rational.both.json.46`, `choice-leading-zeros.rational.both.all-on.46`, `choice-leading-zeros.rational.both.json.47`, `choice-leading-zeros.rational.both.all-on.47`, `choice-leading-zeros.rational.both.json.48`, `choice-leading-zeros.rational.both.all-on.48`, `choice-leading-zeros.rational.both.json.50`, `choice-leading-zeros.rational.both.all-on.50`, `choice-leading-zeros.rational.both.json.51`, `choice-leading-zeros.rational.both.all-on.51`, `choice-leading-zeros.rational.both.json.53`, `choice-leading-zeros.rational.both.all-on.53`, `choice-leading-zeros.rational.both.json.55`, `choice-leading-zeros.rational.both.all-on.55`, `choice-leading-zeros.rational.both.json.59`, `choice-leading-zeros.rational.both.all-on.59`, `choice-leading-zeros.rational.both.json.64`, `choice-leading-zeros.rational.both.all-on.64`, `choice-leading-zeros.rational.both.json.65`, `choice-leading-zeros.rational.both.all-on.65`, `choice-leading-zeros.rational.both.json.69`, `choice-leading-zeros.rational.both.all-on.69` |

## Disputed cases

`../disputed/` holds the cases on which a port and this suite differ, out of the suite until the
owner rules, each stating the suite's answer and, in `dispute`, the other. There are none: no port
disputes a case, and the directory is written when one does.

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
family is a new file here, written by the tool, with its row in the table above. A format renamed
keeps each case's number: an id holding the old name is retired with it, and never reused.
