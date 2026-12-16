---
slug:        fetch-by-hand
title:       Try every way of fetching a source before asking the person to fetch it, and make the ask easy
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "No locus: the moment is a download failing, a login page or a paywall, in any repository and for any file the work is on. The occasion index is the channel."
occasion:    "a source, dataset or page the work needs will not download, or sits behind a paywall or a login"
gates:       []
index_clause: "plain download, page reader, quoted note; then ask the person, with exact URLs"
checked_by:  null
defines:     []
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-11-29"
approved_by: "Alex, 2026-10-09, in the repository where the rule began: 'please make a practice of asking user to retrieve stuff you can't reach yourself' (strength: decided); the ladder and the ban on disguising a client added on his request of 2026-11-29, when he also chose to bring the rule into the universal set (strength: decided)"
---
## Rule
**When a source the work needs will not download, work down this ladder, and
ask the person only at the last rung.** Never stand in for the missing data
with an estimate ([numbers-are-sourced](numbers-are-sourced.md)).

1. **Download it plainly** and store the file.
2. **The site refuses a plain download: fetch it through the session's
   page-reading tool** ("The page reader"). For a file such as a PDF the tool
   keeps the file's own bytes on disk and reports the path: check that the
   file opens and holds the content (for a PDF, extract its text), then store
   it. Look for a file edition the publisher offers of the same content; a
   news release often has a PDF.
3. **The page has no file to store: read it through the page reader and
   quote the passage the figure rests on, word for word, in a source note**
   with the URL and the date read. **That note is a stored copy**, not a
   placeholder waiting for the person.
4. **The figure cannot be read by any of these** (a login, a paywall, a file
   only the person has, a page the reader is refused too): **ask the person
   to fetch it**, in the same reply that finds the gap ("The ask in full").

**Never disguise the client, and never drive a headless browser at a site, to
get past the site's own refusal of automated clients.**

**A refusal by the session's own network policy is a different gap**
("Which refusal is which"): [reach-or-ask](reach-or-ask.md) covers it, and
allowing the host is usually one step that lets the session fetch everything
itself.

## Detail
### The page reader
The harness's own tool for reading a web page. In Claude Code that is
WebFetch, or the web-fetch helper agent where the session has no direct
tool; another harness has its own. Using it is no disguise: it is the
ordinary way a session reads a page, and it sends only what the tool sends
by default ([outbound-privacy](outbound-privacy.md)). A brief for a helper
agent names the URL and says what to bring back: the saved file's path at
rung 2, the passage word for word at rung 3.

### Which refusal is which
**The site's own refusal** comes back from the site: an error status such as
403 and the site's own "access denied" page. The ladder is for this one.
**The session's network policy** refuses before the request reaches the
site, and the refusal names the session's own proxy or policy. No rung gets
past that, and none should try: ask for the host to be allowed
([reach-or-ask](reach-or-ask.md)), and say that first when it is the cheaper
fix.

### The source note
One note per page, kept where the repository keeps its sources. It holds the
URL, the date the page was read, the passage word for word, and which figure
rests on it. Quote what the figure rests on and its qualifiers
([quote-discipline](quote-discipline.md)), not the whole page. A figure
whose passage could not be read word for word has no note, and goes to rung
4.

### What the person hands back
**A file the person saves by hand is stored exactly where the session's own
download of it would have gone, under the name that download would have
had,** and indexed the same way, in the same commit: the repository's
source note or source index gets its URL, the date the person saved it,
and "saved by hand by" with their name. No prefix or folder of its own:
how a copy was fetched is a fact in its note, not part of its name, so a
later plain download of the same page replaces it without a rename. Where
the repository declares no place for sources, ask once where they go, with
your pick.

### The ask in full
1. **Name exactly what to fetch:** every URL, what each holds, and what it
   will change in the work. Keep the list as short as the work allows, most
   useful first, and say which rungs were tried.
2. **Make the fetch easy.** Where there are more than a few items, publish a
   private page that lists them as links, with a way to open or download
   them all and a way to hand the files back: an upload area on the page
   where the runtime allows one, otherwise the steps to attach them to the
   conversation or commit them to the repository.
3. **Say the cheaper alternative first** when there is one.

### Why the ban on disguise
A site that refuses automated clients has said what it will serve to them.
A changed client name or a scripted browser is an answer to a question the
site asked, given falsely, and
[outbound-privacy](outbound-privacy.md) already makes a site that wants more
from us a question for the person. The page reader is offered to the session
for reading pages; a disguise is not.

## Why
Asking costs the person a round trip and their attention, and most refusals
are a site turning away one kind of client, not the content being out of
reach. A stored copy is what keeps a figure checkable after its link dies,
so getting one is the session's ordinary work, and the person is the last
resort for it.

## Story
2026-10-09, a consuming repository. A session reported a government data
archive as blocked by its network and moved on, without asking the person to
fetch the files. The person asked for a practice of asking the user to
retrieve what the session cannot reach, with the exact items named and a
page that makes fetching several of them, and handing them back, easy. That
rule lived in that repository alone until 2026-11-29.

2026-11-28, the same repository. A session needed three pages from a
government statistics site as stored sources. A plain download got "403
Access Denied" from the site itself, not from the session's network. The
rule as written said to ask in the same reply that finds the gap, so the
session asked the person for all three. The person pushed back: saving
sources is standing practice there, so why was an ask needed? The session
also tried a headless browser with a browser-like client name, and the
permission system refused it, correctly. The next day the same session found
that two of the three needed no ask. The ladder and the ban were written
from that, and the rule moved into the universal set the same day.

## Install
No mechanical check. Whether a download and a page read were tried before an
ask is in a session's record of its tool calls, which no check of the
repository's files reads, and whether a figure "can be read" from a page is
the judgment itself. A disguised client is refused by the harness's own
permission check where one runs. The occasion index carries the trigger, so
the rule reaches each repository with its next catalogue refresh. A
repository that already carries a local rule under this name retires its
copy in favor of this one at that refresh.
