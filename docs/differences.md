# Where the ports differ on purpose

A difference between two ports is a defect in one of them unless it is listed here. An entry says
what differs, why, and whether it changes an answer: one that does has a rule in the conformance
suite, named in the entry, so that the suite expects it and nothing else.

Three are listed, and two change an answer.

## Ones that change an answer

- **The TypeScript port rounds a binary32 twice.** It reads a text to the nearest binary64 and
  rounds that to the nearest binary32, where the library rounds once from the exact value: a text
  such as `0x1.000001000000001p0`, just above the point halfway between two binary32 values, is
  first rounded to that point and then to the even one. JavaScript's `Math.fround` is its only
  conversion to a binary32. The difference holds until the port carries its own conversion. The
  rule is in [`conformance/cases/README.md`](../conformance/cases/README.md), Allowed differences.
- **The Go port reads a `max_length` of 0 as one not set**, and so makes a grammar of the default,
  128. The other ports refuse to make one, since no number has a length of 0. A Go program states
  its options in a struct, whose fields are 0 until they are set, and Go's own packages read a 0
  there as the default. The port cannot tell a 0 that was written from one that was not. A negative
  length is refused, as in every port. The rule is in the same section, over ten cases.

## Ones that change no answer

- **The Rust holds an exact fraction in lowest terms**, and the Java and the TypeScript hold it as
  written: `6/4` is 3 over 2 in the one, and 6 over 4 in the others. Each finds it equal to `3/2`,
  and each port's form keeps the text's own digits. No case asks for the value, whose rule is in
  [`conformance/cases/README.md`](../conformance/cases/README.md), Exact fractions and complex
  numbers.

## Capability declarations

A port declares each capability of the suite it cannot ask, and its reader skips the cases it
marks: [`conformance/cases/README.md`](../conformance/cases/README.md) lists them.

| Port | Declares it lacks |
|---|---|
| Java | none |
| TypeScript | none |
| Rust | `lone_surrogates`: its text is UTF-8, which holds none |
