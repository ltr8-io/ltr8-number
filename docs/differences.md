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
- **What a value built of the host's integers holds is its host's, where no limit is set.** An
  `integer`, a `decimal`'s unscaled value and the integer a port builds of a `number` are the host's
  own type, `BigInteger` or `bigint`, and each host stops at a size of its own. Where a caller takes
  the length limit away, or sets it past what the host builds, a value too long for it is `RANGE`.
  So `1e400000` read to an `integer`, and 400,000 digits read to a `decimal`, are read on V8 and
  refused on JavaScriptCore. Both ports hold a `number`'s digits as written and build nothing, so a
  `number` of any length is read. No default read meets the difference. The rule is in
  [`conformance/cases/README.md`](../conformance/cases/README.md), Allowed differences, and the
  suite states no case whose answer turns on it.

  | Host | Its largest integer, in bits | In decimal digits | Measured on |
  |---|---:|---:|---|
  | Java's `BigInteger` | 2,147,483,647 | 646,456,993 | JDK 21.0.12 and 25.0.2 |
  | V8's `BigInt`: Node, Chrome, Edge | 1,073,741,824 | 323,228,497 | Node 24.3.0 |
  | JavaScriptCore's `BigInt`: Safari | 1,048,576 | 315,653 | macOS 26.5.1 |
  | SpiderMonkey's `BigInt`: Firefox | not measured | not measured | |

  A host may stop sooner, on the way to a value it could hold. `RANGE` is where it stops, and not
  only past its largest.

  | Host | Builds | Stops at |
  |---|---|---|
  | `BigInteger.TEN.pow`, JDK 21.0.12 | 10^536,870,919, in six minutes | 10^536,870,920, at once |
  | `BigInteger.TEN.pow`, JDK 25.0.2 | 10^646,456,992, in eight minutes | 10^646,456,993, after seven |
  | V8's `10n ** k` | 10^323,228,480 | 10^323,228,490 |
  | V8's `BigInt` of a text | 318,750,000 digits | 319,375,000 digits |
  | JavaScriptCore's `10n ** k` | 10^315,652 | 10^315,653 |
  | JavaScriptCore's `BigInt` of a text | 313,592 digits | 313,593 digits |

  The Java port runs on JDK 21 and later, so its answer turns on the JDK too: `1e600000000` is
  `RANGE` on 21.

  Neither port judges this before it builds the value, as the contract asks, and each answers once
  its host has stopped. The Java port answers `RANGE` for `1e700000000` at once on JDK 21, and after
  minutes on JDK 25. It lets the `ArithmeticException` of `BigInteger` through where the text's own
  digits are too many, to an `integer`, a `decimal`, a `binary64` or a `binary32`. The TypeScript
  port names the bound that a `decimal` past its host breaks, where the contract has `RANGE`, and on
  JavaScriptCore answers `RANGE` for a based `integer` past its host that breaks a bound, where the
  contract names the bound.

## Ones that change no answer

None.

## Capability declarations

A port declares each capability of the suite it cannot ask, and its reader skips the cases it
marks: [`conformance/cases/README.md`](../conformance/cases/README.md) lists them.

| Port | Declares it lacks |
|---|---|
| Java | none |
| TypeScript | none |
