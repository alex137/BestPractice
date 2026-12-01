#!/usr/bin/env python3
"""Contract: reads one repository's handover file, and with --page that repository's remote address and branch
from git; prints a verdict or a digest, and with --page writes the one HTML file it is told to and notes it
for the publish check; exits 1 when the verdict is "hand over" or "start a
successor", 2 when the file or a declared number cannot be read, 0 otherwise.

The conversation thread runs it (practice: coordinator-setup), so that four things it used to carry in its
head come from the file instead. It reads this repository's handover file and no other repository's.

    python3 tools/coordination_status.py --size 212000        # or --size unknown

--size takes the coordinator's context size as the conversation thread just read it from outside, sets it
against the mark the Limits table declares on its "hands over at" row, and prints the line the reply carries:
"**Coordinator size:** 212,000 of 250,000 tokens; carry on." Past the mark the line ends "hand over now." and
the exit is 1. A size that was not read is passed as "unknown", printed as unknown, and exits 1: an unread
size is never a pass.

    python3 tools/coordination_status.py --own-size 180000    # or --own-size unknown

--own-size takes the conversation thread's OWN context size, read from the same session record, and sets it
against the Limits row "Conversation thread hands itself over at". It prints "**Thread size:** 180,000 of
250,000 tokens; carry on."; past the mark the line ends with the hand-over's four steps and the exit is 1. The
thread runs it at every reply that relays a landing and at least once in an hour of activity, and gives both
flags in one run. An unread size is "unknown" and exits 1, as above.

    python3 tools/coordination_status.py --quiet 75

--quiet takes the minutes since the coordinator last did anything and sets them against the Limits row
"quiet longer than". Past it: do not wake the coordinator, start a successor from the handover file. Exit 1.

    python3 tools/coordination_status.py --away [--since "2026-01-02 21:40"]

--away lists the working calls made since the person last wrote, one line each with the words that overrule
it, largest first. "Since" is the "The person last wrote" line of the file unless --since gives another. A
call's size is the word large, medium or small in its entry; one that says none sorts last and is still shown.
A call with no date is shown too, marked undated, never dropped.

    python3 tools/coordination_status.py --page OUT.html

--page builds one self-contained page from the handover file: what is open for the person with the
words that answer each, the calls made while they were away with the words that overrule each, what landed
since they last wrote, what is running with its ceilings and due time, the day's spend and any ceiling
passed, and an "as of" time in the person's zone (tools/precedent_time.py). No script, no outside file, no
network. The page is generated and never edited by hand (practice: generated-artifact-provenance): it carries
a build code taken from what it shows, and the tool says whether that differs from the page already at OUT,
which is how the conversation thread knows whether its reply opens with the link. It prints the page's size
in bytes, because a harness that makes a session read a page before publishing charges for that size.
Two things it reads besides the file, both for the page alone: the repository's remote and checked-out branch
from git, so that a link to a file in the repository leads somewhere when the page is read outside it; and it
notes the page it wrote with tools/artifact_publish_gate.py, which is what lets the publish check pass a
page no document stands behind. The page is published unedited, within the hour.

    python3 tools/coordination_status.py --self-test
"""
import argparse
import hashlib
import html
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import coordination_open_check as check                    # noqa: E402  the one reader of the file's sections

ROOT = check.ROOT
WHO_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?who talks to whom\b", re.I)
LANDED_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?landed since\b", re.I)
SPEND_TABLE = re.compile(r"\|\s*Day\s*\|.*?(?=\n\s*\n|\Z)", re.I | re.S)
PASSED = re.compile(r"\*\*Ceilings passed,?\*\*(.*?)(?=\n\s*\n|\Z)", re.I | re.S)
LAST_WROTE = re.compile(r"the person last wrote\W*?(\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?)", re.I)
MOMENT = re.compile(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?")
SIZES = ("large", "medium", "small")
OWN_MARK = r"thread hands itself over at"
PAGE_CODE = re.compile(r'data-build="([0-9a-f]+)"')


def size_line(read, mark):
    """(the reply's line, True when the coordinator hands over). `read` is a count or None for unread."""
    if read is None:
        return (f"**Coordinator size:** unknown of {mark:,} tokens; not read, so read it before the next "
                "message to the coordinator.", True)
    over = read >= mark
    return (f"**Coordinator size:** {read:,} of {mark:,} tokens; "
            + ("hand over now." if over else "carry on."), over)


def own_size_line(read, mark):
    """(the reply's line for the conversation thread's own size, True when it hands itself over)."""
    if read is None:
        return (f"**Thread size:** unknown of {mark:,} tokens; not read, so read it before the next reply.",
                True)
    over = read >= mark
    return (f"**Thread size:** {read:,} of {mark:,} tokens; "
            + ("hand over now: land your section of the handover file, start your successor, tell the "
               "coordinator its address, and open this reply with the line and the link."
               if over else "carry on."), over)


def count_or_none(given):
    """(True when `given` is a count or "unknown", the count or None)."""
    digits = re.sub(r"[,_\s]", "", given)
    return digits.isdigit() or digits.lower() == "unknown", int(digits) if digits.isdigit() else None


def quiet_line(minutes, most):
    """(what to do with a coordinator quiet this long, True when a successor starts)."""
    if minutes > most:
        return (f"Quiet {minutes} minutes against the {most} declared: do not wake this coordinator. Start a "
                "successor from the handover file with the successor prompt, then archive this one.", True)
    return f"Quiet {minutes} minutes against the {most} declared: wake it with one complete message.", False


def table(part, key=None):
    """The rows of the first table in `part` as dicts by header, starter rows left out."""
    lines = [l for l in (part or "").splitlines() if l.lstrip().startswith("|")]
    if key:
        lines = lines[next((i for i, l in enumerate(lines) if re.search(key, l, re.I)), len(lines)):]
    if len(lines) < 3:
        return []
    head = check.cells(lines[0])
    return [dict(zip(head, check.cells(l))) for l in lines[2:] if not check.PLACEHOLDER.search(l)]


def last_wrote(text):
    found = LAST_WROTE.search(check.section(text, WHO_HEADING) or "")
    return found.group(1).replace("T", " ") if found else None


def calls(text, since):
    """Working calls made after `since`, largest first then newest: (size, when, call, overruling words)."""
    out = []
    for entry in check.entries(check.section(text, check.CALLS_HEADING)):
        head = re.match(r"\*\*(.+?)\*\*", entry)
        label = head.group(1) if head else entry[:80]
        bracket = re.search(r"\(([^()]*)\)", label)
        what = label[:bracket.start()].strip(" .") if bracket else label.strip(" .")
        when = MOMENT.search(bracket.group(1) if bracket else entry)
        when = when.group().replace("T", " ") if when else None
        if since and when and when <= since[:len(when)]:
            continue
        size = next((s for s in SIZES if re.search(r"\b" + s + r"\b", bracket.group(1) if bracket else "",
                                                   re.I)), None)
        words = check.OVERRULE.search(entry)
        out.append((size, when, what, words.group(1) if words else None))
    rank = lambda c: (SIZES.index(c[0]) if c[0] else len(SIZES))
    out.sort(key=lambda c: c[1] or "", reverse=True)
    return sorted(out, key=rank)


def away_lines(text, since):
    found = calls(text, since)
    head = (f"{len(found)} working call(s) made since you last wrote"
            + (f" ({since})" if since else " (no time recorded, so every call still open is listed)")
            + ("" if not found else ", largest first; say the quoted words to overrule one:"))
    return [head] + [f"- {size or 'size not said'}: {what} ({when or 'undated'}). "
                     + (f'Overrule with "{words}".' if words else "No overruling words recorded.")
                     for size, when, what, words in found]


def landed(text, since):
    rows = table(check.section(text, LANDED_HEADING))
    keep = []
    for row in rows:
        values = list(row.values())
        when = MOMENT.search(values[0] if values else "")
        if since and when and when.group().replace("T", " ") <= since[:len(when.group())]:
            continue
        keep.append(values)
    return keep


INLINE = re.compile(r"\[([^\]]+)\]\(([^\s)]+)\)|(https?://[^\s)>`]+)|`([^`]+)`|\*\*(.+?)\*\*")
CLOSING = ".,;:!?"                                         # punctuation that ends a sentence, not an address


def inline(text, base=None):
    """A handover line as HTML: escaped, with its links, bold and code kept. Nothing else is read as markup.

    A link written the usual way, [words](address), is a link whatever the address. One to a file in the
    repository is joined to `base`, the repository's own web address, because the page is read outside the
    repository; with no base it is the words and the path, never a link that leads nowhere. A bare address
    stops before the comma or full stop that follows it."""
    out, last = [], 0
    for m in INLINE.finditer(text):
        out.append(html.escape(text[last:m.start()]))
        end = m.end()
        if m.group(2):
            address = m.group(2)
            if not re.match(r"(?:https?:|mailto:)", address):
                address = (base.rstrip("/") + "/" + address.lstrip("./")) if base and not address.startswith(
                    ("#", "/", "..")) else None
            if address:
                out.append(f'<a href="{html.escape(address, quote=True)}">{html.escape(m.group(1))}</a>')
            else:
                out.append(f"{html.escape(m.group(1))} (<code>{html.escape(m.group(2))}</code>)")
        elif m.group(3):
            address = m.group(3).rstrip(CLOSING)
            end = m.start() + len(address)
            out.append(f'<a href="{html.escape(address, quote=True)}">link</a>')
        elif m.group(4):
            out.append(f"<code>{html.escape(m.group(4))}</code>")
        else:
            out.append(f"<strong>{inline(m.group(5), base)}</strong>")
        last = end
    return "".join(out) + html.escape(text[last:])


def web_base(remote, branch):
    """The address a file's path is joined to, from the repository's remote and the branch checked out; None
    when either is unknown or the remote is not one whose file addresses this knows how to write."""
    found = re.search(r"(?:github\.com[:/]|/git/)([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", (remote or "").strip())
    if not found or not branch or branch == "HEAD":
        return None
    return f"https://github.com/{found.group(1)}/{found.group(2)}/blob/{branch}/"


def block(title, items, empty):
    body = ("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>") if items else f"<p class=q>{empty}</p>"
    return f"<section><h2>{html.escape(title)} <span class=n>{len(items)}</span></h2>{body}</section>"


def page_body(text, repository, base=None):
    """The page's content, with no clock in it, so the same handover file always builds the same body."""
    plain, inline = globals()["inline"], (lambda t: plain(t, base))
    since = last_wrote(text)
    waits = [f"{inline(item)}"
             + (f'<div class=a>Answer with: <q>{html.escape(answer)}</q></div>' if answer != "not said" else "")
             for item, _since, _link, answer in check.waiting_rows(text)]
    away = [f"<span class=s>{html.escape(size or 'size not said')}</span> {inline(what)} "
            f"<span class=q>({html.escape(when or 'undated')})</span>"
            + (f'<div class=a>Overrule with: <q>{html.escape(words)}</q></div>' if words else "")
            for size, when, what, words in calls(text, since)]
    done = [" &middot; ".join(inline(v) for v in row if v) for row in landed(text, since)]
    running = [" &middot; ".join(f"{html.escape(k)}: {inline(v)}" for k, v in row.items() if v)
               for row in table(check.section(text, check.RUNNING_HEADING))]
    limits = check.section(text, check.LIMITS_HEADING) or ""
    days = table(SPEND_TABLE.search(limits).group() if SPEND_TABLE.search(limits) else "")
    spend = [" &middot; ".join(f"{html.escape(k)}: {inline(v)}" for k, v in days[-1].items() if v)] if days else []
    passed = PASSED.search(limits)
    passed = " ".join(passed.group(1).split()).split(":", 1)[-1].strip() if passed else ""
    if passed and not check.PLACEHOLDER.search(passed) and passed.lower().strip(" .`") != "none yet":
        spend.append("Ceilings passed: " + inline(passed))
    return (f"<h1>What needs you in {html.escape(repository)}</h1>"
            f"<p class=q>This repository only. You last wrote: {html.escape(since or 'not recorded')}.</p>"
            + block("Open for you", waits, "Nothing waits on you.")
            + block("Calls made while you were away", away, "None since you last wrote.")
            + block("Landed since you last wrote", done, "Nothing has landed since.")
            + block("Running now", running, "Nothing is running.")
            + block("Spend today", spend, "No figure recorded yet."))


STYLE = ("<style>:root{--bg:#fff;--fg:#1a1a1a;--dim:#666;--line:#ddd;--mark:#f3f0e8}"
         "@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#161616;--fg:#eee;--dim:#aaa;"
         "--line:#333;--mark:#2a2720}}:root[data-theme=dark]{--bg:#161616;--fg:#eee;--dim:#aaa;--line:#333;"
         "--mark:#2a2720}body{background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif;"
         "max-width:46rem;margin:0 auto;padding:16px}h1{font-size:1.4rem}h2{font-size:1.05rem;"
         "border-top:1px solid var(--line);padding-top:.8rem}.n{color:var(--dim);font-weight:normal}"
         ".q,footer{color:var(--dim)}.a{background:var(--mark);padding:.2rem .5rem;margin:.2rem 0}"
         ".s{font-size:.8rem;text-transform:uppercase;color:var(--dim)}li{margin:.5rem 0}"
         "a{color:inherit}code{font-size:.9em}</style>")


def build_page(text, repository, as_of, base=None):
    """(the whole page, its build code). The code is taken from the body alone, never from the clock."""
    body = page_body(text, repository, base)
    try:
        import typography
        body = typography.smarten_html(body)
    except Exception:                                      # the page still builds, with plain quotes
        pass
    code = hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            '<meta name=viewport content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(repository)}: needs you</title>{STYLE}</head>"
            f'<body data-build="{code}">{body}<footer><p>As of {html.escape(as_of)}. Built from the '
            f"handover file by a tool, never by hand; build {code}.</p></footer></body></html>\n", code)


def self_test():
    assert size_line(212000, 250000) == ("**Coordinator size:** 212,000 of 250,000 tokens; carry on.", False)
    assert size_line(316000, 250000)[0].endswith("hand over now.") and size_line(250000, 250000)[1]
    assert size_line(None, 250000)[1] and "unknown of 250,000" in size_line(None, 250000)[0]
    assert own_size_line(180000, 250000) == ("**Thread size:** 180,000 of 250,000 tokens; carry on.", False)
    assert own_size_line(450000, 250000)[1] and "hand over now: land your" in own_size_line(450000, 250000)[0]
    assert own_size_line(None, 250000)[1] and "unknown of 250,000" in own_size_line(None, 250000)[0]
    assert count_or_none("212,000") == (True, 212000) and count_or_none("unknown") == (True, None)
    assert count_or_none("about 200k") == (False, None)
    assert quiet_line(75, 60)[1] and not quiet_line(60, 60)[1]
    day = "-".join(("2026", "01", "02"))                   # assembled: a fixture's date, not a stamp
    text = (f"## 1. Who Talks to Whom\n- **The person last wrote:** `{day} 21:40`\n"
            "## 2. Workers Running Now\n| Session | Task | Due |\n|---|---|---|\n| s1 | count rows | 23:00 |\n"
            "| `<address>` | `<task>` | `<due>` |\n"
            "## 4. Limits\n| Limit | Value |\n|---|---|\n| Conversation thread hands itself over at | 300,000 tokens |\n"
            "| Coordinator hands over at | 250,000 tokens |\n"
            "| A coordinator quiet longer than | 60 minutes |\n\n**Ceilings passed,** each named: `<none yet>`.\n\n"
            "| Day | Total |\n|---|---|\n| d1 | unknown: one worker not read |\n"
            f'## 8. Open for the Person\n- R2: which of two, since {day}; answer with "the first"\n'
            "## 9. Working Calls, Open to Overruling\n"
            f'- **Small model for counts (coordinator, {day} 22:10; small).** Cheaper. Open to overruling; '
            'overrule with "use the large model".\n'
            f'- **Hold the second run (coordinator, {day} 23:05; large).** Open to overruling; overrule with '
            '"start the second run".\n'
            f"- **An early call (coordinator, {day} 09:00; large).** Open to overruling.\n"
            "- **A call nobody dated.** Open to overruling.\n"
            f"## 12. Landed Since the Person Last Wrote\n| When | What | Link |\n|---|---|---|\n"
            f"| {day} 22:30 | the count | https://example.com/c1 |\n| {day} 08:00 | old | https://example.com/c0 |\n")
    assert check.declared(text, OWN_MARK) == 300000        # each mark is read from its own row, in any order
    assert check.declared(text, r"hands over at") == 250000 and check.declared(text, r"quiet longer") == 60
    assert last_wrote(text) == day + " 21:40"
    found = calls(text, last_wrote(text))
    assert [c[2] for c in found] == ["Hold the second run", "Small model for counts", "A call nobody dated"]
    assert found[0][3] == "start the second run" and found[2][1] is None
    assert len(calls(text, None)) == 4 and len(landed(text, last_wrote(text))) == 1
    lines = away_lines(text, last_wrote(text))
    assert lines[0].startswith("3 working call(s)") and 'Overrule with "start the second run".' in lines[1]
    page, code = build_page(text, "a-repository", "then")
    again, same = build_page(text, "a-repository", "later")
    assert code == same and page != again                  # the clock moves the page, never its build code
    assert build_page(text.replace("which of two", "which of three"), "a-repository", "then")[1] != code
    assert "<script" not in page and "http" not in STYLE and PAGE_CODE.search(page).group(1) == code
    assert "the first" in page and "count rows" in page and "the count" in page and ">old<" not in page
    assert "unknown: one worker not read" in page and "An early call" not in page
    assert inline("a <b> [x](https://example.com/a?b=1&c=2)") == \
        'a &lt;b&gt; <a href="https://example.com/a?b=1&amp;c=2">x</a>'
    assert inline("see https://example.com/c1, then wait.") == \
        'see <a href="https://example.com/c1">link</a>, then wait.'     # the comma is not the address's
    assert inline("at https://example.com/c2.") == 'at <a href="https://example.com/c2">link</a>.'
    there = web_base("https://github.com/someone/a-repository.git", "a-branch")
    assert there == "https://github.com/someone/a-repository/blob/a-branch/"
    assert web_base("http://proxy@127.0.0.1:9/git/someone/a-repository", "b") == there.replace("a-branch", "b")
    assert web_base("https://example.com/x/y", "b") is None and web_base(there, "HEAD") is None
    assert inline("[the note](notes/one.md)", there) == f'<a href="{there}notes/one.md">the note</a>'
    assert inline("[the note](notes/one.md)") == "the note (<code>notes/one.md</code>)"   # no base, no dead link
    assert inline("**[bold](https://example.com/b)**") == '<strong><a href="https://example.com/b">bold</a></strong>'
    linked = build_page(text.replace("R2: which of two", "R2: [which of two](notes/q.md)"), "a-repository",
                        "then", there)[0]
    assert f'<a href="{there}notes/q.md">which of two</a>' in linked
    print("coordination_status self-test: a size under, at and past the mark and an unread one each read as "
          "written, for the coordinator and for the conversation thread's own, each against its own row; a quiet past the declared minutes starts a successor; calls since the person last wrote "
          "come largest first with their overruling words, an undated one kept; the page shows what waits, "
          "what landed since and what runs, carries no script, and its build code moves with its content "
          "and not with the clock")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--file", default="COORDINATION.md")
    parser.add_argument("--size", metavar="TOKENS", help='the coordinator\'s context size as read, or "unknown"')
    parser.add_argument("--own-size", metavar="TOKENS",
                        help='the conversation thread\'s own context size as read, or "unknown"')
    parser.add_argument("--quiet", type=int, metavar="MINUTES", help="minutes since the coordinator last acted")
    parser.add_argument("--away", action="store_true", help="the working calls made since the person last wrote")
    parser.add_argument("--since", help='with --away: a moment other than the file\'s, as "YYYY-MM-DD HH:MM"')
    parser.add_argument("--page", metavar="OUT", help="write the one page of what needs the person to OUT")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        text = (ROOT / args.file).read_text(encoding="utf-8")
    except OSError as err:
        print(f"coordination_status: could not read {args.file}: {err.strerror}", file=sys.stderr)
        return 2
    worst = 0
    for given, label, name, line_for in ((args.size, r"hands over at", "--size", size_line),
                                         (args.own_size, OWN_MARK, "--own-size", own_size_line)):
        if given is None:
            continue
        mark = check.declared(text, label)
        fine, count = count_or_none(given)
        if mark is None or not fine:
            print(f'coordination_status: no "{label}" number in the Limits table (copy the row in from the '
                  f'starter file), or {name} is neither a count nor "unknown"; nothing is confirmed',
                  file=sys.stderr)
            return 2
        line, over = line_for(count, mark)
        print(line)
        worst = max(worst, int(over))
    if args.quiet is not None:
        most = check.declared(text, r"quiet longer")
        if most is None:
            print('coordination_status: no "quiet longer than" number in the Limits table; nothing is '
                  "confirmed", file=sys.stderr)
            return 2
        line, over = quiet_line(args.quiet, most)
        print(line)
        worst = max(worst, int(over))
    if args.away:
        print("\n".join(away_lines(text, args.since or last_wrote(text))))
    if args.page:
        import precedent_time
        try:
            check.waiting_rows(text)
        except LookupError as err:
            print(f"coordination_status: {err}; no page written", file=sys.stderr)
            return 2
        zone = precedent_time.zone(ROOT)
        try:
            base = web_base(check.git("remote", "get-url", "origin"), check.git("rev-parse", "--abbrev-ref", "HEAD").strip())
        except (RuntimeError, OSError):
            base = None
        page, code = build_page(text, ROOT.name, f"{precedent_time.stamp(ROOT)} ({getattr(zone, 'key', zone)})",
                                base)
        out = pathlib.Path(args.page)
        before = PAGE_CODE.search(out.read_text(encoding="utf-8")) if out.exists() else None
        out.write_text(page, encoding="utf-8")
        changed = not before or before.group(1) != code
        # Noted for the publish gate, which passes a page an engine generator wrote, unedited, within the
        # hour (artifact_publish_gate.py, "ENGINE-REGISTERED GENERATORS"). Without the note the gate refuses
        # the page as hand-made (2026-12-01, the first project to publish one).
        try:
            import artifact_publish_gate
            noted = artifact_publish_gate.record_generated(out, "coordination_status.py")
        except Exception:                                  # the page is written either way
            noted = False
        if not noted:
            print("coordination_status: the page was NOT noted for the publish check, which will refuse it; "
                  "tools/artifact_publish_gate.py did not load or its ledger could not be written",
                  file=sys.stderr)
        print(f"wrote {out}: {len(page.encode('utf-8')):,} bytes, build {code}; "
              + ("changed since the page that was there, so the reply opens with its link"
                 if changed else "nothing on it changed, so the reply does not lead with it"))
    if args.size is None and args.own_size is None and args.quiet is None and not args.away and not args.page:
        parser.error("say one of --size, --own-size, --quiet, --away or --page")
    return worst


if __name__ == "__main__":
    sys.exit(main())
