#!/usr/bin/env python3
"""Contract: reads the handover file and git's list of remote branches, writes nothing; exits 1 naming each
branch with work not on the landing branch that the handover file's "Open for the Person" section does not
name, each recorded worker report whose question that section does not carry, each entry in the person's
decision list without quoted words and a date, and a "Current State" section longer than one paragraph or
than its declared word count; 2 when the file, the section or the branch list cannot be read; 0 only when
none of those is found. An instruction the conversation thread keeps for the person, under "Standing
Instructions With No Other Home Yet", is held to the same two things as the person's list: their quoted words
and a date. A file with no "For the Conversation Thread" section predates it; the check says so and does not
fail.

A coordinator runs it before a handover and before archiving a worker (practice: coordinator-setup), so that
"no unlanded branch and no worker's question goes unrecorded" does not rest on memory.

What it reads for questions is the "Worker Reports" table: one row a report, with the report's mark (R1, R2)
and its closing line, "Question for the person: ..." or "Question for the person: none". A row whose question
is not "none" needs its mark under "Open for the Person"; a row with no such line at all is refused, because
the report was recorded without one. What it still cannot see: a report the coordinator never recorded, a
question a worker asked outside that line, whether the copied question says what the worker asked, and
whether a row that has left the table left because the person answered. A handover file with no "Worker
Reports" section predates the table: the check says the questions were not checked and does not fail for it.

    python3 tools/coordination_open_check.py                      # COORDINATION.md, the landing branch
    python3 tools/coordination_open_check.py --file PATH --landing BRANCH --days 14
    python3 tools/coordination_open_check.py --count
    python3 tools/coordination_open_check.py --self-test

A branch counts when its tip is not an ancestor of the landing branch and its last commit is within --days
(default 14, a flag and not a rule: old branches predate the arrangement; --days 0 reads every branch).
A branch named in the "Workers Running Now" section is running, not stranded, and is not reported. Nor is a
branch that holds a record and no work: the engine's own data branches (tools/precedent_data_branches.py),
and the branch the handover file itself is kept on where that is not the landing branch, which the file
declares on its "Record branch" line or as the coordinator's "on branch". Such a branch is never landed
whole, so reporting it at every run taught the reader to skip the list.

The coordinator's seat is never empty with work running. The check refuses a file whose section 1 says
the coordinator's predecessor is retired while a row stands under "Workers Running Now" and the coordinator's
own line records no first message to the conversation thread: a worker that reports then reports to nobody,
and nobody reads its spend. A file whose coordinator line has no "first message" words predates this; the
check says the seat was not checked and does not fail.

A seat that never swept is refused too: once the coordinator now in the seat has sent its first message, a
"The last sweep" line older than its start, or one that records none after a change of seat, fails the run. A
file with no such line is named as not checked and does not fail.

A seat can also be empty from the start. The check refuses a file whose coordinator line gives a start time
and no first message once more minutes have passed than the Limits row "A new coordinator's first message is
due within" declares (10 where the row is missing): on 2026-12-01 a coordinator was refused its model three
minutes in and sat dead for two and a half hours, because a coordinator is quiet by design. The start time is
read in the person's zone (tools/precedent_time.py) unless it carries an offset. Limits with no "The model
each kind of session runs on" table, dated with when it was read against the models the account offers, are
named and do not fail.

The fixed sections come first and keep their headings; a repository may keep sections of its own after
them (who owns which files, its own published pages, spend by shift, lessons, earlier sessions), and
subsections inside a fixed one. The check reads the fixed sections by heading and passes over the rest.
The worker rules sit where the file's "The worker rules are at" line says, coordination/worker-rules.md
where it says nothing; a declared path with no file there is refused.

A rule of the person's that was only ever recorded as a paraphrase sits under "Standing, Paraphrased, to
Confirm", apart from their quoted rules and from the sessions' calls. An entry there needs no quote; one
without "confirm with" words is named and does not fail.

    python3 tools/coordination_open_check.py --count

--count prints how many entries each fixed section holds. The session that moves an existing arrangement
into this file counts the old one first, by hand, and sets this beside it; a difference is explained line
by line or the move is not done.

The "Current State" section is one paragraph, rewritten at each landing; history is the repository's. The
check counts its paragraphs and its words against the number the Limits table declares on its "Current state"
row (120 where the row is missing). A file with no such section predates it: the check says so and does not
fail. A working call with no "overrule with" words is named and does not fail either.

    python3 tools/coordination_open_check.py --waiting

--waiting is the read behind "What's waiting for me?" (practice: administrator-requests). It prints the lines
under "Open for the Person" of THIS repository's handover file as one table (item, since, link, the words
that answer it): every line of the section wherever it sits, an ask below "Ready to archive" or under a
subheading included, and only the archive entries left out. The bare check refuses such a misplaced ask, and
a line that waits on the person without "answer with" words in the same line, naming each. It reads this repository and no other, and takes no directory: nothing crosses from one
repository's list into another's. Exit 0; 2 when the file or the section could not be read.

    python3 tools/coordination_open_check.py --landed BRANCH [BRANCH ...]

--landed reads no handover file. For each branch a thread names it prints one verdict, read from the
repository and never from what the thread last said: landed (its tip is on the landing branch), landed as
copies (every change on it is already there under another commit), unlanded with the count, or not on the
remote. It opens with how long ago this checkout last fetched, because every verdict is as old as that. A
branch landed as one squashed commit reads as unlanded here; a merged pull request from it settles that.
Exit 0 once every branch has a verdict, 2 when one could not be read.
"""
import argparse
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OPEN_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?open for the person\b", re.I)
RUNNING_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?workers running now\b", re.I)
REPORTS_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?worker reports\b", re.I)
PERSON_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?(?:standing rules|decisions) from the person\b", re.I)
HEADING = re.compile(r"^#+\s")
QUESTION = re.compile(r"question for the person\s*:\s*(.*)", re.I)
MARK = re.compile(r"\bR\d+\b")
QUOTED = re.compile(r"[\"\u201c][^\"\u201d]{2,}[\"\u201d]")
DATED = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
PLACEHOLDER = re.compile(r"`?<[^<>\n]+>`?")
STATE_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?current state\b", re.I)
THREAD_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?for the conversation thread\b", re.I)
INSTRUCTIONS_HEADING = re.compile(r"^#+\s*standing instructions with no other home\b", re.I)
CALLS_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?working calls\b", re.I)
LIMITS_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?limits\s*$", re.I)
OVERRULE = re.compile(r"overrule with\s*[\"\u201c]([^\"\u201d]+)[\"\u201d]", re.I)
WHO_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?who talks to whom\b", re.I)
LANDING_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?landing\s*$", re.I)
CONFIRM_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?standing,? paraphrased\b", re.I)
LANDED_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?landed since\b", re.I)
CONFIRM = re.compile(r"confirm with\s*[\"\u201c]([^\"\u201d]+)[\"\u201d]", re.I)
RECORD_BRANCH = re.compile(r"\*\*Record branch:?\*\*:?\s*`([^`<>\s]+)`", re.I)
ON_BRANCH = re.compile(r"\bon branch\s+`([^`<>\s]+)`", re.I)
RULES_AT = re.compile(r"\*\*The worker rules\*\* are at\s+`([^`<>\s]+)`", re.I)
RULES_DEFAULT = "coordination/worker-rules.md"
STATE_WORDS = 120                                          # where the Limits table declares none
FIRST_MESSAGE_MINUTES = 10                                 # where the Limits table declares none
MODELS = re.compile(r"\*\*The model each kind of session runs on\*\*", re.I)


def section(text, heading):
    """The lines under the first heading matching `heading`, up to the next heading; None when absent."""
    lines, out, inside = text.splitlines(), [], False
    for line in lines:
        if heading.match(line):
            inside = True
            continue
        if inside and HEADING.match(line):
            break
        if inside:
            out.append(line)
    return "\n".join(out) if inside else None


def unrecorded(branches, text):
    """Branches named in neither the open section nor the running section. Raises when no open section."""
    open_part = open_section(text)
    if open_part is None:
        raise LookupError('no "Open for the Person" section')
    known = open_part + "\n" + (section(text, RUNNING_HEADING) or "")
    return [b for b in branches if not re.search(r"(?<![\w./-])" + re.escape(b) + r"(?![\w/-])", known)]


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def unasked(text):
    """Problems with recorded reports' questions; None when the file has no Worker Reports section."""
    reports = section(text, REPORTS_HEADING)
    if reports is None:
        return None
    open_part = open_section(text) or ""
    out = []
    for line in reports.splitlines():
        if not line.lstrip().startswith("|") or PLACEHOLDER.search(line):
            continue
        row = cells(line)
        mark = MARK.search(row[0]) if row else None
        if not mark:                                       # the header row and its rule
            continue
        asked = QUESTION.search(line)
        if not asked:
            out.append(f'report {mark.group()} is recorded without its "Question for the person:" line; '
                       "ask the worker for it")
            continue
        words = asked.group(1).split("|")[0].strip(" `*.")
        if words.lower() in ("none", ""):
            if not words:
                out.append(f'report {mark.group()} has an empty "Question for the person:" line; '
                           'it says a question or "none"')
            continue
        if not re.search(r"\b" + mark.group() + r"\b", open_part):
            out.append(f'report {mark.group()} asks the person a question and no line under '
                       f'"Open for the Person" carries {mark.group()}')
    return out


def unquoted(text, heading=PERSON_HEADING, where="the person's list"):
    """Entries in a list of the person's own words that lack their quoted words or a date."""
    part = section(text, heading)
    out = []
    for entry in re.split(r"\n(?=- )", part or ""):
        if not entry.startswith("- ") or PLACEHOLDER.search(entry):
            continue
        if not (QUOTED.search(entry) and DATED.search(entry)):
            label = " ".join(entry[2:].split())[:60]
            out.append(f'{where} has an entry without their quoted words and a date: "{label}"; '
                       "until they say it, it belongs with the working calls")
    return out


def declared(text, label, default=None):
    """The first number in the value cell of the Limits row whose first cell matches `label`; else default."""
    for line in (section(text, LIMITS_HEADING) or "").splitlines():
        row = cells(line) if line.lstrip().startswith("|") else []
        if len(row) > 1 and re.search(label, row[0], re.I):
            number = re.search(r"\d[\d,]*", row[1])
            if number:
                return int(number.group().replace(",", ""))
    return default


def entries(part):
    """The "- " entries of a section, each on one line, starter placeholders left out."""
    out = []
    for entry in re.split(r"\n(?=- )", part or ""):
        entry = entry.split("\n\n")[0]
        if entry.startswith("- ") and not PLACEHOLDER.search(entry):
            out.append(" ".join(entry[2:].split()))
    return out


def overgrown(text):
    """Problems with the Current State section; None when the file has none."""
    part = section(text, STATE_HEADING)
    if part is None:
        return None
    paragraphs = [p for p in re.split(r"\n\s*\n", part.strip()) if p.strip() and not PLACEHOLDER.search(p)]
    words, most = sum(len(p.split()) for p in paragraphs), declared(text, r"current state", STATE_WORDS)
    out = []
    if len(paragraphs) > 1:
        out.append(f'"Current State" holds {len(paragraphs)} paragraphs; it is one, replaced at each '
                   "landing, and what it used to say is in the repository's history")
    if words > most:
        out.append(f'"Current State" runs to {words} words against the {most} declared; rewrite it, '
                   "do not add to it")
    return out


def no_overrule(text):
    """How many working calls carry no "overrule with" words. Named, never failed on."""
    return sum(1 for entry in entries(section(text, CALLS_HEADING)) if not OVERRULE.search(entry))


def table_rows(part):
    """The body rows of the first table in `part`, as lists of cells, starter rows left out."""
    lines = [l for l in (part or "").splitlines() if l.lstrip().startswith("|")]
    return [cells(l) for l in lines[2:] if not PLACEHOLDER.search(l)]


def record_branches(text):
    """Branches the file declares as holding the record and no work: never landed whole, so never reported."""
    out = set(RECORD_BRANCH.findall(section(text, LANDING_HEADING) or ""))
    for entry in entries(section(text, WHO_HEADING)):
        if re.match(r"\*\*The coordinator\*\*", entry):
            out |= set(ON_BRANCH.findall(entry))
    return out


def is_data_branch(name):
    """True for one of the engine's own data branches (receipts, locks, leases): a record, never work."""
    try:
        import precedent_data_branches
        return bool(precedent_data_branches.is_data_branch(name))
    except Exception:                                      # the engine file is missing: its prefix still holds
        return name.startswith("data-")


def empty_seat(text):
    """The refusal when the seat is empty with work running; "" when it is not; None when the file cannot say.

    Empty: the predecessor is marked retired with a date, a worker is running, and the coordinator's line
    records no first message to the conversation thread."""
    who = [" ".join(e[2:].split()) for e in re.split(r"\n(?=- )", section(text, WHO_HEADING) or "")
           if e.startswith("- ")]                           # a line still holding a starter blank is read too
    now = next((e for e in who if re.match(r"\*\*The coordinator\*\*", e)), None)
    before = next((e for e in who if re.match(r"\*\*The coordinator's predecessor\*\*", e)), None)
    if now is None or not re.search(r"first message", now, re.I):
        return None
    retired = before and re.search(r"\bretired\b[^.;]*?\d{4}-\d{2}-\d{2}", before)
    acknowledged = re.search(r"first message[^.;]*?\d{4}-\d{2}-\d{2}", now, re.I)
    running = len(table_rows(section(text, RUNNING_HEADING)))
    if retired and running and not acknowledged:
        return (f"the coordinator's predecessor is marked retired while {running} worker(s) run and the "
                "coordinator's line records no first message to the conversation thread: the seat is empty. "
                "The predecessor stays, reading reports and spend, until that message arrives; put its "
                'retirement back to "not yet" and record the message when it comes')
    return ""


def silent_start(text, now=None):
    """The refusal when a coordinator started longer ago than the declared minutes has sent no first message;
    "" when it has, or is still inside them; None when the file cannot say (no start time, or no "first
    message" words). `now` is an aware datetime; the start time is read in the person's zone
    (tools/precedent_time.py) unless it carries its own offset."""
    import datetime
    who = [" ".join(e[2:].split()) for e in re.split(r"\n(?=- )", section(text, WHO_HEADING) or "")
           if e.startswith("- ")]
    line = next((e for e in who if re.match(r"\*\*The coordinator\*\*", e)), None)
    if line is None or not re.search(r"first message", line, re.I):
        return None
    if re.search(r"first message[^.;]*?\d{4}-\d{2}-\d{2}", line, re.I):
        return ""
    started = re.search(r"\bstarted\s+`?(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})\s*([+-]\d{2}:?\d{2}|Z)?", line)
    if not started:
        return None
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import precedent_time
        zone = precedent_time.zone(ROOT)
    except Exception:                                      # no zone can be read: UTC, and the line says so
        zone = datetime.timezone.utc
    stamp = datetime.datetime.strptime(started.group(1) + " " + started.group(2), "%Y-%m-%d %H:%M")
    offset = started.group(3)
    if offset:
        sign = -1 if offset.startswith("-") else 1
        digits = offset.replace(":", "")[1:] if offset != "Z" else "0000"
        stamp = stamp.replace(tzinfo=datetime.timezone(sign * datetime.timedelta(
            hours=int(digits[:2]), minutes=int(digits[2:]))))
    else:
        stamp = stamp.replace(tzinfo=zone)
    now = now or datetime.datetime.now(datetime.timezone.utc)
    due = declared(text, r"first message is due", FIRST_MESSAGE_MINUTES)
    waited = int((now - stamp).total_seconds() // 60)
    if waited <= due:
        return ""
    return (f"the coordinator started {started.group(1)} {started.group(2)} has sent no first message in "
            f"{waited} minutes, against the {due} declared: the seat may be empty. Read the session; if the "
            "product refused its model, start it again on the next model down in the model table and tell "
            "the person in the same reply; record the first message's time when it comes")


def stale_sweep(text):
    """The refusal when the coordinator now in the seat has sent its first message and the last sweep is
    older than its start, or none was ever made after a change of seat; "" when the sweep is current;
    None when the file cannot say (no "The last sweep" line, or no dated start and first message).

    WHY (2026-12-20, a dependent repository). The sweep was a duty carried in the brief each new seat was
    started from. When that brief was shortened to make startup cheaper the sweep dropped out of it, the
    line went missing from the page, and nothing said so for days, while finished sessions piled up
    unarchived and the person's app showed them as waiting on him. A standing duty is read from its
    dated record, not from whatever the last brief remembered (practice: coordinator-setup)."""
    who = [" ".join(e[2:].split()) for e in re.split(r"\n(?=- )", section(text, WHO_HEADING) or "")
           if e.startswith("- ")]
    sweep = next((e for e in who if re.match(r"\*\*The last sweep\*\*", e)), None)
    seat = next((e for e in who if re.match(r"\*\*The coordinator\*\*", e)), None)
    before = next((e for e in who if re.match(r"\*\*The coordinator's predecessor\*\*", e)), None)
    stamp = r"(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})"
    if sweep is None or seat is None:
        return None
    started = re.search(r"\bstarted\s+`?" + stamp, seat)
    messaged = re.search(r"first message[^.;]*?\d{4}-\d{2}-\d{2}", seat, re.I)
    if not started or not messaged:
        return None
    swept = re.search(r"\bwas at\s+`?" + stamp, sweep)
    seat_changed = before is not None and not re.search(r"\bwas\s+`?none\b", before)
    when = f"{started.group(1)} {int(started.group(2).split(':')[0]):02d}:{started.group(2).split(':')[1]}"
    if swept is None:
        if not seat_changed:
            return ""
        return ("the coordinator in the seat has sent its first message and \"The last sweep\" records none: "
                "every change of seat sweeps. List the arrangement's sessions, archive each that meets the "
                "done test, and replace the line with what was archived and what was left open")
    done = f"{swept.group(1)} {int(swept.group(2).split(':')[0]):02d}:{swept.group(2).split(':')[1]}"
    if done < when:
        return (f"the last sweep ({done}) is older than the coordinator now in the seat (started {when}): "
                "the incoming seat has not swept. Sweep, and replace the line with what was archived and "
                "what was left open")
    return ""


def model_table(text):
    """True when the Limits section carries the model table with a date it was read against the account."""
    part = section(text, LIMITS_HEADING) or ""
    match = MODELS.search(part)
    return bool(match) and bool(re.search(r"read against[^.\n]*?\d{4}-\d{2}-\d{2}", part[match.end():], re.I))


def worker_rules(text):
    """(the path the worker rules sit at, True when the file declares it)."""
    found = RULES_AT.search(text)
    return (found.group(1), True) if found else (RULES_DEFAULT, False)


def unconfirmable(text):
    """How many paraphrased standing rules carry no "confirm with" words. Named, never failed on."""
    return sum(1 for entry in entries(section(text, CONFIRM_HEADING)) if not CONFIRM.search(entry))


def open_section(text):
    """Section 8, "Open for the Person", whole: down to the next heading of its own level or higher, so a
    subheading inside it does not cut it short. None when absent. Every reader of section 8 reads this."""
    lines, out, level = text.splitlines(), [], None
    for line in lines:
        if level is None:
            if OPEN_HEADING.match(line):
                level = len(line) - len(line.lstrip("#"))
            continue
        heading = HEADING.match(line)
        if heading and len(line) - len(line.lstrip("#")) <= level:
            break
        out.append(line)
    return "\n".join(out) if level is not None else None


ARCHIVE = re.compile(r"\*\*Ready to archive", re.I)
# A line below "Ready to archive" is read as an ask put there by mistake when it carries what only an ask
# carries: answering words, a report mark at its head, or words saying it waits on the person.
ASK_SIGNS = re.compile(r"answer with\s*[\"\u201c]|^\W*R\d+\b|\bwait(?:s|ing) on (?:the person|you|your|her|him|"
                       r"them)\b|\bquestion for the person\b", re.I)


def open_entries(text):
    """(entry, stray) for each line of section 8, wherever it sits; stray is True for an ask found below the
    "Ready to archive" line, where nothing that waits on the person belongs. A line there that reads as an
    archive entry is left out. Raises LookupError when the file has no section 8.

    2026-12: a project's page read section 8 only down to "Ready to archive"; five asks appended below it
    never reached the page for four days, while the page was published hourly and said to carry them."""
    part = open_section(text)
    if part is None:
        raise LookupError('no "Open for the Person" section')
    out, below = [], False
    # The "Documents Wanted" subheading and its table end the line above them and are not part of it. Only
    # that table is set aside: any other heading or table row stays in the section, so an ask written as one
    # still reaches the page and its check.
    kept, docs = [], False
    for l in part.splitlines():
        if re.match(r"#+\s*(?:\d+\.\s*)?documents wanted\b", l.strip(), re.I):
            docs = True
        elif docs and not l.lstrip().startswith("|"):
            docs = False
        kept.append("" if docs else l)
    part = "\n".join(kept)
    for entry in re.split(r"\n(?=- |\*\*Ready to archive)", part):
        if ARCHIVE.match(entry.lstrip()):
            below = True
            continue
        if not entry.startswith("- ") or PLACEHOLDER.search(entry):
            continue
        entry = " ".join(entry[2:].split())
        if below and not ASK_SIGNS.search(EARLIER.split(entry)[0]):
            continue                                       # an archive entry: not something the person answers
        out.append((entry, below))
    return out


def strays(text):
    """The asks that sit below "Ready to archive": read, shown, and named so whoever keeps the file moves
    them up."""
    return [entry for entry, stray in open_entries(text) if stray]


def counts(text):
    """(section, how many entries it holds), for the fixed sections a move carries entries into."""
    whole = open_section(text)
    archive = ARCHIVE.split(whole or "", 1)
    asks = open_entries(text) if whole is not None else []
    return [("The person's standing rules, quoted", len(entries(section(text, PERSON_HEADING)))),
            ("Standing rules recorded as a paraphrase, to confirm", len(entries(section(text, CONFIRM_HEADING)))),
            ("Open for the person", len(asks)),
            ("Ready to archive", len(entries(archive[1] if len(archive) > 1 else ""))
             - sum(1 for _entry, stray in asks if stray)),
            ("Working calls", len(entries(section(text, CALLS_HEADING)))),
            ("Workers running now", len(table_rows(section(text, RUNNING_HEADING)))),
            ("Worker reports", len(table_rows(section(text, REPORTS_HEADING)))),
            ("Landed since the person last wrote", len(table_rows(section(text, LANDED_HEADING)))),
            ("Instructions kept for the conversation thread", len(entries(section(text, INSTRUCTIONS_HEADING))))]


def waiting_rows(text):
    """(item, since, link, answer) for each line of Open for the Person that is not an archive entry,
    wherever in the section it sits."""
    rows = []
    for entry, _stray in open_entries(text):
        since = re.search(r"since\s+`?(\d{4}-\d{2}-\d{2})", entry)
        link = re.search(r"https?://[^\s)>`]+", entry)
        link = link and re.match(r".*?(?=[.,;:!?]*$)", link.group())      # a closing comma is not the address's
        answer = re.search(r"answer with\s*[\"\u201c]([^\"\u201d]+)[\"\u201d]", entry, re.I)
        rows.append((entry.replace("|", "/"), since.group(1) if since else "not said",
                     link.group() if link else "none given", answer.group(1) if answer else "not said"))
    return rows


EARLIER = re.compile(r"\bEarlier:\s*")
ANSWER_WITH = re.compile(r"answer with\s*[\"\u201c]([^\"\u201d]+)[\"\u201d]", re.I)
SAYS_CLOSED = re.compile(r"\b(?:answered|landed|overtaken|done)\b|\bnothing(?: more)? waits on\b", re.I)
SAYS_OPEN = re.compile(r"(?<!nothing )(?<!nothing more )\bwaits on\b|\bstays with\b|\bstill (?:waits|open)\b"
                       r"|\bnot (?:yet )?(?:landed|answered)\b", re.I)
WAITS_ON_PERSON = re.compile(r"(?<!nothing )(?<!nothing more )\bwait(?:s|ing) on (?:the person|you|your|her|him|"
                             r"them)\b|\bquestion for the person\b|\bstays with (?:the person|you|her|him|them)\b",
                             re.I)
KEY_MARK = re.compile(r"^\W*(R\d+)\b")
KEY_NAME = re.compile(r"`([^`\s]+)`")
ANSWERS_MARK = re.compile(r"\banswer(?:s|ed)\s+(R\d+)\b", re.I)


def key(entry):
    """What a section 8 line is about, so two lines about one thing can be told apart from two things: its
    report mark at its head (R5), else the first name in backticks before its first colon; None otherwise."""
    mark = KEY_MARK.match(entry)
    if mark:
        return mark.group(1)
    name = KEY_NAME.search(entry.split(":", 1)[0])
    return name.group(1) if name else None


def standing(entry):
    """(where the line stands now, its kind, the words that answer it or None), for one Open for the Person line.

    A line that has been added to keeps its history after "Earlier:", newest first. Where it stands now is
    what comes before the first of those. The kind is read from that part alone: "closed" when it says
    answered, landed, overtaken or done, or that nothing waits on the person, and does not also say that
    something waits, stays with them or is not landed; otherwise "asks" when answering words are still in
    force, and "open" when none are. Answering words are in force only when no newer part of the line says
    the question was answered, so a question already answered never shows its words again. A line that
    cannot be read as closed is shown: showing one too many costs a glance, hiding one costs an answer."""
    parts = [p.strip(" ;") for p in EARLIER.split(entry) if p.strip(" ;")] or [entry]
    now = parts[0]
    if SAYS_CLOSED.search(now) and not SAYS_OPEN.search(now):
        return now, "closed", None
    for part in parts:
        words = ANSWER_WITH.search(part)
        if words:                                          # asked in an older part: the question travels with it
            return (now if part is now else f"{now.rstrip('.')}. As asked: {part}"), "asks", words.group(1)
        if re.search(r"\banswered\b", part, re.I) and not re.search(r"\bnot (?:yet )?answered\b", part, re.I):
            break
    return now, "open", None


def misfiled(text):
    """Problems with section 8 the page would otherwise carry silently: an ask below "Ready to archive", and
    a line waiting on the person with no answering words in it. Each names the line."""
    out = []
    for entry, now, kind, _words, stray in stands(text):
        short = (now[:90] + "...") if len(now) > 90 else now
        if stray and kind != "closed":
            out.append(f'an ask sits below "Ready to archive" in "Open for the Person"; it belongs above that '
                       f"line: {short}")
        if kind == "unworded":
            out.append(f'a line waits on the person and carries no "answer with" words in the same line; add '
                       f"them: {short}")
    return out


def closed_elsewhere(text):
    """The keys (see key()) the record outside section 8 shows settled: a row of "Landed Since" naming it, or
    an entry among the person's decisions that says it answers that mark."""
    settled = set()
    landed_part = section(text, LANDED_HEADING) or ""
    settled.update(found.group(1) for found in KEY_NAME.finditer(landed_part))
    settled.update(re.findall(r"\bR\d+\b", landed_part))
    settled.update(m.upper() for m in ANSWERS_MARK.findall(section(text, PERSON_HEADING) or ""))
    return settled


def stands(text):
    """(entry, where it stands now, kind, answering words or None, stray) for each line of section 8, read
    against the rest of the record. Kinds: "asks" (waiting on the person, with the words that answer it);
    "unworded" (waiting on the person with no answering words recorded: a fault in the file, shown and named,
    never folded away); "open" (nothing asked of the person); "closed".

    A line whose own text still asks is closed when a later line in section 8 about the same thing (key())
    reads as closed, or when the record outside section 8 settles it (closed_elsewhere()). So an answer
    recorded anywhere the file keeps answers takes the question off "Waiting on your answer"."""
    rows = open_entries(text)
    outside = closed_elsewhere(text)
    read = [standing(entry) for entry, _stray in rows]
    out = []
    for i, ((entry, stray), (now, kind, words)) in enumerate(zip(rows, read)):
        k = key(entry)
        later_closed = k is not None and any(key(rows[j][0]) == k and read[j][1] == "closed"
                                             for j in range(i + 1, len(rows)))
        if kind != "closed" and (later_closed or (k is not None and k in outside)):
            kind, words = "closed", None
        if kind == "open" and WAITS_ON_PERSON.search(now):
            kind = "unworded"
        out.append((entry, now, kind, words, stray))
    return out


def waiting_report(name):
    """Print this repository's "Open for the Person" as one table. This repository and no other."""
    try:
        rows = waiting_rows((ROOT / name).read_text(encoding="utf-8"))
    except (OSError, LookupError) as err:
        print(f"coordination_open_check: could not read what waits in {ROOT.name}: "
              f"{err.strerror if isinstance(err, OSError) else err}", file=sys.stderr)
        return 2
    print(f"What waits on the person in {ROOT.name}, and in no other repository:\n")
    print("| Item | Since | Link | Words that answer it |\n|---|---|---|---|")
    for row in rows or [("nothing waiting", "", "", "")]:
        print("| " + " | ".join(row) + " |")
    return 0


def git(*args):
    out = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "git failed")
    return out.stdout


def unlanded(landing, days):
    rows = git("for-each-ref", "--format=%(refname:short) %(committerdate:unix)",
               "--no-merged", f"origin/{landing}", "refs/remotes/origin").splitlines()
    cutoff = time.time() - days * 86400 if days else 0
    out = []
    for row in rows:
        name, _, stamp = row.rpartition(" ")
        name = name.removeprefix("origin/")
        if name in ("HEAD", landing) or not stamp.isdigit() or int(stamp) < cutoff:
            continue
        out.append(name)
    return sorted(out)


def verdict(exists, is_ancestor, cherry, landing):
    """One branch's state in words. `cherry` is git cherry's output: a "+" line is a change not on landing."""
    if not exists:
        return "not on the remote (deleted or never pushed); nothing here says whether its work landed"
    if is_ancestor:
        return f"landed (its tip is on {landing})"
    ahead = [line for line in cherry.splitlines() if line.startswith("+")]
    if not ahead:
        return f"landed as copies (every change on it is already on {landing})"
    return f"unlanded: {len(ahead)} commit(s) not on {landing}"


def landed_report(names, landing):
    """Print a verdict for each named branch (practice: coordinator-setup, the adopt step)."""
    stamp = pathlib.Path(git("rev-parse", "--git-path", "FETCH_HEAD").strip())
    stamp = stamp if stamp.is_absolute() else ROOT / stamp
    if stamp.exists():
        print(f"last fetch: {int((time.time() - stamp.stat().st_mtime) // 60)} minute(s) ago; "
              "fetch first if a merge could have happened since")
    else:
        print("last fetch: none recorded in this checkout; fetch first")
    for name in names:
        name = name.removeprefix("origin/")
        ref = f"refs/remotes/origin/{name}"
        probe = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True,
                                          check=False)
        exists = probe("rev-parse", "--verify", "--quiet", ref).returncode == 0
        ancestor = exists and probe("merge-base", "--is-ancestor", ref, f"origin/{landing}").returncode == 0
        cherry = git("cherry", f"origin/{landing}", ref) if exists and not ancestor else ""
        print(f"{name}: {verdict(exists, ancestor, cherry, landing)}")
    return 0


def self_test():
    assert verdict(False, False, "", "main").startswith("not on the remote")
    assert verdict(True, True, "", "main") == "landed (its tip is on main)"
    assert verdict(True, False, "- a1\n- b2\n", "main").startswith("landed as copies")
    assert verdict(True, False, "- a1\n+ b2\n+ c3\n", "main") == "unlanded: 2 commit(s) not on main"
    text = ("## 2. Workers Running Now\n| s | `claude/running` |\n"
            "## 7. Open Work\n- claude/elsewhere\n"
            "## 8. Open for the Person\n- unlanded branch `claude/held`: waits on a yes\n")
    assert unrecorded(["claude/held", "claude/running"], text) == []
    assert unrecorded(["claude/stranded"], text) == ["claude/stranded"]
    assert unrecorded(["claude/elsewhere"], text) == ["claude/elsewhere"]   # named, but in another section
    assert unrecorded(["claude/hel"], text) == ["claude/hel"]               # a prefix is not a mention
    try:
        unrecorded(["x"], "## 7. Open Work\n")
    except LookupError:
        pass
    else:
        raise AssertionError("a file with no section was read as complete")
    day = "-".join(("2026", "01", "02"))                   # assembled: a fixture's date, not a stamp
    reports = (text + "- R2, `claude/held`: which of two, since " + day + "; answer with \"the first\"\n"
               "## 10. Worker Reports\n| Report | Question |\n|---|---|\n"
               "| R1 | Question for the person: none |\n| R2 | Question for the person: which of two? |\n")
    assert unasked(text) is None and unasked(reports) == []
    assert "R3 asks" in unasked(reports + "| R3 | Question for the person: may it run? |\n")[0]
    assert "without its" in unasked(reports + "| R4 | landed, nothing else said |\n")[0]
    assert "empty" in unasked(reports + "| R5 | Question for the person: |\n")[0]
    assert unasked(reports + "| `<R1>` | `<Question for the person: ...>` |\n") == []     # a starter row
    person = ('## 5. Standing Rules From the Person\n- **Hold it (the person, ' + day
              + ':** "hold that run"**).** Held.\n')
    assert unquoted(person) == [] and unquoted(text) == []
    assert len(unquoted(person + "- **Use the small one.** Agreed in passing.\n")) == 1
    assert len(unquoted(person + '- **Undated.** "do it"\n')) == 1
    thread = ("## 12. For the Conversation Thread\n- **Reply preferences are declared in:** her own set\n"
              "### Standing Instructions With No Other Home Yet\n- **Short replies (the person, " + day
              + ':** "keep it to five lines"**).** Proposed for her own set.\n')
    kept = lambda t: unquoted(t, INSTRUCTIONS_HEADING, "the conversation thread's instructions")
    assert kept(thread) == [] and kept(text) == [] and section(text, THREAD_HEADING) is None
    assert "conversation thread's instructions" in kept(thread + "- **No tables.** She said so once.\n")[0]
    assert waiting_rows(reports) == [("unlanded branch `claude/held`: waits on a yes", "not said", "none given",
                                      "not said"),
                                     ("R2, `claude/held`: which of two, since " + day + '; answer with "the first"',
                                      day, "none given", "the first")]
    assert waiting_rows("## Open for the Person\n- see https://example.com/t1, since " + day + "\n")[0][2] == \
        "https://example.com/t1"
    assert standing('which of two, since d; answer with "the first"') == \
        ('which of two, since d; answer with "the first"', "asks", "the first")
    assert standing('LANDED at 10:00; nothing waits on her. Earlier: WAITS ON HER; answer with "yes"') == \
        ("LANDED at 10:00; nothing waits on her.", "closed", None)        # an answered question shows no words
    assert standing('LANDED at 10:00; the second question stays with her. Earlier: run it? answer with "run it"') \
        == ('LANDED at 10:00; the second question stays with her. As asked: run it? answer with "run it"',
            "asks", "run it")                                             # landed, and still asking: shown
    assert standing('its landing was refused; not landed. Earlier: ANSWERED yes. Earlier: answer with "yes"')[1:] \
        == ("open", None)                                                 # open, the old words not offered again
    late = ("## 8. Open for the Person\n- R1: which first, since " + day + '; answer with "the first"\n'
            "**Ready to archive, on the person's word.** Finished sessions.\n\n"
            "- old thread https://example.com/t9: did the count; not created by the arrangement\n"
            "- R6: may it rent a machine?, since " + day + '; answer with "rent it"\n'
            "- R7: waits on the person for a run that has no words\n"
            "### Notes kept under section 8\n- R8: which file, since " + day + '; answer with "the new one"\n'
            "## 9. Working Calls, Open to Overruling\n- not section 8\n")
    assert [r[3] for r in waiting_rows(late)] == ["the first", "rent it", "not said", "the new one"]
    assert strays(late) == [e for e, _ in open_entries(late)][1:]            # below the archive line, named
    assert not any("old thread" in r[0] for r in waiting_rows(late))         # an archive entry is not an ask
    assert "not section 8" not in open_section(late) and "R8" in open_section(late)   # a subheading is inside
    assert dict(counts(late))["Open for the person"] == 4 and dict(counts(late))["Ready to archive"] == 1
    kinds = [(key(e), kind) for e, _now, kind, _w, _s in stands(late)]
    assert kinds == [("R1", "asks"), ("R6", "asks"), ("R7", "unworded"), ("R8", "asks")]
    faults = misfiled(late)
    assert len([f for f in faults if "below" in f]) == 3 and len([f for f in faults if "no \"answer with\"" in f]) == 1
    settled = late.replace("### Notes kept", "- R1: ANSWERED, the first, " + day + "\n### Notes kept")
    assert [k for k, kind in [(key(e), kd) for e, _n, kd, _w, _s in stands(settled)] if kind == "asks"] == ["R6", "R8"]
    asked_again = late.replace("### Notes kept", "- R1: ANSWERED, " + day + '\n- R1: asked again, since ' + day
                               + '; answer with "the second"\n### Notes kept')
    assert [w for _e, _n, kd, w, _s in stands(asked_again) if kd == "asks"] == ["rent it", "the second",
                                                                                 "the new one"]
    by_landing = late + "## 12. Landed Since the Person Last Wrote\n| When | What |\n|---|---|\n| then | R6's run |\n"
    assert "R6" not in [key(e) for e, _n, kd, _w, _s in stands(by_landing) if kd == "asks"]
    by_word = ('## 5. Standing Rules From the Person\n- **Rent it (the person, ' + day + ':** "rent it"**).** '
               "Answers R6.\n" + late)
    assert "R6" not in [key(e) for e, _n, kd, _w, _s in stands(by_word) if kd == "asks"]
    assert key("`claude/x`: lands on a yes") == "claude/x" and key("plain words: no key") is None
    tabled = ("## 8. Open for the Person\n- R1: which, since " + day + '; answer with "a"\n'
              "### Documents Wanted\n| Document | Why | Needed | Link |\n|---|---|---|---|\n| f | g | needed | h |\n"
              "### Other notes\n| R9 | a row that asks |\n")
    rows = [e for e, _ in open_entries(tabled)]
    assert 'answer with "a"' in rows[0] and "Document" not in " ".join(rows)   # the documents table is set aside
    assert "R9" in " ".join(rows)                          # any other table row stays where the check sees it
    assert standing("unlanded branch `b`: waits on a yes")[1] == "open"
    limits = "## 4. Limits\n| Limit | Value |\n|---|---|\n| Current state is at most | 12 words |\n"
    assert declared(limits, r"current state") == 12 and declared(text, r"current state", 120) == 120
    state = "## 11. Current State, as of then\n\nTwo workers run and one branch waits on a yes.\n"
    assert overgrown(text) is None and overgrown(state) == [] and overgrown(limits + state) == []
    assert "paragraphs" in overgrown(state + "\nAnd an older paragraph kept.\n")[0]
    assert "words" in overgrown(limits + state + "and four more words here\n")[0]
    assert overgrown("## 11. Current State\n\n`<one paragraph>`\n") == []          # the starter's own
    calls = ('## 9. Working Calls, Open to Overruling\n- **Two at a time.** Open to overruling; overrule '
             'with "run three".\n- **Small model for counts.** Open to overruling.\n')
    assert no_overrule(calls) == 1 and no_overrule(text) == 0
    seat = ("## 1. Who Talks to Whom\n- **The coordinator** is `s9`, on branch `claude/record`, started "
            + day + " 10:00; its first message to the conversation thread arrived `not yet`.\n"
            "- **The coordinator's predecessor** was `s8`, retired " + day + " 09:58, for its size.\n"
            "## 2. Workers Running Now\n| Session | Branch |\n|---|---|\n| w1 | `claude/w1` |\n"
            "| `<address>` | `<branch>` |\n"
            "## 3. Landing\n- **Record branch:** `claude/handover`\n")
    assert "seat is empty" in empty_seat(seat)
    assert empty_seat(seat.replace("arrived `not yet`", "arrived " + day + " 10:04")) == ""    # acknowledged
    assert empty_seat(seat.replace("| w1 | `claude/w1` |\n", "")) == ""                        # nothing runs
    assert empty_seat(seat.replace("retired " + day + " 09:58", "retired `not yet`")) == ""    # still seated
    assert empty_seat(text) is None                        # a file that predates the line is not judged
    assert empty_seat(seat.replace("arrived `not yet`", "arrived `<date and time>`")) != ""    # a blank is no message
    seated = seat.replace("arrived `not yet`", "arrived " + day + " 10:04")
    stale = seated.replace("- **The coordinator's predecessor**",
                           "- **The last sweep** was at " + day + " 06:00, by the coordinator before.\n"
                           "- **The coordinator's predecessor**")
    assert "older than the coordinator now in the seat" in stale_sweep(stale)
    assert stale_sweep(stale.replace(day + " 06:00", day + " 10:05")) == ""             # this seat swept
    never = stale.replace("was at " + day + " 06:00", "was at `none yet`")
    assert "records none" in stale_sweep(never)                                         # a change, no sweep
    assert stale_sweep(never.replace("was `s8`, retired " + day + " 09:58, for its size",
                                     "was `none`")) == ""                               # the first seat
    assert stale_sweep(seated) is None and stale_sweep(text) is None                    # no line: not judged
    assert stale_sweep(stale.replace("arrived " + day + " 10:04", "arrived `not yet`")) is None  # not yet seated
    import datetime
    later = datetime.datetime.strptime(day + " 10:30 +0000", "%Y-%m-%d %H:%M %z")
    quiet = seat.replace("started " + day + " 10:00", "started " + day + " 10:00 +00:00")
    assert "no first message in 30 minutes" in silent_start(quiet, later)
    assert silent_start(quiet, later - datetime.timedelta(minutes=25)) == ""            # still inside the ten
    assert silent_start(quiet.replace("arrived `not yet`", "arrived " + day + " 10:04"), later) == ""
    assert silent_start(text, later) is None                                            # predates the line
    due = quiet + "## 4. Limits\n| Limit | Value |\n|---|---|\n| A new coordinator's first message is due within | 45 minutes |\n"
    assert silent_start(due, later) == ""                                               # a declared figure governs
    models = ("## 4. Limits\n| Limit | Value |\n|---|---|\n\n**The model each kind of session runs on**, "
              "read against the models the account offers on " + day + ".\n")
    assert model_table(models) and not model_table(models.replace(day, "`<date>`")) and not model_table(text)
    assert record_branches(seat) == {"claude/record", "claude/handover"} and record_branches(text) == set()
    assert is_data_branch("data-check-receipts") and not is_data_branch("claude/w1")
    assert worker_rules(text) == (RULES_DEFAULT, False)
    assert worker_rules("- **The worker rules** are at `process/rules-for-workers.md`.\n") == \
        ("process/rules-for-workers.md", True)
    extra = (person + "### Standing, Paraphrased, to Confirm\n- **Every number is sourced.** Recorded "
             + day + ' as a paraphrase; confirm with "yes, every number is sourced".\n'
             "- **Predict before a run.** Recorded as a paraphrase.\n"
             "## 13. Who Owns Which Files\n- **Unquoted and undated, and not the check's to read.**\n")
    assert unquoted(extra) == [] and unconfirmable(extra) == 1          # no quote is owed there
    assert dict(counts(extra + reports))["Standing rules recorded as a paraphrase, to confirm"] == 2
    assert dict(counts(extra + reports))["The person's standing rules, quoted"] == 1
    assert dict(counts(extra + reports))["Worker reports"] == 2 and dict(counts(seat))["Workers running now"] == 1
    print("coordination_open_check self-test: a predecessor retired with a worker running and no first "
          "message is refused, and each of the three ways out passes; a coordinator silent past the declared "
          "minutes is refused, inside them or acknowledged it passes, and the model table needs its date; a last sweep older than "
          "the seat, or none after a change of seat, is refused; record and data branches are left "
          "out; a declared path for the worker rules is read; a paraphrased rule needs no quote, and a "
          "repository's own section after the fixed ones is passed over; a second paragraph and a word too many in the current state "
          "are each caught, and a call with no overruling words is counted; a report's question with no line, a report with no question "
          "line, an empty one and an unquoted or undated entry in the person's list, or among the "
          "conversation thread's instructions, are each caught; "
          "an ask below 'Ready to archive' or under a subheading of section 8 is read and named, an archive entry is not, a line waiting with no answering words is named, and an ask settled by a later line, a landing or the person's word leaves the waiting list while one asked again stays; recorded branches pass; a stranded one, a wrong-section one, "
          "a prefix and a missing section are each caught; the four --landed verdicts read as written")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--file", default="COORDINATION.md")
    parser.add_argument("--landing", help="default: what tools/precedent_branches.py --landing prints")
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--landed", nargs="+", metavar="BRANCH",
                        help="say for each branch whether its work is on the landing branch; reads no file")
    parser.add_argument("--waiting", action="store_true",
                        help='this repository\'s "Open for the Person" as one table; no other repository')
    parser.add_argument("--count", action="store_true",
                        help="how many entries each fixed section holds, to set beside a count of the old file")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.waiting:
        return waiting_report(args.file)
    if args.count:
        try:
            rows = counts((ROOT / args.file).read_text(encoding="utf-8"))
        except OSError as err:
            print(f"coordination_open_check: could not read {args.file}: {err.strerror}", file=sys.stderr)
            return 2
        print(f"What {args.file} holds, to set beside a count of what was moved into it:\n")
        print("| Section | Entries |\n|---|---|")
        for name, number in rows:
            print(f"| {name} | {number} |")
        return 0
    path = ROOT / args.file
    try:
        text = "" if args.landed else path.read_text(encoding="utf-8")
        landing = args.landing
        if not landing:
            out = subprocess.run([sys.executable, str(ROOT / "tools" / "precedent_branches.py"), "--landing"],
                                 capture_output=True, text=True, check=False)
            landing = out.stdout.strip().splitlines()[0] if out.stdout.strip() else ""
            if not landing:
                raise RuntimeError("the landing branch could not be read; name it with --landing")
        if args.landed:
            return landed_report(args.landed, landing)
        records = record_branches(text)
        branches = [b for b in unlanded(landing, args.days) if b not in records and not is_data_branch(b)]
        missing = unrecorded(branches, text)
        seat = empty_seat(text)
        silent = silent_start(text)
        swept = stale_sweep(text)
        rules, rules_declared = worker_rules(text)
        questions = unasked(text)
        state = overgrown(text)
        other = ((questions or []) + misfiled(text) + unquoted(text) + (state or [])
                 + unquoted(text, INSTRUCTIONS_HEADING, "the conversation thread's instructions")
                 + ([seat] if seat else [])
                 + ([silent] if silent else [])
                 + ([swept] if swept else [])
                 + ([f"the worker rules are declared at {rules} and no file is there"]
                    if rules_declared and not (ROOT / rules).is_file() else []))
        bare = no_overrule(text)
    except (OSError, RuntimeError, LookupError) as err:
        print(f"coordination_open_check: could not check, so nothing is confirmed: {err}", file=sys.stderr)
        return 2
    for name in missing:
        print(f'{args.file}: branch {name} has work not on {landing} and no line under "Open for the Person"')
    for line in other:
        print(f"{args.file}: {line}")
    if not missing:
        print(f"coordination_open_check: {len(branches)} branch(es) with work not on {landing}, each one named")
    if questions is None:
        print(f'coordination_open_check: {args.file} has no "Worker Reports" section, so workers\' questions '
              "were NOT checked; add the section from the starter file")
    elif not questions:
        print("coordination_open_check: every recorded report's question is on the list; a report never "
              "recorded, or a question asked outside its closing line, cannot be seen from here")
    if state is None:
        print(f'coordination_open_check: {args.file} has no "Current State" section, so its length was NOT '
              "checked; add the section from the starter file")
    if section(text, THREAD_HEADING) is None:
        print(f'coordination_open_check: {args.file} has no "For the Conversation Thread" section, so what '
              "that thread would hand to a successor was NOT checked; add the section from the starter file")
    if seat is None:
        print(f"coordination_open_check: {args.file}'s coordinator line does not say when its first message "
              "to the conversation thread arrived, so whether the seat is empty was NOT checked; copy the "
              "line's wording in from the starter file")
    if swept is None and section(text, WHO_HEADING) is not None:
        print(f'coordination_open_check: {args.file} has no "The last sweep" line, or no dated start and '
              "first message on the coordinator's line, so whether the seat swept was NOT checked; copy the "
              "lines in from the starter file")
    if section(text, LIMITS_HEADING) is not None and not model_table(text):
        print(f'coordination_open_check: {args.file}\'s Limits carry no "The model each kind of session runs '
              'on" table with the date it was read against the models the account offers, so each new '
              "session inherits its parent's model; add the table from the starter file")
    if not rules_declared and not (ROOT / rules).is_file():
        print(f"coordination_open_check: no worker rules at {rules}, and {args.file} names no other path; "
              'say where they are on a "The worker rules are at" line')
    loose = unconfirmable(text)
    if loose:
        print(f'coordination_open_check: {loose} paraphrased standing rule(s) carry no "confirm with" words; '
              "the page shows them without, so add the words")
    if bare:
        print(f'coordination_open_check: {bare} working call(s) carry no "overrule with" words; the digest '
              "shows them without, so add the words")
    return 1 if missing or other else 0


if __name__ == "__main__":
    sys.exit(main())
