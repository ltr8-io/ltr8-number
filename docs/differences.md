# Where the ports differ on purpose

A difference between two ports is a defect in one of them unless it is listed here. An entry says
what differs, why, and whether it changes an answer: one that does has a rule in the conformance
suite, named in the entry, so that the suite expects it and nothing else.

One is listed, and it changes an answer.

## Ones that change an answer

- **The TypeScript port rounds a binary32 twice.** It reads a text to the nearest binary64 and
  rounds that to the nearest binary32, where the library rounds once from the exact value: a text
  such as `0x1.000001000000001p0`, just above the point halfway between two binary32 values, is
  first rounded to that point and then to the even one. JavaScript's `Math.fround` is its only
  conversion to a binary32. The difference holds until the port carries its own conversion. The
  rule is in [`conformance/cases/README.md`](../conformance/cases/README.md), Allowed differences.

## Ones that change no answer

None.

## Capability declarations

A port declares each capability of the suite it cannot ask, and its reader skips the cases it
marks: [`conformance/cases/README.md`](../conformance/cases/README.md) lists them.

| Port | Declares it lacks |
|---|---|
| Java | none |
| TypeScript | none |
