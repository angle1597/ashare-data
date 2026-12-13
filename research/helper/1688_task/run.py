#!/usr/bin/env python3
"""1688 merge validation: 1681 repair + 1663 six sources + 1668 execution sheet.
Only counts / source-coverage checks. No new judgement, no readiness claim."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent

# (id, source_no, title, gap_or_unverified_preserved)
ENTRIES = [
    # 1663 six sources
    ("S1-isST", "1663", "isST", "止于2026-12-08,12-09~11全空白;可达性未核实"),
    ("S2-amount", "1663", "amount", "止于2026-12-08,12-09~11全空白;可达性未核实"),
    ("S3-preclose", "1663", "官方preclose", "本地无字段无序列;除权差异未核实;可达性未核实"),
    ("S4-name", "1663", "name", "本地无字段无全宇宙表;可达性未核实"),
    ("S5-auction", "1663", "竞价", "仅12-11测试快照(非09:25);三路线未验证可达;未核实"),
    ("S6-first_min", "1663", "首分钟", "无数据无显式抽取脚本;可达性未核实"),
    # 1668 five timepoints, 11 rows
    ("E1-pre-62", "1668", "盘前62 gate/漏斗/候选/8槽", "面板止12-08;gate近似待复核;责任未核实;不冻结名单"),
    ("E2-pre-W4", "1668", "盘前W4候选/prev_close/limit_price", "isST/amount止12-08;preclose/name无字段;责任未核实;PROVISIONAL"),
    ("E3-pre-isSTamt", "1668", "盘前isST/amount/turnover逐日值", "12-09~11及12-14本地缺;fetch_bs无产物可达性未核实"),
    ("E4-pre-namepre", "1668", "盘前name/官方preclose", "无字段无表;昨收官方性未核实;责任未核实"),
    ("E5-0925", "1668", "09:25竞价auction_open/open_ratio/open_class/轨A轨B", "仅12-11测试快照;路线/责任未核实;snapshot记missing不插补"),
    ("E6-0932", "1668", "09:32(含09:31首分钟)first_min/print字段", "首分钟无数据无脚本;责任未核实;记missing_first_min"),
    ("E7-intraday", "1668", "盘中只记录检查点", "六源缺口未自动补齐;责任未核实;不新增判定"),
    ("E8-close-daily", "1668", "收盘后daily_open/snapshot_dev/daily_summary", "无09:25快照则计数无源;责任未核实;记missing不编计数"),
    ("E9-close-62", "1668", "收盘后62 elig/入场价/离场日/净值", "elig入场日才可知;候选不可冻结;责任未核实;不生成名单"),
    ("E10-close-W4", "1668", "收盘后W4 exit/gross/net/cum", "竞价/首分钟缺失则成交无源;责任未核实;只记缺失因"),
    ("E11-close-recheck", "1668", "收盘后六源补齐复跑比对", "六源均有缺口可达性未核实;责任未核实;逐源记missing"),
    # 1681 four repairs + three freeze items
    ("R1-signal_price", "1681", "signal_price冻结定义+1668同步改法", "残余:官方preclose无字段,除权差异未核实"),
    ("R2-first_min_price", "1681", "first_min_price冻结定义(09:31,09:32汇总截止)", "残余:无数据无脚本,12-14可得性未核实,记missing_first_min"),
    ("R3-close_price", "1681", "close_price逐腿拆行冻结定义", "无映射残余;前复权与原始价差异未核实不混填"),
    ("R4-slippage_pct", "1681", "slippage_pct晨间代理冻结定义(1665公式不改)", "残余:62收盘真实滑点/冲击未实测未核实"),
    ("F1-freeze-v3", "1681", "冻结1:1668出v3或附注页留痕", "执行人未核实"),
    ("F2-freeze-recorder", "1681", "冻结2:1672记录器20字段不变+填表纪律", "真实记录路径/填写人未核实"),
    ("F3-freeze-change", "1681", "冻结3:改定义=新编号;未就绪腿记missing不判定", "数据源未就绪状态原样保留,不宣称就绪"),
]

def main():
    from collections import Counter
    c = Counter(src for _, src, _, _ in ENTRIES)
    print(f"合并条目总数={len(ENTRIES)} 来源分布 1663={c['1663']} 1668={c['1668']} 1681={c['1681']}")
    for eid, src, title, gap in ENTRIES:
        print(f"{eid} [{src}] {title} | 缺口/未核实: {gap}")
    report = (HERE / "report.md").read_text(encoding="utf-8") if (HERE / "report.md").exists() else ""
    checks = []
    def chk(name, ok): checks.append((name, bool(ok)))
    chk("总数24=6+11+7", len(ENTRIES) == 24 and c["1663"] == 6 and c["1668"] == 11 and c["1681"] == 7)
    chk("三来源全覆盖", set(c) == {"1663", "1668", "1681"})
    chk("id唯一", len({e[0] for e in ENTRIES}) == len(ENTRIES))
    chk("每条有来源编号", all(e[1] in {"1663", "1668", "1681"} for e in ENTRIES))
    chk("每条缺口/未核实非空", all(e[3].strip() for e in ENTRIES))
    chk("含未核实标记条目>=20", sum("未核实" in e[3] for e in ENTRIES) >= 20)
    chk("1663六源齐", {e[0] for e in ENTRIES if e[1] == "1663"} ==
        {"S1-isST", "S2-amount", "S3-preclose", "S4-name", "S5-auction", "S6-first_min"})
    chk("1681四错位齐", {"R1-signal_price", "R2-first_min_price", "R3-close_price", "R4-slippage_pct"} <= {e[0] for e in ENTRIES})
    chk("report含全部条目id", report and all(e[0] in report for e in ENTRIES))
    chk("report含P2固定表", "P2固定表" in report)
    chk("report不宣称就绪/过线", report and "已就绪" not in report and "报过线" not in report.replace("不报过线", ""))
    chk("report保留未核实", report.count("未核实") >= 20)
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
