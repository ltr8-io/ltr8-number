# ltr8-number

ltr8-number reads a number's text in full, against a grammar the caller sets, and gives the
number's form as written and its exact value. The grammar's plainest setting reads exactly the
`number` of [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259), JSON's. Its wider settings read
forms other standards define: the hexadecimal floating constant of C99, ISO/IEC 9899:1999
([WG14](https://www.open-std.org/jtc1/sc22/wg14/www/standards)), which
[IEEE 754-2019](https://standards.ieee.org/ieee/754/6210/) names for a hexadecimal significand,
and the special values `.nan` and `.inf` of the core schema of
[YAML 1.2.2](https://yaml.org/spec/1.2.2/).

ltr8-number is one library for a number's text in several languages, and every port answers
alike. This repository is the project's hub, and holds what the ports share and none of them owns:
the issues, the conformance suite and the versions, for every language. The documentation of the
ltr8 libraries is published at https://ltr8.io.

A text longer than 128 code points is refused by default, before it is read, and so is a read to
an integer whose exponent gives it more than 128 digits when written out. A scan for where a number
ends has no limit. The limit is the library's and no standard's. A caller raises it, to 1,024 at
most: [`docs/surface.md`](docs/surface.md) names the option. A longer text takes a parser of one's
own. The limit bounds a text's length and not its value, which `max` does.

An exact decimal is held to IEEE 754 decimal128's exponents instead: its leading digit's power of
ten lies from -6,176 to 6,144, subnormals included, and a zero is always read. A literal's length
and a value's size are two bounds, and every host's arbitrary-precision decimal holds `1e1024`
cheaply.

The library reads to a binary64 and to a binary32, and to no other format of IEEE 754. A binary128
and a binary256, `float128` and `float256`, are not supported. That is a decision on what the
library is for. Both are rare in data interchange, and call for handling of the caller's own. None
of the languages that the library is written in has a stable built-in type for either.

In place of them, the form of a number holds its text whole, whatever its exponent. Its exact
decimal covers a binary128's range, which goes to about 1.19e4932, and not a binary256's.

The library is written in Java, TypeScript, Rust, Go and Python, and every port has released 1.0.0.
[`docs/surface.md`](docs/surface.md) gives each question and its name in each language, and
[`docs/differences.md`](docs/differences.md) where the ports differ on purpose.

## The ports

| Port       | Repository                                                                  | Package                                                                            | Released | Minimum runtime               |
| ---------- | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | -------- | ----------------------------- |
| Java       | [ltr8-number-java](https://github.com/ltr8-io/ltr8-number-java)             | [`io.ltr8:ltr8-number`](https://central.sonatype.com/artifact/io.ltr8/ltr8-number) | 1.0.0    | Java 21                       |
| TypeScript | [ltr8-number-typescript](https://github.com/ltr8-io/ltr8-number-typescript) | [`@ltr8/number`](https://www.npmjs.com/package/@ltr8/number)                       | 1.0.0    | Node 24, or a current browser |
| Rust       | [ltr8-number-rust](https://github.com/ltr8-io/ltr8-number-rust)             | [`ltr8-number`](https://crates.io/crates/ltr8-number)                              | 1.0.0    | Rust 1.85                     |
| Go         | [ltr8-number-go](https://github.com/ltr8-io/ltr8-number-go)                 | [`ltr8.io/number`](https://pkg.go.dev/ltr8.io/number)                              | 1.0.0    | Go 1.26                       |
| Python     | [ltr8-number-python](https://github.com/ltr8-io/ltr8-number-python)         | [`ltr8-number`](https://pypi.org/project/ltr8-number/)                             | 1.0.0    | Python 3.11                   |

The two switches of the grammar of
[ltr8-number#71](https://github.com/ltr8-io/ltr8-number/issues/71), and the bounds on digits and the
writer of an exact decimal of [ltr8-number#72](https://github.com/ltr8-io/ltr8-number/issues/72),
are held by the conformance suite. The Java, the TypeScript and the Python have them on their
`main`, not released, and no other port has them: [`docs/surface.md`](docs/surface.md) gives their
names, and what stays open.

This table is the record of what is released, and is changed with each release. Each port's
README says how to install and use it.

## Versions

The ports agree on `MAJOR.MINOR`, and the patch is each port's own. Every port at `1.0.x` has the
same surface and gives the answers of the conformance suite at `1.0`, but for the differences
[`docs/differences.md`](docs/differences.md) lists, and a conformance run that passed between the
commits released. A minor or major version changes what a caller sees, and is released in every port
together: a port with nothing to change still releases the number. A new kind of refusal is such a
change. A patch is one port's, a fix that changes nothing of the surface and no answer the suite
asks for, and moves no other port's number. A prerelease is a port's own, spelled as its ecosystem
spells one, and claims no alignment with the other ports. A new port joins at the current
`MAJOR.MINOR`, with a patch of its own: normally 0, and higher where its registry already holds
that number. It does so once it passes the suite. The
conformance suite at `MAJOR.MINOR` is this repository at the tag `vMAJOR.MINOR.0`, and a patch moves
no tag here. The table of the ports, above, records what each port has released.

The first project version is 1.0.0, and every port has released it. This repository is tagged
`v1.0.0` at `083cc52`.

## Conformance

The conformance suite is kept here, under [`conformance/`](conformance/README.md). It is what "the
ports agree" means. Its stated cases are written, in [`conformance/cases/`](conformance/cases/),
with the contract a port's reader is held to; the comparison of ports is not.

## No port is the reference

The standards the library cites are, each for the form it defines. A port is right where it
answers as the standard says, and two ports that disagree are settled by reading the standard,
never by which was written first or which is published. The suite finds the disagreement; it does
not say who is wrong.

## Reporting a problem

A report about any port, or about the project, is filed at
[ltr8-io/ltr8-number/issues](https://github.com/ltr8-io/ltr8-number/issues). The ports' own
repositories take no issues.

A useful report of a wrong answer holds the text, the question asked of it, what the standard says
should happen, what each port you tried did, and the version of each with the runtime it ran on. A
text on which two ports disagree is a report even when you cannot tell which one is wrong. A
place where the documentation is wrong, or a proposal, is filed the same way.

## Contributing

The ports must answer alike, so a change is made by the project across every port at once, from an
issue here. Pull requests from third parties are not accepted, in this repository or in any port:
you contribute by filing an issue. [CONTRIBUTING.md](CONTRIBUTING.md) says what to file and what
happens to it.

## Licence

Copyright (c) 2026, [Litterat Pty Ltd](https://litterat.io).

Apache License 2.0; see [LICENSE](LICENSE).
