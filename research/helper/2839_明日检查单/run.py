#!/usr/bin/env python3
"""2839 明日(2026-12-15)BLOCKED正式行出具检查单: 只检查/列命令, 不出信号不入账不填造.
实测: 面板止日/isST覆盖(gzip流式按日聚合) + 2824验收器当前状态(子进程实跑) + 2826模板/2831样例核对.
"""
import csv, gzip, os, subprocess, sys
from collections import defaultdict

W = os.path.expanduser('~/workspace')
PANEL = f'{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
SUPP = f'{W}/data-3y/supplement'
ACCEPT = f'{W}/helper2821_2825/2824_isST验收器/run.py'
TEMPLATE = f'{W}/goals/goal-4/hidden_files/helper-2157-1214/work/out/2826_纸面台账接线/ledger_template.csv'
SAMPLE = f'{W}/goals/goal-4/hidden_files/helper-2207-1214/work/out/2831_BLOCKED首行预演/sample_blocked_20261215.csv'
ANCHOR, TOMORROW = '2026-12-08', '2026-12-15'
FIELDS = ["row_type","track","date","signal_date","entry_date","exit_date","code","settled_n",
          "nav_025","nav_05","nav_10","net_mean_05","win_rate","max_dd","verdict",
          "blocked_reason","acceptance_items_pass","criteria_version","note"]

# 1) 面板流式按日聚合 (不全量载入)
per = defaultdict(lambda: [0,0,0,0,0])  # rows,isST_valid,isST1,amount_nonempty,turnover_nonempty
cols = []
with gzip.open(PANEL,'rt',encoding='utf-8') as f:
    r = csv.DictReader(f); cols = r.fieldnames or []
    for x in r:
        d = x.get('date',''); a = per[d]; a[0] += 1
        v = (x.get('isST') or '').strip()
        if v in ('0','1','0.0','1.0'):
            a[1] += 1; a[2] += (v in ('1','1.0'))
        if (x.get('amount') or '').strip(): a[3] += 1
        if (x.get('turnover') or '').strip(): a[4] += 1
dates = sorted(per); panel_end = dates[-1] if dates else 'NONE'
isst_dates = [d for d in dates if per[d][1] > 0]
isst_latest = isst_dates[-1] if isst_dates else 'NONE'
ext = [d for d in dates if d > ANCHOR]
print(f"panel_cols={cols}")
print(f"panel_end={panel_end} panel_days={len(dates)} total_rows={sum(per[d][0] for d in dates)}")
for d in dates[-6:]:
    a = per[d]; print(f"DAY {d} rows={a[0]} isST_valid={a[1]} isST1={a[2]} amount_nonempty={a[3]} turnover_nonempty={a[4]}")
print(f"isST_latest_valid_date={isst_latest} ext_dates={ext} ext_rows={sum(per[d][0] for d in ext)} "
      f"ext_isST_valid={sum(per[d][1] for d in ext)} ext_amount_nonempty={sum(per[d][3] for d in ext)} "
      f"ext_turnover_nonempty={sum(per[d][4] for d in ext)}")
print(f"tomorrow={TOMORROW} tomorrow_in_panel={TOMORROW in per} (开盘前本应无当日行)")

# 2) 补数目录 + 2824验收器实跑 (只读; 退出码1=FAIL fail-closed)
print(f"supp_dir_exists={os.path.isdir(SUPP)} supp_ext_fields={os.path.exists(SUPP+'/ext_fields.csv')} "
      f"supp_provenance={os.path.exists(SUPP+'/provenance.json')}")
p = subprocess.run([sys.executable, ACCEPT], capture_output=True, text=True, timeout=600)
items = [ln for ln in p.stdout.splitlines() if ln.startswith(('ITEM','OVERALL','PANEL_END','EXT '))]
for ln in items: print("ACCEPT2824 " + ln)
print(f"accept2824_exit={p.returncode} (0=PASS 1=FAIL fail-closed)")
accept_pass = (p.returncode == 0)

# 3) 2826模板 + 2831样例核对 (只读)
with open(TEMPLATE, encoding='utf-8') as f: trows = list(csv.reader(f))
print(f"template_header_match={trows[0]==FIELDS} template_data_rows={len(trows)-1}")
with open(SAMPLE, encoding='utf-8') as f: srows = list(csv.DictReader(f))
print(f"sample2831_rows={len(srows)} sample_tracks={[r['track'] for r in srows]} "
      f"sample_all_BLOCKED={all(r['row_type']=='BLOCKED' and r['verdict']=='BLOCKED' for r in srows)} "
      f"sample_code_empty={all(r['code']=='' for r in srows)} sample_labelled={all('SAMPLE' in r['note'] for r in srows)}")

# 4) 检查单逐项状态 (今晚预检; 明日开盘前须按顺序复核)
chk = [
 ("C1 面板止日>=2026-12-14且明日无预填行", 'PASS' if panel_end>='2026-12-14' and TOMORROW not in per else 'FAIL',
  f"panel_end={panel_end} tomorrow_in_panel={TOMORROW in per}"),
 ("C2 isST延段覆盖(>2026-12-08)", 'PASS' if ext and sum(per[d][1] for d in ext)==sum(per[d][0] for d in ext) else 'BLOCKED',
  f"isST_latest={isst_latest} ext_isST_valid={sum(per[d][1] for d in ext)}/{sum(per[d][0] for d in ext)}"),
 ("C3 补数目录ext_fields+provenance", 'PASS' if os.path.exists(SUPP+'/ext_fields.csv') and os.path.exists(SUPP+'/provenance.json') else 'BLOCKED',
  f"supp_dir_exists={os.path.isdir(SUPP)}"),
 ("C4 2824六项验收", 'PASS' if accept_pass else 'BLOCKED', f"exit={p.returncode} 见ACCEPT2824行"),
 ("C5 2826模板19字段/0数据行", 'PASS' if trows[0]==FIELDS and len(trows)==1 else 'FAIL',
  f"header_match={trows[0]==FIELDS} data_rows={len(trows)-1}"),
 ("C6 2831 SAMPLE双轨行可作格式参照(不入正式)", 'PASS' if len(srows)==2 else 'FAIL', f"rows={len(srows)}"),
 ("C7 正式台账文件路径已确立", 'BLOCKED', "2826仅模板,正式台账路径未核实;明日先确认/以模板表头新建,不得把SAMPLE改名冒充"),
 ("C8 明日信号出具资格", 'BLOCKED' if not accept_pass else 'PASS',
  "验收未全过=>只记BLOCKED正式行,signal/code/NAV全空" if not accept_pass else "验收全过才可按冻结口径另议"),
]
for name, st, ev in chk: print(f"CHECK {st} {name} | {ev}")

# 5) 明日双轨BLOCKED正式行: 确切字段+生成命令 (只列不执行; note去SAMPLE, 其余同2831口径)
rows = [
 "BLOCKED,COLD62,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2821-v1,formal_blocked_20261215_no_signal",
 "BLOCKED,W4_MID,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2743-v1.1,formal_blocked_20261215_no_signal",
]
print("FORMAL_FIELDS=" + ",".join(FIELDS))
for r in rows: print("FORMAL_ROW_CANDIDATE " + r)
print("CMD_TOMORROW_1_accept: cd ~/workspace/helper2821_2825/2824_isST验收器 && python3 run.py; echo exit=$?  # 须当日实测,0/6才用下面BLOCKED行;全PASS则停,不得照抄")
print("CMD_TOMORROW_2_append_only_if_0of6_and_ledger_confirmed:")
print("  LEDGER=<明日确认的正式台账csv路径>  # 未核实,先确认;不存在则先以2826模板表头新建")
print("  python3 - \"$LEDGER\" <<'PY'")
print("  import csv,sys; F=" + repr(FIELDS))
print("  rows=[dict(zip(F,r.split(','))) for r in " + repr(rows) + "]")
print("  assert all(r['code']=='' and r['verdict']=='BLOCKED' and 'SAMPLE' not in r['note'] for r in rows)")
print("  with open(sys.argv[1],'a',newline='',encoding='utf-8') as f: csv.DictWriter(f,fieldnames=F).writerows(rows)")
print("  PY")
print("CMD_TOMORROW_3_verify: tail -n 2 \"$LEDGER\"  # 核对双轨各1行/date=2026-12-15/code空/acceptance=0/6; 已BLOCKED行永不转正式")
print(f"signals_emitted=0 formal_pass=0 paper=0/30 executed_append=0 note=只出检查单,明日状态未核实须当日复核")
