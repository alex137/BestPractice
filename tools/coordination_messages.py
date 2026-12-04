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

    python3 tools/coordination_messages.py open --for alex

lists the questions put to that reader that no answer names yet, each with the words that answer it.

    python3 tools/coordination_messages.py spend --day 2026-01-02

sums what that day's messages say they spent, and says how many said "unknown" or nothing: a total with
unread parts is given as at least that much, never as the day's spend (practice:
check-says-what-it-could-not-read).

    python3 tools/coordination_messages.py --self-test      # against a scratch remote, never the real one
"""
import argparse
import hashlib
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import branch_store                                         # noqa: E402  the one piece of side-branch plumbing

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRANCH = "coordination-messages"
DIRECTORY = "messages"
STATUSES = ("landed", "blocked", "finding", "question", "answer", "note")
ROLES = ("worker", "reader", "coordinator", "thread", "person")
SHORT_ROLES = ("worker", "reader")                         # the roles whose reports are held to a length
MOST_WORDS = 150
FIELDS = ("at", "from", "role", "for", "task", "status", "answers", "answer_with", "spent", "slowed_by")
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


def self_test():
    def git(*args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout
    day = "-".join(("2026", "01", "02"))                   # assembled: a fixture's date, not a stamp
    base = {"from": "s-w1", "role": "worker", "for": "ana", "task": "count rows", "spent": "4.21",
            "slowed_by": "nothing"}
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
    assert parse("no header")[0] == {} and amount("$1,5") == 1.5 and amount("unknown") is None
    print("coordination_messages self-test: a message is one new file on its own branch, written without "
          "touching the checkout; a reader gets only what is theirs and later than a moment; a question is "
          "open until an answer names it; a day's spend is a sum that says what it could not read; a question "
          "with no answering words, an answer to nothing, an unknown status, a bad time or amount and a "
          "worker's report over its length are each refused, every reason at once; the same message twice is "
          "one file; and two checkouts writing at once both land")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--remote", default="origin")
    sub = parser.add_subparsers(dest="command")
    w = sub.add_parser("write", help="write one message")
    for flag in ("from", "role", "for", "task", "status", "spent", "slowed-by"):
        w.add_argument(f"--{flag}", required=True, dest=flag.replace("-", "_") + ("_" if flag in ("from", "for") else ""))
    w.add_argument("--answer-with")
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
    s = sub.add_parser("spend", help="what a day's messages say they spent")
    s.add_argument("--day")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.command:
        parser.error("say write, new, open or spend, or --self-test")
    st = store(str(ROOT), args.remote, args.branch)
    import precedent_time
    try:
        if args.command == "write":
            body = sys.stdin.read() if args.body_file == "-" else pathlib.Path(args.body_file).read_text(
                encoding="utf-8")
            fields = {"at": args.at or precedent_time.stamp(ROOT)[:16], "from": args.from_, "role": args.role,
                      "for": args.for_, "task": args.task, "status": args.status, "spent": args.spent,
                      "slowed_by": args.slowed_by, "answer_with": args.answer_with, "answers": args.answers}
            print(write(fields, body, st, args.most_words))
            return 0
        if args.command == "spend":
            print(spend_line(messages(st), args.day or precedent_time.stamp(ROOT)[:10]))
            return 0
        if args.since and not MOMENT.match(args.since):
            parser.error('--since is "YYYY-MM-DD HH:MM"')
        found = messages(st, since=getattr(args, "since", None))
        found = open_questions(found, args.for_) if args.command == "open" else [m for m in found
                                                                               if is_for(m, args.for_)]
        if not found:
            print("nothing open" if args.command == "open" else "nothing new")
        for m in found:
            print(render(m, m["body"]) if getattr(args, "full", False) else one_line(m))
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
