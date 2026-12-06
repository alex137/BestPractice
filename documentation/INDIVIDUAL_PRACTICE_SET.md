# Your Individual Practice Set

*The question this document answers:* **a session said my individual
practice set did not load. Do I have one, and how do I make one?**

Your individual set is a private repository of your own, called
`precedent-individual`, under your GitHub account. It holds what is true
about *you* rather than about any project: your name and time zone, how
technical you want replies to be, things you always want or never want.
Every session in every project reads it, so you say each of these once.

You do not need one. Without it, sessions follow the universal rules and
whatever shared sets your projects declare, and nothing is broken.

## Have I Already Got One?

Look for `precedent-individual` among your repositories on GitHub. If it is
there, a session that did not load it just was not given it: ask the
session to attach it ("attach precedent-individual") and your rules apply
from the next turn. If it is not there, you have not made one yet.

## Making One

The easy way is to ask a session in any project that uses Precedent:

> Make me an individual practice set.

The session builds it with
[`tools/precedent_bootstrap_source.py`](https://github.com/alex137/BestPractice/blob/staging/tools/precedent_bootstrap_source.py)
(`--level individual --name precedent-individual`), creates the private
repository under your account (or tells you the one click to make it, where
it cannot), pushes it, and tells your sessions where it is. It will ask you the questions below as it goes.

To do it by hand: create an empty **private** repository named
`precedent-individual` on GitHub, then ask a session to fill it in from
[templates/practice-set-individual/](../templates/practice-set-individual/).
Keep it private: it is where your own details live.

## What to Put in It

### Who You Are: `identity.json`

Fill these in first. The template explains each one
([identity.json.template](../templates/practice-set-individual/identity.json.template)).

| Field | What to write | Why it matters |
|---|---|---|
| `name` | Your name as you want it on commits | Commits are made in your name |
| `email` | The address your commits should carry | Same |
| `timezone` | Where you are, as a place name: `America/New_York`, `Europe/Madrid` | Nothing else can tell a session your time zone. Without it, every "done around 3pm" is a guess |
| `pronouns` | `he/him`, `she/her`, `they/them` | Without it, sessions say "they" |
| `register` | One sentence on how technical replies should be | See below |
| `github` | Your GitHub username, no @ | Decides which repository-running practices you are shown |

**Register** is the field people find most useful. Write it in your own
words. Some examples:

- "Not technical: tell me what changed in my document, not what the tool
  did."
- "Somewhat technical: I read code, give me the real name for a thing and
  explain it once."
- "Technical: skip the explanations, show me the diff."

### Your First Practices

A practice is one short file under `practices/` saying what to do and why.
Good first ones are things you have caught yourself repeating to sessions.
A few people start with:

- **How to talk to you.** "Keep replies short; lead with the answer." Or
  "Write to me in Spanish."
- **What to confirm first.** "Ask before sending anything outside, even a
  draft."
- **How you like documents.** "Dates as 3 December 2026, never 12/03."
  "British spelling in anything I send to clients."
- **Names and words.** "My company is written ACME Ltd, never Acme." "Say
  'customers', not 'users'."
- **Things you never want.** "Never schedule anything before 9am my time."

You do not have to write the file yourself. Tell a session "add this to my
individual set: ..." and it writes the practice in the right format and
shows it to you first.

### Private Terms: `leak-blocklist.txt`

If there are names that must never appear in a public repository, such as
a client, a code name or a person, list them here, one per line. Precedent
refuses a push to a public repository that contains one. The file's own
header explains the format.

## What Not to Put in It

- **Rules for one project.** Those go in that project
  ([local practices](../templates/local-practices/)).
- **Rules for some of your projects but not others.** Those go in a shared
  set you declare where you want it
  ([SHARED_PRACTICE_SETS.md](SHARED_PRACTICE_SETS.md)).
- **Passwords, tokens or keys.** Not here or in any repository.

## Related

- [PER_MACHINE_SETUP.md](PER_MACHINE_SETUP.md): connecting the set to a
  machine or a cloud environment.
- [SHARED_PRACTICE_SETS.md](SHARED_PRACTICE_SETS.md): the four kinds of rule
  and where each lives.
