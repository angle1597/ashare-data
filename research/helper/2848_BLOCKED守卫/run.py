#!/usr/bin/env python3
"""2848 BLOCKED行去重与表头守卫 (DRYRUN only).

2844两隐患: 2839 CMD2原版无去重(重跑行数2->4)、LEDGER不存在时建无表头文件.
本脚本内嵌守卫版writer命令原文(GUARDED_CODE, 与report.md逐字一致), 在临时目录
以子进程干跑四场景+两负例:
 A LEDGER不存在 -> 先建19字段表头再写双轨BLOCKED行
 B 同日重跑     -> 拒绝(exit=3)且文件字节不变
 C 次日         -> 可追加双轨行
 D 仅一轨已存在 -> 仅当已存行与拟写行逐字段一致才只补缺轨(幂等补全);
                   不一致则拒绝(exit=4), 不猜测半成品状态
 E 表头不符     -> 拒绝(exit=2)且不变;  F 空文件 -> 先建表头再写
干跑产物只在TemporaryDirectory, 退出即删; 不写正式台账, formal_pass=0.
"""
import csv, hashlib, os, subprocess, sys, tempfile

FIELDS = ["row_type", "track", "date", "signal_date", "entry_date", "exit_date", "code",
          "settled_n", "nav_025", "nav_05", "nav_10", "net_mean_05", "win_rate", "max_dd",
          "verdict", "blocked_reason", "acceptance_items_pass", "criteria_version", "note"]

# ===== 守卫版命令原文 (report.md逐字引用此段; 用法见report) =====
GUARDED_CODE = '''import csv, os, sys
from datetime import datetime
F = ['row_type', 'track', 'date', 'signal_date', 'entry_date', 'exit_date', 'code', 'settled_n', 'nav_025', 'nav_05', 'nav_10', 'net_mean_05', 'win_rate', 'max_dd', 'verdict', 'blocked_reason', 'acceptance_items_pass', 'criteria_version', 'note']
ledger, date = sys.argv[1], sys.argv[2]
acc = sys.argv[3] if len(sys.argv) > 3 else '0/6'
datetime.strptime(date, '%Y-%m-%d')  # 日期格式守卫
assert acc == '0/6', 'acceptance非0/6不得照抄BLOCKED行, 停'
rows = []
for track, ver in [('COLD62', '2821-v1'), ('W4_MID', '2743-v1.1')]:
    r = dict.fromkeys(F, '')
    r.update(row_type='BLOCKED', track=track, date=date, settled_n='0', verdict='BLOCKED',
             blocked_reason='isST_missing_acceptance_0of6_fail_closed',
             acceptance_items_pass=acc, criteria_version=ver,
             note='formal_blocked_' + date.replace('-', '') + '_no_signal')
    rows.append(r)
assert all(r['code'] == '' and r['verdict'] == 'BLOCKED' and 'SAMPLE' not in r['note'] for r in rows)
need_header = not os.path.exists(ledger) or os.path.getsize(ledger) == 0
existing = []
if not need_header:  # 表头守卫: 已存文件表头必须与19字段逐字一致
    with open(ledger, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != F:
            print(f'REJECT_HEADER_MISMATCH fieldnames={rd.fieldnames}'); sys.exit(2)
        existing = list(rd)
# 去重守卫: 以(row_type=BLOCKED, track, date)为键查当日双轨是否已存
by, dup = {}, []
for r in existing:
    if r['row_type'] == 'BLOCKED':
        k = (r['track'], r['date'])
        if k in by: dup.append(k)
        by[k] = r
if dup:
    print(f'REJECT_EXISTING_DUPLICATES keys={dup} 先人工核台账'); sys.exit(4)
present = [r for r in rows if (r['track'], r['date']) in by]
if len(present) == 2:
    print(f'REJECT_DUPLICATE date={date} 双轨BLOCKED行已存在, 不重复追加'); sys.exit(3)
if len(present) == 1:  # 半成品: 一致才补缺轨, 不一致拒绝
    p = present[0]; old = by[(p['track'], p['date'])]
    if any(old[k] != p[k] for k in F):
        print(f"REJECT_PARTIAL_MISMATCH track={p['track']} date={date} 已存行与拟写行不一致, 先人工核"); sys.exit(4)
    rows = [r for r in rows if r is not p]
    print(f"FILL_MISSING_ONLY present={p['track']} date={date}")
with open(ledger, 'w' if need_header else 'a', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=F)
    if need_header: w.writeheader()  # 表头守卫: 不存在/空文件先建表头
    w.writerows(rows)
print(f'WROTE rows={len(rows)} header_created={int(need_header)} date={date}')
'''
# ===== 守卫版命令原文结束 =====

errors = []


def run_writer(ledger, date):
    return subprocess.run([sys.executable, '-', ledger, date], input=GUARDED_CODE,
                          capture_output=True, text=True, timeout=60)


def read_rows(ledger):
    with open(ledger, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        return rd.fieldnames, list(rd)


def digest(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()[:12]


def check(name, cond):
    print(f"DRYRUN check {name}={cond}")
    if not cond:
        errors.append(name)


with tempfile.TemporaryDirectory(prefix='dryrun2848_') as td:
    ledger = os.path.join(td, 'DRYRUN_ledger.csv')

    # 场景A: LEDGER不存在 -> 先建表头再写双轨行
    assert not os.path.exists(ledger)
    pa = run_writer(ledger, '2026-12-15')
    hdr, rows = read_rows(ledger)
    print(f"DRYRUN A_no_ledger exit={pa.returncode} stdout={pa.stdout.strip()!r} "
          f"header_fields={len(hdr) if hdr else 0} data_rows={len(rows)} "
          f"tracks={[(r['track'], r['criteria_version']) for r in rows]}")
    for r in rows:
        print("DRYRUN_ROW " + ",".join(r[k] for k in FIELDS))
    check('A_exit0_header_created', pa.returncode == 0 and 'header_created=1' in pa.stdout)
    check('A_header_19fields_match', hdr == FIELDS)
    check('A_dual_blocked_rows', len(rows) == 2 and all(
        r['row_type'] == 'BLOCKED' and r['verdict'] == 'BLOCKED' and r['code'] == ''
        and r['date'] == '2026-12-15' and r['acceptance_items_pass'] == '0/6'
        and r['settled_n'] == '0' and 'SAMPLE' not in r['note'] for r in rows))

    # 场景B: 同日重跑 -> 拒绝且行数/字节不变 (修2844隐患1: 原版2->4)
    before = digest(ledger)
    pb = run_writer(ledger, '2026-12-15')
    _, rows_b = read_rows(ledger)
    print(f"DRYRUN B_same_day_rerun exit={pb.returncode} stdout={pb.stdout.strip()!r} "
          f"data_rows={len(rows_b)} bytes_unchanged={digest(ledger) == before}")
    check('B_rejected_exit3', pb.returncode == 3 and 'REJECT_DUPLICATE' in pb.stdout)
    check('B_rows_still_2_unchanged', len(rows_b) == 2 and digest(ledger) == before)

    # 场景C: 次日 -> 可追加
    pc = run_writer(ledger, '2026-12-16')
    _, rows_c = read_rows(ledger)
    print(f"DRYRUN C_next_day exit={pc.returncode} stdout={pc.stdout.strip()!r} "
          f"data_rows={len(rows_c)} dates={[r['date'] for r in rows_c]}")
    check('C_exit0_appended', pc.returncode == 0 and 'header_created=0' in pc.stdout)
    check('C_rows_4_dates', len(rows_c) == 4 and [r['date'] for r in rows_c] ==
          ['2026-12-15', '2026-12-15', '2026-12-16', '2026-12-16'])

    # 场景D: 仅一轨已存在(逐字段一致) -> 只补缺轨
    led_d = os.path.join(td, 'DRYRUN_partial.csv')
    with open(led_d, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerow(rows[0])
    pd = run_writer(led_d, '2026-12-15')
    _, rows_d = read_rows(led_d)
    print(f"DRYRUN D_partial_one_track exit={pd.returncode} stdout={pd.stdout.strip()!r} "
          f"data_rows={len(rows_d)} tracks={[r['track'] for r in rows_d]}")
    check('D_fill_missing_only', pd.returncode == 0 and 'FILL_MISSING_ONLY' in pd.stdout
          and 'WROTE rows=1' in pd.stdout)
    check('D_rows_2_dual_order', len(rows_d) == 2
          and [r['track'] for r in rows_d] == ['COLD62', 'W4_MID'])

    # 负例D2: 仅一轨已存在但内容不一致 -> 拒绝且不变
    led_d2 = os.path.join(td, 'DRYRUN_partial_bad.csv')
    bad = dict(rows[0], note='manual_edit_unknown')
    with open(led_d2, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerow(bad)
    before_d2 = digest(led_d2)
    pd2 = run_writer(led_d2, '2026-12-15')
    print(f"DRYRUN D2_partial_mismatch exit={pd2.returncode} stdout={pd2.stdout.strip()!r} "
          f"bytes_unchanged={digest(led_d2) == before_d2}")
    check('D2_rejected_exit4_unchanged', pd2.returncode == 4
          and 'REJECT_PARTIAL_MISMATCH' in pd2.stdout and digest(led_d2) == before_d2)

    # 负例E: 表头不符 -> 拒绝且不变
    led_e = os.path.join(td, 'DRYRUN_badheader.csv')
    with open(led_e, 'w', encoding='utf-8') as f:
        f.write('a,b,c\n1,2,3\n')
    before_e = digest(led_e)
    pe = run_writer(led_e, '2026-12-15')
    print(f"DRYRUN E_bad_header exit={pe.returncode} stdout={pe.stdout.strip()!r} "
          f"bytes_unchanged={digest(led_e) == before_e}")
    check('E_rejected_exit2_unchanged', pe.returncode == 2
          and 'REJECT_HEADER_MISMATCH' in pe.stdout and digest(led_e) == before_e)

    # 场景F: 空文件(0字节) -> 先建表头再写 (修2844隐患2的空文件变体)
    led_f = os.path.join(td, 'DRYRUN_empty.csv')
    open(led_f, 'w').close()
    pf = run_writer(led_f, '2026-12-15')
    hdr_f, rows_f = read_rows(led_f)
    print(f"DRYRUN F_empty_file exit={pf.returncode} stdout={pf.stdout.strip()!r} "
          f"header_match={hdr_f == FIELDS} data_rows={len(rows_f)}")
    check('F_header_created_rows2', pf.returncode == 0 and hdr_f == FIELDS and len(rows_f) == 2)

print(f"DRYRUN errors={errors}")
print(f"DRYRUN verdict_guard_ok={not errors} "
      f"(A建表头+双轨/B同日拒绝不变/C次日可追加/D一致补缺轨/D2不一致拒绝/E表头拒绝/F空文件建表头)")
print("signals_emitted=0 formal_pass=0 paper=0/30 formal_ledger_written=0 dryrun_temp_deleted=1")
print("note=DRYRUN临时副本演练; 正式台账路径/当日验收状态未核实, 明日须先跑CMD1当日验收(0/6才写)再用守卫版命令")
