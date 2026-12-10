# Adding a port

A port is the library in another language: the same questions, answered in that language's idiom.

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
3. **How it refuses.** A parser refuses with a typed syntax exception that carries a stable reason
   code and an index, and nothing returns null. The reason and the index are the contract between
   ports; the message is the port's own. A check that answers a boolean, with no exception, may
   stand beside a parser.
4. **The names**, in the language's idiom, as a column of [`surface.md`](surface.md). The
   questions are fixed; a method, a function, a builder or a record is the language's choice.
5. **What it will not have**, and why, as entries of [`differences.md`](differences.md).

No port is the reference. A new port is written to the standards the library cites, and reads the
existing ports for how each answers a question in its idiom.

## The repository

`ltr8-io/ltr8-number-<language>`, its directory beside the others, with:

- a `CLAUDE.md` of its own: its build, the checks before a pull request, its conventions, its
  invariants each with the test that holds it, and its release steps. It says the port is managed
  from here. A worker on the port reads that and not this repository's.
- runtime dependencies of the ltr8 family alone: another ltr8 library, or none.
- a `README.md` with the siblings' sections, Issues and contributions and the Licence's copyright
  line among them, and a `CONTRIBUTING.md` that points here.
- the `LICENSE` every ltr8 repository carries, and a `NOTICE`.
- CI on the oldest runtime the package admits and on the newest released line.

The repository is created with the siblings' settings, on the owner's word: public, Apache-2.0,
issues off, the creation of pull requests restricted to collaborators, and `main` protected so
that it takes only a pull request whose checks passed. Its package's issues URL is this
repository's.

## Joining the suite

An adapter under `conformance/`, as [`conformance/README.md`](../conformance/README.md)
describes. A port is one of the ports when the suite passes against the others, every difference
being an entry of `differences.md`.

## Joining the project

1. A release candidate through a trusted publisher where the registry has one, with no token
   stored anywhere, approved by the owner.
2. Its row in `README.md`, its row in `CLAUDE.md`'s table of ports, its option in the issue form,
   and its label `port: <language>`.
3. The release that aligns it: the current project version ([`releasing.md`](releasing.md)).
