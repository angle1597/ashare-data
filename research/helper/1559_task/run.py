#!/usr/bin/env python3
"""1559: 1554 fifteen-gap closure recheck. READ-ONLY: repo get-file probes +
local data-3y tail counts + keyword grep of fetched report text.
No auction real-fetch, no orders, no rule changes. 403/429 = stop."""
import csv, gzip, json, re, subprocess, sys
from collections import Counter
from pathlib import Path

HOME = Path.home()
GH = HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
cache, stopped = {}, False

def get(path):
    """Return (status, content). Cached; 403/429 stops all further probes."""
    global stopped
    if path in cache: return cache[path]
    if stopped or not GH.exists():
        cache[path] = (None, ""); return cache[path]
    r = subprocess.run([sys.executable, str(GH), "get-file", "angle1597",
                        "ashare-data", path], capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(r.stdout); st, content = d.get("status"), d.get("content", "") or ""
    except Exception:
        st, content = None, ""
    if st in (403, 429):
        stopped = True
        print(f"STOP HTTP{st} on {path}; no retry, remaining probes unverified")
    cache[path] = (st, content)
    return cache[path]

def grep(path, pats):
    st, c = get(path)
    if st != 200: return st, []
    hits = []
    for line in c.splitlines():
        if any(p in line for p in pats):
            hits.append(line.strip()[:160])
        if len(hits) >= 3: break
    return st, hits

results = []  # (gap, verdict, evidence, close_action, deadline)
def rec(gap, verdict, evidence, action, deadline):
    results.append((gap, verdict, evidence, action, deadline))
    print(f"{gap}: {verdict} | {evidence} | action={action} | deadline={deadline}")

# GAP1/2 cold signal files in repo
for gap, d in [("GAP1", "2026-12-10"), ("GAP2", "2026-12-11")]:
    p = f"research/helper/paper/cold_{d}.json"
    st, c = get(p)
    if st == 200:
        rec(gap, "CLOSED", f"{p} 200 bytes={len(c)}", "none", "-")
    else:
        rec(gap, "OPEN-未核实", f"{p} status={st} (1554 was 404)",
            "data落地后重跑63生成并推仓库;未落地不编候选", "2026-12-14 09:20前")

# GAP3/4/5 data-3y tail fields
print("== data-3y tail ==")
gz = HOME / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
tail = {}
if gz.exists():
    cnt, nn = Counter(), Counter()
    with gzip.open(gz, "rt", encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            d = (row.get("date") or "")[:10]
            if d in ("2026-12-09", "2026-12-10", "2026-12-11"):
                cnt[d] += 1
                for k in ("isST", "amount", "turnover", "prev_close"):
                    if (row.get(k) or "").strip() not in ("", "nan", "NaN", "None"):
                        nn[(d, k)] += 1
    for d in ("2026-12-09", "2026-12-10", "2026-12-11"):
        tail[d] = (cnt[d], {k: nn[(d, k)] for k in ("isST", "amount", "turnover", "prev_close")})
        print(f"tail {d}: rows={cnt[d]} " + " ".join(f"{k}={nn[(d,k)]}/{cnt[d]}" for k in
              ("isST", "amount", "turnover", "prev_close")))
else:
    print("data-3y csv.gz missing locally")
for gap, d in [("GAP3", "2026-12-09"), ("GAP4", "2026-12-10"), ("GAP5", "2026-12-11")]:
    if d in tail and tail[d][0] and all(tail[d][1][k] == tail[d][0] for k in ("isST", "amount", "turnover")):
        rec(gap, "CLOSED", f"{d} isST/amount/turnover full {tail[d][1]} rows={tail[d][0]}", "none", "-")
    elif d in tail:
        rec(gap, "OPEN-未核实", f"{d} rows={tail[d][0]} nonnull={tail[d][1]}",
            "B渠道单次补数(1391稿);未补相关字段标未核实", "2026-12-14 08:30")
    else:
        rec(gap, "OPEN-未核实", f"{d} tail unreadable", "restore data-3y then recount", "2026-12-14 08:30")

# GAP6 executor placeholder: grep 1358/1363 text
hits = []
for p in ("research/helper/1358_auction-source-spec/report.md",
          "research/helper/1363_paper-day1-runbook/report.md"):
    st, h = grep(p, ["执行人", "占位"])
    hits += [f"{p.split('/')[2]}:{x}" for x in h]
rec("GAP6", "OPEN-未核实", " | ".join(hits[:3]) or "no executor line found in 1358/1363 (未核实)",
    "填实执行人姓名/账号;未填当日不计数", "2026-12-14 09:20前")

# GAP7 auction main source: no real fetch allowed today; check spec only
st, h = grep("research/helper/1358_auction-source-spec/report.md", ["新浪", "hq", "09:25"])
rec("GAP7", "OPEN-未核实",
    f"1358 spec status={st} hits={h[:2]}; 本项不实抓,真9:25快照尚未到(核查日12-13)",
    "12-14按1358规格首抓;403/429停源记no_open_price不重试", "2026-12-14 09:25:10")

# GAP8 isST candidate cells: same tail evidence
tot = sum(tail[d][0] for d in tail) if tail else 0
isnn = sum(tail[d][1]["isST"] for d in tail) if tail else 0
rec("GAP8", "CLOSED" if tot and isnn == tot else "OPEN-未核实",
    f"tail isST nonnull={isnn}/{tot}; 21候选42格/sh600818/sh603825嫌疑无新源证据",
    "B渠道补数后逐格核;未补标未核实+影子18/20", "2026-12-14 08:30")

# GAP9 prev_close value full, source enum sign-off?
pc = sum(tail[d][1]["prev_close"] for d in tail) if tail else 0
st, h = grep("research/helper/1353_paper-freeze-checklist/report.md", ["prev_close"])
rec("GAP9", "OPEN-未核实",
    f"prev_close value nonnull={pc}/{tot}; 1353 hits={h[:2]}; source枚举签核/template_prev产出脚本无关闭证据",
    "首记前签核prev_close_source枚举;否则来源列标未核实", "2026-12-14首记前")

# GAP10 pending patch implemented?
st, h = grep("research/helper/1512_task/report.md", ["未实施", "实施", "批复"])
rec("GAP10", "OPEN-未核实", f"1512 status={st} hits={h[:3]}; 无实施完成证据",
    "走1512清单+批复实施;未实施首日人工复核漏检面", "2026-12-14首日前")

# GAP11 cold + 846 start offset
s10, _ = get("research/helper/paper/cold_2026-12-10.json")
s11, _ = get("research/helper/paper/cold_2026-12-11.json")
rec("GAP11", "CLOSED" if s10 == s11 == 200 else "OPEN-未核实",
    f"cold_12-10 status={s10} cold_12-11 status={s11}; 846起始12-15与首日差1日谁记无新证据",
    "cold落地+写死12-14记录责任方", "2026-12-14 09:20前")

# GAP12 authoritative params DRAFT?
st, c = get("research/helper/P1_frozen_rules/frozen_rules.json")
ver = re.findall(r'"(?:rules_version|version)"\s*:\s*"([^"]*)"', c) if st == 200 else []
rec("GAP12", "OPEN-未核实",
    f"frozen_rules.json status={st} bytes={len(c)} version={ver or '未核实'}; 门时点/eps过滤不一致无定版证据",
    "定版权威参数件并消除2处不一致;未定版双记不合并累计", "2026-12-14 09:20前")

# GAP13 formal_nav sync / name source
st, h = grep("research/helper/1353_paper-freeze-checklist/report.md", ["name", "formal_nav"])
rec("GAP13", "OPEN-未核实", f"1353 status={st} hits={h[:3]}; 同步/name源无关闭证据",
    "核仓库外记录器21列同步+name源;未核留空标未核实", "2026-12-14首记前")

# GAP14 src_ts/src_lag/slippage: structurally unverifiable pre-fetch
rec("GAP14", "OPEN-未核实", "src_ts/src_lag恒未核实(1447);竞价排队/真实滑点无实抓数据,本项不实抓",
    "首抓带fetch_ts近似标签;滑点以纸面成交后实测回填", "2026-12-14 09:25首抓后")

# GAP15 calendar / W4 main layer
st, h = grep("research/helper/1353_paper-freeze-checklist/report.md", ["日历", "W4"])
rec("GAP15", "OPEN-未核实", f"1353 status={st} hits={h[:3]}; 确认无关闭证据",
    "确认交易日历+W4主判定层并留痕", "2026-12-14 09:25前")

closed = sum(1 for r in results if r[1] == "CLOSED")
print(f"== SUMMARY gaps=15 closed={closed} open_unverified={15-closed} "
      f"repo_probes={len(cache)} stopped_403_429={stopped} real_fetch=0 orders=0 rules_changed=0 trials=0 ==")
