#!/usr/bin/env python3
"""2853 G3台账定版方案 DRYRUN: 2847(26字段writer+G2收紧校验) + 2848(去重+表头守卫) 合并writer.
自包含临时目录干跑, 不写正式台账, 不推仓库. 建议正式路径 research/helper/paper_ledger.csv
仅为建议未定版(见report). DRYRUN行不入正式台账. formal_pass=0."""
import csv, hashlib, os, subprocess, sys, tempfile

F19 = ["row_type","track","date","signal_date","entry_date","exit_date","code","settled_n",
       "nav_025","nav_05","nav_10","net_mean_05","win_rate","max_dd","verdict","blocked_reason",
       "acceptance_items_pass","criteria_version","note"]
NEW7 = ["strong_evidence_n","strong_evidence_net_mean","strong_evidence_net_mean_line",
        "strong_evidence_wins","strong_evidence_wins_line","strong_evidence_sd_assumption",
        "strong_evidence_flag"]
F26 = F19 + NEW7

# ===== 合并writer命令原文 (report逐字引用; DRYRUN版 note含DRYRUN) =====
MERGED_CODE = '''import csv, os, sys
from datetime import datetime
F19 = ['row_type', 'track', 'date', 'signal_date', 'entry_date', 'exit_date', 'code', 'settled_n', 'nav_025', 'nav_05', 'nav_10', 'net_mean_05', 'win_rate', 'max_dd', 'verdict', 'blocked_reason', 'acceptance_items_pass', 'criteria_version', 'note']
NEW7 = ['strong_evidence_n', 'strong_evidence_net_mean', 'strong_evidence_net_mean_line', 'strong_evidence_wins', 'strong_evidence_wins_line', 'strong_evidence_sd_assumption', 'strong_evidence_flag']
F = F19 + NEW7  # 表头v2: 前19同序零改动 + 尾追加7
STRONG = {30: (0.0150, 20), 50: (0.0116, 32)}  # 2833线 sd=0.05假设, 只记录不改判据
ledger, date = sys.argv[1], sys.argv[2]
acc = sys.argv[3] if len(sys.argv) > 3 else '0/6'
datetime.strptime(date, '%Y-%m-%d')
assert acc == '0/6', 'acceptance非0/6不得照抄BLOCKED行, 停'
def validate(rows):  # 2847 G2收紧: flag-only STRONG/NOT_STRONG拒绝
    errs = []
    for i, r in enumerate(rows):
        if None in r or r.get(None): errs.append(f'row{i} extra_cols'); continue
        v = {k: (r.get(k) or '') for k in NEW7}
        if all(x == '' for x in v.values()): continue
        if r.get('row_type') != 'MILESTONE':
            errs.append(f'row{i} strong fields only on MILESTONE'); continue
        try:
            n = int(v['strong_evidence_n']) if v['strong_evidence_n'] else None
            nm = float(v['strong_evidence_net_mean']) if v['strong_evidence_net_mean'] else None
            nml = float(v['strong_evidence_net_mean_line']) if v['strong_evidence_net_mean_line'] else None
            w = int(v['strong_evidence_wins']) if v['strong_evidence_wins'] else None
            wl = int(v['strong_evidence_wins_line']) if v['strong_evidence_wins_line'] else None
            sd = float(v['strong_evidence_sd_assumption']) if v['strong_evidence_sd_assumption'] else None
        except ValueError:
            errs.append(f'row{i} strong field not numeric'); continue
        flag = v['strong_evidence_flag']
        if flag not in ('', 'STRONG', 'NOT_STRONG', 'NA'): errs.append(f'row{i} bad flag')
        if n is not None and str(n) != str(r.get('settled_n')): errs.append(f'row{i} n!=settled_n')
        if flag in ('STRONG', 'NOT_STRONG'):
            if n not in STRONG: errs.append(f'row{i} flag={flag} requires n in 30/50 (G2)')
            else:
                hit = (nm is not None and nm >= STRONG[n][0]) or (w is not None and w >= STRONG[n][1])
                if flag == 'STRONG' and not hit: errs.append(f'row{i} flag=STRONG without hitting value (G2)')
                if flag == 'NOT_STRONG' and (nm is None or w is None): errs.append(f'row{i} flag=NOT_STRONG requires both values (G2)')
                if flag == 'NOT_STRONG' and hit: errs.append(f'row{i} flag inconsistent vs 2833')
        if n in STRONG:
            if nml is not None and abs(nml - STRONG[n][0]) > 1e-12: errs.append(f'row{i} net_mean_line mismatch')
            if wl is not None and wl != STRONG[n][1]: errs.append(f'row{i} wins_line mismatch')
            if sd is not None and abs(sd - 0.05) > 1e-12: errs.append(f'row{i} sd!=0.05')
            if w is not None and not (0 <= w <= n): errs.append(f'row{i} wins out of range')
        elif n is not None and flag not in ('', 'NA'): errs.append(f'row{i} n not 30/50 flag must NA/empty')
    return errs
rows = []
for track, ver in [('COLD62', '2821-v1'), ('W4_MID', '2743-v1.1')]:
    r = dict.fromkeys(F, '')
    r.update(row_type='BLOCKED', track=track, date=date, settled_n='0', verdict='BLOCKED',
             blocked_reason='isST_missing_acceptance_0of6_fail_closed',
             acceptance_items_pass=acc, criteria_version=ver,
             note='DRYRUN_2853_not_in_formal_ledger_no_signal')
    rows.append(r)
assert all(len(r) == 26 and r['code'] == '' and r['verdict'] == 'BLOCKED' and 'DRYRUN' in r['note'] for r in rows)
need_header = not os.path.exists(ledger) or os.path.getsize(ledger) == 0
existing, legacy19 = [], False
if not need_header:  # 表头守卫(2848): v2放行; 旧19列兼容读补空并一次性升v2; 其余拒绝
    with open(ledger, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames == F19: legacy19 = True
        elif rd.fieldnames != F:
            print(f'REJECT_HEADER_MISMATCH fieldnames={rd.fieldnames}'); sys.exit(2)
        existing = [{k: (r.get(k) or '') for k in F} | ({None: r[None]} if r.get(None) else {}) for r in rd]
errs = validate(existing + rows)
if errs:
    print(f'REJECT_VALIDATION errors={errs}'); sys.exit(5)
by, dup = {}, []  # 去重守卫(2848): 键=(BLOCKED,track,date)
for r in existing:
    if r['row_type'] == 'BLOCKED':
        k = (r['track'], r['date'])
        if k in by: dup.append(k)
        by[k] = r
if dup:
    print(f'REJECT_EXISTING_DUPLICATES keys={dup} 先人工核'); sys.exit(4)
present = [r for r in rows if (r['track'], r['date']) in by]
if len(present) == 2:
    print(f'REJECT_DUPLICATE date={date} 双轨已存在'); sys.exit(3)
if len(present) == 1:
    p = present[0]; old = by[(p['track'], p['date'])]
    if any(old[k] != p[k] for k in F):
        print(f"REJECT_PARTIAL_MISMATCH track={p['track']} date={date} 先人工核"); sys.exit(4)
    rows = [r for r in rows if r is not p]
    print(f"FILL_MISSING_ONLY present={p['track']} date={date}")
if need_header or legacy19:  # 建v2表头 / 旧19行补7空后整体重写为v2(前19不变)
    with open(ledger, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=F); w.writeheader(); w.writerows(existing); w.writerows(rows)
else:
    with open(ledger, 'a', newline='', encoding='utf-8') as f:
        csv.DictWriter(f, fieldnames=F).writerows(rows)
print(f'WROTE rows={len(rows)} header_created={int(need_header)} legacy19_upgraded={int(legacy19)} date={date}')
'''
# ===== 合并writer命令原文结束 =====

errors = []
def run_writer(ledger, date):
    return subprocess.run([sys.executable, "-", ledger, date], input=MERGED_CODE,
                          capture_output=True, text=True, timeout=60)
def read_raw(p):
    with open(p, newline="", encoding="utf-8") as f: return list(csv.reader(f))
def digest(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]
def check(name, cond):
    print(f"DRYRUN check {name}={cond}")
    if not cond: errors.append(name)

print(f"fields19={len(F19)} fields26={len(F26)} prefix19_ok={F26[:19]==F19}")
print("MERGED_CMD_BEGIN"); print(MERGED_CODE, end=""); print("MERGED_CMD_END")
print("suggested_formal_path=research/helper/paper_ledger.csv (建议未定版, 本轮不建不写)")

with tempfile.TemporaryDirectory(prefix="dryrun2853_") as td:
    led = os.path.join(td, "DRYRUN_paper_ledger.csv")
    # A 不存在 -> 建26表头+双轨BLOCKED DRYRUN
    pa = run_writer(led, "2026-12-15"); raw = read_raw(led)
    print(f"DRYRUN A_no_ledger exit={pa.returncode} out={pa.stdout.strip()!r} header_cols={len(raw[0])} rows={len(raw)-1} cols={[len(r) for r in raw[1:]]}")
    for r in raw[1:]: print("DRYRUN_ROW " + ",".join(r))
    check("A_exit0_header26", pa.returncode == 0 and raw[0] == F26 and "header_created=1" in pa.stdout)
    check("A_dual_blocked_dryrun_new7empty", len(raw) == 3 and all(
        len(r) == 26 and r[0] == "BLOCKED" and r[6] == "" and "DRYRUN" in r[18]
        and all(x == "" for x in r[19:]) for r in raw[1:]))
    check("A_tracks_versions", [(r[1], r[17]) for r in raw[1:]] == [("COLD62","2821-v1"),("W4_MID","2743-v1.1")])
    # B 同日重跑拒绝不变
    before = digest(led); pb = run_writer(led, "2026-12-15")
    print(f"DRYRUN B_same_day exit={pb.returncode} out={pb.stdout.strip()!r} rows={len(read_raw(led))-1} unchanged={digest(led)==before}")
    check("B_reject_exit3_unchanged", pb.returncode == 3 and digest(led) == before)
    # C 次日追加
    pc = run_writer(led, "2026-12-16"); raw = read_raw(led)
    print(f"DRYRUN C_next_day exit={pc.returncode} out={pc.stdout.strip()!r} rows={len(raw)-1} dates={[r[2] for r in raw[1:]]}")
    check("C_append_rows4", pc.returncode == 0 and len(raw) == 5 and [r[2] for r in raw[1:]] == ["2026-12-15"]*2 + ["2026-12-16"]*2)
    # D 旧19列兼容: 19表头+2旧行(12-14) -> 补空升v2并追加12-15双轨
    led_d = os.path.join(td, "DRYRUN_legacy19.csv")
    old_rows = [["BLOCKED", t, "2026-12-14", "", "", "", "", "0", "", "", "", "", "", "",
                 "BLOCKED", "isST_missing_acceptance_0of6_fail_closed", "0/6", v,
                 "DRYRUN_2853_legacy19_sample"] for t, v in [("COLD62","2821-v1"),("W4_MID","2743-v1.1")]]
    with open(led_d, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(F19); w.writerows(old_rows)
    pd = run_writer(led_d, "2026-12-15"); raw_d = read_raw(led_d)
    print(f"DRYRUN D_legacy19 exit={pd.returncode} out={pd.stdout.strip()!r} header_cols={len(raw_d[0])} rows={len(raw_d)-1} cols={[len(r) for r in raw_d[1:]]}")
    check("D_upgraded_v2", pd.returncode == 0 and raw_d[0] == F26 and "legacy19_upgraded=1" in pd.stdout)
    check("D_old_first19_unchanged_new7empty", [r[:19] for r in raw_d[1:3]] == old_rows
          and all(all(x == "" for x in r[19:]) for r in raw_d[1:3]) and len(raw_d) == 5)
    # D2 v2表头下19列短行兼容读补空: 同日已存短行与拟写一致 -> 补缺轨不报错
    led_d2 = os.path.join(td, "DRYRUN_short19_under_v2.csv")
    short = ["BLOCKED","COLD62","2026-12-15","","","","","0","","","","","","","BLOCKED",
             "isST_missing_acceptance_0of6_fail_closed","0/6","2821-v1","DRYRUN_2853_not_in_formal_ledger_no_signal"]
    with open(led_d2, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(F26); w.writerow(short)
    pd2 = run_writer(led_d2, "2026-12-15"); raw_d2 = read_raw(led_d2)
    print(f"DRYRUN D2_short19_under_v2 exit={pd2.returncode} out={pd2.stdout.strip()!r} rows={len(raw_d2)-1}")
    check("D2_fill_missing_only", pd2.returncode == 0 and "FILL_MISSING_ONLY" in pd2.stdout and len(raw_d2) == 3)
    # E flag-only STRONG 已存行 -> 校验拒绝exit5不变
    led_e = os.path.join(td, "DRYRUN_flagonly.csv")
    fx = dict.fromkeys(F26, ""); fx.update(row_type="MILESTONE", track="W4_MID", settled_n="30",
                                           verdict="RETAIN", strong_evidence_flag="STRONG", note="SAMPLE")
    with open(led_e, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=F26); w.writeheader(); w.writerow(fx)
    before_e = digest(led_e); pe = run_writer(led_e, "2026-12-15")
    print(f"DRYRUN E_flag_only_STRONG exit={pe.returncode} out={pe.stdout.strip()!r} unchanged={digest(led_e)==before_e}")
    check("E_reject_exit5_unchanged", pe.returncode == 5 and "G2" in pe.stdout and digest(led_e) == before_e)
    # F 完整STRONG已存 -> 校验过, 可追加BLOCKED
    led_f = os.path.join(td, "DRYRUN_complete_strong.csv")
    fx2 = dict(fx, strong_evidence_n="30", strong_evidence_net_mean="0.0160",
               strong_evidence_net_mean_line="0.0150", strong_evidence_wins="19",
               strong_evidence_wins_line="20", strong_evidence_sd_assumption="0.05")
    with open(led_f, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=F26); w.writeheader(); w.writerow(fx2)
    pf = run_writer(led_f, "2026-12-15")
    print(f"DRYRUN F_complete_STRONG exit={pf.returncode} out={pf.stdout.strip()!r} rows={len(read_raw(led_f))-1}")
    check("F_pass_append", pf.returncode == 0 and len(read_raw(led_f)) == 4)
    # G 表头不符拒绝
    led_g = os.path.join(td, "DRYRUN_badheader.csv"); open(led_g, "w").write("a,b,c\n1,2,3\n")
    before_g = digest(led_g); pg = run_writer(led_g, "2026-12-15")
    print(f"DRYRUN G_bad_header exit={pg.returncode} out={pg.stdout.strip()!r} unchanged={digest(led_g)==before_g}")
    check("G_reject_exit2_unchanged", pg.returncode == 2 and digest(led_g) == before_g)
    # H 空文件建表头
    led_h = os.path.join(td, "DRYRUN_empty.csv"); open(led_h, "w").close()
    ph = run_writer(led_h, "2026-12-15"); raw_h = read_raw(led_h)
    print(f"DRYRUN H_empty exit={ph.returncode} out={ph.stdout.strip()!r} header26={raw_h[0]==F26} rows={len(raw_h)-1}")
    check("H_header_created", ph.returncode == 0 and raw_h[0] == F26 and len(raw_h) == 3)

print(f"DRYRUN errors={errors}")
print("ALL_CHECKS_PASS" if not errors else "CHECKS_FAILED")
print("formal_pass=0 paper=0/30 signals_emitted=0 formal_ledger_written=0 dryrun_only=1 suggested_path_undecided=1")
assert not errors
