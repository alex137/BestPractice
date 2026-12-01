---
slug:            gotcha-2026-11-30-a-public-practice-set-declared-without-its-address-reads-as-unattachable
status:          live
noted:           2026-11-30
severity:        null
retired:         null
retires_when:    null
---
## Symptom

Session start says a practice source "did not load" and asks for an attach, the attach is refused as "not found, or no access", and every push is then refused, although the set is a public repository any session can clone.

## Story

**A practice set declared with a path and no address reads as unattachable,
when it is public and one plain clone away.** On 2026-11-30 a session in this
repository was told at its start to attach the shared writing set, "owner
not known here". Its entry in `precedent.json` gave a name and a sibling path
and no `repo`. The clone step guessed the account the session's token
belongs to, which was the wrong owner, and git answered with an
authentication failure. The session then asked the attach tool for the same
wrong address, was refused, finished its work, and had its push refused
because the set had not loaded. It reported itself blocked and asked a person
for access to a repository that needed none. It was the third session to do
so, and [reach-or-ask](../practices/reach-or-ask.md) already said to try the
plain public read at the address the repository's own files give. The files
gave none.

**A refusal at a guessed address says nothing about the right one.** The
authentication failure and the attach tool's "not found" were both true of a
repository that does not exist under that owner.

## Fix

Two parts, both in the engine since 2026-11-30:

- **The address is declared.** Each source kept outside the repository
  carries `"repo": "https://github.com/OWNER/NAME"` in its `precedent.json`
  entry. `python3 tools/precedent_session_check.py` fails on one that has
  neither that nor a base URL set on purpose.
- **Session start reads plainly before it asks.** With the address declared,
  the clone step fetches a public set with no attach at all. The "did not
  load" notice is printed only after that read was tried, says what git
  answered, and never offers an attach for a set whose address nobody
  declared.

If you meet the notice anyway: run
`GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/OWNER/NAME` to the path
the session check names, before asking anyone for anything.
