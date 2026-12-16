# Contributing to ltr8-number

Thank you for wanting to help. ltr8-number is one library in several languages, and its value is
that every port answers alike. The way to contribute is to file an issue here, at
[ltr8-io/ltr8-number/issues](https://github.com/ltr8-io/ltr8-number/issues). This page says what
to file, what a report should hold, and what happens to it.

## What to file

- **A wrong answer.** A text and a question on which a port is wrong: it admits a text the
  standard refuses or refuses one the standard admits, or gives an answer that is not the
  standard's.
- **A disagreement.** A text and a question on which two ports answer differently. You need not
  know which port is wrong. [`docs/differences.md`](docs/differences.md) lists the differences
  that are deliberate.
- **Wrong documentation.** A place where a README, a doc comment or a document here says something
  the library does not do.
- **A proposal.** Something the project should do that it does not.

Every report goes here, whichever port it concerns. The ports' own repositories take no issues.

## What a report should hold

For a wrong answer or a disagreement, the issue form asks for each of these:

- **The text**, exactly, as passed to the port. Write a character that is hard to see, or that a
  web page would alter, as its code point: U+00A0, U+202E.
- **The question**: the method or function, and its other arguments.
- **What should happen**, and where the standard says so, if you can point to it.
- **What each port you tried did**: its answer, or the error it threw.
- **The versions**: of each port, and of the runtime it ran on.

A smaller case is better than a larger one: the shortest text that still shows it.

## What happens to it

Your report becomes an issue labelled with the ports it affects. Two ports that differ are settled
by reading the standard, and the reading is quoted in the issue. The fix is made in every port it
affects and ships in the next release of those ports: a patch in one port alone where it changes no
answer the suite asks for, and a minor version, released in every port together, where it does.
Where the report is of a wrong answer or a disagreement, the conformance suite gains the case.

## Pull requests

Pull requests are not accepted from outside the project, in this repository or in any port's, and
one opened will be closed without review.

The reason is that the ports must answer alike. A change is made by the project across every port
at once, from an issue here, and released in every port. A pull request to one port
cannot do that: it changes one language and leaves the others behind. An issue lets the
project make the same change everywhere. GitHub's setting that lets only collaborators open pull
requests enforces this rule.

## Licence

ltr8-number is under the Apache License 2.0; see [LICENSE](LICENSE).
