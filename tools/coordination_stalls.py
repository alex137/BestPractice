#!/usr/bin/env python3
"""Contract: reads the open items under todo/ that carry a `rank:`, the handover file's Limits table and its
"Workers Running Now" table, and git's log of the checked-out branch; prints the stall list, writes nothing;
exits 1 when a top-ranked item is flagged, 2 when the handover file cannot be read, 0 otherwise.

The stall list says, for each ranked open item, when work on it last landed, its next step and what it waits
on, and flags two things (practice: coordinator-setup, "The stall list"):

  - STALLED: one of the top N ranked items has had nothing land for longer than the declared limit and waits
    on nothing. Nobody is going to move it but a worker.
  - NO WORKER: one of the top N has no row in "Workers Running Now" naming it, and its item file gives no
    `no_worker_because:` reason written by the coordinator.

    python3 tools/coordination_stalls.py [--file COORDINATION.md] [--todo todo]

What the project's registry declares, one item file each under todo/, in its frontmatter:

    rank:              1                 # 1 is first; an item with no rank is not on the list
    status:            open              # done, closed, parked and retired items are left out
    next_step:         "one line: what the next worker does"
    waiting_on:        null              # or one of: a ruling ..., the person ..., an outside figure ...,
                                         # a design ... (that does not exist yet); anything else is shown as is
    no_worker_because: null              # the coordinator's reason a top-N item has no worker today

and in the handover file's Limits table two rows, with starter values in the coordinator template:
"Top-ranked items that always have a worker" (3) and "A top-ranked item waiting on nothing is flagged when
idle longer than" (24 hours).

"Last landed" is the newer of the last commit on the checked-out branch that touched the item's file and the
last whose message names the item's slug: the record, never a date written by hand. An item nothing has
touched since it was filed shows its `noted:` date. The list is computed at each run; nothing in it is
written by hand. 2026-12-10: in one project the first-ranked item sat untouched for a day while every seat
worked a noisier one, and the ranking was a hand-written page nobody computed.

    python3 tools/coordination_stalls.py --self-test
"""
import argparse
import datetime as dt
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import coordination_open_check as check                    # noqa: E402  the one reader of the file's sections

TOP_LABEL = r"always have a worker"
IDLE_LABEL = r"idle longer than"
TOP_DEFAULT, IDLE_DEFAULT = 3, 24                          # where the Limits table declares neither: starter values
SHUT = {"done", "closed", "parked", "retired", "overtaken", "dropped"}
KINDS = (("a ruling", r"ruling"), ("the person", r"the person|\byou\b|\balex\b"),
         ("an outside figure", r"outside|figure|vendor|data from"),
         ("a design that does not exist yet", r"design"))


def frontmatter(text):
    """The item's frontmatter as {field: value}, with null and quotes stripped; {} when it has none."""
    found = re.match(r"---\n(.*?)\n---", text, re.S)
    out = {}
    for line in (found.group(1) if found else "").splitlines():
        key, sep, value = line.partition(":")
        if sep and re.fullmatch(r"[a-z_]+", key.strip()):
            value = value.strip().strip("\"'")
            out[key.strip()] = "" if value.lower() in ("null", "none", "~") else value
    return out


def waits(fields):
    """(kind, words): what the item waits on. Kind "nothing" only when waiting_on and blocked_on are empty."""
    said = fields.get("waiting_on") or ""
    if not said:
        return ("nothing", "") if not fields.get("blocked_on") else ("other", fields["blocked_on"])
    for kind, sign in KINDS:
        if re.search(sign, said, re.I):
            return kind, said
    return "other", said


def items(todo):
    """Every open item with a rank, as dicts, in rank order (ties by slug)."""
    out = []
    for path in sorted(pathlib.Path(todo).glob("*.md")):
        fields = frontmatter(path.read_text(encoding="utf-8"))
        rank = re.match(r"\d+", fields.get("rank", ""))
        if not rank or fields.get("status", "").lower() in SHUT:
            continue
        out.append(dict(fields, rank=int(rank.group()), slug=fields.get("slug") or path.stem, path=path))
    return sorted(out, key=lambda i: (i["rank"], i["slug"]))


def last_landed(item):
    """The newest commit time touching the item's file or naming its slug, as an aware datetime; None if none."""
    times = []
    for args in (("log", "-1", "--format=%cI", "HEAD", "--", str(item["path"])),
                 ("log", "-1", "--format=%cI", "--fixed-strings", f"--grep={item['slug']}", "HEAD")):
        try:
            out = check.git(*args).strip()
        except (RuntimeError, OSError):
            out = ""
        if out:
            times.append(dt.datetime.fromisoformat(out))
    return max(times) if times else None


def worked(text, slug):
    """True when a row of "Workers Running Now" names the slug in any cell."""
    part = check.section(text, check.RUNNING_HEADING) or ""
    return any(slug in line for line in part.splitlines() if line.lstrip().startswith("|"))


def rows(text, todo, now, landed=last_landed):
    """One dict per ranked open item: the item, its last landing, what it waits on, and its flags."""
    top = check.declared(text, TOP_LABEL, TOP_DEFAULT)
    idle = dt.timedelta(hours=check.declared(text, IDLE_LABEL, IDLE_DEFAULT))
    out = []
    for place, item in enumerate(items(todo)):
        when = landed(item)
        if when is None and re.fullmatch(r"\d{4}-\d{2}-\d{2}", item.get("noted", "")):
            when = dt.datetime.fromisoformat(item["noted"]).replace(tzinfo=dt.timezone.utc)
        kind, words = waits(item)
        flags = []
        if place < top:
            if kind == "nothing" and (when is None or now - when > idle):
                flags.append("STALLED")
            if not worked(text, item["slug"]) and not item.get("no_worker_because"):
                flags.append("NO WORKER")
        out.append(dict(item=item, when=when, kind=kind, words=words, flags=flags, top=place < top,
                        idle=idle))
    return out


def stamp(when):
    return when.strftime("%Y-%m-%d %H:%M %z") if when else "never"


def line(row):
    """One plain line for the brief and the terminal; the clock is not in it, only dates from the record."""
    item = row["item"]
    hours = int(row["idle"].total_seconds() // 3600)
    flag = (" -- " + ", ".join(f"**{f}**" for f in row["flags"])) if row["flags"] else ""
    why = {"STALLED": f"nothing landed in {hours} hours and it waits on nothing",
           "NO WORKER": "no worker named in section 2 and no `no_worker_because:` written"}
    reasons = "; ".join(why[f] for f in row["flags"])
    waiting = row["kind"] + (f" ({row['words']})" if row["words"] and row["kind"] != "nothing" else "")
    return (f"{item['rank']}. `{item['slug']}`: last landed {stamp(row['when'])}; next: "
            f"{item.get('next_step') or 'not written'}; waits on {waiting}{flag}"
            + (f" ({reasons})" if reasons else "")
            + (f"; no worker because: {item['no_worker_because']}" if item.get("no_worker_because") else ""))


def report(found):
    """The lines --brief and the terminal print, flagged items first."""
    if not found:
        return ["**Stalled:** no open item under todo/ carries a `rank:`, so nothing is ranked and nothing can be "
                "found stalled. Rank the open items (practice: coordinator-setup, \"The stall list\")."]
    flagged = [r for r in found if r["flags"]]
    head = (f"**Stalled:** {len(flagged)} of the top-ranked items flagged; read these before any message."
            if flagged else "**Stalled:** nothing flagged; every top-ranked item has a worker or a written reason, "
            "and none waiting on nothing is idle past its limit.")
    return [head] + ["- " + line(r) for r in flagged] + ["- " + line(r) for r in found if not r["flags"]]


def self_test():
    import tempfile
    now = dt.datetime(2026, 12, 10, 18, 0, tzinfo=dt.timezone.utc)
    text = ("## 2. Workers Running Now\n\n| Session | Branch | Task |\n|---|---|---|\n"
            "| s1 | b1 | todo-b: the count |\n\n## 4. Limits\n\n| Limit | Value | Set by |\n|---|---|---|\n"
            "| Top-ranked items that always have a worker | 2 | starter |\n"
            "| A top-ranked item waiting on nothing is flagged when idle longer than | 24 hours | starter |\n")
    files = {"todo-a": "rank: 1\nstatus: open\nnext_step: write the design\nwaiting_on: null\nnoted: 2026-12-01",
             "todo-b": "rank: 2\nstatus: open\nwaiting_on: the person, on the scope\nnoted: 2026-12-01",
             "todo-c": "rank: 3\nstatus: open\nwaiting_on: null\nnoted: 2026-12-01",
             "todo-d": "rank: 1\nstatus: done\nwaiting_on: null",
             "todo-e": "status: open\nwaiting_on: null"}
    with tempfile.TemporaryDirectory() as tmp:
        for slug, head in files.items():
            pathlib.Path(tmp, slug + ".md").write_text(f"---\nslug: {slug}\n{head}\n---\nbody\n", encoding="utf-8")
        found = rows(text, tmp, now, landed=lambda i: None)
        assert [r["item"]["slug"] for r in found] == ["todo-a", "todo-b", "todo-c"], found
        a, b, c = found
        assert a["flags"] == ["STALLED", "NO WORKER"], a["flags"]
        assert b["flags"] == [] and b["kind"] == "the person", b
        assert c["flags"] == [] and not c["top"], c                     # third, past the declared two
        recent = rows(text, tmp, now, landed=lambda i: now - dt.timedelta(hours=2))
        assert recent[0]["flags"] == ["NO WORKER"], recent[0]["flags"]
        pathlib.Path(tmp, "todo-a.md").write_text(
            "---\nslug: todo-a\nrank: 1\nstatus: open\nwaiting_on: a ruling on the method\n"
            "no_worker_because: the ruling comes first\n---\n", encoding="utf-8")
        a = rows(text, tmp, now, landed=lambda i: None)[0]
        assert a["flags"] == [] and a["kind"] == "a ruling", a
        out = report(rows(text, tmp, now, landed=lambda i: None))
        assert out[0].startswith("**Stalled:** nothing flagged"), out
        assert report([])[0].startswith("**Stalled:** no open item"), report([])
    print("coordination_stalls self-test: ok")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--file", default="COORDINATION.md")
    parser.add_argument("--todo", default=str(check.ROOT / "todo"))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        text = (check.ROOT / args.file).read_text(encoding="utf-8")
    except OSError as err:
        print(f"coordination_stalls: could not read {args.file}: {err.strerror}; nothing is confirmed",
              file=sys.stderr)
        return 2
    found = rows(text, args.todo, dt.datetime.now(dt.timezone.utc))
    print("\n".join(report(found)))
    return int(any(r["flags"] for r in found))


if __name__ == "__main__":
    sys.exit(main())
