# Releasing

A release is of a port's version, to its language's registry, by the steps in that port's
`CLAUDE.md`. A minor or major version is released in every port; a patch in one. What is common is
here.

## The project version

- **The ports agree on `MAJOR.MINOR`, and the patch is each port's own.** Every port at `1.0.x` has
  the same surface and gives the answers of the suite at `1.0`, but for the differences
  [`differences.md`](differences.md) lists, and a conformance run that passed between the commits
  released. The project version is that `MAJOR.MINOR`.
- **A minor or major version is released in every port together.** It changes what a caller sees: a
  feature, a member of a closed set, or an answer the suite asks for. A port with nothing to change
  still releases the number.
- **A patch is one port's.** It is a fix to a defect against the suite, to the cost or to the
  build, or packaging its language alone needs that breaks no dependent, such as a Cargo feature
  that is on by default. It changes nothing of the surface and no answer the suite asks for. It is
  released in that port alone and moves no other port's number.
- **The conformance suite at `MAJOR.MINOR` is this repository at the tag `vMAJOR.MINOR.0`**, with
  the list of differences as it stands there. The hub's patch stays 0, and a patch moves no hub tag.
- **A prerelease is a port's own** and claims no alignment with the others. Its spelling is its
  ecosystem's: `-SNAPSHOT` in Maven, `1.0.0-rc.0` on npm.
- **A new port joins at the current `MAJOR.MINOR`, with a patch of its own: normally 0, and higher
  where its registry already holds that number.** It does so once it passes the suite.

## The rules every port keeps

- **A release waits for the owner's word**, for that version of that port, and the word for one
  port is not the word for the next. It is the one thing in the project that does.
- **A published version is permanent**, in every registry, and so is a Go module's tag.
- **Only the owner publishes.** What an agent does ends at a version held by the registry and
  shown to nobody: a validated deployment on Maven Central, a staged version on npm.
- **Where nothing holds a version, the owner's approval comes before it is sent.** crates.io and
  PyPI make a version public at once, and the Python's workflow waits for that approval at an
  environment that the owner makes before the first tag. A Go module has no registry: its tag
  `vX.Y.Z` is the release, pushing it is the owner's own act. A minor or major version is tagged
  only when every port is ready to release it, and a patch when that port is ready itself.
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
2. This repository is tagged `vMAJOR.MINOR.0` for a minor or major version, on the owner's word. A
   patch moves no tag here.
3. Each issue of the milestone is closed, and the milestone with them. Those are the issues of
   code: an issue of documentation or configuration was closed when its change was on `main`.
4. The branches merged for those issues are deleted, on GitHub and in the local clones, here and
   in each port.
