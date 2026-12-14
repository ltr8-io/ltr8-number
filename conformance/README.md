# Conformance

The same questions asked of every port, and the answers held to each other and to the standards
the library cites. It is what "the ports agree" means.

Half of it is written: the stated cases. [`cases/`](cases/) holds texts and their answers in
JSON, with the contract a port's reader is written to in [`cases/README.md`](cases/README.md);
[`tools/`](tools/) writes and checks them; and `disputed/`, when a case is disputed, holds the cases
on which a port and the suite differ, until the owner rules. The comparison of ports, with its
entry point, its adapters and its run in CI, is not written. Until it is, each port is held to the
stated cases by a test of its own, its reader, in that port's CI. This page says what the whole is
held to.

## What it is held to

- **One entry point**, run from this directory against the ports as they stand in their sibling
  directories, or where an environment variable names another place.
- **Three endings.** `0` where the ports differ only as
  [`docs/differences.md`](../docs/differences.md) says, `1` where they differ otherwise, and `2`
  where no comparison could be made: a port that does not build, an adapter that failed. An
  ending of `2` is never reported as agreement.
- **An adapter a port**, in the port's language, that calls the port's public surface and nothing
  else. Its contract is written here: how it is invoked, what it reads and what it writes. A new
  port's adapter is written from that contract alone.
- **Cases with stated answers**, taken from the standards where they give them, their examples
  among them. A comparison of ports alone cannot find a mistake every port shares.
- **Every answer can be stated.** Each case is a text, the setting of the grammar it is read
  under, a question, and the answer, or the reason and the index of the refusal. A refusal's
  message is each port's own and is not compared.
- **A deliberate difference is a rule that names its entry** of `docs/differences.md`, allows that
  difference and nothing wider, and is added with the entry in one change.
- **It runs in CI here**, against each port's `main`, on the oldest runtime each port admits and
  on the newest released line.
- **A check of the suite itself**: a difference planted in a port's answers is shown to be
  reported.

## A difference

Two ports that differ are not settled here: the suite says where, and the standard says who.
[`.claude/skills/conformance`](../.claude/skills/conformance/SKILL.md) is what to do with one.

## What it does not show

A behaviour outside its cases. See the issues labelled `conformance`.
