#!/usr/bin/env python3
"""1554: 12-14 paper day1 readiness check. READ-ONLY: no real fetch of market
data, no orders, no rule changes. Repo probes via PAT get-file only (403=stop).
Local dry-run = compile() syntax check + data file header/tail counts; recorder
scripts are NOT executed (they may fetch/write)."""
import csv, gzip, json, os, subprocess, sys
from collections import Counter
from pathlib import Path

HOME = Path.home()
GH = HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
gaps, checks = [], []

def rec(cat, name, status, evidence):
    checks.append((cat, name, status, evidence))
    print(f"[{cat}] {name}: {status} | {evidence}")
    if status in ("GAP", "UNVERIFIED"):
        gaps.append(f"{cat}/{name}: {evidence}")

# ---- A. repo existence probes (PAT get-file, read-only) ----
REPO = [
    # 三账 / pending
    ("三账pending", "1427三账空表报告", "research/helper/1427_task/report.md"),
    ("三账pending", "1432实填顺序报告", "research/helper/1432_task/report.md"),
    ("三账pending", "1502pending漏检报告", "research/helper/1502_task/report.md"),
    ("三账pending", "1507pending补丁干跑报告", "research/helper/1507_task/report.md"),
    ("三账pending", "1512补丁实施前置报告", "research/helper/1512_task/report.md"),
    ("三账pending", "1517计数器报告", "research/helper/1517_task/report.md"),
    ("三账pending", "1522计数器注入报告", "research/helper/1522_task/report.md"),
    # 竞价快照
    ("竞价快照", "1358竞价源规格报告", "research/helper/1358_auction-source-spec/report.md"),
    ("竞价快照", "1368竞价抓取脚本稿报告", "research/helper/1368_auction-fetch-draft/report.md"),
    ("竞价快照", "1368竞价抓取脚本run.py", "research/helper/1368_auction-fetch-draft/run.py"),
    ("竞价快照", "1437竞价三分支干跑报告", "research/helper/1437_task/report.md"),
    ("竞价快照", "1160真竞价清单报告", "research/helper/1160_1214-auction-checklist-script/report.md"),
    ("竞价快照", "1152记录器venv重跑报告", "research/helper/1152_recorder-venv-rerun/report.md"),
    # 信号记录器 / 纸面跟踪
    ("信号记录器", "63冷门cold_2026-12-09.json", "research/helper/paper/cold_2026-12-09.json"),
    ("信号记录器", "63冷门cold_2026-12-10.json", "research/helper/paper/cold_2026-12-10.json"),
    ("信号记录器", "63冷门cold_2026-12-11.json", "research/helper/paper/cold_2026-12-11.json"),
    ("信号记录器", "846纸面跟踪报告", "research/helper/846_item/report.md"),
    ("信号记录器", "921纸面日志报告", "research/helper/921_paper_log/report.md"),
    ("信号记录器", "1037信号表核对报告", "research/helper/1037_paper-signal-table-checker/report.md"),
    ("纸面跟踪", "P1 frozen_rules.json", "research/helper/P1_frozen_rules/frozen_rules.json"),
    ("纸面跟踪", "1345台账规格报告", "research/helper/1345_paper-ledger-spec/report.md"),
    ("纸面跟踪", "1350首日预演报告", "research/helper/1350_paper-day1-dryrun/report.md"),
    ("纸面跟踪", "1353冻结清单报告", "research/helper/1353_paper-freeze-checklist/report.md"),
    ("纸面跟踪", "1363首日执行单报告", "research/helper/1363_paper-day1-runbook/report.md"),
    ("纸面跟踪", "1371台账空表生成器报告", "research/helper/1371_eps-ledger-day1-generator/report.md"),
    ("纸面跟踪", "1377全链路干跑报告", "research/helper/1377_day1-fullchain-dryrun/report.md"),
]
print("== A repo probes (PAT get-file) ==")
if not GH.exists():
    rec("仓库", "gh_pat.py", "UNVERIFIED", f"not found {GH}; repo state unverified")
else:
    for cat, name, path in REPO:
        r = subprocess.run([sys.executable, str(GH), "get-file", "angle1597",
                            "ashare-data", path], capture_output=True, text=True, timeout=60)
        try:
            d = json.loads(r.stdout); st = d.get("status")
        except Exception:
            st = None
        if st == 403:
            rec(cat, name, "GAP", f"{path} HTTP403 stop, no retry"); break
        elif st == 200:
            rec(cat, name, "OK", f"{path} 200 sha={str(d.get('sha'))[:8]} bytes={len(d.get('content',''))}")
        elif st == 404:
            rec(cat, name, "GAP", f"{path} 404 missing in repo")
        else:
            rec(cat, name, "UNVERIFIED", f"{path} status={st} rc={r.returncode}")

# ---- B. local scripts: existence + compile-only dry run ----
print("== B local scripts (compile only, NOT executed) ==")
LOCAL = [
    ("竞价快照", "crawl/auction.py", "workspace/ashare-data/crawl/auction.py"),
    ("竞价快照", "helper-02 collect_auction_0930.py", "workspace/helper-02-auction/collect_auction_0930.py"),
    ("竞价快照", "1368 run.py(local)", "workspace/goals/goal-4/hidden_files/1368_auction-fetch-draft/run.py"),
    ("纸面跟踪", "1371 run.py(local)", "workspace/goals/goal-4/hidden_files/1371_eps-ledger-day1-generator/run.py"),
    ("纸面跟踪", "1377 run.py(local)", "workspace/goals/goal-4/hidden_files/1377_day1-fullchain-dryrun/run.py"),
    ("纸面跟踪", "1371 daily.csv空表", "workspace/goals/goal-4/hidden_files/1371_eps-ledger-day1-generator/daily.csv"),
    ("纸面跟踪", "1371 signals.csv空表", "workspace/goals/goal-4/hidden_files/1371_eps-ledger-day1-generator/signals.csv"),
    ("纸面跟踪", "1371 trades.csv空表", "workspace/goals/goal-4/hidden_files/1371_eps-ledger-day1-generator/trades.csv"),
]
for cat, name, rel in LOCAL:
    p = HOME / rel
    if not p.exists():
        rec(cat, name, "GAP", f"{rel} missing locally"); continue
    if p.suffix == ".py":
        try:
            compile(p.read_text(encoding="utf-8", errors="replace"), str(p), "exec")
            rec(cat, name, "OK", f"{rel} exists {p.stat().st_size}B compile=PASS (not executed)")
        except SyntaxError as e:
            rec(cat, name, "GAP", f"{rel} compile FAIL {e}")
    else:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        ncol = len(lines[0].split(",")) if lines else 0
        rec(cat, name, "OK", f"{rel} exists rows={len(lines)} header_cols={ncol}")

venv = HOME / "workspace/venv-paper/bin/python"
if venv.exists():
    r = subprocess.run([str(venv), "-c", "import fastparquet;print(fastparquet.__version__)"],
                       capture_output=True, text=True, timeout=60)
    rec("信号记录器", "venv-paper fastparquet", "OK" if r.returncode == 0 else "GAP",
        f"rc={r.returncode} out={r.stdout.strip()[:60]} err={r.stderr.strip()[:80]}")
else:
    rec("信号记录器", "venv-paper", "GAP", "workspace/venv-paper/bin/python missing")

# ---- C. data-3y tail: isST/amount/turnover/prev_close on 2026-12-09..11 ----
print("== C data-3y tail fields ==")
gz = HOME / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
if not gz.exists():
    rec("数据源", "data-3y csv.gz", "GAP", "missing locally")
else:
    cnt, nonnull = Counter(), Counter()
    with gzip.open(gz, "rt", encoding="utf-8", errors="replace") as f:
        rd = csv.DictReader(f); cols = rd.fieldnames or []
        print(f"data-3y columns={cols}")
        dcol = "date" if "date" in cols else cols[0]
        for row in rd:
            d = (row.get(dcol) or "")[:10]
            if d >= "2026-12-09":
                cnt[d] += 1
                for k in ("isST", "amount", "turnover", "prev_close"):
                    if k in row and (row[k] or "").strip() not in ("", "nan", "NaN", "None"):
                        nonnull[(d, k)] += 1
    for d in sorted(cnt):
        ev = " ".join(f"{k}={nonnull[(d,k)]}/{cnt[d]}" for k in ("isST", "amount", "turnover", "prev_close"))
        st = "OK" if nonnull[(d, "isST")] == cnt[d] and nonnull[(d, "prev_close")] > 0 else "GAP"
        rec("数据源", f"data-3y {d}字段", st, f"rows={cnt[d]} {ev}")
    if not cnt:
        rec("数据源", "data-3y tail>=2026-12-09", "GAP", "no rows >=2026-12-09")

# ---- D. known unverified items (from HELPER_TODO conclusions; status today) ----
print("== D known unverified (not closable by read-only check) ==")
KNOWN = [
    ("执行人", "09:20前执行人填实(1358/1363占位,未填当日不计数)"),
    ("竞价数据源", "新浪hq主源未实抓验证;eltdx 09:25实时可得性未核实(1442);真9:25快照待12-14"),
    ("isST", "21候选12-10/11共42格本地无源(1380/1383),B渠道08:30补数未执行;sh600818/sh603825嫌疑"),
    ("prev_close", "prev_close_source枚举待签核(1384);template_prev无独立产出脚本(1390)"),
    ("三账pending", "pending禁带10字段补丁仅干跑未实施(1507/1512),现行漏检4例仍在"),
    ("信号记录器", "cold_2026-12-10/11未落地(1169),63末信号12-09;846起始12-15与12-14差1日(861)"),
    ("纸面跟踪", "权威参数件未定版:门时点/eps过滤2处不一致(875/877草案DRAFT),921 rules_version=DRAFT"),
    ("纸面跟踪", "formal_nav_1pct 21列仓库外记录器同步未核实(817);name数据源未核实留空(1353)"),
    ("竞价快照", "src_ts/src_lag恒未核实,fetch_ts近似须带标签(1447);竞价排队/真实滑点未核实"),
    ("纸面跟踪", "交易日历/W4主判定层确认未核实(1353/1362待09:25前确认)"),
]
for cat, ev in KNOWN:
    rec(cat, "已知未核实", "UNVERIFIED", ev)

ok = sum(1 for c in checks if c[2] == "OK")
print(f"== SUMMARY checks={len(checks)} ok={ok} gap_or_unverified={len(gaps)} real_fetch=0 orders=0 rules_changed=0 ==")
for i, g in enumerate(gaps, 1):
    print(f"GAP{i}: {g}")
