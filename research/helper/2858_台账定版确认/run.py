#!/usr/bin/env python3
"""2858 台账定版确认清单: 2853建议路径/表头v2/合并writer启用前逐项PASS/BLOCKED.
只清单不启用不写正式台账, 不推仓库. 可测项实测(临时目录干跑), 需主线确认项标BLOCKED.
formal_pass=0."""
import ast, csv, hashlib, os, subprocess, sys, tempfile

HOME = os.path.expanduser("~")
SRC2853 = os.path.join(HOME, "workspace/helper2851_2855/2853_台账定版方案/run.py")
RPT2853 = os.path.join(HOME, "workspace/helper2851_2855/2853_台账定版方案/report.md")
RPT2854 = os.path.join(HOME, "workspace/helper2851_2855/2854_首行命令包/report.md")

items = []  # (id, name, status, evidence, who)
def item(i, name, status, evidence, who="-"):
    items.append((i, name, status, evidence, who))

# --- 取2853合并writer原文与字段定义(只读) ---
src = open(SRC2853, encoding="utf-8").read()
rpt = open(RPT2853, encoding="utf-8").read()
rpt54 = open(RPT2854, encoding="utf-8").read()
tree = ast.parse(src)
vals = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        try: vals[node.targets[0].id] = ast.literal_eval(node.value)
        except Exception: pass
F19, NEW7, CODE = vals["F19"], vals["NEW7"], vals["MERGED_CODE"]
F26 = F19 + NEW7  # 2853中F26=F19+NEW7表达式, 非字面量

def run_writer(ledger, date, acc=None):
    args = [sys.executable, "-", ledger, date] + ([acc] if acc else [])
    return subprocess.run(args, input=CODE, capture_output=True, text=True, timeout=60)
def read_raw(p):
    with open(p, newline="", encoding="utf-8") as f: return list(csv.reader(f))
def digest(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]

# C01 建议路径本地无同名文件(只读检查, 限workspace深度4)
hits = []
for root, dirs, files in os.walk(os.path.join(HOME, "workspace")):
    if root[len(HOME):].count(os.sep) > 5: dirs[:] = []
    if "paper_ledger.csv" in files: hits.append(os.path.join(root, "paper_ledger.csv"))
item("C01", "建议路径research/helper/paper_ledger.csv本地无同名正式文件",
     "PASS" if not hits else "BLOCKED", f"本地workspace查paper_ledger.csv hits={hits}")

# C02 路径仓库侧存在性/定版确认: 本轮不拉仓库, 未核实
item("C02", "建议路径仓库侧是否已存在+路径定版确认", "BLOCKED",
     "2853原文'建议未定版'; 本轮只写本地未核实仓库侧", "主线确认路径并核仓库侧无冲突文件")

# C03 表头v2一致性: 26=2826前19+2838新7(以2853代码定义为准, 2826/2838原目录本地不在)
ok03 = (len(F19) == 19 and len(NEW7) == 7 and len(F26) == 26 and F26[:19] == F19
        and F26[19:] == NEW7 and len(set(F26)) == 26
        and all(x.startswith("strong_evidence_") for x in NEW7)
        and "2826原19同序零改动+尾追加7" in rpt)
item("C03", "表头v2 26字段=前19同序+尾追加strong_evidence新7无重名", "PASS" if ok03 else "BLOCKED",
     f"len19={len(F19)} len7={len(NEW7)} len26={len(F26)} prefix_ok={F26[:19]==F19} uniq={len(set(F26))} (2826/2838原目录本地未在,以2853代码+report为准)")

# C04 表头v2定版确认
item("C04", "表头v2正式定版确认", "BLOCKED",
     "2853/2854均声明表头仍建议未定版; 2841 G3未解", "主线确认v2为正式表头(或改v1)")

with tempfile.TemporaryDirectory(prefix="dryrun2858_") as td:
    led = os.path.join(td, "DRYRUN_ledger.csv")
    pa = run_writer(led, "2026-12-15"); raw = read_raw(led)
    # C05 合并writer核心干跑
    ok05 = (pa.returncode == 0 and raw[0] == F26 and len(raw) == 3
            and all(len(r) == 26 and r[0] == "BLOCKED" and r[6] == "" and all(x == "" for x in r[19:]) for r in raw[1:]))
    item("C05", "合并writer核心干跑(建26表头+双轨BLOCKED+新7空+code空)", "PASS" if ok05 else "BLOCKED",
         f"exit={pa.returncode} out={pa.stdout.strip()!r} rows={len(raw)-1}")
    # C10 criteria_version两轨 (借C05产物)
    vers = [(r[1], r[17]) for r in raw[1:]]
    item("C10", "criteria_version两轨COLD62=2821-v1/W4_MID=2743-v1.1",
         "PASS" if vers == [("COLD62", "2821-v1"), ("W4_MID", "2743-v1.1")] else "BLOCKED", f"{vers}")
    # C11 DRYRUN note现状
    notes = [r[18] for r in raw[1:]]
    item("C11", "DRYRUN note替换正式note(formal_blocked_<日期>_no_signal)启用步骤",
         "BLOCKED", f"步骤2853已写明但未执行; 干跑note={notes}仍含DRYRUN, 且须同步去DRYRUN断言",
         "主线确认定版后由首行执行者改note+去断言并复跑干跑")
    # C06 去重守卫
    before = digest(led); pb = run_writer(led, "2026-12-15")
    item("C06", "去重守卫同日重跑拒绝且字节不变",
         "PASS" if pb.returncode == 3 and digest(led) == before else "BLOCKED",
         f"exit={pb.returncode} out={pb.stdout.strip()!r} unchanged={digest(led)==before}")
    # C07 表头守卫+legacy19升级
    bad = os.path.join(td, "bad.csv"); open(bad, "w").write("a,b,c\n1,2,3\n")
    bg = digest(bad); pg = run_writer(bad, "2026-12-15")
    leg = os.path.join(td, "legacy.csv")
    old = [["BLOCKED", t, "2026-12-14", "", "", "", "", "0", "", "", "", "", "", "", "BLOCKED",
            "isST_missing_acceptance_0of6_fail_closed", "0/6", v, "SAMPLE"]
           for t, v in [("COLD62", "2821-v1"), ("W4_MID", "2743-v1.1")]]
    with open(leg, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(F19); w.writerows(old)
    pl = run_writer(leg, "2026-12-15"); rawl = read_raw(leg)
    ok07 = (pg.returncode == 2 and digest(bad) == bg and pl.returncode == 0 and rawl[0] == F26
            and [r[:19] for r in rawl[1:3]] == old)
    item("C07", "表头守卫(不符exit2不变)+旧19列补空升v2前19不变", "PASS" if ok07 else "BLOCKED",
         f"bad_exit={pg.returncode} legacy_exit={pl.returncode} out={pl.stdout.strip()!r}")
    # C08 flag-only STRONG G2
    fe = os.path.join(td, "flagonly.csv")
    fx = dict.fromkeys(F26, ""); fx.update(row_type="MILESTONE", track="W4_MID", settled_n="30",
                                           verdict="RETAIN", strong_evidence_flag="STRONG", note="SAMPLE")
    with open(fe, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=F26); w.writeheader(); w.writerow(fx)
    be = digest(fe); pe = run_writer(fe, "2026-12-15")
    item("C08", "flag-only STRONG校验拒绝(G2 exit5不变)",
         "PASS" if pe.returncode == 5 and digest(fe) == be else "BLOCKED",
         f"exit={pe.returncode} out={pe.stdout.strip()!r}")
    # C09 验收门0/6才写: acc非0/6 writer断言停(6/6与3/6各一)
    p66 = run_writer(os.path.join(td, "a66.csv"), "2026-12-15", "6/6")
    p36 = run_writer(os.path.join(td, "a36.csv"), "2026-12-15", "3/6")
    created = [os.path.exists(os.path.join(td, x)) for x in ("a66.csv", "a36.csv")]
    ok09 = p66.returncode != 0 and p36.returncode != 0 and not any(created) and "assert acc == '0/6'" in CODE
    item("C09", "验收门仅0/6可写BLOCKED(6/6与3/6均停且不建文件)", "PASS" if ok09 else "BLOCKED",
         f"exit6of6={p66.returncode} exit3of6={p36.returncode} files_created={created} (2854串联门同口径)")

# C12 备份/回滚: writer无备份/原子替换, legacy升级为原地整表重写
has_bak = any(k in CODE for k in ("shutil", "os.replace", ".bak", "backup"))
item("C12", "备份/回滚机制", "BLOCKED" if not has_bak else "PASS",
     f"writer含备份/原子替换={has_bak}; legacy19升级原地'w'整表重写无.bak, 中断可损表; 建议启用前定cp备份+git历史回滚",
     "主线定备份/回滚规矩(或接受git回滚)")

# C13 首行日期与当日验收前置
item("C13", "首行日期(2026-12-15)+当日验收实跑前置", "BLOCKED",
     "writer仅校验日期格式strptime, 不校验=当日/交易日; 当日验收未跑未核实, 0/6才写/6/6停/部分停人工核(2854)",
     "2026-12-15开盘前执行者当日实跑验收器")

# C14 验收器版本定版前置
item("C14", "验收器版本定版(2824原版vs2856移植版)", "BLOCKED",
     "2854: 移植版定版前用2824原版+人工核重复/乱序/turnover; 定版未确认",
     "主线确认验收器版本")

# C15 本轮未启用未写正式台账
item("C15", "本轮不启用/未写正式台账/未推仓库", "PASS" if not hits else "BLOCKED",
     f"formal_ledger_hits={hits} 干跑全在临时目录已删")

for i, name, status, evidence, who in sorted(items):
    print(f"{i} [{status}] {name} :: {evidence}" + (f" :: 谁确认={who}" if status == "BLOCKED" else ""))
n_pass = sum(1 for x in items if x[2] == "PASS"); n_block = len(items) - n_pass
print(f"SUMMARY total={len(items)} PASS={n_pass} BLOCKED={n_block}")
print("BLOCKED_IDS=" + ",".join(x[0] for x in items if x[2] == "BLOCKED"))
print("VERDICT 启用条件不齐备: 路径/表头定版未确认(C02/C04)为首要BLOCKED, 不启用不写正式台账")
print("formal_pass=0 paper=0/30 signals_emitted=0 formal_ledger_written=0 dryrun_only=1")
assert n_pass + n_block == len(items) and n_block > 0
