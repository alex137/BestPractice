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
    python3 tools/coordination_open_check.py --self-test

A branch counts when its tip is not an ancestor of the landing branch and its last commit is within --days
(default 14, a flag and not a rule: old branches predate the arrangement; --days 0 reads every branch).
A branch named in the "Workers Running Now" section is running, not stranded, and is not reported.

The "Current State" section is one paragraph, rewritten at each landing; history is the repository's. The
check counts its paragraphs and its words against the number the Limits table declares on its "Current state"
row (120 where the row is missing). A file with no such section predates it: the check says so and does not
fail. A working call with no "overrule with" words is named and does not fail either.

    python3 tools/coordination_open_check.py --waiting

--waiting is the read behind "What's waiting for me?" (practice: administrator-requests). It prints the lines
under "Open for the Person" of THIS repository's handover file as one table (item, since, link, the words
that answer it). It reads this repository and no other, and takes no directory: nothing crosses from one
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
STATE_WORDS = 120                                          # where the Limits table declares none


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
    open_part = section(text, OPEN_HEADING)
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
    open_part = section(text, OPEN_HEADING) or ""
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


def waiting_rows(text):
    """(item, since, link, answer) for each line under Open for the Person, down to the ready-to-archive list."""
    part = section(text, OPEN_HEADING)
    if part is None:
        raise LookupError('no "Open for the Person" section')
    rows = []
    for entry in re.split(r"\n(?=- )", part.split("**Ready to archive")[0]):
        if not entry.startswith("- ") or PLACEHOLDER.search(entry):
            continue
        entry = " ".join(entry[2:].split())
        since = re.search(r"since\s+`?(\d{4}-\d{2}-\d{2})", entry)
        link = re.search(r"https?://[^\s)>`]+", entry)
        link = link and re.match(r".*?(?=[.,;:!?]*$)", link.group())      # a closing comma is not the address's
        answer = re.search(r"answer with\s*[\"\u201c]([^\"\u201d]+)[\"\u201d]", entry, re.I)
        rows.append((entry.replace("|", "/"), since.group(1) if since else "not said",
                     link.group() if link else "none given", answer.group(1) if answer else "not said"))
    return rows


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
    print("coordination_open_check self-test: a second paragraph and a word too many in the current state "
          "are each caught, and a call with no overruling words is counted; a report's question with no line, a report with no question "
          "line, an empty one and an unquoted or undated entry in the person's list, or among the "
          "conversation thread's instructions, are each caught; "
          "recorded branches pass; a stranded one, a wrong-section one, "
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
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.waiting:
        return waiting_report(args.file)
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
        branches = unlanded(landing, args.days)
        missing = unrecorded(branches, text)
        questions = unasked(text)
        state = overgrown(text)
        other = ((questions or []) + unquoted(text) + (state or [])
                 + unquoted(text, INSTRUCTIONS_HEADING, "the conversation thread's instructions"))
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
    if bare:
        print(f'coordination_open_check: {bare} working call(s) carry no "overrule with" words; the digest '
              "shows them without, so add the words")
    return 1 if missing or other else 0


if __name__ == "__main__":
    sys.exit(main())
