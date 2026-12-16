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
the exit is 1. A size that was not read is passed as "unknown" and exits 1: an unread size is never a pass. Its
line is in parentheses and is not a reply line: the reply leaves an unread size out (2026-12-09).

    python3 tools/coordination_status.py --own-size 180000    # or --own-size unknown

--own-size takes the conversation thread's OWN context size, read from the same session record, and sets it
against the Limits row "Conversation thread hands itself over at". It prints "**Thread size:** 180,000 of
250,000 tokens; carry on."; past the mark the line ends with the hand-over's four steps and the exit is 1. The
thread runs it at every reply that relays a landing and at least once in an hour of activity, and gives both
flags in one run. An unread size is "unknown" and exits 1, as above. A size of 0 is unread too: the session
record shows 0 until a session's first turn has ended, so a 0 is the record not yet filled, never a small
session.

    python3 tools/coordination_status.py --own-size 131000 --first-turn

--first-turn judges the conversation thread's FIRST turn, read at the start of its second (the record is
empty until then). It sets the size against the Limits row "first turn is at most", 60,000 where the row is
missing, and prints "**First turn:** ..."; past the figure the exit is 1 and the line says
what that means: the thread did setup or a move itself, or read more than its prompt names, and the person
is told. A conversation thread starts from a finished handover file and reads its card and --brief only.

    python3 tools/coordination_status.py --brief thread       # or --brief coordinator [--days 2]
    python3 tools/coordination_status.py --section 4

--brief prints the first read for a new seat, from the file as it stands: what waits on the person with the
words that answer each, the addresses (each line of section 1 to its first sentence), the limits as values
with their history column dropped and only the last day of spend, what only the person's word starts, the
current state, the person's rules of the last --days days of entries copied whole and every older one named
by its label, never summarized, the working calls of those days with the older ones counted, what landed
since the person last wrote, and for the thread section 12's entries; for the coordinator the workers
running and the reports instead. The window is reckoned from the newest date in each section, never the
clock, so one file always gives one read. A long list (what waits on the person, the reports, what landed)
shows its newest lines and counts the rest, naming the command that prints them all. --section N prints
section N whole, for the case that needs it.

    python3 tools/coordination_status.py --quiet 75

--quiet takes the minutes since the coordinator last did anything and sets them against the Limits row
"quiet longer than". Past it: do not wake the coordinator, start a successor from the handover file. Exit 1.

    python3 tools/coordination_status.py --away [--since "2026-01-02 21:40"]

--away lists the working calls made since the person last wrote, one line each with the words that overrule
it, largest first. "Since" is the "The person last wrote" line of the file unless --since gives another. A
call's size is the word large, medium or small in its entry; one that says none sorts last and is still shown.
A call with no time cannot be placed after the moment the person last wrote, so it is never shown as new:
the digest counts such calls on one closing line and asks for their times. A call carried in from an older
record keeps the time it was first made. Where the file records no moment the person last wrote, every open
call is listed, undated ones last. A rule of the person's recorded only as a paraphrase is not a call and is
not in the digest; it sits under "Standing, Paraphrased, to Confirm", and the digest closes with how many
wait and the page lists them once, under their own heading, each with the words that confirm it.

    python3 tools/coordination_status.py --page OUT.html

--page builds one self-contained page from the handover file: what waits on the person's answer, each as
it stands now with the words that answer it and none of its history; folded under a count, the lines open
with nothing asked of the person; and, as a count alone, the lines that say answered or landed and were
never taken off the list, none of which carries answering words (coordination_open_check.standing reads which is which); with
--messages, the questions still open for --for NAME on the messages branch and the news written for them
since they last wrote (tools/coordination_messages.py), a question leaving the page when an answer names it; the calls made while they were away with the words that overrule each, what landed
since they last wrote, what is running with its ceilings and due time, the day's spend and any ceiling
passed, and an "as of" time in the person's zone (tools/precedent_time.py), at the top. Each ask is a card,
newest first: the ask, the words that answer it with a copy button, when it was asked; with two or more, one
block pastes every answer at once. A "Documents Wanted" table under section 8 becomes a section with one link
each and an "open all" button. One inline script (copy, open all); no outside file, no
network, and the page reads whole without the script. "You last wrote" is the newer of section 1's line and
the newest dated entry of the person's quoted words in section 5. The page is generated and never edited by hand (practice: generated-artifact-provenance): it carries
a build code taken from what it shows, and the tool says whether that differs from the page already at OUT,
which is how the conversation thread knows whether its reply opens with the link. It prints the page's size
in bytes, because a harness that makes a session read a page before publishing charges for that size.
Two things it reads besides the file, both for the page alone: the repository's remote and checked-out branch
from git, so that a link to a file in the repository leads somewhere when the page is read outside it; and it
notes the page it wrote with tools/artifact_publish_gate.py, which is what lets the publish check pass a
page no document stands behind. The page is published unedited, within the hour.

"Waiting on your answer" is every line of section 8 that waits on the person, wherever in the section it
sits: an ask written below the "Ready to archive" line, or under a subheading, is read and shown and named
as misplaced (coordination_open_check.open_entries). A line that waits on the person and carries no
"answer with" words is shown there too, flagged, never folded away. A question the record shows answered
(a later line about the same mark or branch that says so, a landing that names it, the person's decision
that says it answers it) is taken off. Then --page runs the page check below on what it wrote, prints its
lines, and exits 1 when it fails; the page is written either way, and a failed check means it is not
published and the person is not pointed at it.

    python3 tools/coordination_status.py --check-page OUT.html

--check-page sets a built page against the handover file, reading the page as text: every line of section 8
that waits on the person must be under "Waiting on your answer" with its answering words, and no line the
record shows settled may be. It fails (exit 1) on either, naming the lines; it warns, loudly and naming
them, on a line with no answering words and on an ask below "Ready to archive". 2026-12: a project's page
showed one stale ask for four days while five live ones, each blocking a run, sat below that line unread.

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
COMPACT_MARK = r"thread is compacted at"                   # declared in its place where the thread stays pinned
FIRST_TURN = r"first turn is at most"
FIRST_TURN_MOST = 60000                                     # where the Limits table declares none: its starter value
PAGE_CODE = re.compile(r'data-build="([0-9a-f]+)"')


def size_line(read, mark):
    """(the reply's line, True when the coordinator hands over). `read` is a count or None for unread."""
    if read is None:
        # Never a reply line (2026-12-09): "unknown of 1,000,000 tokens" in reply after reply told the
        # person nothing. The reply leaves the size out; this line is for the thread, and still exits 1.
        return (f"(Coordinator size not read, against a mark of {mark:,} tokens: leave the size line out of "
                "the reply, and read it before the next message to the coordinator.)", True)
    over = read >= mark
    return (f"**Coordinator size:** {read:,} of {mark:,} tokens; "
            + ("hand over now." if over else "carry on."), over)


def own_size_line(read, mark, compacted=False):
    """(the reply's line for the conversation thread's own size, True when it is past its mark). `compacted`:
    the file declares the size the thread is compacted at, not one it hands over at, so it is never replaced
    at a size and a thread past the mark is one the product has not compacted."""
    if read is None:
        return (f"(Thread size not read, against a mark of {mark:,} tokens: leave the size line out of the "
                "reply, and read it before the next one.)", True)
    over = read >= mark
    if compacted:
        return (f"**Thread size:** {read:,} of {mark:,} tokens; "
                + ('past the size it is compacted at: the product has not compacted this thread, so tell the '
                   'person in this reply, with the setting to change or the words "Start a fresh thread", '
                   'and bring "Where We Are" up to date now.' if over else "carry on."), over)
    return (f"**Thread size:** {read:,} of {mark:,} tokens; "
            + ("hand over now: land your section of the handover file, start your successor, tell the "
               "coordinator its address, and open this reply with the line and the link."
               if over else "carry on."), over)


def first_turn_line(read, most):
    """(the line for the conversation thread's first turn, True when it passed the declared figure)."""
    if read is None:
        return (f"**First turn:** unknown of {most:,} tokens; the record is empty until the first turn ends, "
                "so read it at the start of the second.", True)
    over = read > most
    return (f"**First turn:** {read:,} of {most:,} tokens declared for a first turn; "
            + ("too much: this thread did setup or a move itself, or read sections whole instead of its first "
               "read (--brief thread), or read more than its prompt names. Tell "
               "the person in this reply, and have a session whose only job it is do what is left."
               if over else "as declared."), over)


def count_or_none(given):
    """(True when `given` is a count or "unknown", the count or None). A 0 is the session record before a
    first turn has ended, so it is unread, never a size."""
    digits = re.sub(r"[,_\s]", "", given)
    return (digits.isdigit() or digits.lower() == "unknown",
            int(digits) if digits.isdigit() and int(digits) > 0 else None)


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
    """When the person last wrote: the newer of the hand-kept line in section 1 and the newest dated entry
    among their own quoted words in section 5, so a line nobody updated never makes the page look days
    old."""
    found = LAST_WROTE.search(check.section(text, WHO_HEADING) or "")
    kept = found.group(1).replace("T", " ") if found else None
    quoted = [m.group().replace("T", " ") for e in check.entries(check.section(text, check.PERSON_HEADING))
              if check.QUOTED.search(e) for m in MOMENT.finditer(e)]
    newest = max(quoted, default=None)
    return max(filter(None, (kept, newest)), default=None)    # as text: a later day, or the same day timed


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
        if since and (not when or when <= since[:len(when)]):
            continue                                       # made before then, or at no known time: not new
        size = next((s for s in SIZES if re.search(r"\b" + s + r"\b", bracket.group(1) if bracket else "",
                                                   re.I)), None)
        words = check.OVERRULE.search(entry)
        out.append((size, when, what, words.group(1) if words else None))
    rank = lambda c: (SIZES.index(c[0]) if c[0] else len(SIZES))
    out.sort(key=lambda c: c[1] or "", reverse=True)
    return sorted(out, key=rank)


def untimed(text):
    """How many working calls carry no time at all."""
    return sum(1 for c in calls(text, None) if c[1] is None)


def to_confirm(text):
    """Rules of the person's recorded only as a paraphrase: (the rule, the words that confirm it or None)."""
    out = []
    for entry in check.entries(check.section(text, check.CONFIRM_HEADING)):
        head = re.match(r"\*\*(.+?)\*\*", entry)
        words = check.CONFIRM.search(entry)
        out.append(((head.group(1) if head else entry[:80]).strip(" ."), words.group(1) if words else None))
    return out


def away_lines(text, since):
    found = calls(text, since)
    head = (f"{len(found)} working call(s) made since you last wrote"
            + (f" ({since})" if since else " (no time recorded, so every call still open is listed)")
            + ("" if not found else ", largest first; say the quoted words to overrule one:"))
    out = [head] + [f"- {size or 'size not said'}: {what} ({when or 'undated'}). "
                    + (f'Overrule with "{words}".' if words else "No overruling words recorded.")
                    for size, when, what, words in found]
    loose = untimed(text) if since else 0
    if loose:
        out.append(f"{loose} more call(s) carry no time, so none is shown as new; whoever made each gives it "
                   "the time it was made.")
    waiting = len(to_confirm(text))
    if waiting:
        out.append(f"{waiting} long-standing rule(s) of yours are recorded as a paraphrase and wait for your "
                   "confirmation; they are not new, and the page lists them once with the words that "
                   "confirm each.")
    return out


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


def folded(title, items):
    """A list the person does not need open: its count shows, its lines unfold. Nothing when it is empty."""
    if not items:
        return ""
    return (f"<section><details><summary>{html.escape(title)} <span class=n>{len(items)}</span></summary><ul>"
            + "".join(f"<li>{i}</li>" for i in items) + "</ul></details></section>")


def from_messages(found, reader, since):
    """(the questions still open for `reader`, the news for them since `since`), each a line of page HTML,
    from the messages branch (tools/coordination_messages.py). A question is open until an answer names it."""
    import coordination_messages as notes
    said = lambda m: (f"{inline((m['body'].splitlines() or [''])[0])} <span class=q>({html.escape(m['from'])}, "
                      f"{html.escape(m['task'])}, {html.escape(m['at'])})</span>")
    asked = [said(m) + f'<div class=a>Answer with: <q>{html.escape(m["answer_with"])}</q></div>'
             for m in notes.open_questions(found, reader)]
    news = [f"<span class=s>{html.escape(m['status'])}</span> " + said(m) for m in found
            if m["status"] in ("landed", "blocked", "finding") and notes.is_for(m, reader)
            and (not since or m.get("at", "") > since)]
    return asked, news


NO_WORDS = "No answering words are recorded for this one; ask for them."
ASKED = re.compile(r"^(?:\W*R\d+\b[,:]?\s*)?(?:`[^`]+`[,:]?\s*)*")
TAIL = re.compile(r"[,;]?\s*since\s+`?\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?`?|[,;]?\s*answer with\s*[\"\u201c][^\"\u201d]+"
                  r"[\"\u201d]\.?", re.I)


def ask_only(now):
    """The ask alone, for a card: its mark and branch at the head, and its date and answering words (shown
    on the card's own lines) taken out."""
    return " ".join(TAIL.sub("", ASKED.sub("", now)).split()).strip(" ;,") or now


def card(now, words, when, render, mark=None):
    """One thing asked of the person: its mark, the ask in a line, the words that answer it with a copy
    button, and when it was asked. The line's history stays in the file. The mark stays on the card so two
    asks worded alike are two cards, and the page check can tell them apart."""
    ask = ask_only(now)
    out = (f'<div class=card><p class=ask>' + (f"<span class=k>{html.escape(mark)}</span> " if mark else "")
           + f"{render(ask)}</p>")
    if words:
        out += (f'<div class=a>Answer with: <q>{html.escape(words)}</q> '
                f'<button type=button data-copy="{html.escape(words, quote=True)}">Copy</button></div>')
    else:
        out += f"<div class=a>{NO_WORDS}</div>"
    return out + (f"<p class=q>Asked {html.escape(when)}</p>" if when else "") + "</div>"


DOCS_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?documents wanted\b", re.I)


def documents(text, render):
    """The documents the work wants from the person, from the "Documents Wanted" table: (rows HTML, links)."""
    rows, links = [], []
    for row in table(check.section(text, DOCS_HEADING)):
        values = list(row.values()) + ["", "", "", ""]
        name, why, need, link = values[:4]
        address = re.search(r"https?://[^\s)>`|]+", link or "")
        if address:
            links.append(address.group().rstrip(CLOSING))
        rows.append(f"<tr><td>{render(name)}</td><td>{render(why)}</td><td>{html.escape(need)}</td><td>"
                    + (f'<a href="{html.escape(links[-1], quote=True)}">open</a>' if address else render(link))
                    + "</td></tr>")
    return rows, links
WAITS_BLOCK = re.compile(r"<h2>Waiting on your answer\b.*?</section>", re.S)
TAG = re.compile(r"<[^>]+>")
QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-",
                        "\u2014": "-", "\u00a0": " "})


def flat(markup):
    """Text a reader sees, from page HTML: tags out, entities read, curly quotes straightened, spaces run
    together, so a line can be looked for on the built page whatever typography did to it."""
    return " ".join(html.unescape(TAG.sub(" ", markup)).translate(QUOTES).split())


def page_check(text, page, base=None):
    """(failures, warnings) from setting the built `page` against the handover file it was built from.

    Fails: a line of section 8 that waits on the person and is not under "Waiting on your answer", or is
    there without its answering words; a line the record shows settled that is still there. Warns: a line
    waiting with no answering words (it is shown, flagged, and the person cannot answer it in their own
    words yet); an ask below "Ready to archive" (it is shown, and belongs above that line). Reads the page
    as text, independently of how page_body() decided what goes where (practice: coordinator-setup)."""
    found = WAITS_BLOCK.search(page)
    shown = flat(found.group()) if found else ""
    fails, warns = [], []
    for entry, now, kind, words, stray in check.stands(text):
        mark = check.key(entry)
        seen = flat((html.escape(mark) + " " if mark else "") + inline(ask_only(now), base))[:80]
        short = (now[:90] + "...") if len(now) > 90 else now
        if kind in ("asks", "unworded"):
            if seen not in shown:
                fails.append(f'waits on the person and is not under "Waiting on your answer": {short}')
            elif kind == "asks" and "Answer with: " + flat(html.escape(words)) not in shown:
                fails.append(f'is on the page without its answering words "{words}": {short}')
            if kind == "unworded":
                warns.append(f"waits on the person with NO answering words in its line; add them: {short}")
            if stray:
                warns.append(f'sits below "Ready to archive", where no ask belongs; move it up: {short}')
        elif kind == "closed" and seen and seen in shown:
            fails.append(f'the record shows it settled, and it is still under "Waiting on your answer": {short}')
    if not found:
        fails.append('the page has no "Waiting on your answer" part at all')
    return fails, warns


def check_lines(fails, warns, page_name):
    """The lines the thread reads before it publishes, and the exit they add: 1 on any failure."""
    out = [f"PAGE CHECK FAILED: {line}" for line in fails] + [f"PAGE CHECK WARNING: {line}" for line in warns]
    if not fails:
        out.append(f"page check: every line of section 8 that waits on the person is under \"Waiting on your "
                   f"answer\" on {page_name}, each with the answering words its line carries, and no settled one is there"
                   + (f"; {len(warns)} warning(s) above, read them before publishing" if warns else ""))
    else:
        out.append(f"page check: {len(fails)} failure(s); do not publish {page_name} or point the person at it "
                   "for anything until the file is mended and the page rebuilt")
    return out, 1 if fails else 0


def stall_lines(text):
    """The stall list's lines, or one line saying why it could not be read; never a silent nothing."""
    try:
        import coordination_stalls as stalls
        import datetime as dt
        return stalls.report(stalls.rows(text, ROOT / "todo", dt.datetime.now(dt.timezone.utc)))
    except Exception as err:                               # could not read is an answer, said as one
        return [f"**Stalled:** the stall list could not be read ({err}); nothing is confirmed idle or worked."]


def page_body(text, repository, base=None, found=None, reader=None, stalls=None):
    """The page's content, with no clock in it, so the same handover file always builds the same body.
    `stalls` is the stall list's lines, computed by the caller (it reads the clock); None leaves it off."""
    plain, inline = globals()["inline"], (lambda t: plain(t, base))
    since = last_wrote(text)
    waits, unasked, closed = [], [], []
    news = None
    if found is not None:
        waits, news = from_messages(found, reader, since)
    cards, words_all = [], []
    for entry, now, kind, answer, _stray in check.stands(text):
        when = re.search(r"since\s+`?(\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?)", entry)
        when = when.group(1).replace("T", " ") if when else ""
        if kind in ("asks", "unworded"):
            cards.append((when, card(now, answer if kind == "asks" else None, when, inline, check.key(entry))))
            if kind == "asks":
                words_all.append((check.key(entry) or now[:40], answer))
        else:
            (closed if kind == "closed" else unasked).append(inline(now))
    cards.sort(key=lambda c: c[0], reverse=True)          # newest first; undated last
    waits = [c for _w, c in cards] + waits
    shut = (f"<p class=q>{len(closed)} more line(s) on the coordinator's list say answered, landed, overtaken or "
            "done. Nothing is asked of you on them, so they are counted here and not shown.</p>") if closed else ""
    away = [f"<span class=s>{html.escape(size or 'size not said')}</span> {inline(what)} "
            f"<span class=q>({html.escape(when or 'undated')})</span>"
            + (f'<div class=a>Overrule with: <q>{html.escape(words)}</q></div>' if words else "")
            for size, when, what, words in calls(text, since)]
    confirm = [f"{inline(rule)}"
               + (f'<div class=a>Confirm with: <q>{html.escape(words)}</q></div>' if words else "")
               for rule, words in to_confirm(text)]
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
    approve = ""
    if len(words_all) > 1:
        lines = "\n".join(f"{k}: {w}" for k, w in words_all)
        approve = ("<section><h2>Say yes to all of them at once</h2><p class=q>Paste this into the conversation "
                   "thread to answer every item above with its words. Leave out a line to answer that one "
                   f"differently.</p><textarea readonly rows={min(len(words_all), 12)}>{html.escape(lines)}"
                   f'</textarea><button type=button data-copy="{html.escape(lines, quote=True)}">Copy all'
                   "</button></section>")
    docs, doc_links = documents(text, inline)
    wanted = ""
    if docs:
        wanted = ("<section><h2>Documents wanted <span class=n>" + str(len(docs)) + "</span></h2>"
                  "<p class=q>The work tried to fetch each of these itself first; each is here because that "
                  "failed. Open each, save it, and attach it in the conversation thread.</p>"
                  "<table><tr><th>Document</th><th>Why</th><th>Needed</th><th>Link</th></tr>" + "".join(docs)
                  + "</table>" + (f'<button type=button data-open="{html.escape(" ".join(doc_links), quote=True)}">'
                                  "Open all</button>" if doc_links else "") + "</section>")
    return (f"<h1>What needs you in {html.escape(repository)}</h1>"
            f"<p class=q>This repository only. You last wrote: {html.escape(since or 'not recorded')}.</p>"
            + block("Waiting on your answer", waits, "Nothing waits on your answer.")
            + approve + wanted
            + (block("Stalled", [inline(s[2:] if s.startswith("- ") else s) for s in stalls], "")
               if stalls else "")
            + (block("News since you last wrote", news, "Nothing reported since.") if news is not None else "")
            + folded("Open, with no answer asked of you", unasked)
            + block("Calls made while you were away", away, "None since you last wrote.")
            + (block("Long-standing rules recorded without your words, to confirm", confirm, "") if confirm
               else "")
            + block("Landed since you last wrote", done, "Nothing has landed since.")
            + block("Running now", running, "Nothing is running.")
            + block("Spend today", spend, "No figure recorded yet.")
            + shut)


STYLE = ("<style>:root{--bg:#fff;--fg:#1a1a1a;--dim:#666;--line:#ddd;--mark:#f3f0e8}"
         "@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#161616;--fg:#eee;--dim:#aaa;"
         "--line:#333;--mark:#2a2720}}:root[data-theme=dark]{--bg:#161616;--fg:#eee;--dim:#aaa;--line:#333;"
         "--mark:#2a2720}body{background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif;"
         "max-width:46rem;margin:0 auto;padding:16px}h1{font-size:1.4rem}h2{font-size:1.05rem;"
         "border-top:1px solid var(--line);padding-top:.8rem}.n{color:var(--dim);font-weight:normal}"
         ".q,footer{color:var(--dim)}.a{background:var(--mark);padding:.2rem .5rem;margin:.2rem 0}"
         ".s{font-size:.8rem;text-transform:uppercase;color:var(--dim)}li{margin:.5rem 0}"
         "a{color:inherit}code{font-size:.9em}summary{cursor:pointer;border-top:1px solid var(--line);"
         "padding-top:.8rem;font-weight:bold}.card{border:1px solid var(--line);border-radius:6px;"
         "padding:.5rem .8rem}.ask{margin:.2rem 0;font-weight:600}button{font:inherit;margin-left:.4rem}"
         "textarea{width:100%;font:inherit;box-sizing:border-box}table{border-collapse:collapse;width:100%}"
         "td,th{border-bottom:1px solid var(--line);padding:.3rem;text-align:left;vertical-align:top}"
         ".top{background:var(--mark);padding:.4rem .6rem}.k{color:var(--dim);font-weight:normal}</style>")
# The page's one script, inline: copy buttons and "open all". No save button: an artifact viewer grants a
# page no download from a plain link or a script. The page reads
# whole without it (practice: coordinator-setup).
SCRIPT = ("<script>document.addEventListener('click',function(e){var b=e.target;"
          "if(b.dataset.copy!==undefined){navigator.clipboard.writeText(b.dataset.copy).then(function(){"
          "b.textContent='Copied'})}if(b.dataset.open){b.dataset.open.split(' ').forEach(function(u){"
          "window.open(u,'_blank')})}});</script>")


def build_page(text, repository, as_of, base=None, found=None, reader=None, stalls=None):
    """(the whole page, its build code). The code is taken from the body alone, never from the clock."""
    body = page_body(text, repository, base, found, reader, stalls)
    try:
        import typography
        body = typography.smarten_html(body)
    except Exception:                                      # the page still builds, with plain quotes
        pass
    code = hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            '<meta name=viewport content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(repository)}: needs you</title>{STYLE}</head>"
            f'<body data-build="{code}"><p class=top>Built {html.escape(as_of)}.</p>'
            f'{body}<footer><p>As of {html.escape(as_of)}. Built from the '
            f"handover file by a tool, never by hand; build {code}.</p></footer>{SCRIPT}</body></html>\n", code)


# ---- the first read: one digest for a named seat, the full sections on request (practice: coordinator-setup)
NOT_LIFT_HEADING = re.compile(r"^#+\s*(?:\d+\.\s*)?limits that are not\b", re.I)
NUMBERED = re.compile(r"^##\s+(\d+)\.\s")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z*\"“])")
ROLES = ("thread", "coordinator")
RECENT_DAYS = 2
NEWEST = {"open": 12, "reports": 5, "landed": 10}           # a long list's newest lines; the rest are counted


def newest(lines, most, rest):
    """The last `most` of `lines`, with one line saying how many earlier ones there are and where they are
    read in full; nothing is dropped without being counted."""
    if len(lines) <= most:
        return lines
    return [f"({len(lines) - most} earlier line(s) not shown: {rest})"] + lines[-most:]


def numbered(text, number):
    """Section `number` in full, its subsections included, up to the next "## " heading; None when absent."""
    out, inside = [], False
    for line in text.splitlines():
        found = NUMBERED.match(line)
        if found or (inside and re.match(r"^##?\s", line)):
            if inside:
                break
            inside = found and int(found.group(1)) == number
        if inside:
            out.append(line)
    return "\n".join(out) if out else None


def first_sentence(entry):
    return SENTENCE_END.split(entry, 1)[0]


def values(limits):
    """Each table under Limits as (label, value) lines, the history column dropped; of the spend table only
    the last day. A placeholder value stays visible, so an unfilled limit is never read as none."""
    out = []
    for chunk in re.split(r"\n\s*\n", limits or ""):
        rows = [check.cells(l) for l in chunk.splitlines() if l.lstrip().startswith("|")]
        if len(rows) < 3:
            continue
        head, body = rows[0], rows[2:]
        if head and head[0].lower() == "day":
            out += [" / ".join(f"{h}: {v}" for h, v in zip(head, body[-1]) if v)]
            continue
        out += [f"{r[0]}: {r[1]}" for r in body if len(r) > 1]
    return out


def dated(entry):
    found = MOMENT.search(entry)
    return found.group()[:10] if found else None


def recent(items, days):
    """(the entries dated within `days` of the newest date among them, or undated; the older ones). Reckoned
    from the file's own newest date, never the clock, so the same file always gives the same digest."""
    import datetime
    dates = [d for d in map(dated, items) if d]
    if not dates:
        return list(items), []
    floor = (datetime.date.fromisoformat(max(dates)) - datetime.timedelta(days=days - 1)).isoformat()
    keep = [e for e in items if not dated(e) or dated(e) >= floor]
    return keep, [e for e in items if e not in keep]


def label(entry):
    head = re.match(r"\*\*(.+?)\*\*", entry)
    return (head.group(1) if head else entry[:80]).strip(" .(")


def brief(text, role, days=RECENT_DAYS):
    """The first read for a seat: only what is in force now, each part read from the file as it stands.
    The person's words are copied whole or not at all: a rule of theirs older than the window is named by
    its label and its section, never summarized."""
    out = [f"# First read for the {'conversation thread' if role == 'thread' else 'coordinator'}",
           "Read from the handover file just now. Limits are its values as written: read them here again, "
           "never from memory. A full section, when a case needs it: "
           "`python3 tools/coordination_status.py --section N`."]

    def part(title, lines, empty="none"):
        out.append(f"\n## {title}")
        out.extend(lines if lines else [empty])

    if role == "coordinator":
        state = (check.section(text, check.STATE_HEADING) or "").strip()
        part("Current state (section 7)", [state] if state and not check.PLACEHOLDER.fullmatch(state) else [])
    try:
        stands = [row[1:4] for row in check.stands(text)]
    except LookupError:
        stands = None
    shut = sum(1 for _now, kind, _words in stands or [] if kind == "closed")
    part("Open for the person (section 8)",
         newest(["- " + now + (f' Answer with "{words}".' if words and words not in now else "")
                 + (" (NO answering words recorded: ask for them.)" if kind == "unworded" else "")
                 for now, kind, words in stands or [] if kind != "closed"], NEWEST["open"],
                "all of them, with since and answering words: `python3 tools/coordination_open_check.py --waiting`"),
         "the file has no section 8: say so, and ask for a session to mend it" if stands is None
         else "nothing waits on the person")
    if shut:
        out.append(f"({shut} more line(s) there say answered, landed, overtaken or done and are not shown: "
                   "each leaves section 8 for the record of what landed, which is the coordinator's to do)")
    part("Addresses (section 1, first sentence of each)",
         ["- " + first_sentence(e) for e in check.entries(check.section(text, WHO_HEADING))])
    if role == "coordinator":
        part("Workers running now (section 2)",
             ["- " + " / ".join(f"{k}: {v}" for k, v in r.items() if v)
              for r in table(check.section(text, check.RUNNING_HEADING))], "none")
    part("Limits, values only (section 4)", ["- " + v for v in values(check.section(text, check.LIMITS_HEADING))])
    part("Not the coordinator's to lift (section 6)",
         ["- " + e for e in check.entries(check.section(text, NOT_LIFT_HEADING))])
    if role == "thread":
        state = (check.section(text, check.STATE_HEADING) or "").strip()
        part("Current state (section 7)", [state] if state and not check.PLACEHOLDER.fullmatch(state) else [])
    rules = check.entries(check.section(text, check.PERSON_HEADING))
    keep, older = recent(rules, days)
    part(f"The person's rules, last {days} days of entries, in their words (section 5)", ["- " + e for e in keep])
    if older:
        out.append(f"{len(older)} older rule(s) in force, by label only; read the entry in section 5 before "
                   "acting on one: " + "; ".join(label(e) for e in older) + ".")
    waiting = to_confirm(text)
    if waiting:
        out.append(f"{len(waiting)} paraphrased rule(s) wait for the person's confirmation (section 5); they "
                   "bind as before: " + "; ".join(r for r, _ in waiting) + ".")
    made = check.entries(check.section(text, check.CALLS_HEADING))
    keep, older = recent(made, days)
    part(f"Working calls, last {days} days (section 9)", ["- " + e for e in keep])
    if older:
        out.append(f"{len(older)} older call(s) stand, open to overruling; `--away` lists them with their "
                   "overruling words.")
    if role == "coordinator":
        part("Worker reports (section 10)",
             newest(["- " + " / ".join(v for v in r.values() if v)
                     for r in table(check.section(text, check.REPORTS_HEADING))], NEWEST["reports"], "`--section 10`"))
    part("Landed since the person last wrote (section 11)",
         newest(["- " + " / ".join(v for v in row if v) for row in landed(text, last_wrote(text))],
                NEWEST["landed"], "`--section 11`"))
    if role == "thread":
        own = numbered(text, 12)
        kept, inside = [], False
        for line in (own or "").splitlines()[1:]:        # its entries and their headings, not the prose
            inside = line.startswith(("- ", "###")) or (inside and line.startswith("  ") and bool(line.strip()))
            if inside:
                kept.append(line)
        part("Your own section (12): its entries", kept)
    else:
        out.append("\nBefore your first landing: `--section 3`.")
    body = "\n".join(out)
    return body + f"\n\n(This read: about {round(len(body.split()) * 1.3):,} tokens, words x 1.3.)"


SUGGESTED_HEADING = re.compile(r"^#+\s*suggested for the person\b", re.I)
MACHINES_HEADING = re.compile(r"^#+\s*machines and spending\b", re.I)
REPLY_PARTS = ("Waiting on you", "Suggested for you", "Decided for you", "Machines and spending")


def reply_sections(text, before=None):
    """The conversation thread's reply, printed from the handover file it keeps (practice: coordinator-setup,
    "A conversation thread's reply"; 2026-12-09): four `## ` sections in order. "Waiting on you" is every
    line of section 8 still asked, each with its answering words, restated until answered. The other three
    are the lines new since `before`, the file as it was at the last reply: section 13's "Suggested for the
    Person" and "Machines and Spending", and section 9's calls. A part with nothing new is left out;
    "Waiting on you" never is."""
    try:
        stands = [row[1:4] for row in check.stands(text)]
    except LookupError:
        stands = None
    waiting = (["- the file has no section 8: say so, and ask for a session to mend it"] if stands is None else
               ["- " + now + (f' Answer with "{words}".' if words and words not in now else "")
                + (" (NO answering words recorded: ask for them.)" if kind == "unworded" else "")
                for now, kind, words in stands if kind != "closed"])

    def lines(of, heading):
        return check.entries(check.section(of, heading)) if of is not None else []
    out = ["## Waiting on you", *(waiting or ["- Nothing."])]
    for title, heading in (("Suggested for you", SUGGESTED_HEADING), ("Decided for you", check.CALLS_HEADING),
                           ("Machines and spending", MACHINES_HEADING)):
        old = set(lines(before, heading))
        new = [e for e in lines(text, heading) if e not in old]
        if new:
            out += ["", f"## {title}", *("- " + e for e in new)]
    return "\n".join(out)


def self_test():
    assert size_line(212000, 250000) == ("**Coordinator size:** 212,000 of 250,000 tokens; carry on.", False)
    assert size_line(316000, 250000)[0].endswith("hand over now.") and size_line(250000, 250000)[1]
    assert size_line(None, 250000)[1] and "not read, against a mark of 250,000" in size_line(None, 250000)[0]
    assert not size_line(None, 250000)[0].startswith("**")                       # never a reply line
    assert own_size_line(180000, 250000) == ("**Thread size:** 180,000 of 250,000 tokens; carry on.", False)
    assert own_size_line(450000, 250000)[1] and "hand over now: land your" in own_size_line(450000, 250000)[0]
    assert own_size_line(None, 250000)[1] and "not read, against a mark of 250,000" in own_size_line(None, 250000)[0]
    assert own_size_line(180000, 400000, True) == ("**Thread size:** 180,000 of 400,000 tokens; carry on.", False)
    pinned = own_size_line(450000, 400000, True)             # a pinned thread is never told to hand over
    assert pinned[1] and "has not compacted this thread" in pinned[0] and "hand over now" not in pinned[0]
    assert count_or_none("212,000") == (True, 212000) and count_or_none("unknown") == (True, None)
    assert count_or_none("about 200k") == (False, None)
    assert count_or_none("0") == (True, None)              # the record before a first turn ends: unread
    assert first_turn_line(40000, 125000) == ("**First turn:** 40,000 of 125,000 tokens declared for a first "
                                              "turn; as declared.", False)
    assert first_turn_line(264000, 125000)[1] and "did setup or a move itself" in first_turn_line(264000, 125000)[0]
    assert first_turn_line(None, 125000)[1] and "unknown of 125,000" in first_turn_line(None, 125000)[0]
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
    assert [c[2] for c in found] == ["Hold the second run", "Small model for counts"]    # the undated one is not new
    assert found[0][3] == "start the second run" and untimed(text) == 1
    everything = calls(text, None)                         # no moment recorded: every open call, undated last
    assert len(everything) == 4 and everything[-1][2] == "A call nobody dated" and everything[-1][1] is None
    assert len(landed(text, last_wrote(text))) == 1
    lines = away_lines(text, last_wrote(text))
    assert lines[0].startswith("2 working call(s)") and 'Overrule with "start the second run".' in lines[1]
    assert lines[-1].startswith("1 more call(s) carry no time") and len(lines) == 4
    kept = text.replace("## 8. Open for the Person", "### Standing, Paraphrased, to Confirm\n"
                        '- **Every number is sourced.** Recorded as a paraphrase; confirm with "yes, every '
                        'number is sourced".\n- **Predict before a run.** Recorded as a paraphrase.\n'
                        "## 8. Open for the Person")
    assert to_confirm(kept) == [("Every number is sourced", "yes, every number is sourced"),
                                ("Predict before a run", None)] and to_confirm(text) == []
    assert len(calls(kept, last_wrote(kept))) == 2          # a paraphrased rule is never a call made while away
    assert away_lines(kept, last_wrote(kept))[-1].startswith("2 long-standing rule(s)")
    asked = build_page(kept, "a-repository", "then")[0]
    assert asked.count("Every number is sourced") == 1 and "Confirm with:" in asked and "to confirm" in asked
    assert "to confirm" not in build_page(text, "a-repository", "then")[0]
    page, code = build_page(text, "a-repository", "then")
    again, same = build_page(text, "a-repository", "later")
    assert code == same and page != again                  # the clock moves the page, never its build code
    assert build_page(text.replace("which of two", "which of three"), "a-repository", "then")[1] != code
    assert page.count("<script") == 1 and " src=" not in SCRIPT and "http" not in STYLE + SCRIPT
    assert PAGE_CODE.search(page).group(1) == code and page.index("Built then") < page.index("<h1>")
    grown = text.replace('- R2: which of two, since', '- R1: LANDED at 10:00; nothing waits on her. Earlier: '
                         'WAITS ON HER; answer with "run the old one"\n- `b`: not landed; its reader is at '
                         'work\n- R2: which of two, since')
    long_page = build_page(grown, "a-repository", "then")[0]
    assert long_page.count("Answer with:") == 1 and "run the old one" not in long_page   # no words for a closed one
    assert "Waiting on your answer <span class=n>1<" in long_page and long_page.count("<details>") == 1 and "1 more line(s) on the" in long_page
    assert "WAITS ON HER" not in long_page                 # a line's history is in the file, never on the page
    assert "1 more line(s) there say answered" in brief(grown, "thread") and "LANDED at 10:00" not in brief(
        grown, "thread")
    assert "<details>" not in page                         # nothing folded when every line asks
    assert page_check(text, page) == ([], [])              # every ask on the page with its words
    assert 'data-copy="the first"' in page and "Say yes to all" not in page     # one ask: no approve-all block
    newer = text.replace("## 9. Working", f'- R5: a newer one, since {day.replace("02", "04")}; answer with '
                         '"the newer"\n## 9. Working')
    both = build_page(newer, "a-repository", "then")[0]
    assert both.index("a newer one") < both.index("which of two")          # newest first
    assert "Say yes to all" in both and "R2: the first\nR5: the newer" in both
    assert "<span class=k>R2</span> which of two" in both                  # the mark, then the ask alone
    fresh = newer.replace("## 4. Limits", "## 5. Standing Rules From the Person\n- **Go (the person, "
                          + day.replace("02", "05") + ' 09:00:** "go"**).**\n## 4. Limits')
    assert last_wrote(fresh) == day.replace("02", "05") + " 09:00"       # newer than the hand-kept line
    wants = text.replace("## 9. Working", "### Documents Wanted\n| Document | Why | Needed | Link |\n|---|---|---|"
                         "---|\n| The 2024 filing | to check the count | needed | https://example.com/f.pdf |\n"
                         "## 9. Working")
    shown = build_page(wants, "a-repository", "then")[0]
    assert "Documents wanted" in shown and 'data-open="https://example.com/f.pdf"' in shown
    assert "The 2024 filing" not in shown.split("Documents wanted")[0]     # the table is not part of an ask
    twin = text.replace("## 9. Working", f'- R6: which of two, since {day}; answer with "the first"\n## 9. Working')
    twin_page = build_page(twin, "a-repository", "then")[0]
    assert page_check(twin, twin_page)[0] == [] and twin_page.count("which of two") == 2
    one_short = twin_page.replace("<span class=k>R6</span>", "<span class=k>R2</span>", 1)
    assert any("is not under" in f for f in page_check(twin, one_short)[0])   # same words, other mark: caught
    assert ask_only(f'R5, `b`: start run B?, since {day} 15:00; answer with "go". ') == "start run B?"
    asks = "".join(f'- R{i}: run {i} waits on her yes, since {day}; answer with "run {i}"\n' for i in range(3, 8))
    stale = text.replace("## 9. Working", "**Ready to archive, on the person's word.** Done ones.\n\n"
                         "- an old thread: finished; not the arrangement's\n" + asks + "## 9. Working")
    shown = build_page(stale, "a-repository", "then")[0]
    assert all(f"run {i}" in shown for i in range(3, 8)) and "an old thread" not in shown
    assert "Waiting on your answer <span class=n>6<" in shown and page_check(stale, shown)[0] == []
    assert len(page_check(stale, shown)[1]) == 5           # each named as sitting below the archive line
    cut = stale.split("**Ready to archive")[0] + "## 9. Working Calls, Open to Overruling\n"
    before = build_page(cut, "a-repository", "then")[0]    # what the page showed while the reader stopped there
    failed = page_check(stale, before)[0]
    assert len(failed) == 5 and all("is not under" in f for f in failed) and "run 7" in failed[-1]
    bare = page.replace("<q>the first</q>", "<q>something else</q>")   # an ask shown without its words
    assert "without its answering words" in page_check(text, bare)[0][0]
    wordless = text.replace('- R2: which of two, since', '- R9: the rented machine waits on her\n- R2: which of two, since')
    told = build_page(wordless, "a-repository", "then")[0]
    assert "the rented machine" in told.split("Open, with no answer")[0] and NO_WORDS in told
    fails, warns = page_check(wordless, told)
    assert fails == [] and "NO answering words" in warns[0]
    settled = text.replace("## 9. Working", f"- R2: ANSWERED the first, {day}\n## 9. Working")
    assert "Answer with:" not in build_page(settled, "a-repository", "then")[0]
    assert "settled" in page_check(settled, page)[0][0]    # an answered ask left on the page is a failure
    lines, bad = check_lines(*page_check(stale, before), "p.html")
    assert bad == 1 and lines[0].startswith("PAGE CHECK FAILED") and "do not publish" in lines[-1]
    lines, bad = check_lines(*page_check(wordless, told), "p.html")
    assert bad == 0 and lines[0].startswith("PAGE CHECK WARNING") and "read them before publishing" in lines[-1]
    notes = [{"id": "q1", "status": "question", "for": "ana", "from": "s-w", "task": "count", "at": day + " 22:00",
              "body": "Run the second count?", "answer_with": "Yes, run it"},
             {"id": "q2", "status": "question", "for": "ben", "from": "s-w", "task": "count", "at": day + " 22:01",
              "body": "Hers, not Ana's?", "answer_with": "Yes"},
             {"id": "f1", "status": "finding", "for": "all", "from": "s-w", "task": "count", "at": day + " 22:05",
              "body": "The count is 12."},
             {"id": "f0", "status": "landed", "for": "ana", "from": "s-w", "task": "count", "at": day + " 09:00",
              "body": "An old landing."}]
    hers = build_page(text, "a-repository", "then", found=notes, reader="ana")[0]
    assert "Run the second count?" in hers and "Yes, run it" in hers and "Hers, not Ana" not in hers
    assert "The count is 12." in hers and "An old landing." not in hers     # news since she last wrote, only
    done = notes + [{"id": "a1", "status": "answer", "answers": "q1", "for": "all", "from": "t", "task": "count",
                     "at": day + " 23:00", "body": "yes"}]
    assert "Yes, run it" not in build_page(text, "a-repository", "then", found=done, reader="ana")[0]
    assert "News since you last wrote" not in page         # without the messages, the page is as it was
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
    early, late = "-".join(("2026", "01", "01")), "-".join(("2026", "01", "05"))   # assembled: fixtures
    filled = (f"## 1. Who Talks to Whom\n- **The coordinator** is `s-co`, on branch `b`. It rewrites section 7.\n"
              f"## 4. Limits\n| Limit | Value | Set by, and when |\n|---|---|---|\n"
              "| Coordinator hands over at | 250,000 tokens | long history here |\n\n"
              "| Day | Total |\n|---|---|\n| d1 | 3 |\n| d2 | 5 |\n"
              "## 5. Standing Rules From the Person\n"
              f'- **Old rule (A, {early}:** "keep it old"**).** Follows.\n'
              f'- **New rule (A, {late}:** "keep it new"**).** Follows.\n'
              "## 6. Limits That Are Not the Coordinator's to Lift\n- **Spending money** needs the person's word.\n"
              "## 7. Current State, as of then\n\nOne worker runs.\n"
              f'## 8. Open for the Person\n- R1: which, since {late}; answer with "the first"\n'
              "## 9. Working Calls, Open to Overruling\n"
              f'- **Early call (coordinator, {early} 10:00; small).** Open to overruling; overrule with "no".\n'
              f'- **Late call (coordinator, {late} 10:00; small).** Open to overruling; overrule with "no".\n'
              "## 10. Worker Reports\n| Report | Session |\n|---|---|\n| R1 | s-w |\n"
              "## 12. For the Conversation Thread\nProse the thread does not need.\n\n- **Kept:** this.\n"
              "### What the Thread Itself Had Open\n- a held answer\n## 13. The Repository's Own\n- not yours\n")
    told = brief(filled, "thread")
    assert '"keep it new"' in told and '"keep it old"' not in told and "1 older rule(s)" in told
    assert "Old rule" in told                              # an older rule is named, never dropped silently
    assert "Late call" in told and "Early call" not in told and "1 older call(s)" in told
    assert "250,000 tokens" in told and "long history" not in told and "d2" in told and "d1" not in told
    assert "`s-co`, on branch `b`." in told and "rewrites section 7" not in told
    assert "the first" in told and "Spending money" in told and "One worker runs." in told
    assert "**Kept:** this." in told and "a held answer" in told and "Prose the" not in told
    assert "not yours" not in told and "s-w" not in told   # 13 is the repository's; 10 is the coordinator's
    run = brief(filled, "coordinator")
    assert "s-w" in run and "a held answer" not in run and "--section 3" in run
    assert run.index("Current state") < run.index("Open for the person")
    assert '"keep it old"' in brief(filled, "thread", days=10)
    many = "".join(f'- Q{i}: which, since {late}; answer with "a{i}"\n' for i in range(20))
    crowded = brief(filled.replace(f'- R1: which, since {late}; answer with "the first"\n', many), "thread")
    assert "(8 earlier line(s) not shown" in crowded and "Q19" in crowded and "Q7:" not in crowded
    assert newest([1, 2], 5, "x") == [1, 2]
    assert numbered(filled, 12).count("\n") == 5 and "not yours" not in numbered(filled, 12)
    assert numbered(filled, 13).endswith("- not yours") and numbered(filled, 14) is None
    assert inline("**[bold](https://example.com/b)**") == '<strong><a href="https://example.com/b">bold</a></strong>'
    linked = build_page(text.replace("R2: which of two", "R2: [which of two](notes/q.md)"), "a-repository",
                        "then", there)[0]
    assert f'<a href="{there}notes/q.md">which of two</a>' in linked
    reply_file = ("## 8. Open for the Person\n\n- Start the gap 14 run? since `2026-12-09`; answer with \"run gap 14\"; "
                  "waits on the person.\n\n## 9. Working Calls, Open to Overruling\n\n- **Gap 3 first** (coordinator, "
                  "2026-12-09 21:40; small). Open to overruling; overrule with \"gap 14 first\".\n\n"
                  "## 13. For the Person's Reply\n\n### Suggested for the Person\n\n- Optionally, a longer relay "
                  "interval.\n\n### Machines and Spending\n\n- One machine, $0.26 an hour, stops by itself at 02:00; "
                  "stop it with \"stop gap 3\".\n")
    whole = reply_sections(reply_file)
    assert [l for l in whole.splitlines() if l.startswith("## ")] == ["## " + t for t in REPLY_PARTS], whole
    assert 'Answer with "run gap 14"' in whole or '"run gap 14"' in whole
    later = reply_file.replace("stop gap 3\".", "stop gap 3\".\n- A second machine, $0.40 an hour.")
    changed = reply_sections(later, reply_file)
    assert "## Waiting on you" in changed and "A second machine" in changed and "One machine" not in changed
    assert "## Decided for you" not in changed and "## Suggested for you" not in changed
    assert reply_sections("## 8. Open for the Person\n\n", "").startswith("## Waiting on you\n- Nothing.")
    card, rules = ROLE_PAGES["thread"][0], ROLE_PAGES["coordinator"][0]
    assert role_page_lines([]) == [] and role_page_lines(["README.md"]) == []
    assert len(role_page_lines([card])) == 1 and card in role_page_lines([card])[0]
    both = role_page_lines([card, rules])
    assert len(both) == 2 and rules in both[1] and "Send the coordinator" in both[1]
    print("coordination_status self-test: a size under, at and past the mark and an unread one each read as "
          "written, for the coordinator and for the conversation thread's own, each against its own row; a quiet past the declared minutes starts a successor; calls since the person last wrote "
          "come largest first with their overruling words, and a call with no time is counted, never shown as new; "
          "a rule recorded as a paraphrase is in no digest and on the page once, with its confirming words; a "
          "first turn past its declared figure is said to be too much, and a size of 0 is unread; the page shows what waits, "
          "every ask in section 8 wherever it sits, an answered one off the waiting list and one with no words flagged, and the page check fails a page missing an ask, its words, or showing a settled one; "
          "what landed since and what runs, newest ask first as a card with a copy button, a paste-all block for two or more, the documents wanted with an open-all button, the build time at the top and 'last wrote' from the person's newest quoted words; it carries one inline script and no outside file, and its build code moves with its content "
          "and not with the clock; the first read gives each seat its parts, the person's recent rules in "
          "their words and older ones by label, limits as values, and a full section on request; the conversation thread's reply is its four sections, what waits restated and the rest only what is new since the last reply, and a role page changed since that reply is named for the thread to read again, its own card and the coordinator's pages each")
    return 0


# The pages each long-running seat works from. A vendor update that changes one reaches a running session only
# if something tells it to read the page again: its own carried-over summary still holds the old rules. The
# thread's --reply --since-rev compares these against the commit of its last reply and says which changed.
ROLE_PAGES = {
    "thread": ("templates/coordinator/thread-card.md",),
    "coordinator": ("templates/coordinator/worker-rules.md", "templates/coordinator/coordinator-prompt.md",
                    "templates/coordinator/successor-prompt.md"),
}


def role_page_lines(changed):
    """-> lines for the thread, in parentheses, naming each role page in `changed` and what to do about it."""
    changed = set(changed)
    lines = []
    mine = [p for p in ROLE_PAGES["thread"] if p in changed]
    if mine:
        lines.append(f"(Your card changed since your last reply: read {', '.join(mine)} again, whole, before "
                     "this reply, and work from it rather than from your summary of it.)")
    theirs = [p for p in ROLE_PAGES["coordinator"] if p in changed]
    if theirs:
        lines.append(f"(The coordinator's pages changed since your last reply: {', '.join(theirs)}. Send the "
                     "coordinator one line telling it to read them again before its next wake's work.)")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--file", default="COORDINATION.md")
    parser.add_argument("--size", metavar="TOKENS", help='the coordinator\'s context size as read, or "unknown"')
    parser.add_argument("--own-size", metavar="TOKENS",
                        help='the conversation thread\'s own context size as read, or "unknown"')
    parser.add_argument("--first-turn", action="store_true",
                        help="with --own-size: judge it as the thread's first turn, read at its second")
    parser.add_argument("--quiet", type=int, metavar="MINUTES", help="minutes since the coordinator last acted")
    parser.add_argument("--away", action="store_true", help="the working calls made since the person last wrote")
    parser.add_argument("--since", help='with --away: a moment other than the file\'s, as "YYYY-MM-DD HH:MM"')
    parser.add_argument("--page", metavar="OUT", help="write the one page of what needs the person to OUT")
    parser.add_argument("--check-page", metavar="PAGE",
                        help="set a built page against the handover file: every ask that waits on the person "
                             "is on it with its answering words, and nothing settled is")
    parser.add_argument("--messages", action="store_true",
                        help="with --page: also read the messages branch, for the open questions and the news")
    parser.add_argument("--for", dest="reader", metavar="NAME",
                        help="with --messages: the person whose page this is; everyone's when not given")
    parser.add_argument("--brief", choices=ROLES,
                        help="the first read for a seat: what is in force now, each part from the file")
    parser.add_argument("--days", type=int, default=RECENT_DAYS,
                        help="with --brief: how many days of the person's rules and the calls are given whole")
    parser.add_argument("--section", type=int, metavar="N", help="print section N of the file in full")
    parser.add_argument("--reply", action="store_true",
                        help="the conversation thread's reply: its four sections from the file; with --since-rev, "
                             "only what is new since the file at that commit")
    parser.add_argument("--since-rev", metavar="REV",
                        help="with --reply: the commit the last reply was printed from")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        text = (ROOT / args.file).read_text(encoding="utf-8")
    except OSError as err:
        print(f"coordination_status: could not read {args.file}: {err.strerror}", file=sys.stderr)
        return 2
    if args.brief or args.section is not None:
        found = brief(text, args.brief, max(1, args.days)) if args.brief else numbered(text, args.section)
        if found is None:
            print(f"coordination_status: no section {args.section} in {args.file}", file=sys.stderr)
            return 2
        if args.brief:                                     # the stall list comes first (practice: coordinator-setup)
            print("\n".join(stall_lines(text)) + "\n")
        print(found)
        return 0
    if args.reply:
        before = None
        if args.since_rev:
            try:
                before = check.git("show", f"{args.since_rev}:{args.file}")
            except (RuntimeError, OSError) as err:
                print(f"coordination_status: could not read {args.file} at {args.since_rev}, so nothing is "
                      f"printed as new: {err}", file=sys.stderr)
                return 2
        if args.since_rev:
            try:
                changed = check.git("diff", "--name-only", args.since_rev, "--",
                                    *[p for pages in ROLE_PAGES.values() for p in pages]).split()
            except (RuntimeError, OSError) as err:
                changed = []
                print(f"(Could not tell whether the role pages changed since {args.since_rev}: {err}. Read your "
                      "card again before this reply.)")
            for line in role_page_lines(changed):
                print(line)
        print(reply_sections(text, before))
        return 0
    worst = 0
    for given, label, name, line_for in ((args.size, r"hands over at", "--size", size_line),
                                         (args.own_size, OWN_MARK, "--own-size", own_size_line)):
        if given is None:
            continue
        mark = check.declared(text, label)
        if name == "--own-size" and mark is None and check.declared(text, COMPACT_MARK) is not None:
            mark, line_for = check.declared(text, COMPACT_MARK), (lambda r, m: own_size_line(r, m, True))
        fine, count = count_or_none(given)
        if mark is None or not fine:
            print(f'coordination_status: no "{label}" number in the Limits table (copy the row in from the '
                  f'starter file), or {name} is neither a count nor "unknown"; nothing is confirmed',
                  file=sys.stderr)
            return 2
        line, over = line_for(count, mark)
        print(line)
        worst = max(worst, int(over))
        if name == "--own-size" and args.first_turn:
            line, over = first_turn_line(count, check.declared(text, FIRST_TURN, FIRST_TURN_MOST))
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
    if args.first_turn and args.own_size is None:
        parser.error("--first-turn judges --own-size; give both")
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
        found = None
        if args.messages:
            import coordination_messages as notes
            try:
                found = notes.messages(notes.store(str(ROOT)))
            except Exception as err:                       # a page that could not read them says so, and is not built
                print(f"coordination_status: could not read the messages branch, so no page is written: {err}",
                      file=sys.stderr)
                return 2
        page, code = build_page(text, ROOT.name, f"{precedent_time.stamp(ROOT)} ({getattr(zone, 'key', zone)})",
                                base, found, args.reader, stall_lines(text))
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
        lines, bad = check_lines(*page_check(text, page, base), out.name)
        print("\n".join(lines))
        worst = max(worst, bad)
    if args.check_page:
        try:
            page = pathlib.Path(args.check_page).read_text(encoding="utf-8")
            try:
                base = web_base(check.git("remote", "get-url", "origin"),
                                check.git("rev-parse", "--abbrev-ref", "HEAD").strip())
            except (RuntimeError, OSError):
                base = None
            lines, bad = check_lines(*page_check(text, page, base), args.check_page)
        except (OSError, LookupError) as err:
            print(f"coordination_status: could not check the page, so nothing is confirmed: "
                  f"{getattr(err, 'strerror', None) or err}", file=sys.stderr)
            return 2
        print("\n".join(lines))
        worst = max(worst, bad)
    if args.size is None and args.own_size is None and args.quiet is None and not args.away and not args.page \
            and not args.check_page:
        parser.error("say one of --size, --own-size, --quiet, --away, --page, --check-page, --brief, --section "
                     "or --reply")
    return worst


if __name__ == "__main__":
    sys.exit(main())
