# What the Arrangement Needs From the Agent Product

Read at setup, on a product other than the one the arrangement has run on.
Everything the arrangement keeps is in files: the handover file, "Open for
the Person", the decision lists, the worker rules, the open check and the
status tool, all plain Markdown and Python. What it borrows from the
product is eight capabilities, and each has a fallback the person or the
session carries out by hand. Setup says in one line which of the eight the
session has.

## The Eight, and What Is Done by Hand Without Each

| The product lets a session | The arrangement uses it to | By hand, without it | Kept | Lost |
|---|---|---|---|---|
| Start a session from inside a session | start the coordinator, each worker, each reader and every successor | The person opens each new session and pastes in the opening prompt the thread or the coordinator wrote out for them | Every prompt, the worker rules, one job to a session | Work that goes on while the person is away; each job waits for them to open its session |
| Send a message to another session | carry the person's words to the coordinator, tasks to workers, and the 150-word reports back | The person pastes each message and each report across, whole, clock line and question line included | The report's shape, the question line, "Open for the Person" | The quiet between the three moments: the person reads everything they carry |
| Read another session's context size from outside | call the hand-over at the size mark | The thread asks the person for the figure from the product's own screen, and writes "unknown" when they cannot give one | The handover file, and a hand-over whenever the person says so | Hand-over at a size mark; an unread size is never a pass, so the thread says each time that it could not judge |
| Read a session's spend | show the day's total and stop a job at its ceiling | The thread asks the person for each figure, and writes "unknown" and which part is missing | The hour ceiling on every task, and the rule that no figure is guessed | Spend ceilings, and the day's total wherever a part is unknown |
| List a repository's sessions | gather the threads already open, at setup | The person names the threads they have open, or pastes each one's last message | The check of the repository itself for work a thread says it made; the open check, which reads branches | Adoption of threads nobody named |
| Archive a session | close a finished worker and a replaced coordinator or thread | The person archives or closes each one on the list the thread gives them | The list, with the reason each is finished | Nothing but the person's time; an old session left open can still be written to by mistake |
| Publish a private page at a stable address | keep the one page of what needs the person | `coordination_status.py --page` writes the page to one fixed path in the repository and it lands with the handover file; the reply links that file | The same page, built from the same file | An address that works outside the repository; the page is as private as the repository and no more, and each refresh is a commit |
| Run a check at the end of each reply | refuse a landing relayed without the two size lines and the spend line, and a full thread that does not hand over | The session reads the reply rules with `python3 tools/precedent_gate.py reply` and runs the status tool, as a step before each reply | The lines themselves, printed by the tool | The refusal: a missed step is caught by a reader of the handover file, later, or not at all |

**A product with none of the eight still runs the arrangement,** as a set
of files and a person who carries messages. What that buys is the record
and the single list of what waits on them. It no longer buys their time
back, and on a small project it is not worth turning on.

## What Is Known of Other Products

**What is known and what is not, as of 2026-12-01.** The arrangement has
been run on one product, Claude Code in its cloud sessions, and on no
other. Nothing below was tried: it is what each product's public pages
said when read on 2026-12-01, for the three other products
[templates/harness/](https://github.com/alex137/BestPractice/blob/staging/templates/harness/README.md)
has adapters for. "Not confirmed" means the pages read did not say; it does
not mean the product lacks it. A cell that names a command says the command
is documented, and not that a session may run it for itself.

| Capability | Codex | Gemini CLI | Grok Build |
|---|---|---|---|
| Start a session from inside a session | `codex cloud` starts cloud chats from a terminal, and `/subagents` exists; that a session may start a full session of its own is not confirmed | `/agents` manages subagents; a separate session is not confirmed | subagents exist (a `--no-subagents` flag, `SubagentStart` and `SubagentStop` events); a separate session is not confirmed |
| Send a message to another session | `codex queue`: "Queue a text message for an existing session by UUID or exact name" | not confirmed | not confirmed |
| Read another session's context size from outside | `/status` shows it inside the session; from outside, not confirmed | `/stats model` shows token counts inside, and a saved session keeps its token statistics; reading another session's, not confirmed | not confirmed |
| Read a session's spend | `/usage` shows the account's token usage; a session's spend in money, not confirmed | not confirmed | not confirmed |
| List a repository's sessions | `codex cloud list` and a session list to resume from; by repository, not confirmed | `--list-sessions`, for the current project | `grok sessions list`; by repository, not confirmed |
| Archive a session | `codex archive` | delete only (`--delete-session`); no archive on the pages read | delete only (`grok sessions delete`); no archive on the page read |
| Publish a private page at a stable address | not confirmed; `/export` writes a file | not confirmed; `/chat share` writes a file | not confirmed; `grok export` writes a file |
| Run a check at the end of each reply | a `Stop` hook that can hold the turn ([PARALLELS.md](https://github.com/alex137/BestPractice/blob/staging/templates/harness/PARALLELS.md), read 2026-09-28); the reply check itself is not ported | `AfterAgent` fires once a turn, is handed the final text and can reject it; the reply check itself is not ported | a `Stop` event fires when a turn ends; that it can hold the turn is not confirmed |

The pages, each read 2026-12-01, with the archive's nearest copy where it
had one (each older than the reading, so the live page is what was read):

- Codex: the [command reference](https://learn.chatgpt.com/docs/developer-commands?surface=cli) ([archived 2026-11-30](https://web.archive.org/web/20261130055128/https://learn.chatgpt.com/docs/developer-commands?surface=cli)).
- Gemini CLI: its [command reference](https://geminicli.com/docs/reference/commands) ([archived 2026-10-28](https://web.archive.org/web/20261028111143/https://geminicli.com/docs/reference/commands/)),
  [session management](https://geminicli.com/docs/cli/session-management) ([archived 2026-11-02](https://web.archive.org/web/20261102101751/https://geminicli.com/docs/cli/session-management/))
  and [hooks reference](https://geminicli.com/docs/hooks/reference.md) (read again 2026-12-02; archive: pending).
- Grok Build: its [command reference](https://docs.grok.com/build/cli/reference.md) (read again 2026-12-02; archive: pending)
  and [hooks page](https://docs.grok.com/build/features/hooks.md) (read again 2026-12-02; archive: pending).

The three marked pending have no archived copy; each was read again at
its own address on 2026-12-02. The Gemini
CLI command reference carried a notice that day that the product "was
replaced by Antigravity CLI on June 18th, 2026" for its unpaid tier and
Google One users. The successor's pages were not read, so every Gemini CLI
cell describes the older product. These products change often
([volatile-rules-carry-dates](https://github.com/alex137/BestPractice/blob/staging/practices/volatile-rules-carry-dates.md)): a session
setting up on one of them reads its pages again and trusts the product in
front of it over this table.
