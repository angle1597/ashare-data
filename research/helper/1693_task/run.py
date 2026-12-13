#!/usr/bin/env python3
"""1693: classify 1688's 24 frozen-list entries by gap type / fill timing / responsibility.
Record only: no readiness judgement, no new evidence. Numbers transcribed from 1688."""
import pathlib, sys
from collections import Counter
HERE = pathlib.Path(__file__).resolve().parent

# (id, source, gap_type_primary, timing, responsibility, gap_note_from_1688)
ROWS = [
    ("S1-isST", "1663", "数据时序缺口", "盘前", "源表未单列责任", "止于2026-12-08,12-09~11全空白;可达性未核实"),
    ("S2-amount", "1663", "数据时序缺口", "盘前", "源表未单列责任", "止于2026-12-08,12-09~11全空白;可达性未核实"),
    ("S3-preclose", "1663", "字段/表/序列缺失", "盘前", "源表未单列责任", "本地无字段无序列;除权差异未核实;可达性未核实"),
    ("S4-name", "1663", "字段/表/序列缺失", "盘前", "源表未单列责任", "本地无字段无全宇宙表;可达性未核实"),
    ("S5-auction", "1663", "快照/首分钟数据与脚本缺失", "09:25", "源表未单列责任", "仅12-11测试快照(非09:25);三路线未验证可达;未核实"),
    ("S6-first_min", "1663", "快照/首分钟数据与脚本缺失", "09:31首分钟(09:32汇总截止)", "源表未单列责任", "无数据无显式抽取脚本;可达性未核实"),
    ("E1-pre-62", "1668", "数据时序缺口", "盘前", "未核实", "面板止12-08;gate近似待复核;不冻结名单"),
    ("E2-pre-W4", "1668", "上游传导缺口", "盘前", "候选fetch_bs/helper-02,可达性未核实", "isST/amount止12-08;preclose/name无字段;PROVISIONAL"),
    ("E3-pre-isSTamt", "1668", "数据时序缺口", "盘前", "未核实", "12-09~11及12-14本地缺;fetch_bs无产物可达性未核实"),
    ("E4-pre-namepre", "1668", "字段/表/序列缺失", "盘前", "未核实", "无字段无表;昨收官方性未核实"),
    ("E5-0925", "1668", "快照/首分钟数据与脚本缺失", "09:25", "路线/采集线未核实", "仅12-11测试快照;snapshot记missing不插补"),
    ("E6-0932", "1668", "快照/首分钟数据与脚本缺失", "09:31首分钟(09:32汇总截止)", "未核实", "首分钟无数据无脚本;记missing_first_min"),
    ("E7-intraday", "1668", "上游传导缺口", "盘中", "未核实", "六源缺口未自动补齐;不新增判定"),
    ("E8-close-daily", "1668", "上游传导缺口", "收盘后", "未核实", "无09:25快照则计数无源;记missing不编计数"),
    ("E9-close-62", "1668", "上游传导缺口", "收盘后", "未核实", "elig入场日才可知;候选不可冻结;不生成名单"),
    ("E10-close-W4", "1668", "上游传导缺口", "收盘后", "未核实", "竞价/首分钟缺失则成交无源;只记缺失因"),
    ("E11-close-recheck", "1668", "上游传导缺口", "收盘后", "未核实", "六源均有缺口可达性未核实;逐源记missing"),
    ("R1-signal_price", "1681", "口径/实测残余", "盘前", "源表未单列责任", "残余:官方preclose无字段,除权差异未核实"),
    ("R2-first_min_price", "1681", "快照/首分钟数据与脚本缺失", "09:31首分钟(09:32汇总截止)", "源表未单列责任", "残余:无数据无脚本,12-14可得性未核实,记missing_first_min"),
    ("R3-close_price", "1681", "口径/实测残余", "收盘后", "源表未单列责任", "无映射残余;前复权与原始价差异未核实不混填"),
    ("R4-slippage_pct", "1681", "口径/实测残余", "09:31首分钟(09:32汇总截止)", "源表未单列责任", "残余:62收盘真实滑点/冲击未实测未核实;09:31后可算晨间代理"),
    ("F1-freeze-v3", "1681", "责任/执行未核实", "冻结前/填表纪律", "执行人未核实", "1668出v3或附注页留痕;执行人未核实"),
    ("F2-freeze-recorder", "1681", "责任/执行未核实", "冻结前/填表纪律", "记录路径/填写人未核实", "1672记录器20字段不变+填表纪律;路径/填写人未核实"),
    ("F3-freeze-change", "1681", "规则/状态保留", "冻结前/填表纪律", "不适用(规则项)", "改定义=新编号;未就绪腿记missing不判定;状态原样保留"),
]

EXPECTED = {
    "gap": {"数据时序缺口": 4, "字段/表/序列缺失": 3, "快照/首分钟数据与脚本缺失": 5,
            "上游传导缺口": 6, "口径/实测残余": 3, "责任/执行未核实": 2, "规则/状态保留": 1},
    "timing": {"盘前": 9, "09:25": 2, "09:31首分钟(09:32汇总截止)": 4, "盘中": 1,
               "收盘后": 5, "冻结前/填表纪律": 3},
    "resp": {"源表未单列责任": 10, "未核实": 9, "候选fetch_bs/helper-02,可达性未核实": 1,
             "路线/采集线未核实": 1, "执行人未核实": 1, "记录路径/填写人未核实": 1,
             "不适用(规则项)": 1},
}

def main():
    src = Counter(r[1] for r in ROWS)
    gap = Counter(r[2] for r in ROWS)
    timing = Counter(r[3] for r in ROWS)
    resp = Counter(r[4] for r in ROWS)
    print(f"条目总数={len(ROWS)} 来源分布 1663={src['1663']} 1668={src['1668']} 1681={src['1681']}")
    for r in ROWS:
        print(f"{r[0]} [{r[1]}] 缺口类型={r[2]} | 时点={r[3]} | 责任={r[4]} | {r[5]}")
    for label, counter in [("缺口类型", gap), ("补齐/计算/记录时点", timing), ("责任归类", resp)]:
        print(label + "计数: " + " ".join(f"{k}={v}" for k, v in counter.items()) + f" 合计={sum(counter.values())}")
    report = (HERE / "report.md").read_text(encoding="utf-8") if (HERE / "report.md").exists() else ""
    checks = []
    def chk(name, ok): checks.append((name, bool(ok)))
    chk("总数24=6+11+7", len(ROWS) == 24 and src == Counter({"1663": 6, "1668": 11, "1681": 7}))
    chk("id唯一", len({r[0] for r in ROWS}) == 24)
    chk("缺口类型计数与预期一致且合计24", dict(gap) == EXPECTED["gap"] and sum(gap.values()) == 24)
    chk("时点计数与预期一致且合计24", dict(timing) == EXPECTED["timing"] and sum(timing.values()) == 24)
    chk("责任计数与预期一致且合计24", dict(resp) == EXPECTED["resp"] and sum(resp.values()) == 24)
    chk("每条三维归类与缺口注非空", all(all(str(x).strip() for x in r) for r in ROWS))
    chk("责任未核实类合计13(9+1+1+1+1)", sum(v for k, v in resp.items() if "未核实" in k) == 13)
    chk("report含全部条目id", report and all(r[0] in report for r in ROWS))
    chk("report含P2固定表", "P2固定表" in report)
    chk("report含三维计数", all(s in report for s in ["数据时序缺口4", "上游传导缺口6", "盘前9", "收盘后5", "源表未单列责任10"]))
    chk("report不判定就绪", report and "已就绪" not in report and "判定就绪" not in report.replace("不判定就绪", ""))
    chk("report保留未核实", report.count("未核实") >= 20)
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
