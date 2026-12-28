# ltr8-number — the project hub

This repository is the hub of ltr8-number, one library for reading a number's text in several
languages: RFC 8259's `number`, and the forms other standards define. It holds what the ports
share and none of them owns, and the project is managed from here: its issues, its conformance
suite and its versions, for every port. `README.md` is the account anyone arriving from a port
reads, and its table is the record of what is released. `CONTRIBUTING.md` is the rule for third
parties. This file is how to work here.

A session here manages the ports. It keeps them answering alike, holds what they share, keeps the
issues of every port, and gives a port's work to a worker. It writes no port's code itself.

The documentation of the ltr8 libraries is published at https://ltr8.io. Another agent tracks
this repository for changes and updates the website from them, so what is on `main` here is the
website's source. The manager does not edit the website: what the website should say is written
here.

Every port has released 1.0.0, on 2026-12-17. The conformance suite's stated cases are written, in
`conformance/cases/`, and each port's own test asks them. The comparison of ports is not written.
The switches of #71 and the bounds and the writer of #72 are in the suite; the Java has them on its
`main`, not released, at `23a81ee`, and no other port has them. Both issues stay open until they are
released, and the version is to be determined when ready (`docs/surface.md`, What stays open). The
reasons `NAN` and `INFINITY`, of a special value the switches leave out, are in the suite, and no
port gives them yet (`docs/surface.md`, A special value the switches leave out). A `complex` reads a
real alone, in the suite, and no port reads it yet (`docs/surface.md`, A real alone). A NaN under a
bound or a step is refused `NAN` by a read of a float, in the suite, and no port refuses it so yet
(`docs/surface.md`, A NaN under a bound). A special value whole is refused `NAN`, `INFINITY` or
`SPECIAL_VALUE` by `rational`, `complex` and the hexadecimal floats too, of #90, in the suite, and
no port refuses it so yet (`docs/surface.md`, A special value to a read that holds none). An
integer's size and the read `uint64`, of #84, are in the suite, and no port has them yet
(`docs/surface.md`, The size of an integer, and an unsigned read). A read of a float that reads no
infinity, a hexadecimal float or a read without `allow_special_values`, refuses a finite text that
rounds to one for `refuse_overflow`, in the suite, and no port refuses it so yet (`docs/surface.md`,
A finite text that rounds to an infinity). A float's bound is rounded to the read's width and judges
the float the text rounds to, of #93, in the suite; the Java's `FloatFormat` judges so on its
`main`, which the suite's runner does not ask, and no other port does yet (`docs/surface.md`, A
float's bound). `binary64-text` writes the positive infinity as `.inf`, of #95, in the suite; the
Java's helper writes it so on its `main`, not released, and no other port's does yet
(`docs/surface.md`, The positive infinity). The suite is written to version 3 of the case format,
of ltr8-io/ltr8-io-standards#102: every refusal for a length holds its count; `int64`, `uint64`,
`integer`, `binary64`, `binary32`, `decimal` and `complex` write their value, each accepted case of
theirs holding `written`; `integer-writing` and `value-writing` state values, of `rational` too,
whose write `value` cases alone ask. A float is written in ECMAScript's layout and a decimal with
its scale kept, by the owner's ruling of 2026-12-28. Every port pins a commit written to version 2.

What the library answers is settled here: `conformance/cases/README.md` states it, and
`docs/surface.md` names each question in each port. A change to either is an issue here first.

## The ports

Each is its own repository, a sibling directory of this one, with its own `CLAUDE.md`, build,
history and release steps. Its issues are here.

| Port       | Directory                   | Repository                       | Package                                          |
| ---------- | --------------------------- | -------------------------------- | ------------------------------------------------ |
| Java       | `../ltr8-number-java`       | `ltr8-io/ltr8-number-java`       | `io.ltr8:ltr8-number`, Maven Central             |
| TypeScript | `../ltr8-number-typescript` | `ltr8-io/ltr8-number-typescript` | `@ltr8/number`, npm                              |
| Rust       | `../ltr8-number-rust`       | `ltr8-io/ltr8-number-rust`       | `ltr8-number`, crates.io                         |
| Go         | `../ltr8-number-go`         | `ltr8-io/ltr8-number-go`         | `ltr8.io/number`, a Go module |
| Python     | `../ltr8-number-python`     | `ltr8-io/ltr8-number-python`     | `ltr8-number`, PyPI                              |

A new port's directory is `../ltr8-number-<language>` and its repository
`ltr8-io/ltr8-number-<language>`.

## What is here, and what is not

| Here                                                           | In a port                                 |
| -------------------------------------------------------------- | ----------------------------------------- |
| `conformance/` — the suite that says the ports agree           | its own tests                             |
| `docs/surface.md` — each question's name in each language      | its public surface and its README         |
| `docs/differences.md` — where ports differ on purpose          | its design, in its `CLAUDE.md`            |
| `docs/adding-a-port.md`                                        | how its build does it                     |
| `docs/releasing.md` — the rules every release keeps            | its release steps and its registry        |
| `.claude/skills/port-work`, `.claude/skills/conformance`       | the checks before a pull request there    |
| the issues, for every port, with their labels and milestones   | none: its repository takes no issues      |
| `CONTRIBUTING.md` — the rule for third parties                 | a `CONTRIBUTING.md` that points here      |

## The rules

- **No port is the reference.** The standards the library cites are, each for the form it
  defines. Two ports that differ are settled by reading the standard, and the reading is quoted
  in the issue. Never by which port is older, or published, or in the majority.
- **A library's runtime dependencies are of the ltr8 family alone.** A port may depend at runtime
  on another ltr8 library, and on nothing outside the family. Rust is the exception: the port there
  may depend on a crate for a value the language has no type for, and takes `bigdecimal`.
- **The value's type is the host's, where it has one.** A port uses its language's built-in type
  for a number's value where there is one, an immutable one preferred, and defines no new type
  beside it: it parses strictly itself, answers with the host's type, and adds what the type lacks
  as functions over it. Where the host has no such type, or its type cannot hold the standard's
  value exactly, the port defines its own. The ports agree in their answers, not in their types.
- **A parser refuses with a typed syntax exception** that carries a stable reason code and an index,
  and in a language that raises none, with a typed error it returns. The reason and the index are
  the contract between ports; the message is each port's own. Beside that read a port may give the
  reads the case format's contract names: one that answers nothing where it refuses, an absent value
  in the port's idiom, and one that answers a boolean.
- **All work goes through a pull request**, here and in every port. Nothing is committed to `main`
  directly, and `main` is protected so that it takes only a pull request whose checks passed.
- **A pull request of code is assessed by an agent that did not write it.** The assessor is given
  the project and the pull request and nothing else: not the writer's session, and not the
  manager's brief or conclusions. Code is everything but prose: sources, tests, the build, the
  workflows, the scripts and the suite. A pull request of documentation alone, the Markdown files
  of a repository, needs no assessment.
- **The manager merges every pull request**, when its assessment is clean and CI is green for its
  head commit. A finding goes back to the writer, and the pull request is assessed again.
- **Only a release waits for the owner's word**: its tag, and its publishing. A commit to a branch
  waits for nothing.
- **Merged branches are cleaned up after the issue is closed.** Once an issue is closed, the
  branches merged for it are deleted, on GitHub and in the local clones, here and in each port.
  The merge commit keeps a branch's history on `main`.
- **Publishing to a registry is the owner's own act**: a Central deployment published, an npm
  stage approved. No agent takes it.
- **A worker does not inherit a port's context from here.** A session in this directory loads this
  file, not the port's. A worker given a port's work is told, first, to read that port's
  `CLAUDE.md` in full, and is held to it. The `/port-work` skill is the brief.
- **A difference is deliberate only when it is written down**: an entry of `docs/differences.md`,
  and, where it changes an answer, a rule in the suite naming the entry. Both in one change.
- **What a port publishes is permanent.** Read `docs/releasing.md` before any step of a release.

## Issues

- Issues live here only. Issues are switched off on every port's repository; a report about any
  port, or about the project, is filed at https://github.com/ltr8-io/ltr8-number/issues.
- An issue is labelled with the ports it affects, and links the pull request that fixes it in
  each. The labels, each with its description on GitHub:

  | Label              | Description                                            |
  | ------------------ | ------------------------------------------------------ |
  | `port: java`       | Affects the Java port                                  |
  | `port: typescript` | Affects the TypeScript port                            |
  | `port: rust`       | Affects the Rust port                                  |
  | `port: go`         | Affects the Go port                                    |
  | `port: python`     | Affects the Python port                                |
  | `all ports`        | Affects every port                                     |
  | `conformance`      | The conformance suite or a disagreement between ports  |
  | `hub`              | The hub itself: its documents, its process             |
  | `new port`         | A port to another language                             |

- `all ports` stands in place of the per-port labels. It means every port in the README's table
  when the fix is released, a port added meanwhile included.
- A milestone is a minor or major version, titled `MAJOR.MINOR.0`. An issue that a patch of one
  port fixes is labelled with that port and sits in no milestone; it closes when that port
  releases the patch. A milestone made before the rule, such as `1.0.1`, keeps its name.
- An issue of code that names ports is closed when its fix is released in every port it names,
  not when a pull request merges: a consumer has the fix only once it is published. A port's
  commits and pull request name the issue as `Refs ltr8-io/ltr8-number#N`, never with a closing
  keyword (`Closes`, `Fixes`), which would close it at the merge.
- An issue of documentation or configuration is closed as soon as its change is done: on `main`
  in every repository it names, whatever its labels. A README, another document, a setting of a
  repository or of its CI waits for no release.
- An issue that names no port (`hub`, `conformance`) is closed when the change that settles it is
  on `main` here. A `new port` issue is closed when the port has released the project version.
- The outstanding work is the open issues and nothing else: no repository keeps a backlog file.

## A change, from issue to release

1. The issue here: the defect or the goal, with its reduction, labelled with the ports it affects,
   in the milestone of the project version that will ship it. A difference between ports quotes
   the standard that settles it.
2. Where the defect is one of an answer, the case that shows it, added to the suite and to each
   port's own tests.
3. A pull request in each port affected, each made on a branch by a worker (`/port-work`), by
   that port's own `CLAUDE.md`. Each names the issue, and the issue links each.
4. Each pull request of code is assessed by an agent that did not write it (`/port-work`, The
   assessment). A finding goes back to the writer.
5. The manager merges each pull request whose assessment is clean and whose CI is green for its
   head commit, as a merge commit. The suite is run again on the merged `main` branches.
6. The release of a minor or major version in every port, each by that port's own Releasing section,
   on the owner's word for that version. A port with nothing to change releases it too. A patch is
   released in its port alone. `docs/releasing.md` is the rule.
7. `README.md`'s table names the version each port has released, and this repository is tagged
   `vMAJOR.MINOR.0`, for a minor or major version.
8. Each issue the release settles is closed, and the branches merged for it are deleted. An issue
   of documentation or configuration does not come this far: it is closed at step 5, when its
   last pull request is merged, and its branches are deleted then.

A change here goes the same way: a branch, a pull request, an assessment where it holds code, and
the manager's merge. A commit that settles an issue naming no port ends `Closes #N`; one for an
issue that names ports ends `Refs #N`.

## Versions

- The ports agree on `MAJOR.MINOR`, and the patch is each port's own, by the owner's ruling of
  2026-12-16. Every port at `1.0.x` has the same surface and gives the answers of the conformance
  suite at `1.0`, but for the differences `docs/differences.md` lists, and a conformance run passed
  between the commits released. The project version is that `MAJOR.MINOR`.
- A minor version, or a major one, changes what a caller sees: a feature, a member of a closed set,
  a new kind of refusal, or an answer the suite asks for. It is released in every port together, and
  a port with nothing to change still releases the number.
- A patch is one port's: a fix to a defect against the suite, to the cost or to the build, or
  packaging its language alone needs that breaks no dependent, such as a Cargo feature that is on by
  default. It changes nothing of the surface and no answer the suite asks for. It is released in
  that port alone and moves no other port's number.
- A Go port is tagged with a minor or major version only when every port is ready, and with a patch
  when it is ready itself.
- The conformance suite at `MAJOR.MINOR` is this repository at the tag `vMAJOR.MINOR.0`. The hub's
  patch stays 0, and a patch moves no hub tag.
- A prerelease is a port's own and carries no claim of alignment. Its spelling differs by
  ecosystem: `-SNAPSHOT` in Maven, `1.0.0-rc.0` on npm.
- A new port joins at the current `MAJOR.MINOR`, with a patch of its own: normally 0, and higher
  where its registry already holds that number. It does so once it passes the suite.
- Where things stand is `README.md`'s table: the first project version, 1.0.0, is released in every
  port, and this repository is tagged `v1.0.0`.

## Contributions

Pull requests from third parties are not accepted, here or in any port: a change is made by the
project across every port at once, from an issue here. `CONTRIBUTING.md` says so to third parties,
and GitHub's setting that restricts pull-request creation to collaborators enforces it.

## Commands

```bash
gh issue list --milestone 1.0.0          # what the first project version waits on
gh pr list -R ltr8-io/ltr8-number-java   # a port's open pull requests
git branch -r --merged origin/main       # in a repository: branches a closed issue leaves to delete
```

The stated cases' commands are in `conformance/cases/README.md`, The tools.

## Working here

- **A change starts here and ends here.** The difference or the goal is an issue here; each
  port's change is that port's, by a worker; the suite is run on the branches before a merge, and
  again on the merged `main` branches.
- **What comes back from a worker is a claim.** Its result is verified by running it, and its
  code is read by an assessor who did not write it, before the manager merges.
- **A port's change that a consumer can see** is reported to the owner with the consumers known
  to import it.
- **`README.md`'s table is kept true**: a port's release changes it in the same change.

## Conventions

- Prose says what is so now: present tense, no dates, no "used to", no "no longer". A comment says
  why, never what. An edit deletes what it makes untrue.
- Markdown is wrapped at 100 characters, tables excepted.
- An adapter of the suite calls its port's public surface and nothing else.
- Nothing here names a person, a credential, or a machine's own paths beyond the sibling
  directories.
- Plain voice: short declarative sentences, no marketing, no emoji.
- No literal control character in any file, nor a BOM, NEL, LS or PS: an escape where one must be
  shown.
- Every repository carries the project's copyright line, `Copyright (c) 2026, Litterat Pty Ltd.`,
  in its `NOTICE` and in its README's Licence section, where the company's name links to
  https://litterat.io. Every README says the documentation is published at https://ltr8.io.
- Every repository carries the same `LICENSE`, the one every ltr8 project carries, committed
  `100644`.
- What is true is verified by running it before it is written down: a version from the registry
  or the build file, a link by following it, a figure from a run.
