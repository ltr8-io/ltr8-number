# The conformance suite

This directory is the conformance suite of ltr8-number: cases of texts and answers, in JSON, that
every port must answer as stated. Each port has one test, its reader, that reads every file here and
checks every case against the library. This README is everything a reader's author needs. Its first
sections are the contract every ltr8 hub's suite shares, held byte for byte with ltr8-io-standards'
`docs/case-format.md`; the later ones are this hub's formats, options, values, reasons and families.

A port reads the suite at a pinned commit of this hub, or a checkout this hub's checker has
passed.

The cases are written to version 3 of the case format.

## The limits

A limit is a refusal that no option moves, by the owner's rule of 2026-12-16
(ltr8-io-standards `docs/limits.md`): its receiver must store the value another way, or use
another reader. A case refused for a limit states its refusal as any other, and a reader maps
this list onto its port's kind of refusal.

| Refusal | Reads | What it holds | Bound |
|---|---|---|---|
| `exponent` | `decimal` | the exponent of a decimal's leading digit, as decimal128 holds it | -6,176 to 6,144 |
| `RANGE` | `int64` | a signed 64-bit integer | -2^63 to 2^63 - 1 |
| `RANGE` | `uint64` | an unsigned 64-bit integer | 0 to 2^64 - 1 |

`max_length` is a constraint, which a caller raises up to its ceiling. A text over a
`max_length` at its ceiling can be moved no further. The digits of an `integer`'s value are held to
the same option, and need no row of their own.

| `max_length` of | Default | Ceiling |
|---|---:|---:|
| `number`, `rational`, `complex`, `hex-float`, `hex-float32`, `binary32`, `binary64`, `int64`, `uint64`, `integer`, `decimal` | 128 | 1,024 |

`refuse_overflow` is a constraint and no limit: a caller who admits the special values leaves it
off, and `binary64` and `binary32` then answer an infinity.

<!-- common: begin -->
## The version

This is version 3 of the case format. The version is raised when a reader written to the last one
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
  as this README's table of options says for the format, for its read and its write alike. An
  option the object does not name is unset, and one this README gives a default then holds it.
  Which reads and writes the question is asked of follows from the object (Judging a case). An
  option whose value is a list is the set the list holds, never a way of saying the option is unset.
  A list this README says admits what it holds admits nothing when it is empty, so no parser is made
  with it and the case refuses the options; a list that excludes what it holds excludes nothing when
  it is empty, and the parser is made as the options are written.
- At most one of:
  - `input`: a text value (below), read by the format.
  - `octets`: a string of lower-case base16 digits, the octets read by a format this README says
    reads octets. It is used only where the octets are no UTF-8 of a text; a text's octets are
    stated as its `input`.
  - `value`: a value, in the shape this README gives the format, written by it under the case's
    `options`, or under none where it holds none.
- Then:
  - with `input` or `octets`, exactly one of `refused` and `accepted`, and `written` beside
    `accepted` exactly where this README says, of the format, that an accepted read holds it. A
    format may write values, through `value` cases, while its reads hold none, as where two hosts'
    types write two texts for one value read: one that reduces a rational and one that keeps its
    terms as read;
  - with `value`, exactly one of `refused` and `written`;
  - with none of the three, `refused`, holding `options`: the options build no parser.
- `refused`: an object with exactly one of these, in this order:
  - `reason`, a string, and `index`, an integer of zero or more. With `input` or `octets`, the
    reason is one of the format's reasons of a read in this README, and the port refuses the text
    with its syntax refusal, of that reason, at that index, and `index` is absent exactly where
    this README says the reason names no position. With `value`, the reason is a reason of a read
    of the format or one of its writer's reasons (Judging a case, A writer's reason), the port's
    write refuses the value for it, and `index` is absent: a value has no position, and the case
    states no text the write would have made. Where the reason is a read's, the port's refusal
    still carries its index into that text (Indexes and lengths), which the reader does not
    compare.
  - `constraint`, a string, the name of the option broken, as `options` names it, which the case
    sets or which has a default; or of a rule this README lists for the format: one its parser holds
    every value to, which no option sets. The port refuses with its constraint refusal, naming that
    option or rule, and no index. What breaks it is the value read, from a text of the format,
    unless this README says that the constraint is on the text, or that it is judged of the text
    before its form, as a length in the value's unit counted from the text's size: then the text is
    refused for it whether or not it is of the format, and a text not of the format gives no value.
    With `value`, the port's write refuses the value for it: the value breaks it, or the text the
    write would write breaks a length. A port names a constraint as it names the option or the rule,
    in its own casing: `max_length` is `MAX_LENGTH` or `maxLength`, and nothing else.
  - beside a `constraint` that bounds a length, `min_length`, `max_length` or `length`, and
    beside no other, `count`: an integer of zero or more, the count the bound was held to
    (Indexes and lengths). A read's refusal for a length of two units that the text is within
    holds none.
  - `options`, the value `true`: building a parser with the case's options is refused.
- `accepted`: the value read, in the shape this README gives the format. A format that answers
  only whether a text is of it reads no value: its `accepted` is `true` where the text is of it
  and `false` where it is not, and its `refused` is only ever the options.
- `written`: a text value, the text the format writes for the value under the case's options: the
  value read, for a case with `input` or `octets`, or `value`.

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
outside the text, or inside a character, fails the case; the reader takes for no index only the
port's sign of none, below.

A refusal's index has one rule, in every port. It counts from the start of the text, and not from
the start of a range of it that is read or written: of a read and of a write of a text, the text is
the caller's own. A refusal whose reason names no place carries no index: a port gives -1 where its
index is an integer that cannot be absent, as in Java and Go, and an absent index otherwise, as
`undefined` and `None`. A caller passes it through unchanged and reads no character by it. A write
of a text is refused as the read of that text, with the read's index. A write of a value refused for
a reason a read gives is refused as the read of the text the write would have made: the same reason,
and the same index, into that text. A case states no index for a writer's reason; a port's refusal
for one carries an index only where the hub's README says what it names, into the value the write
was given and counted as every index is, and no index otherwise. The index a caller's refusal is
handed counts from the start of the text it is handed with: where a write of a range hands it the
range's text, the index is into that text, and the library's own refusal, which carries the caller's
whole text, counts from that text's start. A case states the index of a read and of a write of a
text; it states none of a write of a value, since it states no text the write would have made, and
the reader compares none there, so that a port's own tests hold it.

A length a format judges a text by, a whole number of quanta or a maximum, counts code points too,
unless this README says otherwise for the format. Most texts are ASCII, where every unit agrees. A
length an option states of the value counts the value's own unit, which this README names for the
option.

A length an option states of the text counts its code points too, in every port. A lone surrogate
counts one, and so does a surrogate pair. Where the input is `octets`, each well-formed character of
their UTF-8 counts one, and so does each maximal subpart of an ill-formed sequence (the Unicode
Standard, section 3.9), the one U+FFFD a decoder puts in its place: `E2 82` is one, and `ED A0 80`,
the octets of an encoded surrogate, three.

A refusal for a length holds its `count` in the unit of the length it bounds, but as the next
paragraph says of a length of two units. Of a read, it is the code points of the text read, counted
as above, or the value's own unit where this README says the option counts the value. Of a write, it
is the same count of the text the write would have written, or of the value where the option counts
the value. The bound the count was held to is no key of a case (Judging a case, A refusal's
figures).

A length this README says counts the text in one read and the value in another, as a `max_length`
that holds a text's code points and, of a read that makes a value of more digits than its text, the
value's digits written out, is a length of two units. A refusal for one holds its `count` where the
text itself breaks the bound: the text's code points. Where the text is within the bound and the
value written out broke it, the refusal holds no `count`: the case states none, a port's refusal
carries none, which is the absent figure of its language, and a reader holds that it is absent. A
write of a text refuses as the read does. A write's refusal of a value for such a length always
holds one: the code points of the text it would have written. For an accepted text, a text written
and a write, a length of two units is a length on the text. A read whose text breaks the bound is
refused for a constraint on the text, and is not read again. A read whose text is within the bound
is refused for a constraint on the value, which broke it: it is read again and written again
(Judging a case, Refused, with a constraint), the length left out holding its default, or the figure
this README gives the read again, and not its ceiling, and the write's refusal is taken by its
constraint and a count that breaks the case's bound, since the case states none.

## Judging a case

A case with no `options` is asked of every read and every write the port has for the format: its
plain ones, and those of a parser made with no option. A case with `options` is asked of the
parser made with them alone. A parser is what a port makes from options to read the format, and to
write it where the format writes; in a port that has formats, it is the format made from them. The
questions a port may answer for a format are these, and the hub's `docs/surface.md` gives each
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
- a write of a value, of each host type the port writes for the format, into a text and, where the
  port writes octets, into octets;
- a write by parts;
- a write of a text, which writes the text as given;
- the check of a write, which answers whether a value, its parts or a text would be written.

In a language that raises nothing, as Go and Rust, the read that raises a refusal is the one that
returns it as an error. What this contract says of a refusal raised holds of one returned.

A reader asks a case through every one of these its port has. A port that lacks a question
declares nothing for it and skips no case: it may have no read of a range, no refusal answered
without raising, no write by parts, no write of a text, or no check of a write. A port that has
the question but cannot ask a case of it declares a capability (below): one whose write takes no
options declares `write_options`, and skips each `value` that holds an option this README's list
of the writer's options does not. The reader holds each answer to the case:

- **Refused, with a reason.** The raising read raises the port's syntax refusal for the format,
  whose reason is the case's and whose index is the case's, or has none where the case states none.
  The refusal answered without raising gives the same. Every other read refuses. A port that gives
  the format no raising read, only a boolean or an absent value, is held to the verdict alone.
- **Refused, with a constraint.** The raising read raises the port's constraint refusal, naming the
  case's option or rule and carrying the case's `count` where it holds one, and no count where the
  case holds none, of a length of two units, and the refusal answered without raising gives the
  same. Every other read refuses. The judgement of the value names the same too. To have the value,
  the reader reads the text again with the case's options, leaving out each that names a constraint
  on the value. One that names a constraint on the text stays, and so does one that says how a text
  is read. The reader then asks the judgement of that value by all the case's options, and writes
  that value through every write of the parser made with them all, and of no other: no bound is
  lifted for the write again, as a spelling out of bounds lifts one, and nothing it refuses is read
  back. Each write refuses as the rule of
  a write (below) says, in the read's order: the reader takes the case's constraint, with the case's
  `count` where it holds one, and of a length of two units the case holds no count for, with a count
  that breaks the case's bound, or a refusal for a length that the case sets, which the text the
  write would write breaks, and nothing else. For such a length it compares no `count`, since the
  case states no text written. A hub writes no case refused for a constraint on the value read whose
  value, written again under all the case's options, has a text that breaks a length held by its
  default, which the case does not set. Where a format has such a value, the hub states that write
  as a `value` case of its own, refused for that length with its `count`. The hub's checker cannot
  see such a case, since a refused read states no value: the hub's generator holds it. A length this
  README says counts the value is a constraint on the value as any other: its value is read again
  and written again, and the write's `count`, of the same value, is the case's. The reader asks
  neither where the constraint is on the text, as a length that counts the text is, since no value
  is judged and a write chooses its own spelling, nor where no read of the port gives the value, as
  where each holds the rule that is broken, or where the text, read without the constraint, is
  refused. Where a constraint left out is itself a length, its default holds in the read again, as
  for any option the case does not set, and not its ceiling; where this README says the read again
  sets it to a figure of its own, as the format's greatest length, the reader reads again so.
- **Refused, the options.** Making the parser with the case's options is refused. This is a
  verdict alone: a case never states why options admit nothing, and the names a port gives to why
  are its own, in its language's idiom.
- **Accepted.** Every read accepts, and the value read equals `accepted` as this README says for the
  format; the judgement of it by the case's options names nothing. Where the case holds `written`,
  every write of the parser the case is asked of, given the value read, writes exactly that text,
  but where the case is a spelling out of bounds (below). Wherever a reader asks a parser to write
  `written`, here and in a spelling out of bounds, it asks that same parser to read `written`, and
  holds the value it reads to the value the case's read gave, as the rule of a write says: the same
  value. The equality is of the values, as this README states them. Where `accepted` states a form
  and not only a value, as of a part not written or a magnitude as written, the read back is held to
  what this README says a read back of the form gives, and not to the form: a hub whose `accepted`
  is a form states that in its README. A `value` case is no part of this: its write may round. A
  format that answers whether answers `true` or `false` through every read, as `accepted` states.
- **A value.** The reader makes the port's value from `value`, as this README says, and writes it
  through every write of the parser the case is asked of: each writes exactly `written`, or each
  refuses as `refused` states. A refusal with a reason gives that reason; one with a constraint
  names it, with the case's `count` where it holds one. A write's refusal for a reason of a read
  names the index that read gives, into the text the write would have written (Indexes and
  lengths); a case names none, and the reader compares none.

**The rule of a write.** A write of a value appends a text that the same parser reads back as the
same value. It judges the value as that read would judge the text it would write, in the read's
order, a length first, once no writer's reason refuses it: it refuses where that read would refuse
the text, with the refusal the read would give, and it refuses a value the format cannot spell, for
a writer's reason (below). A writer's reason is judged first, before the lengths and every option: a
value the form cannot spell has no text to judge, and a value past the library's range is refused
for it whatever its text's length. So where a value read is refused for a `max`, and the text its
write would write is shorter than the case's `min_length`, the write is refused for `min_length`. A
write past a bound on a run of digits is refused for the reason `## The bounds of a run of digits`
gives, with the read's kind (The kind of a write's refusal), and no index is compared. Its one
exception is a spelling out of bounds. The cases state the rule, and the reader holds it by them and
by the questions below.

**The kind of a write's refusal.** A writer's reason, a row of `## The writer's reasons`, is given
with the port's refusal for a value it cannot write, whose name the hub's `docs/surface.md` gives,
whether a read has a reason of that name or not. A reason of a read that is no row of that table is
given with the port's syntax refusal, of that reason, or with its limit refusal where this README
lists the reason as a limit (A limit). A constraint is given with the port's constraint refusal,
naming it, or with its limit refusal where this README lists it as a limit. No index of a write's
refusal is compared. A write that refuses with another kind than this, or with another reason or
constraint, fails the case, and so does one that refuses where the case states `written`, or writes
where it states a refusal. A port that declares `write_reasons` is held to the verdict alone.

**A spelling out of bounds.** A case may hold a bound that judges a text's spelling, a length, a run
of digits or a text's exact value, by setting it or, but for a text's exact value, by its default,
which the text read keeps and `written` breaks: a duration read from `P1D` under a `max_length` of 3
is written `PT24H`. Then the write of the value read is refused for that bound. For a length, it is
refused with the constraint the bound is named for, and the code points of `written` as its `count`.
For a run of digits, it is refused with the reason this README gives the bound, and no index is
compared. For a text's exact value, it is refused with the constraint the bound is named for, and no
count, where the suite states it so (below). This README names each option of a format that bounds a
run of digits, and the reason a run out of bounds gives, under the heading
`## The bounds of a run of digits`, outside this contract, in a table of `Option`, `Of` and
`Reason`: the option in backquotes, the formats, each in backquotes, and the reason, a reason of a
read, in backquotes. The hub's checker holds the table and the bounds its `check.py` names to each
other. A hub whose formats bound no run of digits has no such section.

The parser that writes `written` is made with the case's options, each bound that `written` breaks
lifted: a `max_length` on the text, which the case sets or which holds by its default, to the
format's ceiling (A limit), since no parser of the format is made with more, and any other bound
that the case sets, a `min_length`, a `length`, a bound on a run of digits or of a text's exact
value, left out. It writes exactly `written`, and reads `written` back as the value read (Accepted).
Where `written` is longer than the ceiling, no parser can be made that reads it; where this README
states no ceiling for the case's options, as where each row of the format in the table of ceilings
names a `with` option the case does not set, the case has no figure to lift `max_length` to; and
where it breaks a bound but `max_length` that holds by its default, the case states no figure to
lift the default to: then the reader asks the refused write alone, and no parser is asked to write
`written` or to read it back. A length that this README says counts the value judges no spelling,
and is no part of this exception: the value read is the value written. The ceiling is this
exception's alone: the read again of a value refused for a constraint, and its write again, take
none (Refused, with a constraint).

A bound may judge a text's exact value where the value read is rounded, as a step does: a text that
is a multiple of the step may be read as a value whose own text is not. This README names each such
option of a format under the heading `## The bounds of a text's exact value`, outside this contract,
in a table of `Option` and `Of`: the option in backquotes, and the formats, each in backquotes. Such
a bound has no default. The hub's checker holds the table and the bounds its `check.py` names to
each other, and faults such a bound that has a default. For an accepted case that sets such a bound
and holds `written`, the parser made with the case's options but that one writes exactly `written`,
and reads it back as the value read (Accepted), and the write under the case's options follows the
rule of a write: it refuses as the read of `written` under those options refuses. The suite states
that read. Where the write is refused, it holds a case of the same format and options whose `input`
is that `written`, and whose `refused` is that bound alone. A reader looks for it by its format, its
options and its text among the cases refused for that bound: the accepted case itself, whose
`written` may be its `input`, is none, and nor is a case of another format or of other options.
Where there is one so refused, the reader expects the write of the value read refused for that
constraint, and compares no count; where there is none, the write writes `written`. A reader
computes no step. Where the hub gives its own `write`, the hub's checker holds that each accepted
case whose value it refuses for such a bound has that case.

**A write of a text.** For every case with `input`, a port that has a write of a text asks it of the
parser the case is asked of. Where the case is accepted, the write appends the input exactly as
given: not `accepted`, and not `written`. Where it is refused, the write refuses as the read does,
with the same reason and index, or the same constraint and `count`, and no count where the case
holds none. A case with `octets` asks no write of a text. A write of a range of a larger text counts
a refusal's index from the larger text's start, as a read of a range does; a caller's refusal handed
the range's text alone is handed the index into that text (Indexes and lengths). Which of this
README's formats a port's write of a text answers for is the hub's `docs/surface.md`'s to say. A
format whose value holds its text as given may be written by this write alone: where this README
says so of the format, and not of each case, no case of the format holds `written` or `value`, and a
port's write of its value is asked as the write of that text.

The suite asks a write of a value only of a value a read gives or a `value` case states. A hub
states, for each constraint of a format that writes a value, that a write of a value can break, at
least one `value` case refused for it, and the hub's checker holds it, so that a write that skips a
judgement of its format fails. The write again of a value refused for a constraint on the value
reaches such a write too. A write that skips a judgement only on a path that no case reaches passes
still, and a port's own tests hold it. This README lists each constraint of a format that writes a
value that no write of a value can break, and why, under the heading
`## The constraints no write breaks`, outside this contract, in a table of `Constraint`, `Of` and a
last cell that says why: the constraint in backquotes, and the formats, each in backquotes. No
`value` case is refused for one, and the hub's checker holds both. A README with none has no such
section.

**A write by parts.** Which parts a write takes, and in which types, is each port's own, as a
read's value function is, and no case states them. A port that has a write by parts asks it of
every case whose value its parts can be made from, a `value` or the value read, and holds it to the
case's answer. Parts that make no value, as a month of 13, are the port's own to refuse.

**One answer.** A refused write writes nothing: the text it appends to holds what it held before,
and a destination of octets the octets it held. Every write a port asks of a case gives the case's
one answer, through a host type, its parts, a destination of octets and the write of a text alike,
and the check of a write answers true exactly where the write succeeds.

**A host type that holds less than the value.** A write of a host type that holds less than the
value, as an instant holds no offset, is asked only of the values that type holds exactly, and of
each of those it gives the case's one answer. A value the type cannot hold exactly is no question of
that write: the reader asks it of the port's other writes. A read into such a type is held to the
part of `accepted` that the type holds. What the type loses, and how a caller keeps it, is in the
hub's `docs/differences.md`, as this README says for the format.

**A reader's own tests.** A port's reader proves each comparison it makes, by its own tests and
not by the suite. For each kind of answer it compares, a test gives it a planted answer of that
kind, wrong, in place of the port's, and the reader fails it: the verdict, the reason, the index,
the constraint, the kind of the refusal, the count, the bound where the port's refusal carries
one, the value read, the text written, the check of a write, and a refused write that appends to
its sink. A comparison that no planted answer fails compares nothing. The tests show, too:

- the name a reader records for each question is taken from the call it makes, and the names are
  held to the format's public surface both ways, by reflection, or where a language has none, by
  reading the source or the documentation's data in a test;
- each case is held to the set of entry points its shape must be asked through, and the suite to a
  tally of them;
- each entry point answering wrongly alone fails the reader;
- a ranged entry point is asked inside a larger text, with text on either side, and planted reading
  from the larger text's start and to its end, under each host type it is asked of;
- a caller's refusal, given where the port takes one, is proved to be the one that refuses;
- the end a write into octets answers is planted wrong, and fails the reader;
- a sink that holds text before an accepted write keeps it, and a write that clears it first fails
  the reader;
- every loop of the reader, and of the port's own tests, that advances by an answer of the library
  ends whatever the library answers, and a test plants each answer that would keep it going: a start
  before the last end, an end not past its start, and an end past the range. A fault of the library
  fails a case by name, and does not hang the run or exhaust its memory;
- the case a reader takes as the partner of a bound of a text's exact value is one refused for that
  bound: an accepted case whose `written` is its `input` is not taken for its own partner, and a
  case of another format or of other options is not taken;
- this README's sections are checked inside the entry point that every test uses.

**A writer's reason** is a reason this README lists under the heading `## The writer's reasons`, and
nothing else makes one. The hub lists there each reason a write gives for a value that no read of
the format gives: a year past 9999 where the form has four digits, a lone surrogate in a token. A
name is a writer's reason and a reason of a read only where it is the same fault in both, as a
magnitude past the library's range is, and it then takes a row, and a write gives it as a writer's
reason (The kind of a write's refusal). A reason of a read that a write gives for a value some read
gives, as a digit the case's options bound, takes none. The list is outside this contract and apart
from the reasons of a read, in a table of `Reason`, `Of` and `What is wrong`: the reason in
backquotes, then the formats it is of, each in backquotes. A hub whose formats have none says
`No format of this library has a writer's reason.` in its place. A case refused for a writer's
reason states no index (Indexes and lengths). Each that a case states is a capability of its own
name (Capabilities), and a reason of a read that is no writer's reason is none. The hub's checker
holds the table to the suite: each reason is a writer's reason of each format its row names, a
`value` of each is refused for it, but where its row says no case (below), and each writer's reason
of a format has a row. A reason a port's write gives only for a host value that no value of this
README's shape can state, as an offset with seconds where the shape holds minutes, is no writer's
reason of the suite and has no row: the hub's `docs/differences.md` names it, and the port's own
tests hold it. A value the shape can state is no
such value, however rare: its reason takes a row and a case.

A reason whose value no file of the suite can hold, as a value of more octets than a file is let be,
has a row whose last cell begins `no case:`, with the colon, and then says why. No case states it,
it marks no capability, and no port declares it; the hub's checker holds that no `value` is refused
for it. Each port's own tests hold it, as the hub's `docs/adding-a-port.md` says: the greatest value
written, the next refused for the reason, and the refusal holding nothing of the value. The checker
cannot tell a value no file can hold from a case no one has written. The mark is for the first
alone.

**A refusal's figures** are stated by rule, and only a length's count by a key. A length's bound is
the option the constraint names, as the case sets it or by the default this README states. A limit's
bound is the figure of this README's list of limits (A limit). A bound on the value is the option as
the case sets it, and so is a figure this README states of an option, as an integer's width. A
reader holds a port's count and its bound to these where the port's refusal carries them. Every
library's own refusal for a length carries its count beside its bound, so every port's refusal
carries the count, but a refusal for a length of two units that the value written out broke and the
text did not, which carries the absent figure; a port whose refusal does not carry it yet declares
`count` (Capabilities). The hub's checker holds a count to break its bound, and, where the length
counts the text, to be the code points of the case's text. Of a length of two units it holds a
read's refusal to hold the text's code points where the text breaks the bound and no count where the
text is within it, and a write's to hold a count that breaks the bound. It cannot count the value's
own unit, an identifier after its form or the octets an encoded text decodes to, nor the text a
refused write would have written, nor a run of digits. It cannot judge a `value` by a bound on the
value, set or by default. A hub's `check.py` may give a format its own means of a write, `write`,
and the checker then holds every `value` case of the format to it, both ways: whether it is written
or refused, the reason or the constraint, the text and the count. Without one, a `value` written
past a bound on the value, as a count of seconds past its default `max`, passes it. What else the
checker cannot see, the hub's own `check.py` holds where it can.

What a refusal carries, by this contract, is its reason and its index, or no index where the
reason names no place (Indexes and lengths); or its constraint, and a length's count. A port's own
refusal may also carry three things more that its format hands a caller's refusal beside the text
and its range: the format's form, a host's reason, and a UUID's variant and version bits. It may
carry nothing more of what a caller's refusal is handed, and no case states the three. A refusal
holds nothing of the input, in every port, and is safe to log. Its message states the reason, the
index, counted from the start of the text, and a length or a count. No message, field or cause holds
a character or an octet of the input, quoted or otherwise: no field returns the text, and no
refusal keeps a host's error as its cause. An argument the caller gave, a limit, an index or a code
point, is outside the rule, and so are the three. None of them is a character or an octet of the
input. A UUID's version is four bits of the value and its variant up to three: they are facts of
the value the constraint judged, and the rule against holding the input is of its characters and
octets. A caller that shows its text quotes it itself, with ltr8-unicode-units' quotation. The
words of a message are each port's own, and no case states them. Raising anything else, a refusal
of another type or reason, or any abnormal end, fails the case. A case passes when all of this
holds. Where this README allows a port another answer, a rule that names the port's entry in the
hub's `docs/differences.md` and allows that and nothing wider, a reader holds the port to the rule.

## Capabilities

A capability is a question some cases ask, or a part of an answer some cases state, that a port may
be unable to give. A case's content marks each capability it asks, and there are six kinds:

- `octets`: a case holding `octets`. Reading octets is optional for a port.
- `lone_surrogates`: a case holding a text written as an array of code points, anywhere.
- a writer's reason, named as the reason is: a `value` case refused for that reason, one of its
  format's writer's reasons, a reason of a read too or not. A port whose value cannot hold what the
  writer refuses for that reason lacks it. A `value` refused for a reason of a read that is no
  writer's reason marks none.
- `write_options`: a `value` case holding an option that this README's list of the writer's
  options does not hold for its format. The list is under the heading `## The writer's options`,
  outside this contract, in a table of `Option` and `Of`: the option in backquotes, then the
  formats whose every port's write takes it, each in backquotes. It holds only options this README
  listed as a writer's at version 2. A hub with none says
  `No option of this library is a writer's.` in its place. The hub's checker holds the list and
  the writer's options its `check.py` names to each other. A port whose write takes no options
  lacks `write_options`.
- a capability of the hub's own, which its README states in one sentence: what in a case's content
  marks it, and what a port lacks that cannot ask it.
- a capability of an answer: `write_reasons`, which a `value` case that is refused marks, and
  `count`, which a refusal holding `count` marks. A port lacks `write_reasons` whose write's
  refusal carries no reason or constraint as data, and `count` whose refusal for a length carries
  no count. A read's refusal for a length of two units that holds no count marks nothing.

The hub's README lists each capability a case of its suite marks, under the heading
`## The capabilities`, in a table of one row a capability: its name in backquotes, then the number
of cases it marks. The two capabilities of an answer have their rows in every README, at 0 where
no case marks one. A port declares each capability it lacks, and the hub's `docs/differences.md`
states each port's declarations. A reader is given its port's declarations. It skips exactly the
cases a declaration marks, and judges every other, but a capability of an answer skips no case: a
reader whose port declares `write_reasons` holds every refused write, of a case or asked by a rule
above, to the verdict alone, and one whose port declares `count` compares no count. A port may
declare a capability of an answer whatever the suite marks, since the rules above ask refused
writes and counts of cases that mark neither. A declaration of any other capability that marks no
case of the suite fails the reader, and so does a skip that no declaration marks. No other case is
skipped.

## A limit

A limit is a refusal that no option moves (`docs/limits.md` of ltr8-io-standards): its receiver
must store the value another way, or use another reader. The case format has no kind of refusal for
it.

- The hub's README lists its limits under `## The limits`, outside this contract. A table of
  `Refusal`, `Reads`, `What it holds` and `Bound` has a row for each: the reason or constraint in
  backquotes, and the formats it applies to. A hub with no limit says `No refusal of this library
  is a limit.` in its place. A second table, of `` `max_length` of ``, `Default` and `Ceiling`,
  gives the ceiling of each format that holds a `max_length`, eight times its default. A row's
  first cell names its formats, each in backquotes, and may go on with `with` and one or more
  options, each in backquotes, each an option of each of its formats: its default and its ceiling
  are then a case's only where the case sets each of those options, to other than `false`.
- A limit is a refusal of a read: its remedy is another reader. A writer's reason that is no
  reason of a read is no limit, and a row of one is a fault. A write refused for a limit's
  constraint, or for a limit's reason that is no writer's reason, gives the port's limit refusal,
  as its read does. A write that meets what a read calls a limit, where its name is a writer's
  reason of the format, gives it as a writer's reason (The kind of a write's refusal).
- A case refused for a limit states its refusal as any other: a `reason`, or a `constraint`.
- A reader maps the list onto its port's kind of refusal, and the cases need no other key. A
  limit's bound is the figure the list states. A refusal for a `max_length` at its ceiling holds
  its `count` as every refusal for a length does.
- A `max_length` past its ceiling builds no parser: a case that sets one holds no `input`, `octets`
  or `value`, and is refused its options. So no parser reads a text longer than the ceiling of a
  `max_length` on the text, and none writes one: a case states of such a text a refusal alone, of a
  read, of a write of a value, or of the write of the value read where its `written` is past the
  ceiling (Judging a case, A spelling out of bounds).
- The hub's checker holds the list to the suite: each reason or constraint is one of each format
  the row reads, and a text of each format is refused with it; each ceiling is eight times its
  default, and each option a row names after `with` is one of its formats; each format with a
  `max_length` has a row, whose default the hub's `check.py` names; and a case that sets a
  `max_length` past its ceiling holds no subject.

## Families

A family's name says the format it asks and what it aims at. A family whose answers rest on a
choice the library makes where its standard leaves one open, or on a place where the library
departs from its standard, is named `choice-…`, and its row in this README's table names the
document that makes the choice. Where such a choice is met within a family of the standard's
answers, this README lists it instead, under the heading `## The choices`, in a table of one row a
choice whose last cell names, each in backquotes, the ids of the cases that rest on it; the hub's
checker holds each id to the suite. A hub with no such choice has no such section. Every other
answer is the standard's.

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
- a format, an option, a reason or a constraint this README does not list for the format; a writer's
  reason that is no reason of a read of the format, beside `input` or `octets`;
- a `count` beside a refusal that is not for a length, or a refusal for a length without one, but
  a read's of a length of two units that the text is within, where a `count` is the fault;
- an id not of the form `FAMILY.NAME` of its file's family, or an id that appears twice.

A fault in a file fails the reader. Whether it goes on to judge that file's well-formed cases is
its own choice; it judges every other file.

## What a reader reports

A reader reports how many files it read, how many cases it ran, how many passed, how many it
skipped for each capability its port declares, each capability of an answer it declares, each
fault with its file, and, for each case that failed, its id and what differed: the expected and
the actual verdict, reason, index, constraint, count, value or text, and the entry point that
answered so, a write among them. It passes only when no case failed and the
suite held no fault.
<!-- common: end -->

## The formats

Every format but `binary64-text` and `decimal-text` reads a text under a grammar. `binary64-text`
writes a binary64, and `decimal-text` an exact decimal to a number of places (Writing). `int64`,
`uint64`, `integer`, `binary64`, `binary32`, `decimal` and `complex` write their value too, and each
accepted case of theirs holds `written`, the text the write gives the value read (Writing).
`rational` writes its value as well, which `value` cases alone ask: no accepted case of it holds
`written`. No accepted case of another format holds `written`, and no case asks a write of `number`,
`scan`, `hex-float` or `hex-float32`. A format is named by what its value holds.

| Format | Asks | Value |
|---|---|---|
| `number` | the text is a `number` of the grammar, read to its form | a form, below |
| `scan` | where the `number` opening the text ends | `{"end": E}` |
| `rational` | the text is a `rational`, and written | `{"denominator", "numerator", "sign"}` |
| `complex` | the text is a `complex`, and written | `{"imaginary", "imaginary_sign", "real", "real_sign"}` |
| `hex-float` | the `hex-float` read to the nearest binary64 | its bits |
| `hex-float32` | the `hex-float` read to the nearest binary32 | its bits |
| `binary32` | the `number` read to the nearest IEEE 754 binary32, and written | its bits |
| `int64` | the `number` read to a signed integer of 64 bits, and written | its decimal string |
| `uint64` | the `number` read to an unsigned integer of 64 bits, and written | its decimal string |
| `integer` | the `number` read to an integer of any size, and written | its decimal string |
| `binary64` | the `number` read to the nearest IEEE 754 binary64, and written | its bits |
| `decimal` | the `number` read to a decimal, its digits as written, and written | `{"exponent", "unscaled"}` |
| `binary64-text` | a binary64 written as a token the grammar reads | `value` is its bits |
| `decimal-text` | an exact decimal written as plain text to a number of places | `value` is `{"exponent", "unscaled"}` |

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

A refusal for a length holds its `count`, the code points of the text read (Indexes and lengths),
or of the text a write would have written (Writing): 129 characters of four octets are counted 129.
`integer`'s `max_length` is a length of two units (Indexes and lengths, in the contract above): it
counts the text and, of a decimal read with `allow_integral_decimals`, the value's digits written
out. Where the text is within the bound and the value's digits broke it, the case holds no `count`,
by the owner's ruling, "agree with no count when the value written out broke it": `1e128`,
`choice-length-limit.integer-value.2`, is refused for `max_length` with none. Thirty-nine cases of
`integer` are so. The read again of such a case leaves `max_length` out, at its default of 128, as
the contract says; this README gives it no other figure (Writing, A value written again).

### The grammar

With every switch off it is RFC 8259 section 6's `number` and nothing more. Six switches widen
it, and `refuse_exponent` and the bounds on digits narrow it:

```abnf
number       = special / based / [lead] decimal / [lead] natural
                                             ; its natural and fraction digits bounded by
                                             ; the bounds on digits, if set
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
                                             ; only with allow_special_values, and
                                             ; refused NAN or INFINITY without it
hexdigits    = HEXDIG *(sep HEXDIG)          ; octdigits, bindigits alike, over 0-7 and 0-1
rational     = [lead] natural "/" denominator
denominator  = nonzero-digit *(sep DIGIT)
             / *("0" sep) nonzero-digit *(sep DIGIT)
                                             ; only with allow_leading_zeros
complex      = [lead] magnitude ("-" / "+") magnitude ("i" / "j")
             / [lead] magnitude ("i" / "j")
             / [lead] magnitude                ; a real alone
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
Without `allow_special_values` a special value is refused for what it is, `NAN` or `INFINITY`
(Refusals of the grammar).
`rational`, `complex` and `hex-float` are read under the same switches. `allow_plus_sign` and
`allow_separators` change all three, and `allow_leading_point` changes `complex` alone: `0x.8p1` is
a `hex-float` under no switch, and no `rational` has a point. None of the three holds a special
value under any switch: `allow_special_values` changes only the reason a special value whole is
refused for, `NAN` or `INFINITY` without it and `SPECIAL_VALUE` with it, and `allow_plus_sign`
changes which text is one (Refusals of the grammar). `hex-float` needs no
`allow_radix_prefixes`. A hexadecimal float has no suffix: `0x1p0f` and `0x1p0d` are refused.

### A real alone

A `complex` is a real and an imaginary part, an imaginary part alone, or a real part alone. A real
alone is a complex number whose imaginary part is zero: `42`, `-3.14` and `1e5` are each a
`complex`. Its `magnitude` is the same production as the integer and the decimal of `number`, so a
real alone is read under the same switches as they are: a plus sign with `allow_plus_sign`, a
leading point with `allow_leading_point`, separators with `allow_separators`, leading zeros with
`allow_leading_zeros`, and no exponent with `refuse_exponent`. A based integer, a hexadecimal
float, a special value and a rational are no `magnitude`, and so no `complex`: `0x1F`, `0x1p3`,
`.inf` and `1/2` are refused, `.inf` for what it is (Refusals of the grammar). The unit is `i` or
`j`, as before, and a real alone has none.

Every text that `number` reads to an integer or a float form, under the same switches and no bound
on digits, `complex` reads as a real alone, and `complex` reads no other real alone. So the read
that answers whether a text is a `complex` answers true for `42`. Where no bound on digits is set,
a caller who asks which kind a text is asks `number` first, and `complex` of a text that `number`
refuses: a text that `number` reads is a number, whatever `complex` says of it. The bounds on
digits hold no `complex`, a real alone among them (The bounds on digits): under a
`max_integer_digits` of 3, `1234` is `CHARACTER` at 3 to `number`, and `complex` reads it as a real
alone. So where a bound is set, that advice misleads. A text that `number` refuses for a bound is a
number past its bound, and not a complex. The caller tells it by the two answers together: `number`
refuses it, and `complex` reads it as a real alone, which by the rule above `number` with no bound
reads. That the bounds hold no real alone is the owner's ruling for now (`docs/surface.md`, A real
alone).

A real alone adds no prefix that no `complex` began with before, since each is the start of a real
and an imaginary part as well. So no refusal of a text moves: a text that was refused at its end
because no unit followed its last digit, `END` at its length, is read, and every other text is
refused at the same index for the same reason. `3+4` is still `END` at 3, and `3+` `END` at 2. The
groups `choice-complex.real.*` state each answer, under each switch alone, the two of
ltr8-io/ltr8-number#71 together, all five on, and two bounds on digits, each beside the same text
read by `number`.

### Leading zeros, and a number with no exponent

The two switches of ltr8-io/ltr8-number#71 change the ABNF only as it shows.

`allow_leading_zeros` makes `natural` any run of digits, wherever it stands: a `number`, a
`decimal`, the numerator of a `rational`, and each `magnitude` of a `complex`. So `042`, `00` and
`-007.50` are read, in decimal and never as octal: `042` is 42. The denominator of a `rational`
takes leading zeros too, and stays above zero: `1/02` and `01/002` are 1 over 2, and with
`allow_separators` so is `1/0_2`.

A denominator of zeros alone is refused at its start, by the owner's ruling (`docs/surface.md`). The
denominator's run is whole where the grammar reads it as `DIGIT *(sep DIGIT)` and the next character
of the range read is no digit and, with `allow_separators`, no separator. A whole run that holds no
digit but zero is refused `CHARACTER` at its first character, the index just after the `/`, whatever
follows it: `1/0`, `1/00`, `1/00x` and `1/0e5` are each `CHARACTER` at 2, and with
`allow_separators` so is `1/0_0`. The ruling leaves a run the grammar does not finish, and this hub
reads it so: such a run is refused where the grammar stops, as any other text, and that is judged
first: the zeros are judged only in a whole run. With `allow_separators`, `1/00_` is `END` at 5 and
`1/0__` `CHARACTER` at 4, since a separator needs a digit after it. Without it a separator is no
part of the run, so the run of `1/00_` is `00`, whole, and it is `CHARACTER` at 2. With the switch
off `nonzero-digit` refuses a denominator's first zero, so a whole run of zeros has the same answer
under either setting: with no switch set, `1/0`, `1/00` and `1/00x` are `CHARACTER` at 2. Only a run
the grammar does not finish parts the two: with `allow_separators` and the switch off, `1/00_` is
`CHARACTER` at 2. The cases `choice-leading-zeros.rational.*` pin each answer under each setting.

A separator stands between two digits, as everywhere: `0_42` is 42 with `allow_separators`, and
`_00` and `00_` are refused. The digits after a prefix, after a point, of an exponent and of a
`hex-float` took leading zeros already, and the switch changes none of them. A prefix is `0x`, `0o`
or `0b` alone at the start of a `number`, after its sign: so `00x1F` is refused `CHARACTER` at 2, as
are `00b1` and `00o7`, and `-00x1F` at 3, with `allow_radix_prefixes` or without it. `00x1p0` is no
`hex-float`, `CHARACTER` at 1.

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

### The bounds on digits

The three bounds of ltr8-io/ltr8-number#72 change no production of the ABNF. Each is a count of the
`DIGIT`s of one run as written, and each is unset unless given:

| Bound | Holds | RFC 9651's setting |
|---|---|---|
| `max_integer_digits` | the digits of `natural` in `[lead] natural`, a number with no point and no exponent, and in `decimal` where `max_decimal_integer_digits` is unset | 15 |
| `max_decimal_integer_digits` | the digits of `natural` in `decimal`, a number with a point or an exponent | 12 |
| `max_fraction_digits` | the digits of `digits` after the point of a `decimal` | 3 |

Every digit written is counted. Leading zeros are counted, so `0000000000000001` is 16, and so are
trailing zeros, so `1.2340` has four after the point. No separator, sign, prefix or digit of an
exponent is counted. A leading point, `.5` under `allow_leading_point`, has no integer digits, and
`max_fraction_digits` alone holds it. The bounds hold `number`, so every typed read of a number,
and `scan`. They hold no `rational`, `complex`, `hex-float`, based integer or special value, each
of which reads under a bound as with none: `0x1234` is a based integer under a `max_integer_digits`
of 3.

A bound changes which characters the grammar reads, and a text past one is refused by Refusals of
the grammar, with no new reason. Under 3 no number begins with four digits, so `1234` is
`CHARACTER` at 3. A separator after the last digit a bound admits is the character refused, since
it needs a digit after it: with `allow_separators` and 3, `123_4` is `CHARACTER` at 3, and `1_234`
is `CHARACTER` at 4. A point or an exponent's letter after more digits than
`max_decimal_integer_digits` is the character refused: under 2, `123.5` and `123e5` are each
`CHARACTER` at 3, and `1234` is read. A separator within a run counts as no digit of it, on
either side of a bound: with `allow_separators`, a `max_decimal_integer_digits` of 2 and a
`max_fraction_digits` of 2, `1_2.3_4` is read and its scan ends at 7, and `1_2.3_4_5` is
`CHARACTER` at 7. The groups `choice-digit-bounds.separator-run.*` hold each run so.

The table of the issue, under RFC 9651's grammar: `allow_leading_zeros`, `refuse_exponent`,
`max_integer_digits` 15, `max_decimal_integer_digits` 12 and `max_fraction_digits` 3, and no other
switch. The writer derives each cell and checks it, and the family `rfc-9651` states each, in the
groups `rfc-9651.issue.*`.

| Text | `scan` | `number` |
|---|---|---|
| `123456789012345` | ends 15 | read |
| `1234567890123456` | `CHARACTER` 15 | `CHARACTER` 15 |
| `0000000000000001` | `CHARACTER` 15 | `CHARACTER` 15 |
| `-000000000000001` | ends 16 | read |
| `1234567890123456, 1` | `CHARACTER` 15 | `CHARACTER` 15 |
| `123456789012.123` | ends 16 | read |
| `1234567890123.0` | `CHARACTER` 13 | `CHARACTER` 13 |
| `1234567890123.` | `CHARACTER` 13 | `CHARACTER` 13 |
| `1.1234` | `CHARACTER` 5 | `CHARACTER` 5 |
| `-1.1234` | `CHARACTER` 6 | `CHARACTER` 6 |
| `1.230` | ends 5 | read |
| `1.` | `END` 2 | `END` 2 |
| `1..4` | `CHARACTER` 2 | `CHARACTER` 2 |
| `- 42` | `CHARACTER` 1 | `CHARACTER` 1 |
| `1.5.4` | ends 3 | `CHARACTER` 3 |

### Refusals of the grammar

A text of a length the options admit that a format's production does not match whole is refused at
the end of its longest prefix that some text of the production begins with. The reason is `END`
where that prefix is the whole text, and otherwise `CHARACTER`, the index naming the character no
text of the production continues with. So `1.` is refused `END` at 2, `1.x` `CHARACTER` at 2, `01`
`CHARACTER` at 1, and the empty text `END` at 0. `hex-float` and `hex-float32` are refused so, each
by the production `hex-float`.

Two kinds of text are refused otherwise. The first is a `rational` whose denominator is zero. A
denominator whose run of digits is whole and holds no digit but zero is refused `CHARACTER` at the
denominator's first character, the index just after the `/`, and not at the end of the longest
prefix: `1/00` is `CHARACTER` at 2 under `allow_leading_zeros`, not `END` at 4. Its fault is of the
whole run, and of no one character in it, so the refusal points at the run's start, as
ltr8-io-standards' `docs/project-model.md`, Where a refusal points, records the owner's preference.
With no switch set the rule above gives the same index, since `nonzero-digit` refuses the first
zero: `1/0` is `CHARACTER` at 2. A run the grammar does not finish is refused by the rule above.
Leading zeros, and a number with no exponent, states it in full.

A bound on digits refuses by the rule above, as The bounds on digits states: a text past a bound
has no longer prefix that some number of the bounded grammar begins with.

The second is a special value that the switches leave out, refused for what it is. Where
`allow_special_values` is off, a text that is, whole, a `special` that the grammar would read with
that switch on and every other option as it is, is refused `NAN` where it is `.nan`, and `INFINITY`
where it is `.inf` or `.infinity`, signed or not. The index is the special value's first character,
its sign where it has one: 0, or the range's start where a range of a larger text is read. Its fault
is of the whole value and of no one character, so the refusal points at its start, as a value
`int64` cannot hold is `RANGE` at the number's first character. With no switch set `.nan` is `NAN`
at 0, and `.inf`, `.infinity` and `-.inf` are `INFINITY` at 0. With `allow_leading_point` `-.inf` is
`INFINITY` at 0, not `CHARACTER` at 2, and `.5` is read. Every other text is refused by the rule
above:

- a text that only begins like a special value, or goes on past one: `.in`, `.infinit`, `.nann`
  and `.nanx` are `CHARACTER` at 0, and at 1 with `allow_leading_point`;
- a text the switch would refuse too: `.nan` takes no sign, so `-.nan` is `CHARACTER` at 1; and
  without `allow_plus_sign` the plus is refused first, so `+.inf` is `CHARACTER` at 0, and with it
  `+.inf` is `INFINITY` at 0;
- a text of another case: a special value is lower case, so `.NaN` and `.INF` are `CHARACTER` at 0.

Neither reason holds the sign: a caller who needs it has the character at the index. The two
reasons are of `number`, of `scan` and of every typed read of a number. A read of a float gives
`NAN` with the switch on too, where a bound or a step is set (The options). A text of a length the
options refuse is refused for that first, as every text is. The groups of `choice-special-values`
state each answer, beside the same texts with the switch on.

`rational`, `complex`, `hex-float` and `hex-float32` hold no special value under any switch, and
name one as the other reads do, by ltr8-io/ltr8-number#90. A text that is, whole, a `special` that
the grammar of `number` would read with `allow_special_values` on and every other option as it is,
is refused `NAN` or `INFINITY` where the switch is off, and `SPECIAL_VALUE` where it is on, as
`integer` refuses it. The index is the special value's first character, its sign where it has one:
0, or the range's start where a range of a larger text is read. With no switch set `.nan` is `NAN`
at 0 to `complex`, `-.inf` is `INFINITY` at 0 to `rational`, and `.infinity` is `INFINITY` at 0 to
`hex-float`. With `allow_leading_point` `.inf` is `INFINITY` at 0 to `complex`, not `CHARACTER` at
1. With `allow_special_values` `.nan` is `SPECIAL_VALUE` at 0 to `complex`, and `.inf` to
`hex-float32`. No read gains a value. Every other text is refused by the rule above, each at its
production's own index:

- a text that only begins like a special value, goes on past one, the switch would refuse too, or
  is of another case, as to `number`: `.in`, `.nanx`, `-.nan` and `.NaN` are `CHARACTER`, and
  `+.inf` is `CHARACTER` at 0 without `allow_plus_sign`;
- a special value beside whitespace, or with a separator in it: `.inf `, ` .inf` and `.nan` and a
  line feed are `CHARACTER`, and so is `.i_nf` with `allow_separators`;
- a special value as a part, which is no special value whole: `.inf+1i`, `1+.nani`, `.inf/2` and
  `0x.infp0` are refused as they are without the rule.

The length is judged first. To `hex-float` and `hex-float32` the form is judged before
`refuse_overflow`, the bounds and the step, as to `integer`: under a `min` of 0, `.nan` is
`SPECIAL_VALUE` at 0 with `allow_special_values` and `NAN` at 0 without it. The groups
`choice-special-values.named.*` state each answer, under the settings of the groups of `number`, a
special value as a part, the least length, and of the hexadecimal floats the bounds, the step and
`refuse_overflow`; the group `choice-length-limit.special` states a special value past
`max_length` and at it. A port whose read of the four has no switch for the special values
declares the capability `special_values_switch` (The capabilities).

### `scan`

`scan` reads the longest prefix of the text that some `number` begins with, as a `number` refusal
finds it. Where that prefix is a `number`, the case is accepted, `end` its length, whatever follows
it; otherwise it is refused as `number` refuses that prefix: `CHARACTER` at its end where the text
goes on, `END` where it is the whole text. So `12,` ends at 2 and `01` at 1, while `1.x` is refused
`CHARACTER` at 2, not read as `1`: a scan never gives back a point or an exponent it took. Read
from a range of a larger text, both its end and a refusal's index count from the larger text's
start.

A bound on digits makes one exception to the longest prefix. Where the prefix ends because a
bound refuses the next character, and the grammar of the same switches with no bound reads that
character into the number, the scan does not end there: it is refused `CHARACTER` at that index.
So a scan never ends between two digits that a bound parts, nor before a point or an exponent's
letter that a decimal's bound refuses. Under RFC 9651's grammar `1234567890123456` is `CHARACTER`
at 15, and not the number of its first 15 digits, and `1234567890123.5` is `CHARACTER` at 13, and
not the integer of 13 digits before the point. A character that ends a number with no bound ends
it under one: under a `max_integer_digits` of 3, `123,` ends at 3. Under `refuse_exponent` an `e`
is in no number, so a scan ends before it, bound or not: under `refuse_exponent` and a
`max_decimal_integer_digits` of 2, `123e5` ends at 3, and to `number` it is `CHARACTER` at 3. The
next character is that of the range read: a range that ends where a bound does is a number.

A special value that the switches leave out makes a second exception. Where `allow_special_values`
is off, and a scan with it on would end after a special value, the scan does not end before it: it
is refused for that value at its start, `NAN` or `INFINITY` at the index of the range read's first
character. With no switch set `.nan,` is `NAN` at 0, and `.infx` and `-.inf,` are `INFINITY` at 0. A
scan with the switch on refuses `.infin,` and `.infi` too, so they are `CHARACTER` at 0. `scan`
holds no length, so `.infinity` under a `max_length` of 4 is `INFINITY` at 0.

A separator after the last digit a bound admits is a character the grammar with no bound reads
into the number, so a scan is refused `CHARACTER` at it, whatever follows it. With
`allow_separators` and a `max_integer_digits` of 3, `123_4`, `123_x`, `123_,` and `123_` are each
`CHARACTER` at 3, and none ends at 3. The issue's words name two digits that a bound parts, and a
point or an exponent's letter, and not a separator with no digit after it; that it is refused
too is this hub's reading, listed under The choices.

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
- **A `rational`** is `numerator` and `denominator` as written, and `sign` where written. The
  `value` of a write is not a form but the terms a caller holds: `numerator`, a decimal string with
  `-` before a negative one and `0` for zero, and `denominator`, a decimal string above zero, each
  with no leading zero. The terms are as given, in their lowest or not: `6/4` read is the value 6
  and 4.
- **A `complex`** of two parts is `real`, `imaginary_sign` and `imaginary`, and `real_sign` where
  the text opens with a sign; of an imaginary part alone, `imaginary`, and `imaginary_sign` where
  the text opens with a sign; of a real part alone, `real`, and `real_sign` where the text opens
  with a sign. A part not written is absent from the form. A magnitude is as written, exponent
  included; the unit, `i` or `j`, is not held. So the form of `42` is `real` `42`, and that of
  `42+0i` is `real` `42`, `imaginary_sign` `+` and `imaginary` `0`. The `value` of a write is not
  a form but the number: `real` and `imaginary`, each a `decimal`'s `unscaled` and `exponent`. The
  value read of a form is each part as `decimal` reads it, its sign applied, and a part not written
  0 and 0: `-2.5j` is `real` 0 and 0, `imaginary` -25 and -1.
- **An `int64`, `uint64` or `integer`** is the integer as a decimal string, `-` before a negative
  one, with no leading zero, and `0` for zero, never `-0`. The `value` of a write is the same,
  within the format's range: -2^63 to 2^63 - 1 for `int64`, 0 to 2^64 - 1 for `uint64`, and any
  integer for `integer`. A reader makes the port's integer of it, of each type the port writes for
  the format.
- **A `binary64`** is the 16 lower-case hexadecimal digits of its IEEE 754 binary64 bits, sign bit
  first: `-0` is `8000000000000000`, and NaN is `7ff8000000000000`. A port that cannot tell one
  NaN from another holds every NaN as this one; the bits stated bind a port that can.
- **A `binary32`** is the 8 lower-case hexadecimal digits of its IEEE 754 binary32 bits, NaN being
  `7fc00000`. The `value` of a write of either is the same, any bits of the width: a NaN of any
  sign or payload, the infinities, and every finite float.
- **A `hex-float`** is a `binary64`, and **a `hex-float32`** a `binary32`. The text's exact value is
  its significand's digits times two to the power of its exponent less four for each fraction digit.
- **A `decimal`** is `unscaled` and `exponent`, both decimal strings: the value is `unscaled` times
  ten to the power of `exponent`. Both are as written: `1.50` is 150 and -2, `1e3` 1 and 3, an
  integer of any radix 0. A zero's unscaled value is `0`, signed or not. A zero keeps the places
  after its point and no power of ten above 0: `0.00` is 0 and -2, `0.00e1` 0 and -1, and `0e3` 0
  and 0, where its form keeps the 3. That is of a read. A zero that a program makes for itself may
  hold a power of ten above 0, as a bound of `0e8192` does, and a host's own decimal type may.
  The `value` of a write is the same, of any `unscaled` and an `exponent` the case format states:
  a zero of a power of ten above 0 among them, and one below the read's clamp.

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
- **An exact complex number** is two decimals, each as `decimal` reads its part, and 0 for a part
  not written, the real part of an imaginary alone or the imaginary part of a real alone: the zero
  `decimal` reads from `0`, unscaled 0 and exponent 0, of no sign. So `42` and `42+0i` are the same
  complex number, and only their forms tell them apart. Each part is held as a decimal is. Where
  either is past that, the whole is refused: no part is rounded, left out or made a zero.

A port that refuses here as it refuses a text names what a typed read names: the constraint
`max_length`, or the limit `exponent`. One that answers with its host's refusal of a number gives
that.

### Typed reads

`int64`, `uint64`, `integer`, `decimal`, `binary64`, `binary32`, `hex-float` and `hex-float32` are
reads of a parser, made from a grammar and options. Each first reads the text as `number`, but
`hex-float` and `hex-float32` as `hex-float`, and refuses it for its length or its form. So no read
of a `number` takes a hexadecimal float, under any switch: to `binary64` and `binary32` alike,
`0x1p0` is `CHARACTER` at 1, and at 3 with `allow_radix_prefixes`. Then, of a text the grammar
reads:

| Reason | What is wrong | `index` |
|---|---|---|
| `SPECIAL_VALUE` | a special value, to `int64`, `uint64`, `integer` or `decimal`; a special value whole that `number` would read, to `hex-float` or `hex-float32`, with `allow_special_values` | 0 |
| `DECIMAL` | a decimal to `int64`, `uint64` or `integer`, without `allow_integral_decimals`, or with it where its value is no integer | the point, or the exponent's letter where there is none |
| `RANGE` | a value `int64` or `uint64` cannot hold | 0 |

`SPECIAL_VALUE` is, to `int64`, `uint64`, `integer` and `decimal`, of a special value the grammar of
`number` reads, with `allow_special_values`; to `hex-float` and `hex-float32`, whose grammar reads
none, of a text that the grammar of `number` would read whole as one, with the same switch. Without
the switch such a text is refused by the grammar first, `NAN` or `INFINITY` (Refusals of the
grammar), in every typed read of a number, the floats among them: `.nan` is `NAN` at 0 to `int64`
and to `binary64` alike. `hex-float` and `hex-float32` read no special value under any switch, and
refuse one whole by their grammar with the answers `int64` gives it: `NAN` or `INFINITY` at 0
without the switch, and `SPECIAL_VALUE` at 0 with it. With the switch, `binary64` and `binary32`
read `.nan`, but not where a bound or a step is set: there it is `NAN` at 0, as without the switch
(The options).

`RANGE` is a limit and no reason of syntax (The limits). A case states it as a reason, as
`{"reason": "RANGE"}`, at index 0, which the list of limits maps onto a port's limit kind.

- `int64` holds -2^63 to 2^63 - 1. With `allow_integral_decimals`, a decimal whose value is an
  integer outside that range is `RANGE`, and one whose value is no integer is `DECIMAL` however
  many digits it has: `99999999999999999999.5` is `DECIMAL`.
- `uint64` holds 0 to 2^64 - 1, of ltr8-io/ltr8-number#84, and is refused past either end as
  `int64` is. `-1` is `RANGE`, and `-0` and, with `allow_radix_prefixes`, `-0x0` are 0. With
  `allow_integral_decimals`, `1e20` and `1e2147483648` are `RANGE`, the second judged from its
  digits. `18446744073709551615` is read, and `18446744073709551616` is `RANGE`. A `RANGE`
  refusal's figure is the end of the type's range the value is past (`docs/surface.md`, A refusal).
  The upper end of `uint64`'s, 2^64 - 1, has no place in a figure that is a signed 64-bit integer,
  as the Java's, the Rust's and the Go's are, and there the figure is the end's raw bits, -1; the
  TypeScript's and the Python's are the end itself. No case states a figure.
- `integer` holds `max_length` on its value's digits too, where its text is decimal: those it has
  when written out with no exponent, sign or leading zero. A value of more is refused for
  `max_length`, whatever the bounds. It is judged from the digits and the exponent, before the value
  is built: after the form, `SPECIAL_VALUE`, `DECIMAL` and a size, and before the bounds. Of a
  decimal read with `allow_integral_decimals`, they are the integer's. By default `1e127` is read,
  `1e128` and `1e700000000` are refused, and `0e700000000` is 0. A decimal text with no exponent
  never has more digits than code points, so there this refuses none that its own length does not.
  A based integer is held by its text's length alone, which bounds its value: at the upper bound,
  1,024 code points of hexadecimal hold a value below 16^1022, of at most 1,231 decimal digits.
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
  bounds and the step. The form, and `SPECIAL_VALUE`, `DECIMAL`, a size, `RANGE` and the `NAN` of
  a NaN under a bound, are judged after the length and before those.
- A size is judged after `SPECIAL_VALUE` and `DECIMAL`, and before an `integer`'s `max_length` on
  its value's digits and `RANGE` (The size of an integer).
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

  So `1e999` rounds to an infinity in `binary64`, and `1e40` in `binary32`. Only a read that reads
  an infinity answers one (below).
- **The nearest may be a zero**, of the text's sign, at or below half the least float above zero. So
  `1e-400` is 0 and `-0` is negative zero. No option refuses a text for that.
- **A read that reads no infinity refuses a finite text that rounds to one.** `binary64` and
  `binary32` read an infinity only with `allow_special_values`. `hex-float` and `hex-float32` read
  none under any switch, since their grammar holds no special value. So a text that rounds to an
  infinity is refused for the constraint `refuse_overflow` by `hex-float` and `hex-float32` always,
  and by `binary64` and `binary32` without `allow_special_values`, whatever that option is, unset,
  `true` or `false`: `1e999` and `-1e999` are refused so by the parser of no option, `1e40` by its
  `binary32`, and `0x1p1024` by its `hex-float`, with `allow_special_values` or without it. With the
  switch, `binary64` and `binary32` read the text as the infinity of its sign, and refuse it for
  `refuse_overflow` only where that is set. So the option refuses an overflow that the switch would
  admit: with the special values it tells `.inf` written from `1e999` rounded. A text that rounds to
  a finite value is never refused so: the text one below the point halfway rounds to the greatest
  finite float, and is read, as `1e308` is. Nor is a text that rounds to a zero. The constraint is
  named for the option, as every constraint is, though the case may not set it: the option has a
  default, off, which a read that reads no infinity overrides. It is no `RANGE`: that reason is a
  value `int64` cannot hold, a limit (The limits). It is a constraint on the text's rounding, judged
  in the read, and no judgement of a value names it: a reader that asks a port to judge a value it
  already has asks no judgement of the value for a case refused so.
- **A port's read that reads an infinity answers one.** By this rule, a port whose one read of a
  float takes a hexadecimal float by a switch beside the special values, as the Java's
  `FloatFormat` takes one with `allowHexFloats` beside `allowInfinity`, reads an infinity where that
  switch admits one, and only there. There a hexadecimal text that overflows reads as an infinity,
  and that is the same rule: the read reads an infinity, so it answers one. `hex-float` and
  `hex-float32` are the reads the cases state, and they read none. This is what a port is to do,
  and not what each does today: [`../../docs/surface.md`](../../docs/surface.md), A finite text that
  rounds to an infinity, states that.
- **A special value is no overflow.** It reads as what it says, with `refuse_overflow` or without,
  where the grammar admits it, and is refused for what it is where it does not (Refusals of the
  grammar). So `hex-float` and `hex-float32`, which read no special value, refuse `.inf` `INFINITY`
  at 0 without `allow_special_values` and `SPECIAL_VALUE` at 0 with it, under `refuse_overflow` or
  without it, and refuse a finite text that rounds to an infinity for `refuse_overflow` under every
  switch: the form is judged before the overflow, and `.inf` is refused by its form. A NaN under a
  bound or a step is refused `NAN`, with `refuse_overflow` or without (The options).
- **The order** is the length, the form, the overflow, and then the bounds and the step. The cases
  state it, and `refuse_overflow` is judged before the other constraints that follow the form:
  `1e999` under a `max` of 10 is refused for `refuse_overflow`, with the option or without, where
  `allow_special_values` is off; with the switch on, it is refused for `refuse_overflow` with the
  option and for `max` without it. `0x1p1100` under a `max` of 10 is refused for `refuse_overflow`
  by `hex-float` under any switch.
- **A bound judges the float, rounded to the width itself; the step judges the exact value** (A
  float's bound, below). So with `allow_special_values`, `1e999` is an infinity to `binary64`, and
  breaks every `max`, as `.inf` does, since no `max` is an infinity; and it holds one side alone,
  `-1e999` being an infinity under a `max` of 10. `1e-400` is 0 to `binary64`, and so not above an
  `exclusive_min` of 0. A `max` takes the place of `refuse_overflow` in that it refuses the
  infinity, but names the bound and not the overflow. A hexadecimal float has no such answer:
  `0x1p1100` under a `max` of the greatest float is refused for `refuse_overflow` by `hex-float`.

### A float's bound

A bound of a read of a float is rounded once to the read's width when the parser is made, and the
value judged against it is the float the text rounds to, not the text's exact value. `binary64` and
`hex-float` round to a binary64, and `binary32` and `hex-float32` to a binary32, each bound to the
nearest value of the width, ties to the even one, as a read rounds a text: once, from the bound's
exact value, and a binary32 never through a binary64. It holds of `min`, `exclusive_min`, `max` and
`exclusive_max`. The owner ruled it on ltr8-io/ltr8-number#93, of the four float reads, for every
port. So:

- Under an `exclusive_min` of 1, `1.00000000000000000000000001` rounds to 1, and `binary64` refuses
  it for `exclusive_min`; under a `min` of 1, `0.99999999999999999999999999` rounds to 1, and is
  read. A text whose exact value is within a bound and whose float is not is refused for that
  bound, and one whose float is within it and whose exact value is not is read. The refusal is the
  bound's constraint, with no index, as every constraint is.
- A bound that rounds to a zero is a zero: under a `min` of `1e-400`, `0` is read, and under an
  `exclusive_min` of `1e-400`, `2e-400` rounds to 0 and is refused, while `5e-324` is read.
- Two zeros are equal, as IEEE 754's comparison has them: under an `exclusive_min` of `-0`, `0` is
  refused, and under a `min` of `0`, `-0` is read. A bound of `-0` and one of `0` admit the same
  values. The exact values gave the same answers, since both zeros are 0.
- A bound halfway between two floats rounds to the even one: under an `exclusive_max` of
  `1.00000000000000011102230246251565404236316680908203125`, 1 + 2^-53, the bound is 1 and `1` is
  refused. A bound among the subnormals rounds to one: under a `min` of `3e-324`, the least
  subnormal, `2.5e-324`, which rounds to that subnormal, is read.
- The greatest finite float, and a bound past it that rounds to it, `1.7976931348623158e308` to
  `binary64`, admit every finite float at most the greatest, `1.7976931348623158e308` itself among
  them. A binary32's bound is rounded to a binary32 once: under a `max` of
  `1.0000000596046447753906251`, just above the point halfway between 1 and the next binary32, the
  bound is that next binary32, and `binary32` reads `1.00000006`.
- **A bound that rounds to an infinity makes no parser** of the read, and the case is
  `{"options": true}`: a `max` of `1.7976931348623159e308`, or of `1e400`, to `binary64`, and of
  `3.4028236e38` to `binary32`, which `binary64` takes. The format has no finite value to bound by.
  This is the manager's reading of the owner's ruling, and not a ruling of the owner's
  (ltr8-io/ltr8-number#93).
- **Bounds that leave no float of the width between them make no parser** of the read either: an
  `exclusive_min` of 1 and an `exclusive_max` of `1.0000000000000002`, the next binary64, to
  `binary64`; and an `exclusive_min` of 1 and a `max` of `1.00000000000000000001`, which rounds to
  1. An infinity is a value of the width there, so an `exclusive_min` of the greatest finite float
  makes a parser, which with `allow_special_values` reads `1e999` and `.inf`, and without it refuses
  `1e999` for `refuse_overflow` and the greatest float for `exclusive_min`; so too of `hex-float`,
  which refuses `0x1p1024` for `refuse_overflow`, and of the `exclusive_max` of the negative
  greatest. This follows from the coherence rule of The options, judged on the rounded bounds.
- An infinity read under `allow_special_values` is compared with the rounded bound: it breaks the
  bound on its side. A NaN is compared with none and refused `NAN` (The options).
- The overflow is judged before the bounds (the order above): `1e999` under a `max` of the
  greatest float is refused for `refuse_overflow` without the switch.
- `multiple_of` is not rounded, and judges the text's exact value, as before: under a `multiple_of`
  of 1, `1.00000000000000000000000001` is refused, though it rounds to 1. The owner's ruling names
  the four bounds alone.
- **A step with two bounds makes no parser where no multiple of it has a float within the rounded
  bounds.** The exact values that round to a float within them are one interval, from halfway below
  the least such float to halfway above the greatest, each end held where a value at it rounds into
  the range, ties going to the even float; the test is whether a multiple lies in it. Under a `min`
  of `0.9999999999999999999` and a `max` of `0.99999999999999999995`, both of which round to 1, no
  multiple of 1 lies between the exact bounds, but `1` is one whose float is within the rounded
  bounds, so a `multiple_of` of 1 makes a parser, and `binary64` reads `1`. Under an
  `exclusive_min` of `0.99999999999999999999`, which rounds to 1, a `max` of 1.5 and a `multiple_of`
  of 1, `1` lies above the exact bound but its float does not, and no parser is made. At the ends:
  a `multiple_of` of 2 - 2^-53, halfway below 2, makes a parser under two bounds that round to 2,
  and one of 1 + 2^-53 none under two bounds that round to the float above 1, whose word is odd.
  This is the manager's reading, and not a ruling of the owner's (ltr8-io/ltr8-number#93). It is of
  a step with two bounds: with one, the range is not judged so, and a `min` of the greatest float
  with a `multiple_of` of `1e300` makes a parser that reads nothing, as a `min` of `1e30` makes an
  `int64` parser that reads nothing (The options).
- **Two bounds are ordered as they round, not as they are written.** A `min` of
  `1.00000000000000000002` with a `max` of `1.00000000000000000001`, both 1 to `binary64`, makes a
  parser that reads `1`, where to `decimal` they make none. This too is the manager's reading, and
  not a ruling of the owner's (ltr8-io/ltr8-number#93). A size changes neither rule: a read of a
  float takes a size and reads as with none, so under an unsigned size of 8 bits the same bounds,
  and the step's example, make a parser that reads `1`.
- **What the step leaves.** Since the step judges the text's exact value and the bounds the float,
  two texts of one float may part on the step: under a `multiple_of` of 1,
  `1.00000000000000000000000001` is refused and `1` read, each the binary64 1
  (`at-a-bound.binary64.rounded.68` and `.69`). And a value read as a multiple may not be one as it
  is written: under a `multiple_of` of 3, `9007199254740993`, a multiple, is read as the binary64
  9007199254740992, whose own text is no multiple, and is refused (`.91` and `.92`). The suite
  states it as the rule leaves it; whether the step is to judge the float too is a question for the
  owner (ltr8-io/ltr8-number#93), whose ruling named the four bounds only.
- The size of a bound, at most 1,024 digits and a power of ten of -8,192 to 8,192, holds as for
  every read (The options): a `min` of `1e-8193` makes no parser, though it would round to 0.
- `decimal`, `int64`, `uint64` and `integer` judge the exact value against the exact bound, and
  nothing of theirs changes.

The groups `at-a-bound.*.rounded` state each of these edges, of each read of a float, and the
cases at a bound in `at-a-bound`, `choice-constraints` and `choice-overflow` follow the rule.

A port may read a form on to its nearest float. No option applies there, and the conversion reads
every special value of a form, so a form past the greatest float is an infinity. No case asks it,
and each port tests it for itself.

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

Every format but `binary64-text` reads under seven switches, each a boolean, off until given `true`:
the five `allow_plus_sign`, `allow_leading_point`, `allow_separators`, `allow_radix_prefixes` and
`allow_special_values`, and the two of ltr8-io/ltr8-number#71, `allow_leading_zeros` and
`refuse_exponent`. Off is RFC 8259's reading. A switch given `false` is the same as one not given. A
case states one of the five only to turn it on; the cases of the groups
`choice-leading-zeros.false.*` give `allow_leading_zeros` or `refuse_exponent` `false`, alone and
beside the other set, and answer as the switch unset. Where this README or a family's `about` says
every switch on, or all on, it means the five: the two are on only where a case names them. Each
format also takes `min_length` and `max_length`, each an integer (The length of a text); `scan`
takes them as options of its grammar, and is not held to them.

Every format that reads a text takes the three bounds on digits of ltr8-io/ltr8-number#72,
`max_integer_digits`, `max_decimal_integer_digits` and `max_fraction_digits`, each an integer,
unset unless given (The bounds on digits). They hold `number` and `scan`, and every typed read of
a number. `rational`, `complex`, `hex-float` and `hex-float32` take them and read as with none.
Each is 1 to 1,024. A grammar is not built, and the case is `{"options": true}`, where one is
outside that, or where `max_decimal_integer_digits` is above `max_integer_digits`: for `scan` as for
the rest, and in each format. In a typed read a bound is of the form. It is judged after
`min_length` and `max_length`, and before `SPECIAL_VALUE`, `DECIMAL`, a size, `RANGE`, `integer`'s
`max_length` on its value's digits, the limit `exponent`, `refuse_overflow`, and the bounds and the
step on the value. The groups `choice-digit-bounds.order.*` state the order.

`int64`, `uint64` and `integer` take `allow_integral_decimals`, a boolean: a decimal whose value is
an integer, `1.0`, `1e3`, `100e-2`, is read as that integer.

`binary64`, `binary32`, `hex-float` and `hex-float32` take `refuse_overflow`, a boolean, off until
given `true`: a finite text that rounds to an infinity is refused for `refuse_overflow`.
`hex-float` and `hex-float32` refuse such a text so whatever the option, and `binary64` and
`binary32` where `allow_special_values` is off (A float).
It is an option of the parser, as the bounds are, and changes no other read of it.

The typed reads take five bounds, each a decimal string of RFC 8259's form:

| Option | Admits | Constraint |
|---|---|---|
| `min` | values at least this | `min` |
| `exclusive_min` | values above this | `exclusive_min` |
| `max` | values at most this | `max` |
| `exclusive_max` | values below this | `exclusive_max` |
| `multiple_of` | values an integer multiple of this | `multiple_of` |

`decimal`, `int64`, `uint64` and `integer` judge the exact value the text writes against the exact
bound: `0.30000000000000001` is above a `max` of `0.3` to `decimal`. A read of a float judges the
float the text rounds to against each bound rounded to its width, so `0.30000000000000001` is within
a `max` of `0.3` to `binary64`, whose binary64 is `0.3`'s, and its step judges the exact value (A
float's bound). Where a port judges a value already read, a reader of a float gives it the float for
the bounds and the text's exact value for the step. A text refused for its length, by the grammar,
by its type or for a `decimal`'s `exponent` is refused for that first: the limit `exponent` is
judged after `max_length` and before `min`. Of the bounds, the lower is judged first, then the
upper, then the step. An infinity breaks the bound on its side and is no multiple: `.inf` breaks a
`max` and is within a `min`, and `-.inf` breaks a `min` and is within a `max`.

A NaN is compared with no bound and no step: it is neither below a minimum nor above a maximum.
Where any of the five is set, `binary64` and `binary32` refuse a NaN for what it is, `NAN` at the
number's start, as the same read answers where `allow_special_values` is off (Refusals of the
grammar). The index is 0, or the range's start where a range of a larger text is read. So with the
switch on, `.nan` is `NAN` at 0 under a `min` of 0, a `max` of 10 and a `multiple_of` of 1 alike,
and it is read, as Values gives its bits, where none of the five is set. The NaN is refused with the
text's other refusals of its form, before any bound is judged:

- after the length: `.nan` under a `min_length` of 5 and a `min` is `min_length`;
- before `refuse_overflow`, which no special value breaks: under it and a `max` of 10, `.nan` is
  `NAN` at 0;
- beside the bounds on digits, which hold no special value: under a `max_integer_digits` of 1 and a
  `max` of 10, `.nan` is `NAN` at 0.

The rule is of a text the grammar reads as a NaN, which is `.nan` alone. A bound changes no
production, so a text the grammar with the switch refuses is refused as it is with no bound: `.nan`
takes no sign, so `-.nan` is `CHARACTER` at 2, and `+.nan` with `allow_plus_sign` too; a special
value is lower case, so `.NaN` is `CHARACTER` at 1; and `.nanx` is `CHARACTER` at 4. `int64`,
`uint64`, `integer` and `decimal` refuse `.nan` with the switch `SPECIAL_VALUE`, bound or not,
and so do `hex-float` and `hex-float32`, which hold no special value (Refusals of the grammar).
`number`, `scan`, `rational` and `complex` take no bound. No case states what a port's judgement of
a value answers for a NaN (`docs/surface.md`, A NaN under a bound). The groups
`choice-special-values.nan-bounded.*` state each answer, beside an infinity under the same bounds;
they hold no `uint64` case, and `choice-integer-size.uint64.nan-bounded.*` holds those of `uint64`.

A grammar is not built, and the case is `{"options": true}`, where `min_length` is negative, where
`max_length` is outside 1 to 1,024, or where `min_length` is above `max_length`, set or by default:
for `scan` as for the rest. A `min_length` of 0 admits every length. One that is no integer builds
none either, which no case can state and each port tests for itself.

A port whose type for a length holds no negative cannot be given one, and that is its refusal: its
reader passes the 24 cases of a `min_length` or a `max_length` below zero, as cases run and not
skipped, and asserts their number.

A bound or a step has at most 1,024 digits, those of its unscaled value, the digits as written, and
the power of ten beside them is -8,192 to 8,192: `0.1e8193` is within it.

A parser is not built, and the case is the same, where a bound or the step is past either of those;
where `min` and `exclusive_min` are both set, or `max` and `exclusive_max`; where `multiple_of` is
not above zero; where the lower bound is above the upper, or equal to it with either exclusive; or
where no multiple of `multiple_of` lies between them. To a read of a float, the bounds and the step
are judged so on the bounds rounded to its width, not the exact ones: a parser is not built where a
bound rounds to an infinity of the width, where the rounded bounds leave no value of it between
them, or where no multiple of the step has a float within them; and a `min` of
`1.00000000000000000002` with a `max` of `1.00000000000000000001`, both 1 to `binary64`, makes a
parser that reads `1`. The infinite bound, the step and the order are the manager's readings (A
float's bound). Whether options are coherent is otherwise judged apart from the read they are given
to: a `min` of `1e30` builds a parser whose `int64` read refuses every text, and a `max` of `1e400`
one whose `decimal` reads, while the same options make no parser of `binary64`.

### The size of an integer

The typed reads take `size`, of ltr8-io/ltr8-number#84, unset unless given. It is an object of two
keys given together, `bits`, an integer, and `signed`, a boolean:
`{"size": {"bits": 64, "signed": false}}` is an unsigned size of 64 bits. With N bits a signed size
holds two's complement's range, -2^(N-1) to 2^(N-1) - 1, and an unsigned one the raw bits', 0 to
2^N - 1. With no size an integer is held to none, which is RFC 8259's reading.

The size judges the value read. Nothing in the text is a bit pattern: it is decimal digits with a
sign, or a based integer under `allow_radix_prefixes`. So `0xff` is 255, which a signed size of 8
bits refuses and an unsigned one holds, and `-1` under an unsigned size is refused, and is not
2^N - 1. `-0` is 0, which every size holds. With 1 bit a signed size holds -1 and 0, and an
unsigned one 0 and 1.

The integer reads alone judge it: `int64`, `uint64` and `integer`. `decimal`, `binary64`,
`binary32`, `hex-float` and `hex-float32` take it and read as with none: under an unsigned size of
8 bits, `300` and `-1` are read by each that reads a `number`, and `0x1p9` by `hex-float`. A size
is none of the five bounds, so with `allow_special_values` `.nan` is read by `binary64` and
`binary32` under a size alone. `number`, `scan`, `rational` and `complex` take no size.

A value outside the size is refused for the constraint `size`, as every constraint is named for its
option, with no index. A port's refusal carries the bits as its figure, where it carries the figure
of a length, and the signedness in a field of its own (`docs/surface.md`, A refusal). It names no
end: a negative value is past the lower end, and any other past the upper. A case states the
constraint's name alone, as the contract has a constraint, and the figure and the signedness are
the case's own option, as the figure of a writer's `max_integer_digits` is (Writing).

A size is judged after the text's length, its form, the bounds on digits, `SPECIAL_VALUE` and
`DECIMAL`, and before an `integer`'s `max_length` on its value's digits, `RANGE`, the bounds and the
step. So a value past a size and past the type it is read to, or past a size and a bound, is
refused for the size:

- under a signed size of 8 bits, `1000` is `max_length` under a `max_length` of 3, and `1234`
  `CHARACTER` at 3 under a `max_integer_digits` of 3;
- with `allow_special_values`, `.inf` is `SPECIAL_VALUE` at 0 to `integer` under any size;
- `1e3` is `DECIMAL` at 1 under a signed size of 8 bits, and with `allow_integral_decimals` it is
  `size`; `1000.5` is `DECIMAL` at 4 with it;
- with `allow_integral_decimals`, `1e128` to `integer` is `max_length` with no size, and `size`
  under a signed size of 64 bits; under an unsigned size of 3,401 bits, `1e200` is `max_length`;
- `9223372036854775808` to `int64` is `size` under a signed size of 32 bits, and `RANGE` under an
  unsigned one of 64; to `uint64`, under a signed size of 8 bits, `-1` is `RANGE` and `-129` `size`;
- under an unsigned size of 8 bits and a `max` of 100, `300` is `size` and `101` is `max`, and so of
  each bound and the step.

A size bounds the digits a value can have. A read may count a value's digits from its digits and
its exponent, and refuse one of more than its size's ends have before it builds it: that refusal is
`size` still, whatever path a port takes to it. With `allow_integral_decimals`, `1e700000000` to
`integer` under a signed size of 64 bits is `size`. It is the value's digits that are counted, and
not the digits as written: with `allow_leading_zeros`, `0000000000000000000000001` to `int64` is 1,
which an unsigned size of 8 bits holds.

A read to a type narrower than the size meets `RANGE`, as with no size, and the parser is made:
`9223372036854775808` to `int64` under a signed size of 128 bits is `RANGE`.

A parser is not built, and the case is `{"options": true}`, where `bits` is 0 or below; where it is
above 3,401; where a bound, `min`, `exclusive_min`, `max` or `exclusive_max`, lies outside the
size's range, whichever its kind; or where the bounds and the size leave no value, or no multiple of
`multiple_of`, between them. The rules of the bounds above are judged over the range the two leave,
a size's end standing for a bound not given. So under an unsigned size of 8 bits, a `min` of -1, a
`max` of 256 and an `exclusive_max` of 256 make none, and a `max` of 255 makes one; an
`exclusive_max` of 0 makes none, and nor does an `exclusive_min` of 255; a `min` of 201 and a
`multiple_of` of 100 make none, and a `min` of 200 and the same step make one. A `multiple_of` of
256 with no bound makes one, as a `multiple_of` of 1,000 does under a signed size of 8 bits, since 0
is a multiple within every size; the step itself is held to no size. A bound is judged by its
value, however it is written: under an unsigned size of 8 bits a `max` of `2.55e2` makes one, and a
`max` of `2.56e2` or a `min` of `-1e0` makes none. Bounds within a size that leave a fraction and no
integer make one, as they do with no size: under an unsigned size of 8 bits an `exclusive_min` of
254 and an `exclusive_max` of 255 make one, whose `int64` refuses `254` and `255` and whose
`decimal` reads `254.5`. As with every option, this is judged apart from the read the options are
given to: a `bits` of 0 makes no parser for `binary64` either.

A port whose type for `bits` holds no negative cannot be given one, and that is its refusal: its
reader passes the 24 cases of a `bits` below zero, as cases run and not skipped, and asserts their
number.

The ceiling, 3,401 bits, signed and unsigned, is the most whose ends have no more digits than a
bound may hold, 1,024: 2^3401 has 1,024 digits, and 2^3402 has 1,025, so 3,402 bits make no parser.
At the ceiling the lower end of a signed size, -2^3400, is 1,025 code points as decimal text, with
its sign, and a text the length refuses never reaches the size: it is `max_length` under a
`max_length` of 1,024, and with `allow_radix_prefixes` it is read as a based integer of 854 code
points. Below the ceiling an end's text first passes the default `max_length`, 128 code points, at
these sizes: an unsigned size's upper end, 2^N - 1, is 128 code points at 425 bits and 129 at 426; a
signed size's lower end, -2^(N-1) with its sign, is 128 at 422 bits and 129 at 423; and its upper
end, 2^(N-1) - 1, is 128 at 426 bits and 129 at 427. A caller who reads the ends of a larger size
raises the length: under a `max_length` of 129 the ends of 426 bits unsigned and of 423 bits signed
are read. The group `choice-integer-size.length-edges` states each.

The twelve points leave nine readings of the size unstated. The hub made each, and cases above
state each. The owner kept readings 1 and 2 on 2026-12-27, in a comment on ltr8-io/ltr8-number#84
(https://github.com/ltr8-io/ltr8-number/issues/84#issuecomment-8113357141). Readings 3 to 9 are this hub's own, and the owner has not ruled on them. A port that reads
one otherwise raises it at this hub:

1. An exclusive bound one past a size's end lies outside its range, whatever the bound's kind: an
   `exclusive_max` of 256 under an unsigned size of 8 bits makes no parser, though it refuses no
   value that a `max` of 255 does not. This goes past the letter of point 6, which names a bound
   outside the size's range, and not what the bound admits. The owner has kept it.
2. Bounds and a size that leave no value between them make no parser, as bounds that leave none
   with no size make none: under an unsigned size of 8 bits an `exclusive_max` of 0, or an
   `exclusive_min` of 255. This goes past the letter of point 6 too, which names no multiple of the
   step within both, and not an empty range. The owner has kept it. A range that holds a fraction
   and no integer makes a parser, as it does with no size.
3. The step is held to no size; its multiples are. 0 is a multiple within every size, so a
   `multiple_of` of 256 makes a parser under an unsigned size of 8 bits.
4. `-0` is 0, which every size holds, unsigned ones of 1 bit among them, and which `uint64` reads.
5. `uint64` is a read alone. No format of this suite writes an integer, so `docs/surface.md` says
   what a write answers and no case states it.
6. The Go's `IntegerSize` is given as a pointer, `Size`, nil where no size is set, and its `Bits`
   of 0 is refused, as every port refuses a size of 0 bits, so the 16 cases of a `bits` of 0 make
   no parser in the Go either. This hub lists no difference for it.
7. The field of a refusal that holds the signedness is named by each port in its pull request, and
   the constraint for its option in the port's casing, by the hub's rule of names.
8. The cases are one family, `choice-integer-size`, written after the others, so that no existing
   id moves, and read at the default `max_length`, which it sets where a case needs another.
9. With `allow_integral_decimals`, `uint64` refuses from its digits and its exponent, before the
   value is built, a value of more than 20 digits, as `RANGE`, as `int64` does one of more than 19;
   a size, where one is set, is judged first.

## Writing

`int64`, `uint64` and `integer` write an integer of the format's range (Values), and a `value` case
states one. Every accepted case of the three holds `written`, the text the write gives the value
read, and the family `integer-writing` writes values. `binary64`, `binary32`, `decimal` and
`complex` write their value, each accepted case of theirs holds `written`, and the family
`value-writing` writes values of them and of `rational`; they follow the integers here.

- **The text** is RFC 8259's `int`: a `-` before a negative integer, then its digits with no
  leading zero, and `0` for zero. A write uses no switch, whatever the case's options: no plus sign,
  no separator, no prefix, no leading zero and no exponent. So `0x10` read with
  `allow_radix_prefixes` is written `16`, `1e3` read with `allow_integral_decimals` is written
  `1000`, and `-0` is written `0`.
- **The rule of a write** (in the contract above). A write judges the text it would write as the
  read of that text would, in the read's order: `min_length`, then `max_length`, by its code points,
  the sign among them; then `max_integer_digits`, by its digits, refused `CHARACTER` (The bounds of
  a run of digits); then a size; then the bounds and the step. `max_decimal_integer_digits` and
  `max_fraction_digits` bound no run of an integer's text, which has no point, and refuse no write.
  `integer`'s `max_length` of the value's digits refuses no write that its text's length does not.
  No value of the three shapes is past what the text spells, so no writer's reason refuses one (The
  writer's reasons), and no write is refused `RANGE`: a `value` of `int64` or `uint64` is within its
  range. The groups `integer-writing.*.order` hold the order, each case a value that breaks two of
  the rules.
- **A length's count** is the code points of the text the write would have written: -12345 under a
  `max_length` of 5 is counted 6, and 10^155 under the default, `integer-writing.integer.long.5`,
  156.
- **A value written again.** Of the three, the constraints on the value are the bounds, the step, a
  size, and `integer`'s `max_length` where the text is within it and the value's digits broke it,
  the case holding no count. A reader reads a case refused for one again and writes its value
  (Judging a case, in the contract above). A length the text breaks is a constraint on the text, and
  is not read again. Of the 39 refused for `max_length` with no count, the read again at the default
  gives a value to four, `choice-length-limit.integer-value.25`, `.27`, `.29` and `.31`, each under
  a `max_length` of 4, and its write is refused for `max_length` with a count of 5 or 6; the other
  35 are refused again, and ask no write. The write of a value of more digits than the default is in
  `integer-writing`: 10^128 and every value of more than 128 digits is refused for `max_length`, its
  text's code points counted. The value of no case refused for a constraint on the value has a text
  past a default length: `-1e127` under a `min` of 0, whose value is written in 129 code points,
  sets a `max_length` of 129 in `choice-length-limit.integer-bound.4`, and
  `integer-writing.integer.long.17` writes that value under the default, refused for `max_length`
  with its count of 129. The writer stops on a case that would be one, and on one whose value
  written again is refused for anything but the case's constraint or a length the case sets, or, of
  `max_length` with no count, by a count within the case's bound.
- **A spelling out of bounds** (in the contract above). Eighteen accepted cases state a `written`
  that breaks a bound of their own which the text read keeps, and their write of the value read is
  refused for that bound: the contract's spelling out of bounds:
  `choice-length-limit.default.at.19`, `choice-length-limit.counted.59`,
  `choice-length-limit.integer-value.3`, `choice-length-limit.integer-value.30`,
  `choice-length-limit.higher.19`, `choice-length-limit.higher.65`,
  `choice-length-limit.least-default.11`, `choice-length-limit.least-default.40`,
  `choice-length-limit.least-default.41`, `choice-length-limit.upper-bound.17`,
  `choice-length-limit.least-integer.1`, `choice-leading-zeros.length.zeros.16`,
  `choice-leading-zeros.length.zeros.20`, `choice-leading-zeros.length.both.16`,
  `choice-leading-zeros.length.both.20`, `choice-digit-bounds.int64.integer-3.all-on-both.10`,
  `choice-digit-bounds.int64.all.all-on-both.10` and `choice-integer-size.integer.signed-3401.6`. A
  reader asks each write as the contract says. Where the bound is `max_length` by its default, as of
  `choice-length-limit.integer-value.3`, `-1e127` written in 129 code points, it asks the refused
  write, and the write at the ceiling of 1,024, which writes `written` and reads it back. Where
  `written` is past the ceiling, as of `choice-length-limit.higher.65`, 1,231 code points under a
  `max_length` of 1,024, it asks the refused write alone. Sixteen are of a length, `integer`'s
  `max_length` among them, and two, `0x1234` read under a `max_integer_digits` of 3 and written
  `4660`, of a run of digits, refused `CHARACTER`.

The spelling of a float and of a decimal is the owner's, 2026-12-28. The manager asked: "Do you
agree that a format writes a float in the ECMAScript layout with negative zero kept as `-0` and a
32-bit float in its own shortest digits, and a decimal with its scale kept and a lowercase `e`,
including `0e+3` for zero?" The owner answered: "yes.. agree with both recommendations." The
question's last words, `0e+3` for zero, rested on a premise that was wrong, and the manager withdrew
them: a zero is written as A decimal below says.

`binary64` and `binary32` write a float, its bits (Values).

- **The digits** of a finite float other than zero are the fewest decimal digits d1...dk, with a
  power n, such that 0.d1...dk times 10^n reads back to the same float of the format's width; of
  several as few, the nearest the float's exact value, and of two as near, the even one. A
  `binary32`'s digits are its own, the fewest that read back to the same binary32, and never those
  of the binary64 that holds it: 0.1 as a binary32 is written `0.1`.
- **The layout** is ECMAScript's Number::toString:
  - where k <= n <= 21, the digits and n - k zeros: 10^20 is `100000000000000000000`;
  - where 0 < n <= 21 otherwise, the first n digits, a point and the rest: `1.5`;
  - where -6 < n <= 0, `0.`, -n zeros and the digits: 10^-6 is `0.000001`;
  - otherwise the first digit, a point and the rest where k > 1, then `e`, the sign of n - 1, `+`
    or `-`, and its magnitude: 10^21 is `1e+21`, 1.23 times 10^-7 `1.23e-7`, and the least
    binary64 `5e-324`.

  It is what `JSON.stringify` and RFC 8785 write of every value but negative zero. A zero is `0`,
  and a negative zero `-0`, which they write `0`. Every text reads back to the same bits.
- **A special value.** Every NaN is written `.nan`, whatever its sign and its payload, which are not
  kept: its read gives the one NaN of Values. The infinities are `.inf` and `-.inf`. Under
  `allow_special_values` the read reads each back; without it the write is refused `NAN` or
  `INFINITY`, the reason the read gives the text. A NaN under a bound or a step is refused `NAN`, as
  its read is (A float). An infinity is judged by the bounds as its read is: under a `min` of -10,
  `-.inf` is refused for `min` and `.inf` written.
- **`refuse_exponent`.** Under it a float is written in the plain layout at every n: 10^21 is
  `1000000000000000000000`, 10^-7 `0.0000001`, and the least binary64 a text of 326 code points,
  refused for `max_length` past the default. The manager put to the owner that "a caller who sets
  refuse_exponent is describing a text grammar with no exponents, and would expect the format to
  write that grammar." The owner answered: "this is correct. if what is written can't be written to
  a value that can be read the write should be rejected."
- **The rule of a write** is the integers': the text is judged as its read would judge it, in the
  read's order: `min_length` and `max_length`, a run of digits refused `CHARACTER`, a special value,
  the bounds on the float the text reads back to, and the step on the text's exact value. The
  groups `value-writing.*.order` hold the order.
- **A value written again.** Of a float, the constraints on the value are the bounds. The step
  judges the text's exact value (ltr8-io/ltr8-number#93), and `refuse_overflow` the text's
  rounding: both are constraints on the text, and a case refused for either is not read again. A
  case refused for a bound is read again with the bounds left out, and its value written under all
  the case's options is refused for that bound, or for a length the case sets. The writer stops on
  one that is not.
- **The step and a write.** A float's step judges the text's exact value, a bound of a text's
  exact value (The bounds of a text's exact value), and a float's text need not be a multiple of the
  step where the text read was: the float is the same, and the exact values differ. Four accepted
  cases are so, `at-a-bound.binary64.rounded.85`, `.87`, `.91` and `.93`:
  `1.99999999999999988897769753748434595763683319091796875` read under a step of that value is
  written `2`, which is no multiple of it. For each, the suite holds a case of the same format and
  options whose `input` is that `written`, refused for `multiple_of` alone: of `.91`,
  `9007199254740993` written `9007199254740992` under a step of 3, it is
  `at-a-bound.binary64.rounded.92`, which the group held already, and of `.85`, `.87` and `.93`,
  `at-a-bound.binary64.step-written.1` to `.3`. So a reader expects the write of each value read
  refused for `multiple_of`, compares no count, and computes no step. The four are spellings out of
  bounds below.

`decimal` writes an exact decimal, `unscaled` and `exponent` (Values).

- **The text** is the General Decimal Arithmetic's scientific string, as Java's
  `BigDecimal.toString` and Python's `str(Decimal)` write it, with a lowercase `e` and a sign on
  every exponent. It is plain where the exponent is 0 or below and the adjusted exponent, that of
  the first digit, is -6 or above, and otherwise the first digit, a point and the rest where there
  are more, and the adjusted exponent: 1 and 3 is `1e+3`, 123 and -9 `1.23e-7`, 10000 and -2
  `100.00`, 12345 and -10 `0.0000012345`, 123 and 3 `1.23e+5`, and 0 and -7 `0e-7`. The scale is
  kept: the text reads back to the same `unscaled` and `exponent`.
- **`refuse_exponent`.** Under it a decimal is written in the plain layout at every exponent: 123
  and -9 is `0.000000123`, and 1 and -6176 a text of 6,178 code points, refused for `max_length`. A
  power of ten above 0 is written out: 1 and 3 is `1000`, which reads back as 1000 and 0. The owner
  asked, of that write: "if the source is a BigDecimal and is stored as 1x10^3 and it is being
  written to a decimal format with refuse_exponent true, why refuse it?  1000 is a valid number
  that another program reading with the same schema could read. So why reject it?" It is the one
  place a decimal's write of a value other than zero does not give back the exponent it was handed.
- **A zero no read gives.** A read holds no zero of a power of ten above 0, and none of more than
  6,176 places (Values). A zero of a power of ten above 0 is written `0`, under any options, and
  one below the clamp at the clamp, `0e-6176`, or under `refuse_exponent` its plain text, refused
  for a length where that is too long, as any text is. That the zeros are written so is the
  manager's reading of the owner's words above. So, as this hub's rule of a decimal's write: a write
  keeps the exponent wherever a read under the same options gives it back, and where none does it
  writes the same number in the layout the read takes. A write is refused only where no text the
  format reads holds the number: for a length, a run of digits, a bound, the step, or the limit
  `exponent`.
- **The rule of a write** is the integers': the text is judged as its read would judge it, in the
  read's order: `min_length` and `max_length`, a run of digits refused `CHARACTER`, the exponent,
  the bounds and the step. The exponent is decimal128's, as a read's (Typed reads): 1 and 6145 is
  refused for `exponent`, and under a `max_length` of 3 for `max_length`, its text `1e+6145` being
  judged by its length first. The constraints on the value are the bounds and the step, and a case
  refused for one is read again and written as a float's is. The exponent is a rule every read
  holds, and a case refused for it is not read again.

`complex` writes a complex number, its two parts (Values). How the parts are joined is the
manager's reading, which the owner confirmed: "yes.. I think 42+0i makes sense."

- **The text** is both parts always: the real part as `decimal` writes it, then `+` or `-`, the
  sign of the imaginary part, its magnitude as `decimal` writes it, and `i`. So `42` read is written
  `42+0i`, `-2i` is `0-2i`, `1i` is `0+1i`, `1e3+1.50e-7i` is `1e+3+1.50e-7i`, and `3-0i` is
  `3+0i`, since a part's zero has no sign. Each read back gives the same two parts.
- **`refuse_exponent`** writes each part as `decimal` does under it.
- **The rule of a write.** A `complex` holds no bound, no step and no bound on the digits of a part
  (The bounds on digits), so a write is judged by its text's length alone, and is refused for
  nothing else.

`rational` writes a rational, its terms (Values).

- **The text** is the numerator, with `-` before a negative one, then `/` and the denominator, the
  terms as given: 1 and 2 is `1/2`, -6 and 4 `-6/4`, and 0 and 5 `0/5`. Its read gives the same
  terms back.
- **The write is asked by `value` cases alone**, and no accepted case of `rational` holds `written`.
  The block's rule of an accepted case is: "Where the case holds `written`, every write of the
  parser the case is asked of, given the value read, writes exactly that text". A port whose
  rational reduces its terms, as Python's `fractions.Fraction` and Go's `*big.Rat` do, holds 6/4 as
  3/2 and would write `3/2`, and a case of a read could not hold one `written` for every port. So
  the terms in their lowest, the sign on the numerator and 0/1 for zero, are asked of every port,
  in the groups `value-writing.rational.plain` and `.length`. The terms not in their lowest of every
  accepted read of `rational`, once each, are the group `value-writing.rational.terms`, and mark the
  capability `rational_terms`, which a port that reduces its terms lacks (The capabilities).
- **The rule of a write.** A `rational`'s write is judged by its text's length alone, and is
  refused for nothing else.

The spellings out of bounds of the other formats. 51 accepted cases of the other formats that write
state a `written` that breaks a bound of their own which the text read keeps, and their write of the
value read is refused for that bound: the spellings out of bounds of the other formats that write:
`at-a-bound.binary64.rounded.85`, `at-a-bound.binary64.rounded.87`,
`at-a-bound.binary64.rounded.91`, `at-a-bound.binary64.rounded.93`,
`choice-decimal-exponent.options.7`, `choice-digit-bounds.binary64.integer-3.all-on-both.9`,
`choice-digit-bounds.binary64.fraction-1.json.6`, `choice-digit-bounds.binary64.all.all-on-both.9`,
`choice-digit-bounds.decimal.integer-3.all-on-both.11`,
`choice-digit-bounds.decimal.all.all-on-both.11`, `choice-leading-zeros.length.zeros.12`,
`choice-leading-zeros.length.zeros.24`, `choice-leading-zeros.length.zeros.28`,
`choice-leading-zeros.length.zeros.32`, `choice-leading-zeros.length.both.12`,
`choice-leading-zeros.length.both.24`, `choice-leading-zeros.length.both.28`,
`choice-leading-zeros.length.both.32`, `choice-length-limit.default.at.11`,
`choice-length-limit.counted.35`, `choice-length-limit.counted.37`,
`choice-length-limit.counted.38`, `choice-length-limit.counted.74`,
`choice-length-limit.counted.81`, `choice-length-limit.decimal-value.60`,
`choice-length-limit.decimal-value.61`, `choice-length-limit.decimal-value.64`,
`choice-length-limit.decimal-value.65`, `choice-length-limit.decimal-value.66`,
`choice-length-limit.decimal-value.67`, `choice-length-limit.decimal-value.68`,
`choice-length-limit.decimal-value.69`, `choice-length-limit.decimal-value.71`,
`choice-length-limit.decimal-value.72`, `choice-length-limit.decimal-value.73`,
`choice-length-limit.decimal-value.80`, `choice-length-limit.decimal-value.81`,
`choice-length-limit.decimal-value.95`, `choice-length-limit.higher.11`,
`choice-length-limit.higher.57`, `choice-length-limit.least.29`, `choice-length-limit.least.47`,
`choice-length-limit.least.53`, `choice-length-limit.least-default.28`,
`choice-length-limit.least-default.36`, `choice-length-limit.least-default.37`,
`choice-length-limit.least-default.44`, `choice-length-limit.least-default.45`,
`choice-length-limit.upper-bound.8`, `choice-length-limit.upper-bound.14` and
`choice-length-limit.upper-bound.20`. A reader asks each write as the contract says. Forty-two are
of a length, five of a run of digits, refused `CHARACTER`, and four of the step (above).

`binary64-text` writes a binary64: NaN as `.nan` and the infinities as `.inf` and `-.inf`, each
read back by the grammar wherever `allow_special_values` is set, whatever the other switches are.
The positive infinity is written with no sign, since the plus of `+.inf` takes `allow_plus_sign` as
well (The grammar). A finite binary64 is written in the port's own spelling, which must read back to
the same bits, and is stated by no case.

`decimal-text` writes an exact decimal as plain text to a number of places, by the writer of
ltr8-io/ltr8-number#72. Its `value` is `unscaled` and `exponent`, as a `decimal` is (Values), and
its writer takes four options:

| Option | Unset | Does | RFC 9651's setting |
|---|---|---|---|
| `max_fraction_digits` | no rounding | rounds to at most this many places, 0 to 1,024 | 3 |
| `min_fraction_digits` | 0 | writes at least this many places, with zeros, 0 to `max_fraction_digits` | 1 |
| `rounding` | `half_even` | the rule at a tie: `half_even`, or `half_away_from_zero` | `half_even` |
| `max_integer_digits` | none | refuses a value of more digits before the point, once rounded, 1 to 1,024 | 12 |

- **The text** is an optional `-`, the integer digits with no leading zero (`0` for none), and
  then, where there is a fraction digit to write, a `.` and the fraction. It is never written with
  an exponent. Trailing zeros are dropped down to `min_fraction_digits`, so the number is written
  and not its scale: 150 and -2 is `1.5`. A zero, and any value that rounds to one, has no sign:
  -5 and -4 is `0.0` under RFC 9651's setting. A negative zero has none either: the Python's
  `Decimal('-0.0')` is written `0.0` under RFC 9651's setting. A case's `unscaled` of `0` has no
  sign, so no case gives a negative zero, and a port whose decimal type holds one tests it itself.
  The Java's `BigDecimal`, the Rust's `BigDecimal` and the Go's and the TypeScript's `Decimal` hold
  their unscaled value as an integer, which has no negative zero. `min_fraction_digits` 1 gives
  `1.0` and `0.0`, and 0 gives `1` and `1000`.
- **The text reads back.** It is a `number` of RFC 8259, with no switch, and `number` reads it to
  the number written, once rounded. The writer asserts it of every case.
- **A refusal.** A value whose integer digits, once rounded, are more than `max_integer_digits` is
  refused for the constraint of that name: 9999999999999996 and -4 rounds to 13 digits, and is
  refused under 12. A port's refusal carries the figure as data and no index. The case states the
  constraint's name alone, as the contract has a constraint, and the figure is the case's own
  option. A reader holds the constraint's name, and the figure where the port's refusal carries one
  (A refusal's figures, in the contract above). A value is judged from its exponent before its
  digits are written out, so 1 and 6144 is refused under 12 without its 6,145 digits.
- **Options that make no writer.** The case is `{"options": true}` where `max_fraction_digits` is
  outside 0 to 1,024, where `min_fraction_digits` is below 0 or above `max_fraction_digits`, or
  above 1,024 where that is unset, or where `max_integer_digits` is outside 1 to 1,024. A
  `rounding` of another name makes none either, which no case states.
- **No float.** The writer takes an exact decimal and never a binary float. A caller with a float
  converts it through its shortest text first. No case gives a float.
- **Any scale.** A writer answers a value of any scale its host's decimal holds, and the answer
  turns on the value's digits and its exponent alone. A value whose digits all lie more than one
  place below the last place kept rounds to zero, whatever its exponent; a vast positive exponent
  is refused from the digits' count, under `max_integer_digits`; and a zero is written `0`, with
  the places `min_fraction_digits` asks, whatever its exponent. The case format's `value` states
  an exponent of -2,147,483,647 to 2,147,483,648, the least and the greatest that the Java's
  `new BigDecimal(BigInteger, int)` builds, whose scale is an `int`. The other hosts' public
  surfaces build these exponents: the TypeScript's `Decimal` a safe integer; the Rust's
  `BigDecimal::new` a scale of `i64`; the Python's `Decimal` of a tuple -1,999,999,999,999,999,997
  to 999,999,999,999,999,999; and the Go's `NewDecimal` and `NewDecimalFromBigInt` an `int32`,
  -2,147,483,648 to 2,147,483,647. So the cases of an exponent of 2,147,483,648, which the Go
  cannot build, mark the capability `exponent_past_int32`, and every class of theirs is asked at
  2,147,483,647 as well, behind no capability. The groups `choice-decimal-text.vast-*` and
  `choice-decimal-text.zero-positive` hold it, at the scales 10^4, 10^6, 10^9 and 2,147,483,647,
  and the exponents to 2,147,483,648. A tie, one digit either side of it, and the scale where the
  places dropped equal the precision are asked at 0, 3 and 1,024 places, at precisions to 3,001
  digits; at a scale of 2,147,483,647 that last needs as many digits, which no case can state. Nor
  can a case state a negative zero, since an unscaled value is an integer. The cases are large on
  purpose: a writer that builds a power of ten of the scale, or writes out the digits of a value it
  rounds or refuses, fails or does not finish them. The JDK's `setScale`, which builds that power,
  takes about a second on JDK 25 at a scale of 10^7 and throws an `ArithmeticException` at 10^9.
  Every port's writer, on its `main`, not released, refuses, before any of it is built, a text
  longer than 2^29 - 24 code points, of a vast exponent where the bound on that side is unset: the
  TypeScript's with a `RangeError`, of so many characters; no case gives such a value
  ([`../../docs/differences.md`](../../docs/differences.md)).

Beside the writer, a port's exact decimal may write itself as text. No format asks it, and the
spelling is the port's own, or its host's where the type is the host's: 1 and 3 may be `1e3`,
`1E+3` or `1000`. The text is a `number` of RFC 8259 and reads back to the same number, under a
`max_length` that admits it. Whether it reads back to the same `unscaled` and `exponent` is the
port's to say. Each port tests this for itself.

## The writer's reasons

No format of this library has a writer's reason.

A `value` of `int64` is an integer within -2^63 to 2^63 - 1, one of `uint64` within 0 to 2^64 - 1,
and one of `integer` any integer, so every value of the three shapes has a text, and a write refuses
one only as the read of that text refuses it (Writing). So too every value of `binary64`,
`binary32`, `decimal`, `complex` and `rational`: a special value has its text, which the read
refuses without `allow_special_values`, and a decimal past decimal128's exponent has its text, which
every read refuses for `exponent`. `decimal-text` refuses a value for `max_integer_digits`, a
constraint, and `binary64-text` writes every special binary64 the suite states.

## The writer's options

A write takes every option of its format (The options). The options this README listed as a
writer's at version 2 of the case format are `decimal-text`'s, which a `value` case may hold and
mark no capability:

| Option | Of |
|---|---|
| `max_fraction_digits` | `decimal-text` |
| `min_fraction_digits` | `decimal-text` |
| `rounding` | `decimal-text` |
| `max_integer_digits` | `decimal-text` |

A `value` case of any other format holding any option marks `write_options` (The capabilities).

## The bounds of a run of digits

| Option | Of | Reason |
|---|---|---|
| `max_integer_digits` | `number`, `scan`, `rational`, `complex`, `hex-float`, `hex-float32`, `binary32`, `int64`, `integer`, `uint64`, `binary64`, `decimal` | `CHARACTER` |
| `max_decimal_integer_digits` | `number`, `scan`, `rational`, `complex`, `hex-float`, `hex-float32`, `binary32`, `int64`, `integer`, `uint64`, `binary64`, `decimal` | `CHARACTER` |
| `max_fraction_digits` | `number`, `scan`, `rational`, `complex`, `hex-float`, `hex-float32`, `binary32`, `int64`, `integer`, `uint64`, `binary64`, `decimal` | `CHARACTER` |

A read refuses a digit past one of the three bounds `CHARACTER`, at the digit (The bounds on
digits). Of the formats that write, `int64`, `uint64` and `integer`, a write of a value of more
digits than `max_integer_digits` is refused `CHARACTER` too, with the read's kind, the port's syntax
refusal, and no index is compared (The rule of a write, in the contract above). The other two bound
no run of an integer's text. The groups `integer-writing.*.digits` hold it at each edge: 9 written
and 10 refused under 1, 999 and 1000 under 3, and 2^64 - 1 under 19 and 20, each of either sign
where the format has one. Two accepted cases are spellings out of bounds of a run of digits
(Writing). Of `binary64`, `binary32` and `decimal`, a write whose text has a run past any of the
three bounds is refused `CHARACTER` too, and the groups `value-writing.*.digits` hold it at each
edge; five accepted cases of theirs are spellings out of bounds of a run (Writing). `decimal-text`'s
`max_integer_digits` is a constraint of its own, on a value rounded, and no bound of a run that a
text read keeps.

## The constraints no write breaks

| Constraint | Of | Why no write of a value breaks it |
|---|---|---|
| `refuse_overflow` | `binary64`, `binary32` | a finite float's shortest text reads back to the same finite float, and an infinity is a special value, refused for the reason `INFINITY` or written under `allow_special_values`: the constraint judges a text's rounding, in a read alone |

## The bounds of a text's exact value

| Option | Of |
|---|---|
| `multiple_of` | `binary64`, `binary32` |

A float's step judges the exact value of the text read, and its bounds the float the text rounds
to (A float's bound). Of a `decimal` the read is exact, and its step judges the value read.

## Allowed differences

A port whose entry in [`../../docs/differences.md`](../../docs/differences.md) says it rounds a
binary32 twice is held, on a `binary32` or a `hex-float32` case that accepts a text, to the binary32
nearest the binary64 nearest the text's exact value, and on every other case as stated. Where that
binary32 is an infinity the text does not say, and the read reads no infinity or the case sets
`refuse_overflow` (A float), it is held to the constraint `refuse_overflow`:
`340282356779733661637539395458142568447` is one below the point halfway, and its nearest binary64
is that point. Its bounds are rounded so too, each to the binary32 nearest the binary64 nearest it,
and judge that binary32 (A float's bound); its step judges the exact value, as every port's does. So
under a `max` of `1.0000000596046447753906251` it refuses `1.00000006`, and `0x1.000002p0` to
`hex-float32`, for `max`, where the others read it, and it is held to that on
`at-a-bound.binary32.rounded.34` and `at-a-bound.hex-float32.rounded.25`. Under a `min` of
`1.0000001788139343261718749`, which it rounds to 1 + 2^-22 and the others to 1 + 2^-23, it refuses
`1.00000011920928955078125`, which is 1 + 2^-23, for `min`, and it is held to that on
`at-a-bound.binary32.rounded.42`. On a case where the binary32 it reads is not the one the case
states, its write of that binary32 is not held to `written`, which is of the one stated. The
overflow is judged
first, so a text that it refuses so and that breaks a bound or the step as well is `refuse_overflow`
to it too. The four cases `choice-overflow.binary32.at-greatest.3` and `.4`, the text above and its
negative under a `max` of the greatest binary32 and a `min` of its negative, and
`choice-overflow.hex-float32.at-greatest.3` and `.4`, `0x1.fffffefffffffffffffffp127` and its
negative under the same, each accept the greatest binary32, which such a port gives as
`refuse_overflow`.

A port whose entry there says that a `max_length` of 0 is one not set makes a grammar of the default
from it. Eleven cases refuse that option, one a format that takes it and each with no other option.
On each, such a port is held to this in place of the refusal: the grammar is made, and the format's
read refuses a text of 129 code points for `max_length` and not one of 128. Of `scan`, which no
length holds, the grammar is made and no more. The eleven are run and not skipped. No port reads a
bound or a step on the value of 0 as one not set.

A port whose entry there says that a bound on digits of 0 is one not set makes the grammar, or the
writer, as if it were unset. Thirty-four cases refuse such an option, each with no other: a bound
of 0 in each of the eleven formats that read a text, for each of the three bounds, in the groups
`choice-digit-bounds.options.zero.*`, and the writer's `max_integer_digits` of 0. On each, such a
port is held to this in place of the refusal: the grammar or the writer is made, and no more. The
thirty-four are run and not skipped. The writer's `max_fraction_digits` of 0 is a setting, and no
port reads it as unset.

A port whose entry there says that its integer reads take a bound as an integer of the host, with no
exponent, refuses to make a parser of a bound of more than 1,024 digits written out, and makes one
of a zero bound whatever its power of ten. Twenty cases make a parser of an `int64` or an `integer`
under such a bound, `1e8192`, `-1e8192`, `0.1e8193` and `-0.1e8193`, of each of the five options:
`choice-constraints.int64.bound-size` and `choice-constraints.integer.bound-size`, each `.3`, `.7`,
`.11`, `.15`, `.19`, `.23`, `.27`, `.31`, `.35` and `.39`. On each, such a port is held to
`{"options": true}` in place of the case's answer. Four cases refuse a zero bound of a power of ten
past 8,192, `choice-constraints.int64.zero-bound.2` and `.3` and
`choice-constraints.integer.zero-bound.2` and `.3`; on each, such a port is held to this in place of
the refusal: the parser is made, and no more. The twenty-four are run and not skipped. A read of a
float, a `decimal` and every other bound are held as stated.

## The capabilities

| Capability | Cases | A port lacks it where |
|---|---:|---|
| `octets` | 779 | it has no read that takes octets |
| `lone_surrogates` | 7 | its string cannot hold a lone surrogate, or its text is octets |
| `allow_leading_zeros` | 9,360 | its grammar has no switch for leading zeros |
| `refuse_exponent` | 9,368 | its grammar has no switch that refuses an exponent |
| `digit_bounds` | 7,166 | its grammar has no bound on digits |
| `decimal_writer` | 884 | it has no writer of an exact decimal to places |
| `exponent_past_int32` | 14 | it cannot build a decimal of an exponent past an `int32` |
| `size` | 1,049 | it has no size of an integer |
| `uint64` | 472 | it has no read to an unsigned integer of 64 bits |
| `special_values_switch` | 1,874 | its read of `rational`, `complex`, `hex-float` or `hex-float32` has no switch for the special values |
| `rational_terms` | 11 | its rational holds its terms reduced, and writes them so |
| `write_options` | 442 | its write of a value takes no options |
| `write_reasons` | 258 | its write's refusal carries no reason or constraint as data |
| `count` | 805 | its refusal for a length carries no count |

A case whose `options` give `allow_leading_zeros`, `true` or `false`, marks the capability of that
name, and one whose `options` give `refuse_exponent` marks that one; a case that gives both marks
both. A port whose grammar lacks the switch declares the capability, and its reader skips the cases
it marks. A reader never asks such a case of a grammar made without the switch: the answer would be
the grammar's with the switch off, and a case that passed so would say nothing of the port. A case
that gives the switch `false` is marked too, though its answer is the one with the switch off: a
port that lacks the switch has no option of that name to give, so it cannot ask the case as stated.
A port that has the switch declares nothing, and its reader gives the switch to the grammar of every
case that gives it, as the case gives it.

A case of a format that reads a text, or a `value` of a format that writes one, whose `options` give
any of the three bounds on digits, marks `digit_bounds`, whatever the figure: a bound that builds no
grammar is still an option that a port without the bounds cannot give. Every case of `decimal-text`
marks `decimal_writer`. A bound has no value that says it is unset, so no case gives one unset. A
port has the three bounds or none, and the writer or none, and declares the one capability it lacks.
A case of `decimal-text` whose value's exponent is 2,147,483,648, one past an `int32`, marks
`exponent_past_int32` as well: a port whose public decimal takes an exponent of an `int32` cannot
build its value.

A case whose `options` give `size` marks the capability of that name, whatever its figure: a size
that makes no parser is still an option that a port without one cannot give. Every case of `uint64`
marks `uint64`, and one of them under a size marks both. A port without the size declares `size`,
and one without the read `uint64`; both are of ltr8-io/ltr8-number#84.

A case of `rational`, `complex`, `hex-float` or `hex-float32` whose `options` give
`allow_special_values`, `true` or `false`, marks `special_values_switch`, and a port whose read of
one of those formats has no switch for the special values lacks it. Such a read answers as with the
switch off: it refuses a special value whole `NAN` or `INFINITY` (Refusals of the grammar), and is
asked every case of the four whose options do not give the switch. Its reader skips the cases the
capability marks, since it cannot give the option they give. It marks the cases of `choice-overflow`
that give the switch to a hexadecimal float too, 134 of them, though each answers as it would
without the switch: the option is what such a port cannot give. The capability is of
ltr8-io/ltr8-number#90. The group `choice-special-values.named.*.false` gives each of the four
the switch `false`.

A `value` case of `rational` whose terms are not in their lowest, with a common factor or a zero
over a denominator other than 1, marks `rational_terms` (Writing). A port whose rational reduces its
terms declares it lacking and skips those cases whole. The Python's `RationalFormat`, on its
`main`, not released, reads to a `fractions.Fraction`, and its `write` of one writes the terms the
host holds, reduced; its `write_value` writes the two terms it is given as they are given. The
Go's `RationalFormat`, on its `main`, not released, reads to a `*big.Rat`, and its `Append` of one
writes the lowest terms; its `AppendTerms` writes the two terms it is given as they are given. So a
reader of either that writes each `value` case by its write of two terms asks these cases, and
neither declares the capability (`docs/differences.md`, Capability declarations).

The last three are the contract's (Capabilities, in the contract above). A `value` case of a
format but `decimal-text` that holds an option marks `write_options`, since none of theirs is a
writer's option (The writer's options); one that gives a switch, a bound on digits or a size marks
the capability of it as well, as a case that reads does. Every refused `value` marks
`write_reasons`, `decimal-text`'s among them, and every refusal holding a `count` marks `count`:
729 reads and 76 writes. The 39 refusals of `integer` for `max_length` that hold no count mark
none.

## The choices

The readings that the issue, ltr8-io/ltr8-number#72, leaves unstated, and that this hub has chosen.

| Choice | Reading | Cases |
|---|---|---|
| The range of the writer's `max_integer_digits` | 1 to 1,024, the range the issue gives the grammar's bounds and the upper bound of every figure of this library. Against two other readings: one that admits 0, as a figure that writes only a value below 1, which moves `options.7`; and one with no upper bound, which moves `options.9` | `choice-decimal-text.options.7`, `choice-decimal-text.options.9` |
| `min_fraction_digits` with `max_fraction_digits` unset | 0 to 1,024. The issue says "0 to `max_fraction_digits`", which says nothing where that is unset. Against two other readings: one that holds it to 0 there, which refuses every write of a `min_fraction_digits` above 0 with no `max_fraction_digits`, and moves the groups `least.1` and `least.3` and `places.8`; and one with no upper bound, which moves `options.4` | `choice-decimal-text.least.1.1`, `choice-decimal-text.least.1.2`, `choice-decimal-text.least.1.3`, `choice-decimal-text.least.1.4`, `choice-decimal-text.least.1.5`, `choice-decimal-text.least.1.6`, `choice-decimal-text.least.1.7`, `choice-decimal-text.least.3.1`, `choice-decimal-text.least.3.2`, `choice-decimal-text.least.3.3`, `choice-decimal-text.least.3.4`, `choice-decimal-text.least.3.5`, `choice-decimal-text.least.3.6`, `choice-decimal-text.least.3.7`, `choice-decimal-text.places.8`, `choice-decimal-text.options.4` |
| A scan at a separator after the last digit a bound admits, with no digit after the separator | Refused `CHARACTER` at the separator (`scan`). The issue's exception names two digits that a bound parts, and a point or an exponent's letter. Against the reading that applies it there alone, so that `123_x` under 3 ends at 3 | `choice-digit-bounds.scan.integer-1.all-on-both.23`, `choice-digit-bounds.scan.integer-3.all-on-both.25`, `choice-digit-bounds.scan.integer-3-decimal-2.all-on-both.25`, `choice-digit-bounds.scan.integer-3-decimal-3.all-on-both.25`, `choice-digit-bounds.scan.integer-3-fraction-2.all-on-both.25`, `choice-digit-bounds.scan.all.all-on-both.25`, `choice-digit-bounds.separator.2`, `choice-digit-bounds.separator.4`, `choice-digit-bounds.separator.8`, `choice-digit-bounds.separator.10`, `choice-digit-bounds.separator.12`, `choice-digit-bounds.separator-run.18` |

Each row names the cases that its other reading would answer otherwise, and `check.py` holds that
list to the one the writer finds.

The reason for the third row. The separator is part of the number being written: the grammar with
no bound reads it into the number, and the digit it would bring is past the bound. A scan that ended
before it would hand back a shorter number than the text writes, and say nothing. Of point 4 of the
issue, that a scan refuses at a bound, the owner said, 2026-12-22:

> "Refuse. Returning a wrong number silently is the worst thing a parsing library can do"
> completely agree.

The words in quotation marks are the manager's, and the owner agreed with them. They are of
point 4, and say nothing of a separator. The step from them to this case is this hub's.

## The families

| Family | Cases | What it aims at | Answers from |
|---|---:|---|---|
| [`at-a-bound`](at-a-bound.json) | 992 | A value equal to its bound, the texts beside it nearer than a float tells apart, and zero of each sign: of each sign, under each of the four bounds, in every typed read but `uint64`; a float's bound rounded to its width, at each edge of A float's bound; the text written of each value read whose write the step refuses, read under the same options; a size whose ends round to an infinity, which a float's read takes and reads as with none | this README, The options and A float's bound; ltr8-io/ltr8-number#93 |
| [`choice-binary32`](choice-binary32.json) | 126 | Decimal texts and based integers read to the nearest binary32, rounded once, those that two roundings get wrong among them, and hexadecimal floats, which it refuses | IEEE 754 rounding; the library's grammar |
| [`choice-binary64-text`](choice-binary64-text.json) | 3 | The special binary64 values written as tokens | YAML 1.2.2 section 10.3.2's spellings, as the library writes them; ltr8-io/ltr8-number#95 |
| [`choice-complex`](choice-complex.json) | 1,072 | The complex form, with every switch off and every one on; and a real alone, an integer or a decimal, beside each text that is none, under each switch that changes a magnitude, the two of ltr8-io/ltr8-number#71, all five on and two bounds on digits, each beside its read by `number` | the library's grammar, this README, A real alone |
| [`choice-constraints`](choice-constraints.json) | 1,607 | Bounds and steps on each typed read but `uint64`, their order, a text and its float either side of a bound, a bound at and past the greatest size it may have, an exponent far past every bound and past decimal128's, a decimal of 1,024 digits written out, a zero under a step of a higher power of ten, a negative based integer at each bound and beside it, an infinity under a bound within the doubles and past them, which makes no parser of a float (A float's bound), a NaN under each bound and the step, refused `NAN`, a value past its type under each, and options that build no parser | the library's options, this README |
| [`choice-decimal-text`](choice-decimal-text.json) | 851 | An exact decimal written as plain text to a number of places: each rounding at a tie and beside it, of either sign and each parity, to 0, 1 and 3 places; zeros, signed and rounded to; `min_fraction_digits` 0, 1 and 3; `max_integer_digits` at its figure, one past it after rounding and far past it; many places and large values under no option; trailing zeros dropped; options given at their defaults; the options that make no writer; and values of a vast scale, to the largest the value states, far below half a unit; at a tie, one digit either side of it far down, and where the places dropped equal the precision, at 0, 3 and 1,024 places; of a vast positive exponent; trailing zeros of a vast precision; and a zero of a positive exponent | the library's writer, ltr8-io/ltr8-number#72, this README, Writing |
| [`choice-decimal-exponent`](choice-decimal-exponent.json) | 97 | The exponent of an exact decimal, held to IEEE 754 decimal128's, subnormals included: each end and one past it, of either sign and of several digits; values of more digits written out than the default length, read at it; exponents past an int64; zeros of any exponent, clamped; the rule under the switches, the length and the bounds, and after the length and the form; and an integer, which keeps its limit on digits written out | IEEE 754 decimal128's exponent range; this README, Typed reads |
| [`choice-digit-bounds`](choice-digit-bounds.json) | 6,711 | Texts at, below and past each of `max_integer_digits`, `max_decimal_integer_digits` and `max_fraction_digits`, set alone and together, beside the switches of ltr8-io/ltr8-number#71 and the five: digits counted as written, leading and trailing zeros among them, and no separator, sign, prefix or digit of an exponent; a scan, which a bound refuses and does not end early; every typed read but `uint64`; what no bound holds; the order of the refusals; a bound of 1,024; the options that build no grammar; a separator after the last digit a bound admits; and separators within each run a bound holds, at the bound and one past it | the library's grammar and its bounds, ltr8-io/ltr8-number#72, this README, The bounds on digits |
| [`choice-integer-size`](choice-integer-size.json) | 1,147 | An integer's size, of bits and signedness, judged by the integer reads alone: each end of a size and one past it, signed and unsigned, from 1 bit to the ceiling of 3,401, decimal and, at the ceiling, based; based integers, integral decimals, a plus sign, separators and leading zeros at the ends of 8 bits; the order of its refusal against the length, the form, `SPECIAL_VALUE`, `DECIMAL`, an integer's digits, `RANGE`, each bound and the step, each beside the other alone; a read to a type narrower than the size; the other reads, which read as with none; the options that make no parser and those beside them that make one, bounds written with an exponent and bounds that leave a fraction and no integer among them; `-0` under an unsigned size; the ends whose text first passes the default length; and `uint64`, with no size at both ends of its range and past them, with integral decimals, based integers, its bounds, leading zeros and a NaN under a bound | the library's options, ltr8-io/ltr8-number#84, this README, The size of an integer |
| [`choice-hex-float`](choice-hex-float.json) | 84 | C99's hexadecimal floating constant (section 6.4.4.2), narrowed, read to the nearest binary64: halfway points, overflow, underflow, exponents longer than any integer | the library's grammar: lower-case `0x`, no suffix, a sign; IEEE 754 rounding |
| [`choice-leading-zeros`](choice-leading-zeros.json) | 6,112 | Texts with leading zeros and without, under `allow_leading_zeros` and `refuse_exponent` each unset and set, alone and together, beside the five switches: before each kind of part, of each sign, with separators, before a prefix and a special value, beside a digit of another script; each rational's numerator and denominator, a denominator of zeros alone among them; each magnitude of a complex; a hexadecimal float; the edges of each typed read but `uint64`; a length and one past it, every zero counted; the texts `-` and `1.` of the issue's table in every format; each switch given `false`, alone and beside the other set | the library's grammar and its switch `allow_leading_zeros`, `docs/surface.md`; RFC 8259 section 6 where no switch is on |
| [`choice-hex-float32`](choice-hex-float32.json) | 86 | The same texts, and those at and beside the points a binary32 rounds at, read to the nearest binary32, rounded once | the library's grammar; IEEE 754 rounding |
| [`choice-length-limit`](choice-length-limit.json) | 1,218 | Texts at the length limit and past it, by default, set lower and set higher, to the upper bound, and at, below and past a least length, well formed and malformed; texts beyond ASCII, with characters of each leading octet of UTF-8, whose length is their code points, a lone surrogate one, and octets that are no UTF-8, each maximal subpart one; an integer whose exponent takes it past the limit, and decimals of as many digits written out, large, small and zero; a scan, held to no length; options on the length that build no grammar, those past the upper bound among them; the length before an overflow, in each read of a float, without `allow_special_values`; a special value whole past the limit and at it, to `rational`, `complex`, `hex-float` and `hex-float32`, with the switch and without it | the library's limit, this README |
| [`choice-overflow`](choice-overflow.json) | 888 | A finite text past the greatest float, to each read of a float: refused for `refuse_overflow` by a hexadecimal float always, and by the others without `allow_special_values`, whatever that option is, given `false` among them; with the switch, an infinity to `binary64` and `binary32`, or `refuse_overflow` under the option, given `false` beside the switch among them; at the point halfway to the next power of two, beside it and far past it, of each sign; the zeros, unset and under the option, and the special values, which it does not refuse; the order of the form, the overflow and the bounds, with the switch and without; a bound past the greatest float, which makes no parser where it rounds to an infinity (A float's bound), at the point halfway and at that float; a long run of digits with no exponent; a hexadecimal float's binary exponent with a plus | IEEE 754 rounding; the library's options, this README |
| [`choice-rational`](choice-rational.json) | 50 | The rational form, with every switch off and every one on | the library's grammar, this README |
| [`choice-refuse-exponent`](choice-refuse-exponent.json) | 3,572 | Texts with an exponent and without, under `refuse_exponent` and `allow_leading_zeros` each unset and set, alone and together, beside the five switches: an exponent after an integer, a fraction and a leading point, of `e` and `E`, of each sign, with digits and without, at the end and before another character; in each magnitude of a complex; a hexadecimal float's binary exponent and its digit `e`; each typed read but `uint64`, and the order of its refusals; the texts `-` and `1.` of the issue's table in every format | the library's grammar and its switch `refuse_exponent`, `docs/surface.md`; RFC 8259 section 6 where no switch is on |
| [`choice-reads`](choice-reads.json) | 587 | Each typed read but `uint64` and those of a binary32 and of a hexadecimal float: its range, its exponent, one past 64 bits among them, its refusals, with and without integral decimals; decimals of many digits at and beside a halfway point | IEEE 754 rounding; the library's types and reasons |
| [`choice-special-values`](choice-special-values.json) | 1,871 | NaN and the infinities, spelled as YAML 1.2.2's core schema spells them and otherwise; and without `allow_special_values`, refused `NAN` or `INFINITY` at their start where the switch would read them, and as before where it would not: each spelling, signed and not, the near misses, under the switches that move the sign, the point and the digits, by `number`, `scan`, each typed read but `uint64` and the other productions, and the order of the refusals, each beside the switch on; and a NaN under each bound and the step, refused `NAN` by a float with the switch on and compared with none, after the length and before `refuse_overflow`, beside the texts that are no NaN, the other typed reads and an infinity under the same bounds; and to `rational`, `complex`, `hex-float` and `hex-float32`, which hold none, a special value whole refused `NAN` or `INFINITY` at its start without the switch and `SPECIAL_VALUE` with it, under the settings of the groups of `number`, beside the texts that are none, a special value beside whitespace or with a separator in it, a special value as a part, the least length, and of the hexadecimal floats the bounds, the step and `refuse_overflow`; and the switch given `false` to the four | YAML 1.2.2 section 10.3.2, lower case only, with `.infinity`; this README, Refusals of the grammar and The options |
| [`choice-switches`](choice-switches.json) | 280 | The texts each switch admits, under no switch, each alone and all | the library's grammar, wider than RFC 8259 |
| [`exact-values`](exact-values.json) | 48 | Forms and exact values: zeros, the edges of 64 bits, long runs, every scale | RFC 8259 section 6; Python's `int` |
| [`integer-writing`](integer-writing.json) | 308 | The writes of `int64`, `uint64` and `integer`, of a value to its text: zero, one, each end of `int64`'s and `uint64`'s range, and integers of 1,024 digits and more; the same text under each switch, which a write uses none of; under `min_length` and `max_length`, at each edge and one past it, the count the code points of the text it would write, a sign among them; under `max_integer_digits`, at its edge and one past it, refused `CHARACTER`, and the two other bounds on a run of digits, which no integer's text has; under a size and the bounds and the step, at each edge and one past it; the order of the refusals, a length first, then a run of digits, a size, the bounds and the step; and values written past the default length that a refused read states no value of | RFC 8259 section 6's `int`; this README, Writing |
| [`value-writing`](value-writing.json) | 266 | The writes of `binary64`, `binary32`, `decimal`, `complex` and `rational`, of a value to its text: each layout of a float and its edges, a binary32's own digits, the specials, every NaN written `.nan`, with and without `allow_special_values` and under a bound; a decimal's scale kept, its zeros, and its exponent at decimal128's ends and past them; a complex's two parts; a rational's terms, in their lowest and as read; each under each length at its edge and past it, the bounds on runs of digits, the bounds and the step, `refuse_exponent`, and the order of the refusals | the owner's ruling of the spelling; ECMAScript's Number::toString; the General Decimal Arithmetic's scientific string; this README |
| [`module-tables`](module-tables.json) | 306 | Texts first stated as one port's grammar tests; no port is the reference | as each case's format |
| [`no-utf8`](no-utf8.json) | 611 | Octets that are no UTF-8, read by every format that reads a text: alone, in each place of a text and at its end, beside a whole character beyond ASCII and beside another fault, and where a scan ends at one | RFC 8259 section 6; the library's grammar; this README, The length of a text |
| [`other-digits`](other-digits.json) | 632 | A digit of another script in each place that a digit may stand, in every form and every read of a text: Arabic-Indic, Devanagari and fullwidth digits, and one beyond the BMP; a superscript and a fullwidth letter in some; and where a scan ends at one | RFC 5234 appendix B.1's `DIGIT` and `HEXDIG`; this README's index |
| [`refusals`](refusals.json) | 139 | Numbers cut at each place, and broken there by a character | RFC 8259 section 6; this README's index |
| [`rfc-8259`](rfc-8259.json) | 84 | RFC 8259 section 6's number, section 13's examples, and texts it refuses | RFC 8259 sections 6 and 13 |
| [`rfc-9651`](rfc-9651.json) | 170 | RFC 9651's grammar of an Integer and a Decimal over the 44 tests of the working group's `number.json`, each read by `number` and `scan`, and an accepted item by `int64` or `decimal`; the table of ltr8-io/ltr8-number#72; and the writer of RFC 9651's setting over the 15 decimals of the working group's `serialisation-tests/number.json` and the issue's table of writes | RFC 9651 sections 3.3.1, 3.3.2, 4.1.5 and 4.2.4; `httpwg/structured-field-tests` at `d2631437`; this README |
| [`sampled`](sampled.json) | 300 | Texts joined from a number's pieces, and numerals of every kind, at random | as each case's format |
| [`scans`](scans.json) | 47 | Where a number opening a larger text ends | RFC 8259 section 6; this README's scan |
| [`short-texts`](short-texts.json) | 366 | Every text to two characters over a number's characters | RFC 8259 section 6; the library's grammar |
| Total | 30,631 | | |

The family `value-writing` sorts its rows by format and then by group, and holds no case of a
read.

A case of a family other than `choice-length-limit`, `choice-decimal-exponent`,
`choice-leading-zeros`, `choice-digit-bounds` and `choice-integer-size`, each of which asks the
default maximum length, that the default would refuse states a `max_length` of 1,024, unless that
would refuse it too. A `value` of `integer-writing` is written under the options it states, and one
past the default is refused for it.

The family `rfc-9651` reads under RFC 9651's grammar, as The bounds on digits gives it, and writes
under RFC 9651's setting: `max_fraction_digits` 3, `min_fraction_digits` 1, `half_even` and
`max_integer_digits` 12. Each test of the working group's is a group, `rfc-9651.number-json.*` or
`rfc-9651.serialisation.*`, named for the test: its name in lower case, each run of other
characters a hyphen. A test of an item that must fail is refused by `number`, and one of a list by
`scan`. A test of an item read is read whole by `number` to the value the file states, and its
`int64` or `decimal` read is stated beside it. A test of a list read is stated by `scan`, which ends
after its first member, and by `number`, which refuses the whole text. No case reads the member
alone: the writer holds the text before the scan's end to the value the file states. The working
group's names, raw texts and verdicts
are this library's reading of them, and its reasons and indexes are this library's. The two tests of
an Integer in `serialisation-tests/number.json`, `1000000000000000` and its negative, are of
RFC 9651's range of an Integer, which is the caller's, and are not carried.

Every verdict is computed by `../tools/write_cases.py` from regular expressions it builds from the
ABNF above, and every one under no switch is held to an expression written from RFC 8259 section 6's
ABNF alone; a text the two judge apart stops the writer. Every verdict, reason and index of the
grammar, under every setting of the seven switches, is held as well to a walk of the ABNF written by
hand, which shares nothing with the expressions, and a disagreement stops the writer. A special
value that the switches leave out is found twice too: by an expression of `special` under the
grammar's sign, and by the walk of the grammar with `allow_special_values` on, which names the value
it read; the anchors hold a text for each answer of Refusals of the grammar and `scan` about it. A
special value whole to `rational`, `complex`, `hex-float` and `hex-float32` is found the same two
ways, and `check.py` works out each read of the four a second way, from the text and the options
alone: refused for its length where its length is broken, refused `NAN` or `INFINITY` at 0 without
the switch and `SPECIAL_VALUE` at 0 with it where the text is a special value whole that `number`
would read with the switch on, and refused for none of the three otherwise. A
NaN under a bound or a step is refused before any bound is judged, and the writer stops where one is
judged. `check.py` works out each read of `.nan` to `binary64` or `binary32` with the switch a
second way, from the text and the options alone: refused for its length where its length is broken,
`NAN` at 0 under a bound or a step, and read as the NaN otherwise. The anchors hold a text for each
answer of The options about it. The families of the two switches stop it too where a class of text,
a format or a setting of the two is missing from them, where a cell of ltr8-io/ltr8-number#71's
table is not what the writer derives, and where an accepted value is not the one Python's
`decimal.Decimal`, or `int` of a based integer, reads from the text. Before any family is made, the
writer holds a table of anchors written by hand, texts with the answers this README states for them,
a text for each ruled point of the two switches that would move were the point read otherwise, so
that a fault made in both the expressions and the walk at once still stops it. The groups
`choice-complex.real.*` are held to `number` as well: a text of them that the grammar of no bound
reads to an integer or a float form is read by `complex` as a real alone, as written, and no other
text of them is, or the writer stops.

The bounds on digits are held the same way: the expressions and the walk each count a run's digits,
and the writer stops where they part. The `scan` exception is derived in both, by the expressions
from the grammar of the same switches with no bound, and by the walk from where a bound stopped it.
A case of `number`, `scan` or a typed read of a number under a bound, of a text that the grammar of
no bound reads, is held to a third reading that counts each run's digits by hand, and a case of a
form no bound holds to the same read with the bounds removed. `decimal-text` is written twice, in
integers and by Python's `decimal` under a context of its own, and a text the two write apart stops
the writer; every text written is read back as Writing says. The working group's tests are held to
a table written by hand, of each test's name, raw text and verdict, and a case that answers
otherwise stops the writer. The families of ltr8-io/ltr8-number#72 stop it where a class of text, a
setting, a figure against its bound, a rounding, a sign or a parity is missing from them, where a
test of the working group's is not carried, or where a cell of the issue's two tables is not what
the writer derives. The anchors hold each cell of the two tables, the working group's writes, and a
text for each ruled point of the bounds. Neither derivation of `decimal-text` builds a power of ten
of a value's scale: the integers round from the value's digits and its exponent, and Python's
`decimal` makes the value from its sign, digits and exponent, with no arithmetic, and rounds it
under a context of the host's widest exponents. The anchors hold a table of values of a vast scale
and a zero of a positive exponent, each under both roundings, against both derivations. Each text
of `binary64-text` is read back by the writer's expressions and its walk, with
`allow_special_values` alone and with every switch on, and `check.py` works out each case a second
way, from the value's bits read by `struct`: the spelling Writing states, read back by its own
reading of the grammar with `allow_special_values` alone.

The size of ltr8-io/ltr8-number#84 is judged by the writer in its read, and `check.py` works out
each case of a size, and each of `uint64`, a second time from the text and the options alone, by a
reading of the grammar and of the order of its own: the length, the form, `SPECIAL_VALUE`,
`DECIMAL`, the size, an integer's digits, `RANGE`, the bounds and the step, and whether the options
make a parser. Of a text that its reading finds no number, it works out the reason and the index
where the grammar stops: `END` where the text ends there, and `CHARACTER` at the character it stops
at otherwise. It holds the reason's kind alone, `CHARACTER` or `END`, where a bound on digits is
set, where a separator stands at that character, and where a special value could begin after the
sign with `allow_special_values`; no text of the family is of those. A read of a float under a size
is worked out with the other floats, as with no size, and a `decimal` as its text writes it.
`check.py` holds the count of the cases of a `bits` below zero that The size of an integer states.
Before the family is made, the writer holds anchors: a text for each answer that The size of an
integer and Typed reads state of a size and of `uint64`, each set of options that section gives as
making a parser or none, and each figure it gives of a size's ends. Every integer of a size, its
ends and its bounds, is Python's `int` or `Fraction` in both, and never a float.

Values are Python's `int` and `fractions.Fraction`. A binary64 and a binary32 are rounded by the
writer from the exact value, in integers; the binary64 of a decimal text is held to Python's
`float`, and of a hexadecimal one to `float.fromhex`, both of which round once, and a binary32 is
held to its two neighbours, neither of which lies nearer the exact value. A disagreement stops the
writer. Whether a read refuses an overflow, by the option or because it reads no infinity, is held
to anchors written by hand, and `check.py` works it out a second way from the text's exact value and
the case's options. It works out every case refused `refuse_overflow`, and holds each to be one that
no other refusal comes before: its length is one the options admit, its text one the grammar reads
under them, and its value one that rounds to an infinity under a read that reads none or under the
option. A float's bound is held so too: `check.py` rounds each bound and each text to the width by a
search of the floats' own bits, read by `struct`, which shares nothing with the writer's rounding,
judges the float against the rounded bounds and the step against the exact value, and holds each
case of a read of a float to whether its options make a parser, a bound that rounds to an infinity
and bounds that leave no float among them. Of a step with two bounds, it finds by halving the least
multiple whose float is at or above the lower bound, and asks whether that float is within the
upper, where the writer works out the interval's ends. The reason and the index are the writer's, by
the rules above; RFC 8259 names neither.

The writes of `binary64`, `binary32`, `decimal` and `complex` are worked out twice. The writer
finds a float's fewest digits by its own exact rounding, a decimal's text from its digits and its
exponent, and reads every text it writes back, stopping where the value read is not the one written
or, of a decimal, the one the rule above keeps. `check.py` finds a binary64's digits by Python's
`repr`, a binary32's by a search of the decimals of each length through Python's `decimal` and its
own rounding by `struct`, and a decimal's by its own layout of its digits; it lays each out by the
rules above, judges the text by its own reading, and holds every accepted case's `written` and every
`value` case of the five to it, and the list of the spellings out of bounds above to the cases
whose write it refuses, both ways. It holds each of those refused for the step to a case that reads
its text refused for it.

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
python3 conformance/tools/ltr8cases.py plant --kind write --out DIR   # a copy with wrong counts
ruff check conformance/tools           # the lint, by tools/ruff.toml; it needs ruff
ruff format --check conformance/tools  # the layout, by the same
```

`ltr8cases.py` is ltr8-io-standards' shared code, copied byte for byte; it is changed there and
synced. A new case goes at the end of its group in `write_cases.py`, so that no id moves; a new
family is a new file here, written by the tool, with its row in the table above. A format renamed
keeps each case's number: an id holding the old name is retired with it, and never reused.
