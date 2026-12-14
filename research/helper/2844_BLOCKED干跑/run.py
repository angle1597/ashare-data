#!/usr/bin/env python3
"""2844 明日BLOCKED行干跑演练 (DRYRUN only).

按2839三条命令在临时副本干跑: CMD1验收器实跑(只读) + CMD2双轨BLOCKED行追加
(逐字代码, 目标=临时目录副本) + CMD3 tail -n 2 尾行核对.
干跑产物只存在于 TemporaryDirectory, 退出即删; 本脚本输出每行干跑行均带DRYRUN前缀.
绝不写正式台账、不出信号、formal_pass=0.
另测两个可执行性隐患(均在临时目录): 重跑追加的重复行、无表头新建文件.
"""
import csv, os, subprocess, sys, tempfile

W = os.path.expanduser('~/workspace')
OUT2839 = f'{W}/goals/goal-4/hidden_files/helper-2217-1214/work/out/2839_明日检查单/output.txt'
TEMPLATE = f'{W}/goals/goal-4/hidden_files/helper-2157-1214/work/out/2826_纸面台账接线/ledger_template.csv'
SAMPLE = f'{W}/goals/goal-4/hidden_files/helper-2207-1214/work/out/2831_BLOCKED首行预演/sample_blocked_20261215.csv'
ACCEPT_DIR = f'{W}/helper2821_2825/2824_isST验收器'
FIELDS = ["row_type","track","date","signal_date","entry_date","exit_date","code","settled_n",
          "nav_025","nav_05","nav_10","net_mean_05","win_rate","max_dd","verdict",
          "blocked_reason","acceptance_items_pass","criteria_version","note"]
EXPECTED_TRACKS = [('COLD62', '2821-v1'), ('W4_MID', '2743-v1.1')]

# --- 素材核对: 2826模板 / 2831 SAMPLE / 2839候选行与命令 ---
with open(TEMPLATE, encoding='utf-8') as f:
    trows = list(csv.reader(f))
print(f"DRYRUN template_fields={len(trows[0])} header_match={trows[0] == FIELDS} template_data_rows={len(trows) - 1}")
with open(SAMPLE, encoding='utf-8') as f:
    srows = list(csv.DictReader(f))
print(f"DRYRUN sample2831_rows={len(srows)} sample_all_BLOCKED="
      f"{all(r['row_type'] == 'BLOCKED' and r['verdict'] == 'BLOCKED' for r in srows)} "
      f"sample_code_empty={all(r['code'] == '' for r in srows)} (仅格式参照, 不入干跑副本)")

src = open(OUT2839, encoding='utf-8').read().splitlines()
cand = [ln.split(' ', 1)[1] for ln in src if ln.startswith('FORMAL_ROW_CANDIDATE ')]
cmds_present = [any(ln.startswith(f'CMD_TOMORROW_{i}') for ln in src) for i in (1, 2, 3)]
print(f"DRYRUN src2839_candidate_rows={len(cand)} cmd123_present={cmds_present} "
      f"candidate_field_counts={[len(r.split(',')) for r in cand]}")
assert len(cand) == 2 and all(cmds_present) and all(len(r.split(',')) == 19 for r in cand)

# --- CMD1: 2824验收器实跑 (只读; 今晚状态, 明日须当日复跑) ---
p1 = subprocess.run([sys.executable, 'run.py'], cwd=ACCEPT_DIR,
                    capture_output=True, text=True, timeout=600)
overall = [ln for ln in p1.stdout.splitlines() if ln.startswith('OVERALL')]
print(f"DRYRUN cmd1_accept_exit={p1.returncode} overall={overall} "
      f"(1=FAIL fail-closed, 与2839一致才可走BLOCKED行; 0则停)")

# --- CMD2 逐字追加代码 (与2839 output.txt CMD_TOMORROW_2 一致, 仅LEDGER指向临时副本) ---
append_code = (
    "import csv,sys; F=" + repr(FIELDS) + "\n"
    "rows=[dict(zip(F,r.split(','))) for r in " + repr(cand) + "]\n"
    "assert all(r['code']=='' and r['verdict']=='BLOCKED' and 'SAMPLE' not in r['note'] for r in rows)\n"
    "with open(sys.argv[1],'a',newline='',encoding='utf-8') as f: csv.DictWriter(f,fieldnames=F).writerows(rows)\n"
)

errors = []
with tempfile.TemporaryDirectory(prefix='dryrun2844_') as td:
    ledger = os.path.join(td, 'DRYRUN_ledger_copy.csv')
    # 前置条件 (2839 C7): 副本以2826模板表头新建, 0数据行
    with open(ledger, 'w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow(FIELDS)

    # CMD2 干跑
    p2 = subprocess.run([sys.executable, '-', ledger], input=append_code,
                        capture_output=True, text=True, timeout=60)
    print(f"DRYRUN cmd2_append_exit={p2.returncode} stderr={p2.stderr.strip()!r}")

    # CMD3 干跑: tail -n 2
    p3 = subprocess.run(['tail', '-n', '2', ledger], capture_output=True, text=True, timeout=60)
    tail_lines = p3.stdout.strip().splitlines()
    print(f"DRYRUN cmd3_tail_exit={p3.returncode} tail_lines={len(tail_lines)}")
    for ln in tail_lines:
        print(f"DRYRUN_TAIL {ln}")  # 干跑行标注, 非正式台账记录

    # 尾行逐字段核对
    with open(ledger, encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    checks = {
        'total_data_rows==2': len(rows) == 2,
        'tracks_order': [(r['track'], r['criteria_version']) for r in rows] == EXPECTED_TRACKS,
        'row_type_verdict_BLOCKED': all(r['row_type'] == 'BLOCKED' and r['verdict'] == 'BLOCKED' for r in rows),
        'date_2026-12-15': all(r['date'] == '2026-12-15' for r in rows),
        'code_signal_dates_empty': all(r[k] == '' for r in rows
                                       for k in ('code', 'signal_date', 'entry_date', 'exit_date')),
        'nav_stats_empty': all(r[k] == '' for r in rows
                               for k in ('nav_025', 'nav_05', 'nav_10', 'net_mean_05', 'win_rate', 'max_dd')),
        'settled_n_0': all(r['settled_n'] == '0' for r in rows),
        'acceptance_0of6': all(r['acceptance_items_pass'] == '0/6' for r in rows),
        'blocked_reason_filled': all(r['blocked_reason'] == 'isST_missing_acceptance_0of6_fail_closed' for r in rows),
        'note_formal_no_SAMPLE': all(r['note'] == 'formal_blocked_20261215_no_signal' for r in rows),
        'tail_matches_rows': tail_lines == cand,
        'header_intact': open(ledger, encoding='utf-8').readline().strip() == ','.join(FIELDS),
    }
    for k, v in checks.items():
        print(f"DRYRUN check {k}={v}")
        if not v:
            errors.append(k)

    # 隐患1: CMD2无去重守卫, 重跑一次即重复 (临时副本实测)
    p2b = subprocess.run([sys.executable, '-', ledger], input=append_code,
                         capture_output=True, text=True, timeout=60)
    with open(ledger, encoding='utf-8') as f:
        n_after_rerun = len(list(csv.DictReader(f)))
    print(f"DRYRUN hazard_rerun_append_exit={p2b.returncode} rows_after_2nd_append={n_after_rerun} "
          f"(无去重: 明日追加前须先tail查2026-12-15双轨行是否已存在, 只跑一次)")

    # 隐患2: LEDGER不存在时追加会建无表头文件 (2839要求先以模板表头新建, 此为前置条件实测)
    nohead = os.path.join(td, 'DRYRUN_noheader.csv')
    p2c = subprocess.run([sys.executable, '-', nohead], input=append_code,
                         capture_output=True, text=True, timeout=60)
    first = open(nohead, encoding='utf-8').readline().strip()
    print(f"DRYRUN hazard_noheader_exit={p2c.returncode} first_line_is_header={first == ','.join(FIELDS)} "
          f"(不存在的路径追加不报错但无表头: 明日必须先建表头再追加)")

    # 守卫: SAMPLE行喂给CMD2断言应被拦截 (2831行不得冒充正式行)
    sample_code = append_code.replace(repr(cand),
                                      repr([','.join(r[f] for f in FIELDS) for r in srows]))
    p2d = subprocess.run([sys.executable, '-', os.path.join(td, 'DRYRUN_guard.csv')],
                         input=sample_code, capture_output=True, text=True, timeout=60)
    print(f"DRYRUN guard_sample_rows_exit={p2d.returncode} blocked={p2d.returncode != 0} "
          f"(SAMPLE标注行被CMD2 assert拦截, 如预期)")

print(f"DRYRUN errors={errors}")
executable = (p1.returncode == 1 and p2.returncode == 0 and p3.returncode == 0 and not errors)
print(f"DRYRUN verdict_cmd_executable={executable} "
      f"(CMD1 exit=1 fail-closed / CMD2 exit=0 追加2行 / CMD3 tail 2行全核对过; "
      f"前提: 明日当日验收仍0/6且台账先建表头且追加只跑一次)")
print("signals_emitted=0 formal_pass=0 paper=0/30 formal_ledger_written=0 dryrun_temp_deleted=1")
print("note=DRYRUN演练仅判命令可执行性; 2026-12-15当日验收/补数/正式台账路径未核实, 须当日复核")
