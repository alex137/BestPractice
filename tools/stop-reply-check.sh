#!/bin/bash
# Claude Code adapter: Stop hook. Install to .claude/hooks/stop-reply-check.sh
# (wired by the adapter's settings.json, as its own `Stop` entry alongside
# stop-git-check.sh). Prints the REPLY gate's advisory reminders and blocks
# the stop when the reply itself broke a declared requirement, or when this
# session merged something worth a close-detect nudge. Carries none of
# stop-git-check.sh's git-hygiene check -- see that file's header for why
# the two were split.
#
# 2026-09-23: split out of stop-git-check.sh. That file was one Stop-hook
# entry doing four unrelated things: the reply gate's advisory print, the
# BLOCKING reply-content check, close detection, and git-tree cleanliness.
# INSTALL.md's own decision table already called (4) "intrusive in a repo
# shared with someone who did not choose it" and said the administrator can
# remove the Stop entry if the team objects -- but removing THAT entry threw
# away (1)-(3) as well, which nobody had objected to. Splitting the file
# lets a consuming repo wire either half independently.
#
# It runs the REPLY gate (tools/precedent_gate.py reply): a practice source
# may declare a reply_check.json stating what a reply must close with, and
# this hook refuses the stop when the session's own transcript shows the
# reply did not. A repo where no source declares one is never blocked by it.
#
# And CLOSE DETECTION (tools/precedent_close_detect.py) -- the noticing end
# of the same engine. A session that merged something and is closing as
# ready to archive is asked, once, whether its own work turned up a rule
# worth keeping, and only when a Stage-1 detector actually found something.
# Silent otherwise, and silent in any repo whose sources declare no
# close_detect.json.
#
# Every reason to stop is COLLECTED and reported in one exit-2 message
# rather than the first one ending the script. Claude Code re-invokes a
# blocked Stop hook with stop_hook_active=true and this script exits clean
# on that, so whichever check came first used to be the only one that ever
# got enforced on a turn.
set -euo pipefail

# THE DECLARED PYTHON (2026-10-16, practice one-python). Claude Code starts
# a hook with its own PATH, so a bare `python3` here is the image's default,
# not the Python precedent.json declares, and lacks the packages setup put
# there. Setup links the declared one at .precedent/python-bin; it goes
# first on PATH here. The same block sits in every hook that starts python3;
# verify_harness keeps the copies identical. No link: python3 as before,
# never a refusal.
_precedent_pybin="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." 2>/dev/null && pwd)/.precedent/python-bin" || true
if [ -x "$_precedent_pybin/python3" ]; then PATH="$_precedent_pybin:$PATH"; fi

# Claude Code re-invokes a Stop hook once after it already blocked a stop
# this turn, with stop_hook_active=true on stdin — exit clean rather than
# loop if this hook (or another one) already fired.
input="$(cat)"
if command -v jq >/dev/null 2>&1; then
  stop_hook_active="$(echo "$input" | jq -r '.stop_hook_active // empty' 2>/dev/null || true)"
  [[ "$stop_hook_active" == "true" ]] && exit 0
fi

# The gate below reads the transcript from PRECEDENT_TRANSCRIPT_PATH, as it
# does under reply-gate.sh. Until 2026-10-30 this hook never set it, so a
# refused stop showed "no transcript reached this gate" beside the compact
# requirement in every session -- read as a lost path after a restart.
export PRECEDENT_TRANSCRIPT_PATH="$(printf '%s' "$input" | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("transcript_path") or "")
except Exception: pass' 2>/dev/null || true)"

root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
tools=""
if [[ -n "$root" ]]; then
  for d in "$root/tools" "$root/process/upstream/tools"; do
    [[ -f "$d/precedent_gate.py" ]] && { tools="$d"; break; }
  done
fi

# The pilot is explicitly opt-in and observational. Its failure cannot
# replace the incumbent verdict, and it never invokes a blocking check a
# second time. Unknown mode is ordinary full enforcement.
pilot_mode="${PRECEDENT_STOP_PILOT:-}"
pilot_start="${EPOCHREALTIME:-}"
pilot_before=""
reply_start="" reply_end="" reply_rc=-1
close_start="" close_end="" close_rc=-1
advisory_start="" advisory_end="" advisory_rc=-1
if [[ "$pilot_mode" == shadow && -n "$PRECEDENT_TRANSCRIPT_PATH" ]]; then
  pilot_before="$(stat -Lc '%d:%i:%s:%y:%z' -- "$PRECEDENT_TRANSCRIPT_PATH" 2>/dev/null || true)"
fi
pilot_record() {
  [[ "$pilot_mode" == baseline || "$pilot_mode" == shadow ]] || return 0
  [[ -n "$tools" && -f "$tools/precedent_stop_check.py" ]] || return 0
  local end="${EPOCHREALTIME:-}" stable=no after=""
  if [[ "$pilot_mode" == shadow && -n "$pilot_before" ]]; then
    after="$(stat -Lc '%d:%i:%s:%y:%z' -- "$PRECEDENT_TRANSCRIPT_PATH" 2>/dev/null || true)"
    if [[ "$pilot_before" == "$after" ]]; then stable=yes; fi
  fi
  # A stalled observational run must not hold the real gate indefinitely.
  # If timeout is absent, do not launch a potentially unbounded shadow run.
  if ! command -v timeout >/dev/null 2>&1; then return 0; fi
  printf '%s' "$input" | timeout 30s python3 "$tools/precedent_stop_check.py" \
    --repo "$root" --mode "$pilot_mode" --start "$pilot_start" --end "$end" \
    --stable "$stable" --reply "$reply_start" "$reply_end" "$reply_rc" \
    --close "$close_start" "$close_end" "$close_rc" \
    --advisory "$advisory_start" "$advisory_end" "$advisory_rc" \
    >/dev/null 2>&1 || true
}

reasons=()

if [[ -n "$tools" ]]; then
  # …and the BLOCKING half. The advisory print above goes to stderr on a
  # clean exit, which Claude Code does not feed back to the model — so for a
  # rule about how the reply is WRITTEN it arrives after the only moment it
  # could have been applied. precedent_reply_check.py reads the session
  # transcript this hook is handed and refuses the stop when the reply broke
  # a requirement a practice source declared. It checks nothing at all in a
  # repo where no source declares one.
  if [[ -f "$tools/precedent_reply_check.py" ]]; then
    reply_start="${EPOCHREALTIME:-}"
    reply_rc=0
    reply_out="$(echo "$input" | python3 "$tools/precedent_reply_check.py" --repo "$root" 2>&1)" || {
      reply_rc=$?
      reasons+=("$reply_out")
    }
    reply_end="${EPOCHREALTIME:-}"
  fi

  # …and CLOSE DETECTION, the other end of the same engine.
  # precedent_close_detect.py asks, at the one moment all of its conditions
  # can be known, whether this session turned up a rule worth keeping: it
  # merged something, it is closing as ready to archive, it has not already
  # offered one, and a Stage-1 detector found something in this session's own
  # material. All four, or it is silent. Like the reply check, it detects
  # nothing in a repo where no source declares a close_detect.json.
  if [[ -f "$tools/precedent_close_detect.py" ]]; then
    close_start="${EPOCHREALTIME:-}"
    close_rc=0
    close_out="$(echo "$input" | python3 "$tools/precedent_close_detect.py" --repo "$root" 2>&1)" || {
      close_rc=$?
      reasons+=("$close_out")
    }
    close_end="${EPOCHREALTIME:-}"
  fi
fi

# A REFUSAL PRINTS ONLY WHAT FAILED (Alex, 2026-11-24: "yes to 1,2, and 4").
# Until then the advisory print below ran first, on every Stop, and a
# refusal is the one Stop whose stderr IS fed back to the session: so each
# refusal carried the whole brief list, about 10,000 characters, ahead of
# the one line that mattered. A project's coordinator measured it at about
# fifteen refusals in ninety minutes. The list is already printed at the
# start of every turn by reply-gate.sh, and each refusal ends with the
# command that prints the full rules.
if [[ ${#reasons[@]} -gt 0 ]]; then
  pilot_record
  printf '%s\n' "${reasons[@]}" >&2
  exit 2
fi

# NO ADVISORY PRINT FOR A SESSION ABOVE ITS REPOSITORIES (2026-11-29).
# precedent_run_session_hooks.py's user-level Stop hook runs this script once
# per repository under the session's folder and reads only a refusal. The
# print below took about eight seconds a repository there, for text nothing
# reads, so that caller sets PRECEDENT_STOP_NO_ADVISORY.
if [[ -n "$tools" && -z "${PRECEDENT_STOP_NO_ADVISORY:-}" ]]; then
  # The advisory print — --brief, not the full Rules: this fires on every
  # single Stop, unconditionally, and the un-briefed form prints every
  # reply-gate practice's entire text, every time, whether or not anything
  # is wrong. reply-gate.sh (UserPromptSubmit) already prints the same list
  # in brief form at the START of the turn -- this call was reprinting it in
  # full at the END of every turn, on top of that, which is what "printing
  # is advisory and costs nothing" missed: it costs the person reading it.
  advisory_start="${EPOCHREALTIME:-}"
  advisory_rc=0
  python3 "$tools/precedent_gate.py" reply --brief >&2 || advisory_rc=$?
  advisory_end="${EPOCHREALTIME:-}"
fi

pilot_record
exit 0
