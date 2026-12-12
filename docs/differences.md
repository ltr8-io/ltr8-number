# Where the ports differ on purpose

A difference between two ports is a defect in one of them unless it is listed here. An entry says
what differs, why, and whether it changes an answer: one that does has a rule in the conformance
suite, named in the entry, so that the suite expects it and nothing else.

Two are listed, and each changes an answer.

## Ones that change an answer

- **The TypeScript port rounds a binary32 twice.** It reads a text to the nearest binary64 and
  rounds that to the nearest binary32, where the library rounds once from the exact value: a text
  such as `0x1.000001000000001p0`, just above the point halfway between two binary32 values, is
  first rounded to that point and then to the even one. JavaScript's `Math.fround` is its only
  conversion to a binary32. The difference holds until the port carries its own conversion. The
  rule is in [`conformance/cases/README.md`](../conformance/cases/README.md), Allowed differences.
- **What an integer holds where no limit is set is its host's.** The value is the host's own type,
  `BigInteger` or `bigint`, and each host stops at a size of its own. Where a caller takes the
  length limit away, or sets it past what the host holds, a value too long for the host is `RANGE`:
  `1e400000` is read on V8 and refused on JavaScriptCore. No default read meets it. The rule is in
  [`conformance/cases/README.md`](../conformance/cases/README.md), Allowed differences, and the
  suite states no case whose answer turns on it.

  | Host | Its largest integer, in bits | In decimal digits | Measured on |
  |---|---:|---:|---|
  | Java's `BigInteger` | 2,147,483,647 | 646,456,993 | OpenJDK 25.0.2 |
  | V8's `BigInt`: Node, Chrome, Edge | 1,073,741,824 | 323,228,497 | Node 24.3.0 |
  | JavaScriptCore's `BigInt`: Safari | 1,048,576 | 315,653 | macOS 26.5.1 |
  | SpiderMonkey's `BigInt`: Firefox | not measured | not measured | |

  A host may stop a little sooner on the way to its largest. V8 raises 10 to the power 323,228,480
  and not to 323,228,490, and reads a text of 318,750,000 decimal digits and not one of 319,375,000.
  JavaScriptCore reads no text of more than 313,592.

  Neither port judges this before it builds the integer, as the contract asks. Each answers `RANGE`
  once its host has stopped, which takes the Java port minutes for `1e700000000`, and the Java port
  lets the `ArithmeticException` of `BigInteger` through where it is the text's own digits that are
  too many.

## Ones that change no answer

None.

## Capability declarations

A port declares each capability of the suite it cannot ask, and its reader skips the cases it
marks: [`conformance/cases/README.md`](../conformance/cases/README.md) lists them.

| Port | Declares it lacks |
|---|---|
| Java | none |
| TypeScript | none |
