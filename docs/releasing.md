# Releasing

A release is of the project version, in every port: each port's to its language's registry, by the
steps in that port's `CLAUDE.md`. What is common is here.

## The project version

- **There is one project version, `X.Y.Z`.** The same version means the same answers in every
  port, but for the differences [`differences.md`](differences.md) lists, and a conformance run
  that passed between the commits released.
- **A release is cut across all ports together.** A port with nothing to change still releases
  that number, and a fix that touches one port alone still moves the project's version.
- **The conformance suite at project version `X.Y.Z` is this repository at the tag `vX.Y.Z`**,
  with the list of differences as it stands there.
- **A prerelease is a port's own** and claims no alignment with the others. Its spelling is its
  ecosystem's: `-SNAPSHOT` in Maven, `1.0.0-rc.0` on npm.
- **A new port joins at the current project version**, once it passes the suite.

## The rules every port keeps

- **A release waits for the owner's word**, for that version of that port, and the word for one
  port is not the word for the next. It is the one thing in the project that does.
- **A published version is permanent**, in every registry, and so is a Go module's tag.
- **Only the owner publishes.** What an agent does ends at a version held by the registry and
  shown to nobody: a validated deployment on Maven Central, a staged version on npm.
- **Where nothing holds a version, the owner's approval comes before it is sent.** crates.io and
  PyPI make a version public at once, and the Python's workflow waits for that approval at an
  environment that the owner makes before the first tag. A Go module has no registry: its tag
  `vX.Y.Z` is the release, pushing it is the owner's own act, and none is made until every port is
  ready to release that version.
- **No credential is stored in a repository**, and none is printed or exported into a shell.
- **A release is of a tagged commit on `main`**, `v<version>`, whose CI passed.

## Before the release

1. Every issue in the version's milestone has its fix merged in each port it names.
2. The suite passes between the commits to be released.
3. Every difference is an entry of [`differences.md`](differences.md).
4. [`surface.md`](surface.md) has the names the version fixes. Before a port's first version its
   names are free; after it, a rename is a major version.

## The release

Each port by its own Releasing section, on the owner's word for that version of that port:

| Port       | Registry      | Its steps                                     |
| ---------- | ------------- | --------------------------------------------- |
| Java       | Maven Central | `ltr8-number-java/CLAUDE.md`, Releasing       |
| TypeScript | npm           | `ltr8-number-typescript/CLAUDE.md`, Releasing |
| Rust       | crates.io     | not written yet                               |
| Go         | none: its tag | not written yet                               |
| Python     | PyPI          | `ltr8-number-python/CLAUDE.md`, Releasing     |

## After

1. `README.md`'s table names the version each port has released.
2. This repository is tagged `vX.Y.Z`, on the owner's word.
3. Each issue of the milestone is closed, and the milestone with them. Those are the issues of
   code: an issue of documentation or configuration was closed when its change was on `main`.
4. The branches merged for those issues are deleted, on GitHub and in the local clones, here and
   in each port.
