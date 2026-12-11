#!/usr/bin/env python3
"""31 — CONTINUOUS BACKTEST LOOP (driver skeleton, stdlib only).

Purpose: close the "idle" gap. Existing crons scan / watch / pick, but no
job owns "take next untested topic -> preregister -> run -> report".
This driver is the loop body. It is run by the proposed hourly cron
`quant-continuous-backtest` (see continuous-work-loop.md); it does NOT
create the cron itself and does NOT invent results.

One run = one queue item, max. Order per run:
  1. load queue (18w-work/backtest-queue.jsonl), pick first status=pending
     (lowest priority number wins; ties: earliest created).
  2. fail-closed gates BEFORE any compute:
     - data SHA: cache_full5_v2.npz must be d302e4b9... (v2 universe,
       1500x3446). Anything else -> item stays pending, run exits BLOCKED.
     - a lock file 18w-work/.continuous-loop.lock: if present and < 3h old,
       exit quietly (previous run still in flight / crashed mid-run).
     - if the item's runner script does not exist yet -> mark blocked with
       reason "no runner script", write prereg stub, exit. NEVER fabricate
       numbers for a topic with no runner.
  3. write prereg file 18w-work/31_<slug>_prereg.md from the item's frozen
     spec (thresholds copied verbatim from the queue item, never tuned here).
  4. run the topic runner as a subprocess with the repo venv python
     (~/workspace/.venv-realtime/bin/python), timeout 50 min, no network.
     Runner contract (same as rounds 18-30): reads cache_full5_v2.npz,
     writes 18w-work/31_<slug>.json + .log, prints one-line verdict.
  5. on exit 0: mark item done, append trial-ledger row, append one line
     to ~/workspace/continuous-work-loop.md § "Run log" is NOT done here
     (the cron worker does the human-readable summary); the JSON is the
     source of truth.
     on exit != 0: mark failed (not retried automatically), keep the log.
     on 403/429 text in stdout/stderr: mark blocked, stop, do NOT retry.

Usage:
  python3 31_continuous_loop.py --list            # show queue
  python3 31_continuous_loop.py --dry-run         # pick next, run gates only
  python3 31_continuous_loop.py --run             # full one-item run
No network. No pickle.load of repo files. Paper only.
"""
import argparse, hashlib, json, os, subprocess, sys, time
from datetime import datetime, timezone

WORK = '/home/hatch/workspace/18w-work'
QUEUE = os.path.join(WORK, 'backtest-queue.jsonl')
LEDGER = os.path.join(WORK, 'trial-ledger.jsonl')
LOCK = os.path.join(WORK, '.continuous-loop.lock')
VENV_PY = '/home/hatch/workspace/.venv-realtime/bin/python'
EXPECTED_SHA = 'd302e4b9'  # prefix of cache_full5_v2.npz sha256, v2 universe
DATA = os.path.join(WORK, 'data', 'cache_full5_v2.npz')


def sha_prefix(path, n=8):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:n]


def load_queue():
    items = []
    if os.path.exists(QUEUE):
        with open(QUEUE) as f:
            for line in f:
                line = line.strip()
                if line:
                    items.append(json.loads(line))
    return items


def save_queue(items):
    tmp = QUEUE + '.tmp'
    with open(tmp, 'w') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + '\n')
    os.replace(tmp, QUEUE)


def pick_next(items):
    pending = [i for i in items if i.get('status') == 'pending']
    pending.sort(key=lambda i: (i.get('priority', 99), i.get('created', '')))
    return pending[0] if pending else None


def prereg_path(item):
    return os.path.join(WORK, '31_%s_prereg.md' % item['slug'])


def write_prereg(item):
    p = prereg_path(item)
    if os.path.exists(p):
        return p
    body = (
        '# Prereg 31 — %s\n\n'
        'Frozen BEFORE run. Source: %s\n\n'
        '- Topic: %s\n- Rule (verbatim from queue): %s\n'
        '- Universe: v2 cache_full5_v2.npz (1500x3446), 2021-01-04..2026-11-30, '
        'main board, point-in-time isST, price>=3, T+1, single stock 10k, '
        '100-share lots, cost 0.5%% (0.7%%/1.0%% sensitivity only after a pass).\n'
        '- Seeds 0-29. Five lines: median >1.44x, both segments >1, p10 >1.0, '
        'random increment >0.2, bootstrap p10 >1.0.\n'
        '- Pass also needs event-layer net mean >0 and net median >=0 '
        '(C3 lesson: high hit rate with negative median is a lottery).\n'
        '- Fail = stop. No second round tuning thresholds.\n'
        % (item['id'], item.get('source', ''), item['title'],
           item.get('rule', ''))
    )
    with open(p, 'w') as f:
        f.write(body)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--run', action='store_true')
    args = ap.parse_args()

    items = load_queue()
    if args.list:
        for it in items:
            print(it['id'], it['status'], 'P%d' % it.get('priority', 99),
                  it['title'])
        return 0

    item = pick_next(items)
    if item is None:
        print('QUEUE EMPTY: no pending topic. Replenish from '
              'quant-strategy-repos-scan.md §2/§5 before next run.')
        return 0
    print('NEXT:', item['id'], item['title'])

    # Gate 1: data SHA (fail-closed)
    if not os.path.exists(DATA):
        print('BLOCKED: data file missing:', DATA)
        return 2
    got = sha_prefix(DATA)
    if got != EXPECTED_SHA:
        print('BLOCKED: data SHA mismatch: got %s expected %s... '
              'Do not run on a stale/wrong universe.' % (got, EXPECTED_SHA))
        return 2
    print('DATA OK: cache_full5_v2.npz sha prefix', got)

    # Gate 2: lock file
    if os.path.exists(LOCK):
        age = time.time() - os.path.getmtime(LOCK)
        if age < 3 * 3600:
            print('SKIP: lock present, age %.0fs — previous run in flight.' % age)
            return 0
        print('STALE LOCK (age %.0fs), removing.' % age)
        os.remove(LOCK)

    if args.dry_run:
        print('DRY RUN OK. Prereg would be:', prereg_path(item))
        return 0

    # Full run: prereg first, then runner if it exists
    write_prereg(item)
    runner = os.path.join(WORK, '31_%s.py' % item['slug'])
    if not os.path.exists(runner):
        item['status'] = 'blocked'
        item['reason'] = 'no runner script yet: %s' % runner
        item['updated'] = datetime.now(timezone.utc).isoformat()
        save_queue(items)
        print('BLOCKED: no runner script. Prereg stub written at',
              prereg_path(item), '— a human/agent must write the runner '
              'from the frozen spec, then re-queue the item.')
        return 3

    with open(LOCK, 'w') as f:
        f.write(json.dumps({'id': item['id'],
                            'started': datetime.now(timezone.utc).isoformat()}))
    try:
        r = subprocess.run([VENV_PY, runner], capture_output=True, text=True,
                           timeout=3000)
        print(r.stdout[-2000:])
        if r.returncode != 0:
            print(r.stderr[-2000:])
        if '403' in r.stdout + r.stderr or '429' in r.stdout + r.stderr:
            item['status'] = 'blocked'
            item['reason'] = '403/429 seen in runner output — stop, no retry'
        elif r.returncode == 0:
            item['status'] = 'done'
        else:
            item['status'] = 'failed'
            item['reason'] = 'runner exit %d' % r.returncode
        item['updated'] = datetime.now(timezone.utc).isoformat()
        save_queue(items)
        with open(LEDGER, 'a') as f:
            f.write(json.dumps({'id': item['id'], 'status': item['status'],
                                'at': item['updated'],
                                'reason': item.get('reason', '')},
                               ensure_ascii=False) + '\n')
        print('RESULT:', item['id'], item['status'])
        return 0 if item['status'] == 'done' else 1
    finally:
        if os.path.exists(LOCK):
            os.remove(LOCK)


if __name__ == '__main__':
    sys.exit(main())
