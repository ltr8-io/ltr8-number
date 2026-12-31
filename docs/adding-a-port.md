# Adding a port

A port is the library in another language: the same questions, answered in that language's idiom.

A new port is written from this repository: the contract,
[`conformance/cases/README.md`](../conformance/cases/README.md), the cases beside it,
[`surface.md`](surface.md) and [`differences.md`](differences.md). No port is the reference, and no
answer is taken from another port's code. A question that these do not answer is an issue here, and
is answered here for every port.

## Before any code

1. **An issue here, labelled `new port`.**
2. **What does the platform give?** List what the language's standard library already does with a
   number's text and its value: its parsers and its numeric types. Where it has a type that holds
   the value exactly, that type is the port's value, and the port defines no new one: it parses
   strictly itself, answers with the platform's type, and adds what the type lacks as functions
   over it. An immutable type is preferred. Where the platform has none, or its type cannot hold
   the standard's value exactly, the port defines its own. The ports agree in their answers, not
   in their types. List also where the platform's parsers read text the standards refuse: the port
   reads text itself. It is the port's first design decision and goes in its `CLAUDE.md`.
3. **How it refuses.** A read refuses with a typed error of one of three kinds, under one base the
   caller catches: syntax, which carries a stable reason and an index; a constraint, which names
   the option broken; and a limit, which no option moves, and which names the limit, its figure and,
   where it has one, an index. A constraint carries the option's figure where it is a whole number,
   and a length its count too; a caller's own refusal of a limit is handed the limit, its figure and
   the index (ltr8-io-standards `docs/limits.md`, What a port answers). A language that raises
   has a typed exception, and one that does not returns the error: a `Result` in Rust, an `error` in
   Go. The reason, the index, the option and the limit are the contract between ports; the message
   is the port's own, and holds nothing of the text. Beside that read a port may have one that
   answers nothing where it refuses, and one that answers a boolean.
4. **What a text is**, and what an index counts: characters, code units or bytes. A length is the
   text's code points in every port, whatever its strings hold, counted through ltr8-unicode-units
   where the host's string does not count them itself. Each maximal subpart of octets that are no
   UTF-8 counts one. An index is in the port's own unit, and its reader converts it before comparing
   it with a case's.
5. **The names**, in the language's idiom, as a column of [`surface.md`](surface.md). The
   questions are fixed; a method, a function, a builder or a record is the language's choice.
   A port need not have an entry point for every row, and an empty cell says that it has none.
6. **What it will not have**, and why, as entries of [`differences.md`](differences.md).

## The repository

`ltr8-io/ltr8-number-<language>`, its directory beside the others, with:

- a `CLAUDE.md` of its own: its build, the checks before a pull request, its conventions, its
  invariants each with the test that holds it, and its release steps. It says the port is managed
  from here. A worker on the port reads that and not this repository's.
- runtime dependencies of the ltr8 family alone: another ltr8 library, or none. Rust is the
  exception, and may depend on a crate for a value the language has no type for.
- a `README.md` with the siblings' sections, Issues and contributions and the Licence's copyright
  line among them, and a `CONTRIBUTING.md` that points here.
- the `LICENSE` every ltr8 repository carries, and a `NOTICE`.
- a `CHANGELOG.md`, of what each version changed for its users. It names no version until the owner
  has agreed one.
- CI on the oldest runtime the package admits and on the newest released line.

The repository is created with the siblings' settings, on the owner's word: public, Apache-2.0,
issues off, the creation of pull requests restricted to collaborators, and `main` protected so
that it takes only a pull request whose checks passed. Its package's issues URL is this
repository's.

## Joining the suite

The port has a test that reads every case of [`conformance/cases/`](../conformance/cases/) and asks
it of the library, its reader. [`conformance/cases/README.md`](../conformance/cases/README.md) is
all that its author needs.

- It reads the suite at a commit of this repository, pinned by its full SHA in the port. A script of
  the port fetches it, in CI as on a desk. A suite that was not fetched fails the test.
- It skips no case but those of a capability the port declares it lacks. The declaration is a row of
  [`differences.md`](differences.md), Capability declarations.
- A wrong answer planted in a copy of the cases is shown to fail it. `ltr8cases.py plant` makes the
  copy, and the contract's section The tools has the command.
- The reader proves each comparison it makes by tests of its own, as the contract's A reader's own
  tests says: for each kind of answer it compares, a test plants a wrong answer of that kind in
  place of the port's, and the reader fails it. The kinds are the verdict, the reason, the index,
  the constraint, the kind of the refusal, the count, the bound where the port's refusal carries
  one, the value read, the text written, the check of a write, and a refused write that appends to
  its sink.
- The reader asks each case of `int64`, `uint64` and `integer` through every write the port has
  for the format, of each host type, given the value read or the case's `value`, and a case refused
  for a bound, the step or a size by a read again without those and a write of that value under
  all the case's options (`conformance/cases/README.md`, Writing). It asks the cases of `binary64`,
  `binary32`, `decimal`, `complex` and `rational` so too, the constraints on the value being those
  Writing names for each format; a write of a float refused for its step, which judges the text's
  exact value, is known from the case beside it that reads the text written. A port with no write
  of a rational's two terms as given declares `rational_terms`.
- The port's own tests hold what no case states: the exact value of a form, a form read on to a
  float, an option that is no integer, an exact decimal written as text, and a write of a host
  integer that no `value` of the suite can state, as an unsigned 64-bit value held in a signed
  type. The contract says what each has to answer.

A port is one of the ports when its reader passes every case it is asked, and every difference is
an entry of `differences.md`. The comparison of ports that
[`conformance/README.md`](../conformance/README.md) describes is not written, and a new port writes
no adapter for it.

## Joining the project

1. Its column in [`surface.md`](surface.md), its row in `README.md`'s table and in each of
   `CLAUDE.md` and [`releasing.md`](releasing.md), its option in the issue form, and its label
   `port: <language>`.
2. A release candidate through a trusted publisher where the registry has one, with no token stored
   anywhere, approved by the owner. A Go module has no candidate: its tag is as public and as
   lasting as a release's.
3. The release that aligns it, on the owner's word: the current `MAJOR.MINOR`, with a patch of its
   own, normally 0 and higher where its registry already holds that number
   ([`releasing.md`](releasing.md)). The project version is released, so it joins that one.
