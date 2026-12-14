---
name: conformance
description:
  Hold the ports of ltr8-number to each other and to the standards the library cites, and deal
  with what the suite finds - run it, read it, reduce a difference, settle it by the standard
  that defines the form, and get it fixed in the port that is wrong or listed as deliberate. Use
  when asked whether the ports agree or are aligned, before a merge that touches an answer the
  ports share, before a port's release, when a port is added, or when a port's behaviour is in
  doubt.
---

# Hold the ports to each other

`conformance/README.md` says what the suite is held to. Its stated cases are written, in
`conformance/cases/`, and each port's own test, its reader, asks them at the commit the port pins.
The comparison of ports is not written: sections 1 and 5 are for when it is. Until then a run is
each port's reader, and a report says which commit of the hub each port pinned.

## 1. Run it

The suite runs each port **as it stands in its working tree**, so say which commit each was at
and whether its tree was clean. `0`: the ports differ only as `docs/differences.md` says. `1`:
they differ otherwise. `2`: no comparison was made, which is never reported as agreement.

Report the runtimes, the count of deliberate differences under each rule, and every other
difference.

## 2. A difference

1. **Reduce it.** Find the shortest value that still differs. Ask each port directly, outside its
   adapter, to rule the adapter out.
2. **Read the standard** that defines the form: the section, the definition, the example. Quote
   it. Fetch the text; do not answer from memory, and do not answer from what a port's comments
   say the standard says.
3. **Decide which port is wrong**, or that both are. Not by which is older, published, or agreed
   with by a third.
4. **Record it**: an issue here, with the reduction, each answer and the quotation, labelled
   `conformance` and with each port that is wrong.
5. **Get it fixed** in each port that is wrong: the work given to a worker with `/port-work`, and
   a pull request there that names this issue. The fix's test is the reduction, shown to fail
   without the fix.
6. **Run the suite again** on the branches before the merge, and on `main` after it.

## 3. A difference that is right

Where the difference is a language's idiom, or a platform's own answer, it is deliberate only
once written down, in one change:

- an entry of `docs/differences.md`: what differs, why, whether it changes an answer;
- where it changes an answer, a rule in the suite naming the entry, allowing that difference and
  nothing wider. Show that it is no wider: the run's count under the rule is the count the entry
  gives.

A rule is never added to make a run pass.

## 4. A case

A defect the suite missed, found some other way, becomes a case with its stated answer. The suite
then holds every port to it.

## 5. A new adapter

`conformance/README.md` gives the contract. It is done when the suite passes against the other
ports, and a planted difference in its output is reported.
