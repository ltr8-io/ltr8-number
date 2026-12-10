---
name: port-work
description:
  Give work on one port of ltr8-number to a worker agent, have it assessed, and merge it - the brief
  that makes the worker read the port's own CLAUDE.md, the scope, what it reports, the assessor
  who did not write the code and sees the project and the pull request alone, and what the
  manager checks before merging. Use whenever a change is needed in a port's repository (a fix,
  a feature, a rename), when the same change is needed in several ports at once, and when a pull
  request of code is waiting to be assessed or merged.
---

# Give a port's work to a worker, and merge it

The manager writes no port's code. A worker does, in the port's directory, under the port's rules.
An assessor who did not write it reads it. The manager merges.

A worker started from here knows only what its brief says. It has not read the port's `CLAUDE.md`,
and this repository's is not the port's: the port's conventions, its invariants, its build and
its checks are in the port, and the brief sends the worker there before anything else.

## 1. Before the brief

- **One worker a port at a time.** Two in one working tree overwrite each other. Several ports at
  once is one worker each, started together.
- **The port's tree is clean and on `main`, up to date**, or the brief says what is there and why.
- **The why is written down**: an issue here, labelled with the ports it affects and in its
  milestone. A port's repository takes no issues.

## 2. The brief

Write it for a capable engineer who has never seen this project. In this order:

1. **Where.** The port's directory, absolute. "Work only in this directory."
2. **Read first.** "Before anything else, read `CLAUDE.md` in this directory, in full. It is the
   rules for this repository and it overrides your defaults." For a design question, the README
   too.
3. **The goal and why.** The issue, as `ltr8-io/ltr8-number#N`, the reduction, each port's answer,
   and the standard's words that settle it. What done looks like, as a behaviour and a test.
4. **What is known and ruled out.** What was tried, what another port does and where, what must
   not change. Point at files; do not paste them.
5. **The scope.** What is in, and what is not: other findings are reported, not fixed.
6. **The checks.** The port's own, from its `CLAUDE.md`, Before a pull request, every one, with
   the fix's test shown to fail without the fix.
7. **The end.** "Work on a branch off `main`. Commit, push, and open a pull request against
   `main`. The commit and the pull request name the issue as `Refs ltr8-io/ltr8-number#N`, never
   with a closing keyword. Open no issue in the port. Stop at the open pull request with CI green
   for its head commit, matched by SHA."

   And always: "Never merge, tag, publish or release, and never change another repository or a
   repository's settings."
8. **The report.** The pull request's link; what changed, file by file; each check and its
   result, with the count of tests and the runtime they ran on; what was not done or not
   verified; anything found outside the scope.

A change of documentation alone, the Markdown files of a port, is given the same way and needs no
assessment: go to section 4.

## 3. The assessment

A pull request of code is assessed by an agent that did not write it. What makes the assessment
worth having is that it is the assessor's own reading: an assessor told what the change is meant
to do, and that it does it, returns that confirmed.

- **A fresh agent, never a fork of this session and never the worker.** A fork carries the
  manager's context, and the worker its own.
- **Its brief holds the project and the pull request, and nothing else.** The port's directory,
  the pull request's number, and that the hub is the sibling directory. Not the worker's report,
  not the brief the worker was given, not what the manager expects to find.
- **What it is asked:**

  > Assess pull request #N of the repository in `<the port's directory>`. Read `CLAUDE.md` there
  > in full first. The project's hub is the sibling directory `ltr8-number`; the pull request
  > names the issue it answers, which is there (`gh issue view <n> -R ltr8-io/ltr8-number`). Read
  > the issue, the diff (`gh pr diff N`) and the code around it. Check the change out and run the
  > checks `CLAUDE.md` lists under Before a pull request. Judge whether the change does what the
  > issue asks, as the standard that defines the form says it should, and whether it keeps the
  > invariants `CLAUDE.md` names. Change nothing, commit nothing, and do not merge.
  >
  > Write the assessment as a comment on the pull request (`gh pr comment N --body-file`). Give
  > each finding its file and line, what goes wrong, and the input that shows it. Say what you
  > ran and what you could not verify. End with one line: `Assessment: clean` or
  > `Assessment: not clean`.

- **It is written on the pull request**, as a comment: the writer and the assessor act through
  one GitHub account, which cannot review its own pull request.
- **A finding goes back to the writer**: the worker, or a new one, with the finding as its goal.
  The assessment after its change is a new one, by an agent that has seen neither.
- **The manager does not edit an assessment**, and does not settle a finding by deciding it is
  wrong. An assessor's finding the manager disputes goes to the owner.

## 4. Before the merge

The manager merges when the assessment is clean. Before it does:

- **CI is green for the head commit**, matched by SHA, since `gh pr checks --watch` can return the
  previous commit's finished run:

  ```
  SHA=$(gh pr view <n> -R <repository> --json headRefOid --jq .headRefOid)
  gh run list -R <repository> --commit "$SHA" --json databaseId,status,conclusion
  ```

- **The assessment is of that head commit.** A commit pushed after it is not assessed.
- **The suite passes** on the branch, where the change touches an answer the ports share
  (`/conformance`).
- **What is here is kept true**: `docs/surface.md` for a name, `docs/differences.md` and its rule
  for a difference, `README.md`'s table, and the issue, which links each port's pull request.

Then `gh pr merge <n> --merge`, in the port: a merge commit, which keeps the branch visible in
history. Then the suite on the merged `main` branches. An issue of code stays open: it closes
when its fix is released in every port it names. An issue of documentation or configuration is
closed now, if this merge is the last it waits on.

The branch stays until the issue is closed. Once it is, the branches merged for it are deleted, on
GitHub and in the local clone, in every repository that has one:

```
git branch -r --merged origin/main        # after a fetch: what is merged, main apart
git push origin --delete <branch>
git branch -d <branch>
```

A branch that is not merged is not touched.

## 5. What waits for the owner

A release: its tag and its publishing (`docs/releasing.md`). Nothing else. Tell the owner what
was merged, what was verified and on which runtimes, what a consumer will see, and what a
release now holds.
