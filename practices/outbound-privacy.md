---
slug:        outbound-privacy
title:       A request leaving the machine never carries the person's private details
tier:        on-demand
severity:    default
applies_to:  ["**"]
applies_to_why: "Fires on any request to an outside service, which no path identifies; the gate and the scan enforce it on every tool call."
occasion:    "fetching a page, searching the web or calling an outside service, or scripting one; or about to contact a vendor, fill in a form, place an order or open an account"
gates:       []
index_clause: "nothing private outbound; answer no site, approach no vendor -- ask first"
checked_by:  null
defines:     ["private term"]
status:      active
in_force_at: null
supersedes:  []
overrides:   null
added:       "2026-10-18"
approved_by: "Alex, 2026-10-18: \"Do all of the above\", on the proposal to block, log, scan, write the rule and send it upstream; no site's request answered, a site that needs more is a question for the person, Alex, 2026-10-18; nobody outside approached without the person's word, a default of the universal set: Alex, 2026-12-01: \"All of these except, perhaps, New York time should be BestPractice defaults. Timezone should be repo specific.\""
strength:    decided
---
## Rule
**No request that leaves the machine carries the person's private
details**: their email, name, address, or any term they list as private.
That covers a page fetched, a search, a call to an outside service, and
every header, query and script that builds one. **And nothing answers what
an outside site asks for:** a request goes out with only what its tool
sends by default, never contact details, identification, a form, a sign-up
or anything else a site requests, real or invented. **A site that will not
serve without more from us is a question for the person:** name the site
and what it wants, ask, and do what the answer does not touch meanwhile. **A brief for an agent that will fetch
from the web says this in a line of its own.**

**Nobody outside is approached without the person's word.** No vendor is
contacted, no form filled in, no order placed and no account opened, and a
request for a quote counts. Say who would be approached and for what, ask,
and do what the answer does not touch meanwhile. This is a default: a
person's or a repository's own set may allow named cases, and that
declaration governs there.

A private term is the signed-in person's email, which Claude Code puts in
the session's environment, and each line of `.precedent/private_terms.txt`
(untracked, this machine) and of the file `precedent.json` names at
`private_terms` (a private repository's list). Tell the person, in the
reply, of any refusal the gate made and anything the scan found.

## Detail
Two tools enforce it. **The gate**
([tools/outbound_privacy_gate.py](https://github.com/alex137/BestPractice/blob/staging/tools/outbound_privacy_gate.py)),
before every tool call, refuses a web fetch, a web search, a fetching Model
Context Protocol (MCP) tool, or a shell command that reaches the network, when its text holds a
private term, and appends the refusal, the term masked, to
`.precedent/outbound_refusals.jsonl`. **The scan**
([tools/outbound_privacy_scan.py](https://github.com/alex137/BestPractice/blob/staging/tools/outbound_privacy_scan.py)),
at the end of each turn, reads the session's own record of its tool calls
and its agents' records, and stops the turn once for each request that
already went out with a private term, so the reply has to say what, where
and when. Run it bare to read every transcript on the machine.

A git push is not refused: a commit's author address is attribution the
person chose, to their own repository. Search queries carry the work's
subject matter, which is not private in this sense; a private repository
that wants unfiled project names kept out of searches lists them as
private terms.

**Approaching somebody is not the same as reading their page.** Reading a
vendor's public price list or documentation is a fetch like any other. What
waits for the person is anything that makes them known to the other side or
commits them to something: an email or a chat to a sales or support desk, a
contact or quote form, a trial or an account in their name or the
project's, an order, a booking, a subscription. A quote request is on the
list because it reads as free and is not: it starts a correspondence in the
person's name.

## Why
A site's request for contact details is a courtesy it asks of automated
tools, not an obligation, and the person never agreed to answer it, for
themselves or with a stand-in; whether to give a site anything is theirs to
decide (Alex, 2026-10-18: "Why are we responding to any outside requests?
If something won't fill out request without more information from us, then
that should be a conversation with the user."). An agent that knows the
person's email will fill such a field with it unless something stops it,
and a rule in its context did not.

## Story
2026-10-18, in a consuming repository: a research agent fetching
encyclopedia pages set its download script's identification header to
"Research/1.0 (<the person's email>)", because the site asks for contact
details, though its context said never to send that address anywhere. Four
pages went out that way in one command. It came to light only because the
agent mentioned it in its report; the scan, run afterwards over every
transcript on the machine, found that one command and nothing else.

2026-12-01: "no vendor contacted, no forms, no orders" had been one
person's preference, carried by a conversation thread. Alex, asked which of
those were his alone: "All of these except, perhaps, New York time should
be BestPractice defaults." It is written here beside the rule about
answering a site, which already covered a form a site puts in the way.

## Install
[`tools/outbound_privacy_gate.py`](https://github.com/alex137/BestPractice/blob/staging/tools/outbound_privacy_gate.py)
and
[`tools/outbound_privacy_scan.py`](https://github.com/alex137/BestPractice/blob/staging/tools/outbound_privacy_scan.py)
are part of the engine every repository receives, wired through
`tools/hook_wiring.json`: the gate before every tool call, the scan when a
turn ends. Private terms beyond the signed-in address go one per line in
`.precedent/private_terms.txt`, which is never committed.
