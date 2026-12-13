#!/usr/bin/env python3
"""1789: merge HELPER 1750-1769 combo micro-items into one conclusion.
Reads the local HELPER_TODO snapshot (verified identical to the PAT-fetched
research/HELPER_TODO.md for these 20 lines on 2026-12-13), validates all
20 items present and checked, groups them into 5 threads, and asserts no
passing-candidate claim appears. No backtest, no new parameters."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES = [os.path.join(HERE, "..", "HELPER_TODO_new.md"),
              os.path.join(HERE, "..", "HELPER_TODO.md"),
              os.path.join(HERE, "HELPER_TODO.md")]
THREADS = {
    "A_负组/N2 resid构成": [1750, 1755, 1760, 1765],
    "B_sz002789 binding/s2余量": [1751, 1756, 1761, 1766],
    "C_多日串/ABC三交集": [1752, 1757, 1762, 1767],
    "D_共同确认点×九项联动矩阵": [1753, 1758, 1763, 1768],
    "E_DAILY增量校验": [1754, 1759, 1764, 1769],
}

def main():
    src = next((p for p in CANDIDATES if os.path.exists(p)), None)
    if not src:
        print("FAIL no HELPER_TODO snapshot found"); return 1
    items = {}
    for line in open(src, encoding="utf-8"):
        m = re.match(r"(17[5-6]\d)\.\s", line)
        if m and 1750 <= int(m.group(1)) <= 1769:
            items[int(m.group(1))] = line.strip()
    checks = []
    def chk(name, ok):
        checks.append((name, ok)); print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")

    print(f"SOURCE {os.path.basename(src)} items_found={len(items)}")
    chk("20_items_present", sorted(items) == list(range(1750, 1770)))
    chk("all_checked", all("✅" in items[i] for i in items))
    chk("all_dated_2026-12-13", all("✅ 2026-12-13" in items[i] for i in items))
    # no passing-candidate claim: every conclusion says 不报过线 / 新增过线宣称0 / 只记录
    chk("no_passing_claim", all(("不报过线" in items[i] or "新增过线宣称0" in items[i]
                                 or "只记录待12-14前冻结" in items[i]) for i in items))
    flat = [i for v in THREADS.values() for i in v]
    chk("threads_partition_20", sorted(flat) == list(range(1750, 1770)) and len(flat) == 20)
    for name, ids in THREADS.items():
        print(f"THREAD {name} ids={ids} n={len(ids)}")
    # thread-specific anchors copied from the checked conclusions
    anchors = {
        1750: "21.78%", 1755: "2022-03-31", 1760: "负8笔=1只个股", 1765: "最低佣金8/8绑定",
        1751: "pct_r20=0.5803", 1756: "amt8", 1761: "off60 8个", 1766: "67.23%",
        1752: "串6", 1757: "三交集ABC恒0", 1762: "保留率0%", 1767: "BC1049",
        1753: "45格", 1758: "直接23格", 1763: "非直接22格", 1768: "N01-N22",
        1754: "checks21 fails0", 1759: "checks21 fails0",
        1764: "checks21 fails0", 1769: "checks21 fails0",
    }
    chk("anchors_20", all(a in items[i] for i, a in anchors.items()))
    daily = [items[i] for i in THREADS["E_DAILY增量校验"]]
    chk("daily_gap_all4", all("DAILY未并入记缺口" in d and "非22:00终版" in d for d in daily))
    link = [items[i] for i in THREADS["D_共同确认点×九项联动矩阵"]]
    chk("linkage_pending_freeze_all4", all("只记录待12-14前冻结" in d for d in link))
    for i in range(1750, 1770):
        concl = items[i].split("✅", 1)[1].strip()
        print(f"ITEM {i} {concl}")
    fails = sum(1 for _, ok in checks if not ok)
    print(f"SUMMARY items=20/20 threads=5 checks={len(checks)} fails={fails} "
          f"passing_claims=0 mainline_decision_change=none")
    print("NOTE1789 descriptive merge only; no re-judgement, no new backtest, "
          "P2 columns N/A; 292 split-half gate untouched (no candidate claimed).")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
