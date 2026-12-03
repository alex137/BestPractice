#!/usr/bin/env python3
"""Warns when the change on this branch would take a repository that uses Precedent past a budget its person approved -- for each such repository this session can read; one it cannot read is named as not checked, never counted as fine

consumer_budget_effect.py -- what this branch's practices would do to the
budgets of the repositories that take them.

CONTRACT (Alex, 2026-12-02, strength: decided -- "Your picks"): for each
repository using Precedent whose copy this session can read, the check
warns exactly when taking this tree would put that repository's
occasion-index budget above its approved number, or its session load above
its declared total; one it cannot read is named "not checked", never
counted as fine.

WHY IT EXISTS (2026-12-02, a dry-run update). A batch of practices landed
here, and a repository's next update then failed its own full check: what
it carried in took the occasion index past the budget its person had
approved. Nothing here could have said so, because this repository's suite
reads only itself. The update now stops on that case where it is taken
(precedent_update.budget_approval_step); this says it where it is made,
while the batch can still be changed.

WHICH REPOSITORIES. There is no stored list of repositories that use
Precedent (Morgan, 2026-10-11: "Is it even worth it to have a list?"), so
"known" means readable: every directory beside this clone that has a
precedent.json naming this source, and any path given with --consumer.
A session with none beside it and none named says exactly that. It never
clones, fetches or attaches anything.

WHAT IT COMPUTES, per repository:
  - one that declares a session-load total (`session_load_tokens`): what a
    session there loads now, plus the tokens this branch adds to this
    source's occasion index over the branch it was cut from. That is an
    estimate of the load after its next update, and is said as one.
  - one with no total: the occasion-index budget it would have in force
    with this tree's allowance in place of the one it holds, computed by
    the function its own check reads (build_views.derived_occasion_cap),
    against the occasion_index number in its approved_budgets.

    python3 tools/consumer_budget_effect.py                # every one beside this clone
    python3 tools/consumer_budget_effect.py --consumer DIR # and this one
    python3 tools/consumer_budget_effect.py --warnings-only  # what the push check runs
    python3 tools/consumer_budget_effect.py --base REF     # the change is REF..this tree

It warns and never refuses: exit status 0 in every case. Whether to change
the batch or tell the people whose budgets it moves is a person's call.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

WARNING, FINE, NOT_CHECKED = 'WARNING', 'fine', 'not checked'
REGISTRY = pathlib.Path('tools') / 'session_load_budgets.json'


def _json(path):
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def source_name(root):
    return (_json(pathlib.Path(root) / 'precedent-source.json') or {}).get('name')


def measured_share(root):
    """-> tokens of the occasion index `root`'s own practices render."""
    import build_views as bv
    pdir = pathlib.Path(root) / 'practices'
    if not pdir.is_dir():
        return 0
    return bv.occasion_share(bv.load_practices(pdir, announce=False))


def default_base(root):
    """-> the commit this branch was cut from on its landing branch, or
    None when that cannot be told."""
    try:
        import precedent_branches as pb
        landing = pb.landing_branch(root)[0]
    except Exception:                                        # noqa: BLE001
        landing = 'main'
    for ref in (f'origin/{landing}', landing):
        r = subprocess.run(['git', '-C', str(root), 'merge-base', 'HEAD', ref],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    return None


def batch_effect(root, base):
    """-> {'added': tokens this tree's occasion index has over `base`'s,
    'declared': (allowance at base, allowance now)}, or None when `base`
    cannot be read. Read from the working tree, so an uncommitted practice
    counts."""
    root = pathlib.Path(root)
    with tempfile.TemporaryDirectory(prefix='consumer-budget-') as td:
        arch = subprocess.run(['git', '-C', str(root), 'archive', base, '--',
                               'practices', 'precedent-source.json'],
                              capture_output=True)
        if arch.returncode != 0:
            return None
        if subprocess.run(['tar', '-x', '-C', td], input=arch.stdout,
                          capture_output=True).returncode != 0:
            return None
        was = measured_share(td)
        was_declared = (_json(pathlib.Path(td) / 'precedent-source.json')
                        or {}).get('occasion_share_tokens')
    return {'added': measured_share(root) - was,
            'declared': (was_declared, (_json(root / 'precedent-source.json')
                                        or {}).get('occasion_share_tokens'))}


def find_consumers(root, named=()):
    """-> the directories to judge: each one named, then every directory
    beside `root` that has a precedent.json."""
    root = pathlib.Path(root).resolve()
    out = [pathlib.Path(p).resolve() for p in named]
    try:
        beside = sorted(d for d in root.parent.iterdir() if d.is_dir())
    except OSError:
        beside = []
    for d in beside:
        if d != root and (d / 'precedent.json').is_file() and d not in out:
            out.append(d)
    return out


def _cap_with_this_tree(consumer, carried, name, root, registry):
    """-> the occasion-index budget `consumer` would have in force with
    `root` standing in for the source called `name`: block_occasion_cap's
    own sum, with one path replaced."""
    import build_views as bv
    swapped = [dict(s, path=str(root)) if s.get('name') == name else s
               for s in carried]
    total = 0
    if (consumer / 'precedent-source.json').is_file() and not any(
            bv._same_repository(s['path'], consumer) for s in carried):
        own = bv.own_occasion_allowance(consumer)
        if own is None:
            return None
        total = own
    cap, _why = bv.derived_occasion_cap(consumer, swapped, registry)
    return None if cap is None else total + cap


def judge(consumer, root=ROOT, effect=None):
    """-> (WARNING | FINE | NOT_CHECKED, one sentence) for one repository."""
    consumer, root = pathlib.Path(consumer), pathlib.Path(root)
    name = source_name(root)
    registry = consumer / REGISTRY
    reg = _json(registry)
    if not (consumer / 'precedent.json').is_file():
        return NOT_CHECKED, 'no precedent.json could be read there'
    if reg is None:
        return NOT_CHECKED, (f'its {REGISTRY.as_posix()} could not be read, so '
                             f'its budgets are unknown here')
    try:
        import build_views as bv
        import precedent_resolve as pr
        sources = pr.load_config(str(consumer))
        carried, _deferred, _notes = bv.sources_for_tracked_block(consumer, sources)
    except (Exception, SystemExit) as exc:                   # noqa: BLE001
        return NOT_CHECKED, f'its declared sources could not be read ({exc})'
    if not any(s.get('name') == name for s in sources):
        return NOT_CHECKED, (f'it does not declare the source {name!r}, so this '
                             f'change does not reach it')
    added = (effect or {}).get('added')
    total = reg.get('session_load_tokens')
    if isinstance(total, int) and not isinstance(total, bool):
        import session_load_trend as slt
        _sizes, load = slt.total_tokens(consumer)
        if added is None:
            return NOT_CHECKED, ('what this change adds could not be measured '
                                 '(no base commit to compare with)')
        after = load + added
        if added > 0 and after > total:
            return WARNING, (
                f'a session there loads about {load:,} tokens of its '
                f'{total:,}-token total; this change adds about {added:,} to '
                f'the occasion index it takes, so its next update would put '
                f'it at about {after:,}, over the total its person approved')
        return FINE, (f'about {load:,} of its {total:,}-token total now, about '
                      f'{after:,} with this change')
    approved = (reg.get('approved_budgets') or {}).get('occasion_index')
    limit = approved.get('max') if isinstance(approved, dict) else None
    if not isinstance(limit, int) or isinstance(limit, bool):
        return NOT_CHECKED, ('it records no approved occasion-index number to '
                             'compare with')
    own = reg.get('occasion_index_tokens')
    if isinstance(own, int) and not isinstance(own, bool):
        return FINE, (f'it sets its own occasion-index budget ({own:,}), which '
                      f'a change here does not move')
    if not any(s.get('name') == name for s in carried):
        return FINE, ('the block it commits does not carry this source, so its '
                      'occasion-index budget does not move')
    cap = _cap_with_this_tree(consumer, carried, name, root, registry)
    if cap is None:
        return NOT_CHECKED, 'its occasion-index budget could not be computed here'
    if cap > limit:
        return WARNING, (
            f'with this tree its occasion-index budget would be {cap:,} '
            f'tokens, above the {limit:,} its person approved '
            f'({approved.get("approved_by")}); its next update would stop '
            f'and ask them')
    return FINE, (f'its occasion-index budget would be {cap:,}, within the '
                  f'{limit:,} approved')


def report(root=ROOT, named=(), base=None, warnings_only=False, out=sys.stdout):
    root = pathlib.Path(root)
    base = base or default_base(root)
    effect = batch_effect(root, base) if base else None
    consumers = find_consumers(root, named)
    rows = [(c, *judge(c, root, effect)) for c in consumers]
    if warnings_only:
        for c, verdict, why in rows:
            if verdict == WARNING:
                print(f'WARNING: this change would take {c.name} past a budget '
                      f'its person approved -- {why}. Tell the person, or '
                      f'change the batch (python3 tools/consumer_budget_effect.py).',
                      file=out)
        return 0
    if effect is None:
        print('consumer-budget: what this change adds could not be measured: '
              'no commit to compare this tree with (--base REF names one)',
              file=out)
    else:
        was, now = effect['declared']
        print(f"consumer-budget: against {base[:12]}, this tree's occasion "
              f"index is {effect['added']:+,} tokens, and its declared "
              f"allowance is {now if now is not None else 'not set'}"
              + ('' if was == now else f" (was {was})"), file=out)
    if not rows:
        print('consumer-budget: not checked -- no repository using Precedent '
              'is readable from this session: none beside this clone, and '
              'none named with --consumer. That is not the same as none '
              'being affected.', file=out)
        return 0
    for c, verdict, why in rows:
        print(f'consumer-budget: {verdict} -- {c.name}: {why}', file=out)
    count = lambda v: sum(1 for _c, verdict, _w in rows if verdict == v)
    print(f'consumer-budget: {len(rows)} readable -- {count(WARNING)} warned, '
          f'{count(FINE)} fine, {count(NOT_CHECKED)} not checked (not checked '
          f'is not fine). Any repository not readable from here is not in '
          f'this count.', file=out)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument('--consumer', action='append', default=[],
                    help='a repository to judge, beside the ones found')
    ap.add_argument('--base', default=None,
                    help='the commit the change is measured from')
    ap.add_argument('--warnings-only', action='store_true',
                    help='print only the warnings, one line each')
    a = ap.parse_args(argv)
    return report(ROOT, a.consumer, a.base, a.warnings_only)


if __name__ == '__main__':
    sys.exit(main())
