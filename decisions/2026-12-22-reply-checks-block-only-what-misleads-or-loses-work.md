---
date:        2026-12-22
question: |
  Which end-of-reply checks should refuse a reply, and which should only
  leave a note for the next one?
decision: |
  A check refuses only what misleads the reader or loses work. Matters of
  form become notes, shown to the session at the start of its next turn. A
  repository may keep the old refusals with "reply_form": "refuse".
alternatives: ["Leave every check refusing", "Remove the checks of form altogether", "Make matters of form refuse once per session"]
decided_by:  Alex, relayed by another project's thread ("Yes" to that thread's offer of five BestPractice fixes); the sorting below is this change's
strength:    assented
---

# Reply checks refuse only what misleads or loses work

In one shift, 8 of 10 refusals changed no fact in the reply, by that
session's own count. Each refusal puts a second message in front of a person
who has already read the first.

## The Refusing Checks, Sorted

Each is an entry in [reply_check.json](../reply_check.json).

| Check | Now | Reason |
|---|---|---|
| "You can archive this session" over work found only in the container | refuses | archiving loses the work |
| "You can archive this session" with plan steps left | refuses | a false claim that the work is done |
| Two statements that cannot both be true | refuses | one of them misleads |
| Unlanded work not named, or named after a tier | refuses | it was read as landed once, and four changes missed a move |
| An ask that does not say what each answer does | refuses | the question goes unanswered |
| The same, in a conversation thread | refuses | the question goes unanswered |
| A question left in the prose above the closing section | refuses | the question goes unseen |
| Work left undone with no reason given | refuses | the work is dropped with nobody told why |
| A pasted prompt that orders a landing without the person's word | refuses | it claims an approval nobody gave |
| No closing heading | note | the reader has the content already |
| First bullet's opening words | note | wording; the unlanded check above guards the fact |
| Closing section repeats the last one | note | it is already on screen |
| More than one line while a background job runs | note | noise, and it misfired on jobs long ended |
| Practice ideas before the close | note | timing of a suggestion |
| Something pointed at but not shown or linked | note | the reader can ask, and an ask is held by the check above |
| A finished plan that does not ask to be acted on | note | an offer, not a fact |
| "Don't archive" with no line saying what holds it | note | the safe direction: nothing is lost by keeping a session |
| A fenced block with no "Paste into" | note | a missing label |
| The What's New link not on the first line | note | order |
| A prompt block without its From and For lines | note | a missing label |
| A coordinator's landing without the spend line | note | a missing figure, not a wrong one |
| A conversation thread's section order | note | order |
| "What's blocking" used for work that is only running | note | the wrong label on a true statement |

The engine also refuses "You can archive this session" over a branch not
landed, and a fast move into `main` whose full check never ran, where a
practice set declares them. Both guard work and are unchanged. So are the
uncommitted-work hook and the check that asks, once, whether a merged
session learned a rule.

## Three Things That Had to Change With It

- **A reply with no closing section must still name unlanded work.** The
  heading's refusal used to force the line that names it. Now a reply that
  leaves it unsaid is refused for that, and one plain sentence is enough.
- **A note never hides a refusal.** The one-line-only finding used to
  replace every other. As a note it stands beside them, so a false archive
  line in such a reply is still refused.
- **A background job stops counting as running after two hours,** the
  longest the harness lets one run. A lost end notice had kept jobs
  "running" all day.

## A Project Measuring the Present Checks

A project running the stop-check pilot takes this change after its pilot
ends. The pilot's switch and its log are untouched here. If such a project
updates before then, it first adds `"reply_form": "refuse"` to its
`precedent.json`, which keeps every refusal in the table's "note" rows and
leaves the two-hour limit off, and removes that line when the pilot is over.

A practice set that declares requirements of its own decides for itself: an
entry refuses until the set adds `"advisory": "form"` to it.
