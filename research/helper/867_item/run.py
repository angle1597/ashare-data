#!/usr/bin/env python3
"""867: 862批1(B1单格非推断35项)从既有output.txt提取补格,不重跑原回测、不扫参数。

清单来源:862 report/output的B1 ids(成本16/样本数6/逐年5/终值4/两段3/入离场1),
每项缺格与本地路径来自854 output.txt的NONCOMPLIANT行(内嵌下表)。
判定(写死):整格可从该项既有output.txt提取才算成功;部分档位/只有口径约定/
只有两段冒充逐年等一律标未核实并写明缺什么,不编、不重跑。
本地根目录:环境变量HELPER_HIDDEN,或~/workspace/goals/goal-4/hidden_files。
找不到源文件同样标未核实(不把缺文件当提取成功)。
"""
import os, re
from pathlib import Path
from collections import Counter

ITEMS = [
 ("116","成本0.25%/0.5%/1%三列","helper-run-20261211-1427/116-w4/output.txt"),
 ("334","成本0.25%/0.5%/1%三列","helper-334/output.txt"),
 ("339","成本0.25%/0.5%/1%三列","helper-339/output.txt"),
 ("474","成本0.25%/0.5%/1%三列","helper-0747/474_r1_slippage/output.txt"),
 ("587","成本0.25%/0.5%/1%三列","helper-20261212-1027/587_cold_top1_features/output.txt"),
 ("797","成本0.25%/0.5%/1%三列","helper-797/output.txt"),
 ("802","成本0.25%/0.5%/1%三列","helper-802/output.txt"),
 ("807","成本0.25%/0.5%/1%三列","helper-807/output.txt"),
 ("812","成本0.25%/0.5%/1%三列","helper-812/output.txt"),
 ("817","成本0.25%/0.5%/1%三列","helper-817/output.txt"),
 ("822","成本0.25%/0.5%/1%三列","helper-loop/stage/822_cold_first_readback/output.txt"),
 ("828","成本0.25%/0.5%/1%三列","helper-1647/828_t2_misread_tol/output.txt"),
 ("833","成本0.25%/0.5%/1%三列","helper-1657/833_t2_misread_asym/output.txt"),
 ("838","成本0.25%/0.5%/1%三列","helper-20261212-1707/838_t2_slope_decay/output.txt"),
 ("K1","成本0.25%/0.5%/1%三列","helper-run-20261211-1427/K1K2/stage/K1_10d50_hit_rate/output.txt"),
 ("K2","成本0.25%/0.5%/1%三列","helper-run-20261211-1427/K1K2/stage/K2_benchmark/output.txt"),
 ("382","样本数","helper-0527/382_incentive_recheck/output.txt"),
 ("399","样本数","helper-0557/399_w4_holdN/output.txt"),
 ("401","样本数","helper-0557/401_pool_v2_rolling/output.txt"),
 ("402","样本数","helper-0557/402_pool_vs_random/output.txt"),
 ("411","样本数","helper-0557/411_yearly_table/output.txt"),
 ("421","样本数","helper-loop/stage/421_w4_stop/output.txt"),
 ("363","逐年","helper-20261212-0507/363_paper_candidates/output.txt"),
 ("392","逐年","helper-0527/392_w4_lastq/output.txt"),
 ("395","逐年","helper-0527/395_w4_capacity/output.txt"),
 ("414","逐年","helper-0557/414_kelly_size/output.txt"),
 ("438","逐年","helper-loop/stage/438_alt_threshold/output.txt"),
 ("250","终值中位p10p90","helper-250/output.txt"),
 ("307","终值中位p10p90","helper-307/output.txt"),
 ("308","终值中位p10p90","helper-308/output.txt"),
 ("337","终值中位p10p90","helper-337/output.txt"),
 ("546","两段2021-23/2024-26","helper-20261212-0927/546_d10_exclusion/output.txt"),
 ("553","两段2021-23/2024-26","helper-20261212-0947/553_cold_right_tail/output.txt"),
 ("558","两段2021-23/2024-26","helper-20261212-0947/558_cold_single_pick/output.txt"),
 ("314","入场与离场时点","helper-314/output.txt"),
]

ROOT = Path(os.environ.get("HELPER_HIDDEN",
            Path.home() / "workspace/goals/goal-4/hidden_files"))

def clip(s, n=240):
    s = s.strip()
    return s if len(s) <= n else s[:n] + "..."

def extract(missing, lines):
    """返回 (成功bool, 证据行list, 未核实原因)"""
    if missing.startswith("成本"):
        tiers = [("0.25%", r"0\.25%|0\.0025"), ("0.5%", r"0\.5%|0\.005"),
                 ("1%", r"(?<!\d)1(?:\.00)?%|(?<!\d)0\.01(?!\d)")]
        ev, miss = [], []
        for name, pat in tiers:
            hit = [l for l in lines if re.search(pat, l)
                   and re.search(r"\bmed=|\bmedian\b|terminal|hit=|fin0|fin=", l, re.I)]
            if hit: ev.append(f"[{name}] " + clip(hit[0]))
            else: miss.append(name)
        if miss:
            return False, ev, f"output无{'/'.join(miss)}档成本结果行(口径约定/清单不算结果),整格未核实"
        return True, ev, ""
    if missing == "样本数":
        hit = [l for l in lines if re.search(r"EVENTS?\b.*\bn=|ntr_med=|WEEKLY.*\bn=", l)]
        if hit: return True, [clip(l) for l in hit[:2]], ""
        return False, [], "output无n=/ntr_med样本行,未核实"
    if missing == "逐年":
        ev, miss = [], []
        for y in range(2021, 2027):
            hit = [l for l in lines if re.search(rf"\b{y}\b\s*[:=]|EVENT_YEAR {y}\b|YEARLY.*\b{y}=", l)]
            if hit: ev.append(clip(hit[0], 200))
            else: miss.append(str(y))
        if miss:
            return False, ev, f"output无{'/'.join(miss)}逐年值(两段/区间行不算逐年),整格未核实"
        # 去重保序,最多6行
        seen, out = set(), []
        for e in ev:
            if e not in seen: seen.add(e); out.append(e)
        return True, out[:6], ""
    if missing.startswith("终值"):
        hit = [l for l in lines if re.search(r"terminal|fin0\.5|终值", l, re.I)
               and re.search(r"med|median|中位", l, re.I) and "p10" in l and "p90" in l]
        if hit: return True, [clip(hit[0])], ""
        return False, [], "output无终值中位/p10/p90行(审计类中位/p10/p90非终值分布),未核实"
    if missing.startswith("两段"):
        ev, miss = [], []
        for seg in ("2021-23", "2024-26"):
            hit = [l for l in lines if seg in l and re.search(r"\bmed=|median", l, re.I)]
            if hit: ev.append(clip(hit[0]))
            else: miss.append(seg)
        if miss:
            return False, ev, f"output无{'/'.join(miss)}段结果行,整格未核实"
        return True, ev, ""
    if missing.startswith("入场"):
        hit = [l for l in lines if re.search(r"入场|离场|entry|exit", l, re.I)
               and re.search(r"T\+1|开盘|收盘|次日|当日|close|open", l, re.I)]
        if hit: return True, [clip(hit[0])], ""
        return False, [], "output无入场/离场时点行(仅buyable计数),未核实"
    return False, [], "未知缺格类型,未核实"

def main():
    print("867 862批1单格非推断35项提取补格(不重跑) root=" + str(ROOT))
    print("FUNNEL B1_items=35 成本16/样本数6/逐年5/终值4/两段3/入离场1")
    stat, by = Counter(), Counter()
    for iid, missing, rel in ITEMS:
        p = ROOT / rel
        if not p.exists():
            ok, ev, why = False, [], "本地源output不存在,未核实"
        else:
            ok, ev, why = extract(missing, p.read_text(errors="ignore").splitlines())
        st = "提取成功" if ok else "未核实"
        stat[st] += 1; by[(missing, st)] += 1
        print(f"ITEM {iid} 缺格={missing} 状态={st} 来源={rel}")
        for e in ev: print("  证据: " + e)
        if why: print("  原因: " + why)
    for missing in ["成本0.25%/0.5%/1%三列","样本数","逐年","终值中位p10p90","两段2021-23/2024-26","入场与离场时点"]:
        print(f"BY_CELL {missing} 成功={by[(missing,'提取成功')]} 未核实={by[(missing,'未核实')]}")
    print(f"TOTAL items=35 提取成功={stat['提取成功']} 未核实={stat['未核实']}")
    print("867 DONE")

if __name__ == "__main__":
    main()
