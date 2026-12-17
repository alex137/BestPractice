#!/usr/bin/env python3
"""Reports, questions and answers as one file each on a branch of their own, and what is new for a reader

Coordination messages (practice: coordinator-setup; plan: spec/COORDINATION_REPORTS_AND_PINNED_THREAD_PLAN.md).

A worker's report, a reader's verdict, a coordinator's ruling and the person's answer are each one small
file. Nobody relays them: whoever needs one reads it. They sit on a branch of their own (`coordination-messages`
unless --branch says otherwise), so a report is visible the moment it is written and not when its work lands,
and each is a new file, so two people's sessions writing at once never edit the same one (practice:
shared-index-is-a-directory). The working tree, the index and the checked-out branch are never touched
(tools/branch_store.py).

    python3 tools/coordination_messages.py write --from NAME --role worker --for alex --task "count rows" \\
        --status landed --spent 4.21 --slowed-by "the full check refused one abbreviation" --body-file report.md

writes one message and prints its id. --status is one of: landed, blocked, finding, question, answer, note.
A question carries --answer-with "the words that answer it". An answer carries --answers ID, the question's
id, and its body is the person's words, quoted and dated by whoever heard them. --spent is an amount in the
account's currency, or "unknown". --slowed-by is one line on what cost this work time, or "nothing": it is
the record a later session reads to improve the arrangement. A worker's or a reader's body is at most
--most-words words (150 unless said).

    python3 tools/coordination_messages.py new --for alex --since "2026-01-02 21:40"

lists what was written for that reader after that moment, oldest first, one line each; --full prints each
whole. A message is for a reader when its "for" names them or says "all". The moment is the time in the
message's own header, which is in the repository's zone (tools/precedent_time.py).

    python3 tools/coordination_messages.py digest --for coordinator --since "2026-01-02 21:40"

is the coordinator's read at each scheduled wake: one line per message written for it since that moment,
from the header and the body's first line (status, sender, task, held or missed against its prediction, the
figure, spend, answering words), then the count of each status, any that missed their prediction, how many
questions for the person are open, and the day's spend. No session reads the bodies unless a line calls for
it. A worker or reader sends the coordinator a message only for work held on it: status blocked (a
refusal, a ceiling reached), a finding, or a finished piece that cannot move until the coordinator acts;
everything else waits for the digest. The digest and `new` end with "Next --since", the moment the next
read starts from, taken from the newest header this read covered: it is copied from there, never typed, and
a wake that ran no read moves nothing. A worker's or reader's result (landed, finding,
blocked) carries --predicted (held, missed or none) and --figure (the one number, or "none"), and is refused
without them.

    python3 tools/coordination_messages.py open --for alex

lists the questions put to that reader that no answer names yet, each with the words that answer it.

    python3 tools/coordination_messages.py spend --day 2026-01-02

sums what that day's messages say they spent, and says how many said "unknown" or nothing: a total with
unread parts is given as at least that much, never as the day's spend (practice:
check-says-what-it-could-not-read).

    python3 tools/coordination_messages.py --seat-hook      # a PreToolUse hook (practice: coordinator-setup)

refuses a prompt that seats a session (create_session, create_trigger, update_trigger) or a send_message that
gives one a task, when it tells the receiver to report by direct message to the sender ("report to this
thread", "by send_message", "reply to me") and the repository's COORDINATION.md says in section 4 that reports
are kept as messages. The receiver obeys the prompt it was given, so a prompt from an older hand-written
pattern undoes the declared channel one session at a time. A prompt that names `coordination_messages.py write`
passes (its one-line send of an id is the declared nudge), as does a stop, a ruling with no task in it, and
anything in a repository that has not declared the channel. Fails open on anything it cannot read.

    python3 tools/coordination_messages.py --self-test      # against a scratch remote, never the real one
"""
import argparse
import datetime
import hashlib
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import branch_store                                         # noqa: E402  the one piece of side-branch plumbing

ROOT = pathlib.Path(__file__).resolve().parent.parent
# The branch this tool keeps its records on. Declared as RECORD_BRANCH so the engine reads it as a
# record that never lands, never as unlanded work (precedent_data_branches.declared_record_branches).
RECORD_BRANCH = "coordination-messages"
BRANCH = RECORD_BRANCH
DIRECTORY = "messages"
STATUSES = ("landed", "blocked", "finding", "question", "answer", "note")
ROLES = ("worker", "reader", "coordinator", "thread", "person")
SHORT_ROLES = ("worker", "reader")                         # the roles whose reports are held to a length
MOST_WORDS = 150
FIELDS = ("at", "from", "role", "for", "task", "status", "answers", "answer_with", "predicted", "figure", "spent",
          "slowed_by")
PREDICTED = ("held", "missed", "none")
RESULTS = ("landed", "finding", "blocked")                 # a worker's or reader's result: carries the two fields
README = ("# Coordination messages\n\nOne file for each report, question and answer, written by "
          "`tools/coordination_messages.py` and never edited. Nothing here is landed anywhere: this branch is "
          "the record.\n")
MOMENT = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")


class Refused(ValueError):
    """A message that may not be written, with the reason for the person who tried."""


def store(repo=None, remote="origin", branch=BRANCH):
    return branch_store.BranchStore(remote, branch, repo, ref=f"refs/coordination/{branch}", history=True,
                                    seed={"README.md": README})


def render(fields, body):
    """A message file's text: a header of the fields that are set, in a fixed order, then the body."""
    lines = [f"{k}: {str(fields[k]).strip()}" for k in FIELDS if fields.get(k)]
    return "---\n" + "\n".join(lines) + "\n---\n\n" + body.strip() + "\n"


def parse(text):
    """(fields, body) of a message file. A file with no header has no fields and is all body."""
    found = re.match(r"---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    if not found:
        return {}, text.strip()
    fields = {}
    for line in found.group(1).splitlines():
        key, _, value = line.partition(":")
        if key.strip() in FIELDS:
            fields[key.strip()] = value.strip()
    return fields, found.group(2).strip()


def checked(fields, body, most_words=MOST_WORDS):
    """The fields as they will be written, or Refused with what is missing. One reason at a time is no help
    to a session that has five wrong, so every reason is given at once."""
    wrong = []
    for key in ("at", "from", "role", "for", "task", "status", "spent", "slowed_by"):
        if not str(fields.get(key) or "").strip():
            wrong.append(f"no --{key.replace('_', '-')}" if key != "at" else "no time")
    if fields.get("at") and not MOMENT.match(fields["at"]):
        wrong.append('the time is not "YYYY-MM-DD HH:MM"')
    if fields.get("status") and fields["status"] not in STATUSES:
        wrong.append(f"--status is not one of {', '.join(STATUSES)}")
    if fields.get("role") and fields["role"] not in ROLES:
        wrong.append(f"--role is not one of {', '.join(ROLES)}")
    if fields.get("status") == "question" and not fields.get("answer_with"):
        wrong.append('a question needs --answer-with, the words that answer it')
    if fields.get("status") == "answer" and not fields.get("answers"):
        wrong.append("an answer needs --answers, the id of the question it answers")
    if fields.get("role") in SHORT_ROLES and fields.get("status") in RESULTS:
        if not str(fields.get("predicted") or "").strip():
            wrong.append('no --predicted: whether the result held or missed the task\'s prediction, or "none"')
        if not str(fields.get("figure") or "").strip():
            wrong.append('no --figure: the one number the work produced, or "none"')
    if fields.get("predicted") and fields["predicted"] not in PREDICTED:
        wrong.append(f"--predicted is not one of {', '.join(PREDICTED)}")
    if fields.get("status") != "question" and fields.get("answer_with"):
        wrong.append("--answer-with belongs to a question")
    spent = str(fields.get("spent") or "")
    if spent and spent != "unknown" and amount(spent) is None:
        wrong.append('--spent is neither an amount nor "unknown"')
    if any("\n" in str(v) for v in fields.values()):
        wrong.append("a header field runs over one line")
    if not body.strip():
        wrong.append("no body")
    elif fields.get("role") in SHORT_ROLES and len(body.split()) > most_words:
        wrong.append(f"the body is {len(body.split())} words, and a {fields['role']}'s is at most {most_words}")
    if wrong:
        raise Refused("; ".join(wrong))
    return {k: str(v).strip() for k, v in fields.items() if v}


def amount(text):
    """A spent figure as a number, or None when it is not one."""
    found = re.fullmatch(r"\s*[$€£]?\s*(\d+(?:[.,]\d+)?)\s*", str(text))
    return float(found.group(1).replace(",", ".")) if found else None


def name_for(fields, text):
    """The file's path: its month, then its minute, status and a short code of its content, so two messages
    of one minute differ and the names sort in the order they were written."""
    minute = re.sub(r"[^0-9]", "", fields["at"])
    code = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    return f"{DIRECTORY}/{fields['at'][:7]}/{minute}-{fields['status']}-{code}.md"


def write(fields, body, st, most_words=MOST_WORDS):
    """Write one message. Returns its id. An answer is refused when the question it names is not there."""
    fields = checked(fields, body, most_words)
    text = render(fields, body)
    path = name_for(fields, text)

    def add(tip):
        if fields["status"] == "answer" and fields["answers"] not in {m["id"] for m in messages(st, tip)}:
            raise Refused(f"no message {fields['answers']} to answer; `open --for NAME` lists the questions")
        return ({path: text}, []) if st.read(tip, path) is None else None
    st.transact(add, f"{fields['status']} from {fields['from']}: {fields['task']}"[:72])
    return pathlib.PurePosixPath(path).stem


def messages(st, tip=None, since=None):
    """Every message at the branch's tip, oldest first, as its fields with "id" and "body". With `since`, only
    files whose name says a later minute are read at all, so a long record costs what is new."""
    tip = tip or st.fetch()
    floor = re.sub(r"[^0-9]", "", since) if since else ""
    out = []
    for month in sorted(st.list(tip, DIRECTORY)):
        if floor and month.replace("-", "") < floor[:6]:
            continue
        for name in sorted(st.list(tip, f"{DIRECTORY}/{month}")):
            if not name.endswith(".md") or (floor and name[:12] <= floor[:12]):
                continue
            fields, body = parse(st.read(tip, f"{DIRECTORY}/{month}/{name}") or "")
            if fields.get("status"):
                out.append(dict(fields, id=name[:-3], body=body))
    return out


def is_for(message, reader):
    return not reader or message.get("for", "").lower() in (reader.lower(), "all")


def open_questions(found, reader=None):
    """The questions put to `reader` that no answer names."""
    answered = {m.get("answers") for m in found if m["status"] == "answer"}
    return [m for m in found if m["status"] == "question" and m["id"] not in answered and is_for(m, reader)]


def spend(found, day):
    """(the sum of what the day's messages say they spent, how many gave an amount, how many did not)."""
    total, told, untold = 0.0, 0, 0
    for m in found:
        if not m.get("at", "").startswith(day):
            continue
        value = amount(m.get("spent", ""))
        if value is None:
            untold += 1
        else:
            total, told = total + value, told + 1
    return total, told, untold


def spend_line(found, day):
    total, told, untold = spend(found, day)
    if not told and not untold:
        return f"**Spend today:** unknown; no message is dated {day}."
    if untold:
        return (f"**Spend today:** at least {total:,.2f}, from {told} message(s); {untold} more said "
                '"unknown", so this is not the day\'s total.')
    return f"**Spend today:** {total:,.2f}, from {told} message(s), each with its amount."


def one_line(m):
    first = (m["body"].splitlines() or [""])[0]
    words = f' Answer with "{m["answer_with"]}".' if m.get("answer_with") else ""
    return f'- {m["at"]} {m["status"]} from {m["from"]} ({m["task"]}), id {m["id"]}: {first}{words}'


def read_to(found, since=None):
    """The --since the next read starts from, taken from what this read covered and never from a clock or a
    typed moment: the newest message header at the tip, less one minute, so a message stamped in that same
    minute after this read is shown next time rather than lost (a line repeated beats a line missed). With
    nothing newer than `since`, it stays `since`. A wake that ran no read has no such line and moves nothing
    (Alex, 2026-12-17, relayed by the thread that heard him: "Make the batching a BestPractice?")."""
    newest = max((m.get("at", "") for m in found), default="")
    if not newest or (since and newest <= since):
        return since
    moment = (datetime.datetime.strptime(newest, "%Y-%m-%d %H:%M") - datetime.timedelta(minutes=1)
              ).strftime("%Y-%m-%d %H:%M")
    return max(moment, since) if since else moment


def next_since_line(found, since=None):
    moment = read_to(found, since)
    return (f'Next --since: "{moment}" (from this read; keep this line, never a typed time)' if moment else
            "Next --since: none yet (no message at the tip; the next read starts from the beginning)")


def digest(found, reader=None, since=None):
    """The coordinator's read at a wake: one line per message for `reader` since `since`, oldest first, from
    the headers and each body's first line alone, then the count of each status, the questions still open
    and the day's spend. A script, not a session, because the header is fixed: it prints the same digest
    every time and costs nothing (todo-2026-12-07-coordinator-reads-worker-reports-as-a-digest-not-one-
    message-each; Alex, 2026-12-07, relayed quoted by the thread that heard it: "build all three")."""
    mine = [m for m in found if is_for(m, reader) and (not since or m.get("at", "") > since)]
    out = [f"{len(mine)} message(s) for {reader or 'everyone'}"
           + (f" since {since}" if since else "") + (", oldest first:" if mine else ".")]
    for m in mine:
        first = (m["body"].splitlines() or [""])[0]
        first = first if len(first) <= 110 else first[:107] + "..."
        bits = [f"predicted {m['predicted']}" if m.get("predicted") else "",
                f"figure {m['figure']}" if m.get("figure") and m["figure"] != "none" else "",
                f"spent {m.get('spent', 'unknown')}",
                f'answer with "{m["answer_with"]}"' if m.get("answer_with") else ""]
        out.append(f"- {m['at'][11:] or m['at']} {m['status'].upper()} {m['from']} ({m['task']}): {first} "
                   f"[{'; '.join(b for b in bits if b)}] id {m['id']}")
    if mine:
        counts = {}
        for m in mine:
            counts[m["status"]] = counts.get(m["status"], 0) + 1
        out.append("By status: " + ", ".join(f"{n} {k}" for k, n in sorted(counts.items())))
        missed = [m["id"] for m in mine if m.get("predicted") == "missed"]
        if missed:
            out.append(f"Missed their prediction: {', '.join(missed)}; read these in full.")
    asked = open_questions(found, None)
    if asked:
        out.append(f"{len(asked)} question(s) for the person still open; they are on the page, not yours to "
                   "answer.")
    day = (mine[-1]["at"] if mine else (found[-1]["at"] if found else ""))[:10]
    if day:
        out.append(spend_line(found, day))
    out.append(next_since_line(found, since))
    return out


# The guard on the channel a seated session is told to report by (--seat-hook). Read for intent: each pattern
# is an instruction to send the report straight to the sender, and a negation just before it ("never by
# send_message") or a prompt that also names the message tool is not one.
DECLARED = re.compile(r"^\|\s*Reports[^|\n]*\bkept\s*\|\s*as messages\b", re.I | re.M)
DIRECT = [re.compile(p, re.I) for p in (
    r"\b(?:by|via|with|using|through|over)\s+`?send_message\b",
    r"\bsend_message\s+(?:me|back|to\s+(?:me|this|my|the\s+(?:thread|session|conversation)))\b",
    r"\b(?:report|reply|respond|write|answer|message)\s+(?:back\s+)?(?:only\s+|directly\s+)?to\s+"
    r"(?:this|my|the\s+(?:calling|sending|parent))\s+(?:thread|session|conversation|chat)\b",
    r"\b(?:reply|respond|report)\s+back\s+to\s+me\b",
    r"\breply\s+to\s+me\b",
    r"\bmessage\s+me\b",
    r"\bsend\s+me\s+(?:your|the|a)\s+(?:report|results?|findings|summary|update)\b",
    r"\breport\s+(?:back\s+)?(?:only\s+)?to\s+(?:https://claude\.ai/code/)?session_[A-Za-z0-9]{6,}",
)]
NEGATED = re.compile(r"\b(?:not|never|no longer|don't|do not|instead of|rather than)\b[^.\n]{0,40}$", re.I)
USES_MESSAGES = re.compile(r"coordination_messages\.py`?\s+write\b")
TASKS = re.compile(r"\b(?:your\s+(?:new\s+|next\s+)?(?:task|job|work)\b|task\s*:|new\s+task|re-?task|"
                   r"take\s+over|you\s+are\s+(?:now\s+)?the\b|start\s+(?:on|work)\b|next\s+unit\b)", re.I)
STOP = re.compile(r"^\W*(?:stop|halt|pause|cancel|land your state and stop)\b", re.I)
SEATING = ("create_session", "create_trigger", "update_trigger")


def declared(handover_text):
    """True when the handover file's section 4 says reports are kept as messages."""
    return bool(DECLARED.search(handover_text or ""))


def direct_report(text):
    """-> the words that tell the receiver to report by direct message to the sender, or None."""
    flat = re.sub(r"\s+", " ", text or "")
    if USES_MESSAGES.search(flat):
        return None
    for pattern in DIRECT:
        for m in pattern.finditer(flat):
            if not NEGATED.search(flat[max(0, m.start() - 60):m.start()]):
                return m.group(0)
    return None


def seat_refusal(tool, text, handover_text):
    """-> why this call is refused, or None. `tool` is the tool's name, any server prefix."""
    kind = tool.rsplit("__", 1)[-1]
    if kind not in SEATING + ("send_message",) or not declared(handover_text):
        return None
    if kind == "send_message":
        body = [l for l in (text or "").splitlines() if l.strip() and not l.startswith("Sent automatically by")]
        if not body or STOP.match(body[0]) or not TASKS.search(text):
            return None                                     # a stop or a ruling sent down is not a seat
    words = direct_report(text)
    if not words:
        return None
    return (f'coordinator-setup: this tells the session to report by direct message ("{words}"), but '
            "COORDINATION.md section 4 says reports, questions and answers are kept as messages here, and each "
            "direct report wakes the sender and reaches the person as a relay. Tell it instead to write each "
            "report as a message for you:\n  python3 tools/coordination_messages.py write --from <its name> "
            "--role worker --for <your name> --task <the task> --status <landed|blocked|finding|question> "
            "--spent <amount> --slowed-by <one line> --body-file <file>\nand to send you one line with the "
            "message's id only for what section 4 lists (something reserved for the person, a refusal, a run "
            "ready to start, a machine past its limit, the landing branch moving). Read what it wrote with "
            "`coordination_messages.py new --for <your name> --since <moment>` on a timer while it runs. A stop "
            "or a ruling with no task in it is not refused.")


def seat_hook():
    """The PreToolUse hook: exit 2 with the reason on a refused call, 0 on everything else."""
    import json
    import os
    try:
        payload = json.load(sys.stdin)
        tool = str(payload.get("tool_name") or "")
        given = payload.get("tool_input") or {}
        text = str(given.get("prompt") or given.get("message") or "")
        root = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or ROOT)
        handover = (root / "COORDINATION.md").read_text(encoding="utf-8")
    except (ValueError, OSError, AttributeError):
        return 0
    why = seat_refusal(tool, text, handover)
    if why:
        print(why, file=sys.stderr)
        return 2
    return 0


def self_test():
    def git(*args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout
    day = "-".join(("2026", "01", "02"))                   # assembled: a fixture's date, not a stamp
    base = {"from": "s-w1", "role": "worker", "for": "ana", "task": "count rows", "spent": "4.21",
            "slowed_by": "nothing", "predicted": "held", "figure": "12"}
    with tempfile.TemporaryDirectory() as td:
        remote, clone = pathlib.Path(td) / "remote.git", pathlib.Path(td) / "clone"
        git("init", "--quiet", "--bare", str(remote))
        git("init", "--quiet", str(clone))
        git("remote", "add", "origin", str(remote), cwd=clone)
        for key, value in (("user.name", "t"), ("user.email", "t@example.com")):
            git("config", key, value, cwd=clone)            # a test machine may have no identity of its own
        git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "--quiet", "--allow-empty",
            "-m", "start", cwd=clone)
        before = git("rev-parse", "HEAD", cwd=clone)
        st = store(str(clone))
        first = write(dict(base, at=f"{day} 10:00", status="landed"), "The count is 12.", st)
        asked = write(dict(base, at=f"{day} 10:05", status="question", answer_with="Yes, run it"),
                      "Run the second count?", st)
        write(dict(base, at=f"{day} 10:06", status="blocked", spent="unknown", **{"for": "ben"}),
              "No access to the store.", st)
        found = messages(st)
        assert [m["status"] for m in found] == ["landed", "question", "blocked"] and found[0]["id"] == first
        assert [m["id"] for m in messages(st, since=f"{day} 10:00")] == [m["id"] for m in found[1:]]
        assert messages(st, since=f"{day} 10:06") == []     # only what is later than the moment
        assert [m["id"] for m in found if is_for(m, "ANA")] == [first, asked]     # each reader reads their own
        assert [m["id"] for m in open_questions(found, "ana")] == [asked] and open_questions(found, "ben") == []
        assert 'Answer with "Yes, run it".' in one_line(found[1])
        assert spend(found, day) == (8.42, 2, 1) and "at least 8.42" in spend_line(found, day)
        assert "unknown; no message" in spend_line(found, "1999-01-01")
        write({"at": f"{day} 11:00", "from": "s-thread", "role": "thread", "for": "all", "task": "count rows",
               "status": "answer", "answers": asked, "spent": "0", "slowed_by": "nothing"},
              f'Ana, {day} 10:59: "Yes, run it"', st)
        assert open_questions(messages(st), "ana") == []    # an answered question is no longer open
        for bad, why in ((dict(base, at=f"{day} 12:00", status="question"), "needs --answer-with"),
                         (dict(base, at=f"{day} 12:00", status="answer", answers="no-such-id"), "no message"),
                         (dict(base, at=f"{day} 12:00", status="done"), "--status is not one of"),
                         (dict(base, at="noon", status="note"), "the time is not"),
                         (dict(base, at=f"{day} 12:00", status="note", spent="a little"), "--spent is neither")):
            try:
                write(bad, "Text.", st)
            except Refused as err:
                assert why in str(err), (why, str(err))
            else:
                raise AssertionError(f"written, and it should not have been: {why}")
        try:
            write(dict(base, at=f"{day} 12:00", status="note"), "word " * 151, st)
        except Refused as err:
            assert "151 words" in str(err)
        else:
            raise AssertionError("a worker's report of 151 words was written")
        write(dict(base, at=f"{day} 12:00", status="note", role="coordinator"), "word " * 151, st)   # not held
        try:
            checked({"status": "question"}, "")
        except Refused as err:
            assert str(err).count(";") >= 6                 # every reason at once
        assert len(messages(st)) == 5 and write(dict(base, at=f"{day} 10:00", status="landed"),
                                                "The count is 12.", st) == first       # the same message, once
        assert len(messages(st)) == 5
        assert git("rev-parse", "HEAD", cwd=clone) == before and git("status", "--porcelain", cwd=clone) == ""
        assert git("ls-remote", "--heads", "origin", BRANCH, cwd=clone).strip()
        other = pathlib.Path(td) / "other"
        git("clone", "--quiet", str(remote), str(other))    # a second person's checkout, writing at once
        for key, value in (("user.name", "u"), ("user.email", "u@example.com")):
            git("config", key, value, cwd=other)
        theirs = store(str(other))
        stale = theirs.fetch()
        write(dict(base, at=f"{day} 13:00", status="note"), "From the first checkout.", st)
        write(dict(base, at=f"{day} 13:00", status="note", **{"from": "s-w2"}), "From the second.", theirs)
        assert stale != theirs.fetch() and len(messages(theirs)) == 7      # both are there; neither was lost
        for bad, why in ((dict(base, at=f"{day} 14:00", status="landed", predicted=None), "no --predicted"),
                         (dict(base, at=f"{day} 14:00", status="finding", figure=""), "no --figure"),
                         (dict(base, at=f"{day} 14:00", status="landed", predicted="maybe"), "--predicted is not")):
            try:
                checked(bad, "Text.")
            except Refused as err:
                assert why in str(err), (why, str(err))
            else:
                raise AssertionError(f"accepted, and it should not have been: {why}")
        checked(dict(base, at=f"{day} 14:00", status="note", predicted=None, figure=None), "A note needs neither.")
        checked(dict(base, at=f"{day} 14:00", status="landed", role="coordinator", predicted=None, figure=None),
                "A coordinator's landing needs neither.")
        write(dict(base, at=f"{day} 14:10", status="finding", predicted="missed", figure="9", **{"for": "all"}),
              "The count came out 9, not 12.\nDetail on the second line.", st)
        told = digest(messages(st), "coordinator", f"{day} 12:30")
        assert told[0].startswith("1 message(s) for coordinator since") and "FINDING s-w1" in told[1]
        assert "predicted missed; figure 9" in told[1] and "Detail on the second line" not in told[1]
        assert any(l.startswith("Missed their prediction") for l in told) and told[-2].startswith("**Spend today:**")
        assert told[-1] == f'Next --since: "{day} 14:09" (from this read; keep this line, never a typed time)'
        assert read_to(messages(st), f"{day} 23:00") == f"{day} 23:00"      # nothing newer: it does not move
        assert read_to([{"at": "2026-12-17 10:00"}]) == "2026-12-17 09:59" and read_to([]) is None
        assert digest(messages(st), "coordinator", f"{day} 23:00")[0] == "0 message(s) for coordinator since " \
            f"{day} 23:00."
        whole = digest(messages(st), "ana")
        assert any('answer with "Yes, run it"' in l for l in whole)
    assert parse("no header")[0] == {} and amount("$1,5") == 1.5 and amount("unknown") is None
    row = "| Reports, questions and answers are kept | as messages, one file each on the branch |\n"
    relayed = "| Reports, questions and answers are kept | relayed by the coordinator |\n"
    header = "Sent automatically by the session \"t\" (session_01AbCdEfGh). Nobody typed this.\n"
    refused = [
        ("mcp__S__create_session", header + "Rent the machine. Report to this thread only, by send_message."),
        ("mcp__any__create_session", header + "When it is done, reply to me with the figure."),
        ("mcp__S__create_trigger", header + "Rebuild the page and send_message me the link."),
        ("mcp__S__send_message", header + "Your new task: count gap 3. Report back to me when done."),
        ("mcp__S__create_session", header + "You take the seat. Report to session_01AbCdEfGh when landed."),
    ]
    for tool, text in refused:
        assert seat_refusal(tool, text, row), (tool, text)
        assert seat_refusal(tool, text, relayed) is None, ("no declared channel, nothing refused", text)
    assert "coordination_messages.py write" in seat_refusal(*refused[0], row)
    passed = [
        ("mcp__S__create_session", header + "Write each report with coordination_messages.py write --for thread, "
                                            "and send_message me its id only if blocked."),
        ("mcp__S__create_session", header + "Never report to this thread by send_message: write a message."),
        ("mcp__S__send_message", header + "Stop. Land your state and reply to me when stopped."),
        ("mcp__S__send_message", header + "Ruling: gap 3 goes first. Reply to me if that conflicts."),
        ("mcp__S__send_later", header + "Report to this thread by send_message."),
        ("mcp__S__create_session", header + "Role: coordinator. You report to me and to nobody else."),
    ]
    for tool, text in passed:
        assert seat_refusal(tool, text, row) is None, (tool, text)
    print("coordination_messages self-test: a message is one new file on its own branch, written without "
          "touching the checkout; a reader gets only what is theirs and later than a moment; a question is "
          "open until an answer names it; a day's spend is a sum that says what it could not read; a question "
          "with no answering words, an answer to nothing, an unknown status, a bad time or amount and a "
          "worker's report over its length are each refused, every reason at once; the same message twice is "
          "one file; two checkouts writing at once both land; a worker's or reader's result without --predicted "
          "or --figure is refused; and the digest gives one line per new message from its header, the misses "
          "named, and the day's spend; and where section 4 declares messages, a seating prompt or a re-tasking "
          "message that says to report by direct message is refused, while one naming the message tool, a "
          "negated one, a stop, a ruling, a self-reminder, a bare \"report to me\" and any repository without "
          "the declared row pass")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--seat-hook", action="store_true", help="run as a PreToolUse hook on create_session, "
                        "create_trigger, update_trigger and send_message")
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--remote", default="origin")
    sub = parser.add_subparsers(dest="command")
    w = sub.add_parser("write", help="write one message")
    for flag in ("from", "role", "for", "task", "status", "spent", "slowed-by"):
        w.add_argument(f"--{flag}", required=True, dest=flag.replace("-", "_") + ("_" if flag in ("from", "for") else ""))
    w.add_argument("--answer-with")
    w.add_argument("--predicted", choices=PREDICTED,
                   help="a worker's or reader's result: held or missed against its task's prediction, or none")
    w.add_argument("--figure", help='a worker\'s or reader\'s result: the one number it produced, or "none"')
    w.add_argument("--answers")
    w.add_argument("--at", help='the time, "YYYY-MM-DD HH:MM" in the repository\'s zone; now when not given')
    w.add_argument("--body-file", required=True, help='the body\'s file, or "-" for standard input')
    w.add_argument("--most-words", type=int, default=MOST_WORDS)
    n = sub.add_parser("new", help="what was written for a reader after a moment")
    n.add_argument("--for", dest="for_")
    n.add_argument("--since")
    n.add_argument("--full", action="store_true")
    o = sub.add_parser("open", help="the questions no answer names yet")
    o.add_argument("--for", dest="for_")
    d = sub.add_parser("digest", help="one line per message since a moment, from the headers: the coordinator's "
                                      "read at each wake")
    d.add_argument("--for", dest="for_", default="coordinator")
    d.add_argument("--since")
    s = sub.add_parser("spend", help="what a day's messages say they spent")
    s.add_argument("--day")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.seat_hook:
        return seat_hook()
    if not args.command:
        parser.error("say write, new, open, digest or spend, or --self-test")
    st = store(str(ROOT), args.remote, args.branch)
    import precedent_time
    try:
        if args.command == "write":
            body = sys.stdin.read() if args.body_file == "-" else pathlib.Path(args.body_file).read_text(
                encoding="utf-8")
            fields = {"at": args.at or precedent_time.stamp(ROOT)[:16], "from": args.from_, "role": args.role,
                      "for": args.for_, "task": args.task, "status": args.status, "spent": args.spent,
                      "slowed_by": args.slowed_by, "answer_with": args.answer_with, "answers": args.answers,
                      "predicted": args.predicted, "figure": args.figure}
            print(write(fields, body, st, args.most_words))
            return 0
        if args.command == "spend":
            print(spend_line(messages(st), args.day or precedent_time.stamp(ROOT)[:10]))
            return 0
        if getattr(args, "since", None) and not MOMENT.match(args.since):
            parser.error('--since is "YYYY-MM-DD HH:MM"')
        if args.command == "digest":
            print("\n".join(digest(messages(st), args.for_, args.since)))
            return 0
        read = found = messages(st, since=getattr(args, "since", None))
        found = open_questions(found, args.for_) if args.command == "open" else [m for m in found
                                                                               if is_for(m, args.for_)]
        if not found:
            print("nothing open" if args.command == "open" else "nothing new")
        for m in found:
            print(render(m, m["body"]) if getattr(args, "full", False) else one_line(m))
        if args.command == "new":
            print(next_since_line(read, getattr(args, "since", None)))
        return 0
    except Refused as err:
        print(f"coordination_messages: not written: {err}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as err:
        print("coordination_messages: git refused, so nothing was written or read: "
              f"{(err.stderr or '').strip() or err}. A commit needs a name and an email: set git's user.name "
              "and user.email in this checkout.", file=sys.stderr)
        return 2
    except (branch_store.Unreachable, OSError) as err:
        print(f"coordination_messages: could not read or write the messages branch, so nothing here is a "
              f"count of what is there: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
