#!/usr/bin/env python3
"""1698: for 1693's 13 responsibility-unverified entries, record fillable source / timing per entry.
Record only: no new evidence, no readiness judgement, every source reachability stays 未核实."""
import pathlib, sys
from collections import Counter
HERE = pathlib.Path(__file__).resolve().parent

# (id, resp_1693, timing_1693, source_class, fillable_source, fill_timing, if_not_filled)
ROWS = [
    ("E1-pre-62", "未核实", "盘前", "面板/字段表更新",
     "更新至2026-12-11的主板面板(现止12-08)+gate近似复核记录",
     "2026-12-14盘前、冻结名单前",
     "不冻结名单;记面板止于2026-12-08"),
    ("E2-pre-W4", "候选fetch_bs/helper-02,可达性未核实", "盘前", "候选采集产物",
     "候选fetch_bs/helper-02产物(isST/amount)+preclose/name字段表",
     "2026-12-14盘前",
     "保持PROVISIONAL,不转正"),
    ("E3-pre-isSTamt", "未核实", "盘前", "面板/字段表更新",
     "fetch_bs产物补2026-12-09~11的isST/amount;12-14当日值来源同此",
     "历史段2026-12-14盘前;12-14当日值可得时点未核实",
     "逐日记missing,不以12-08值冒充"),
    ("E4-pre-namepre", "未核实", "盘前", "面板/字段表更新",
     "name全宇宙表+官方preclose序列(昨收官方性待核)",
     "2026-12-14盘前",
     "记无字段无表,昨收官方性未核实"),
    ("E5-0925", "路线/采集线未核实", "09:25", "当日快照/首分钟",
     "09:25竞价snapshot采集路线(1693注三路线未验证可达,须先验证一条)",
     "2026-12-14 09:25当日采集,不可事后补造",
     "snapshot记missing,不插补;12-11测试快照不替代"),
    ("E6-0932", "未核实", "09:31首分钟(09:32汇总截止)", "当日快照/首分钟",
     "首分钟显式抽取脚本+2026-12-14 09:31首分钟数据",
     "脚本须盘前就绪;数据09:31后、09:32汇总截止前",
     "记missing_first_min"),
    ("E7-intraday", "未核实", "盘中", "逐源回执",
     "六源盘中逐源补齐回执/状态(哪源已补、哪源仍缺)",
     "2026-12-14盘中",
     "记未补源清单,不新增判定"),
    ("E8-close-daily", "未核实", "收盘后", "当日快照/首分钟",
     "当日09:25快照(计数源)+收盘后日线",
     "快照09:25当日;计数汇总收盘后",
     "无快照则记missing,不编计数"),
    ("E9-close-62", "未核实", "收盘后", "面板/字段表更新",
     "入场日elig判定所需当日字段(面板更新至入场日)",
     "入场日收盘后(elig入场日才可知)",
     "候选不可冻结,不生成名单"),
    ("E10-close-W4", "未核实", "收盘后", "当日快照/首分钟",
     "当日竞价快照+首分钟成交价源",
     "快照/首分钟当日上午;成交汇总收盘后",
     "竞价/首分钟缺失则只记缺失因"),
    ("E11-close-recheck", "未核实", "收盘后", "逐源回执",
     "六源逐源补齐回执(与E7盘中回执衔接的收盘版)",
     "2026-12-14收盘后",
     "逐源记missing"),
    ("F1-freeze-v3", "执行人未核实", "冻结前/填表纪律", "冻结文件/记录器",
     "1668出v3或附注页留痕文件+执行人署名",
     "冻结前",
     "执行人未核实原样保留"),
    ("F2-freeze-recorder", "记录路径/填写人未核实", "冻结前/填表纪律", "冻结文件/记录器",
     "1672记录器(20字段不变)落盘路径+填写人+填表纪律确认",
     "冻结前定路径/填写人,填表时执行",
     "记录路径/填写人未核实原样保留"),
]

EXPECTED = {
    "timing": {"盘前": 4, "09:25": 1, "09:31首分钟(09:32汇总截止)": 1, "盘中": 1,
               "收盘后": 4, "冻结前/填表纪律": 2},
    "source_class": {"面板/字段表更新": 4, "候选采集产物": 1, "当日快照/首分钟": 4,
                     "逐源回执": 2, "冻结文件/记录器": 2},
}

def main():
    timing = Counter(r[2] for r in ROWS)
    sclass = Counter(r[3] for r in ROWS)
    print(f"未核实类条目总数={len(ROWS)}(1693责任含未核实13=E1~E11+F1/F2)")
    for r in ROWS:
        print(f"{r[0]} 责任1693={r[1]} | 时点1693={r[2]} | 来源类={r[3]} | 可补来源={r[4]} | 补齐时点={r[5]} | 未补记录={r[6]} | 来源可达性=未核实")
    for label, counter in [("时点1693", timing), ("可补来源类", sclass)]:
        print(label + "计数: " + " ".join(f"{k}={v}" for k, v in counter.items()) + f" 合计={sum(counter.values())}")
    report = (HERE / "report.md").read_text(encoding="utf-8") if (HERE / "report.md").exists() else ""
    checks = []
    def chk(name, ok): checks.append((name, bool(ok)))
    chk("总数13", len(ROWS) == 13)
    chk("id唯一且=E1~E11+F1/F2", {r[0] for r in ROWS} == {f"E{i}-" + s for i, s in
        [(1,"pre-62"),(2,"pre-W4"),(3,"pre-isSTamt"),(4,"pre-namepre"),(5,"0925"),(6,"0932"),
         (7,"intraday"),(8,"close-daily"),(9,"close-62"),(10,"close-W4"),(11,"close-recheck")]}
        | {"F1-freeze-v3", "F2-freeze-recorder"})
    chk("每条责任1693含未核实", all("未核实" in r[1] for r in ROWS))
    chk("时点计数与预期一致且合计13", dict(timing) == EXPECTED["timing"] and sum(timing.values()) == 13)
    chk("来源类计数与预期一致且合计13", dict(sclass) == EXPECTED["source_class"] and sum(sclass.values()) == 13)
    chk("每条可补来源/补齐时点/未补记录非空", all(all(str(x).strip() for x in r) for r in ROWS))
    chk("当日不可事后补造项标注(E5/E8/E10)", all("当日" in r[5] for r in ROWS if r[0] in ("E5-0925","E8-close-daily","E10-close-W4")))
    chk("report含全部条目id", report and all(r[0] in report for r in ROWS))
    chk("report含P2固定表", "P2固定表" in report)
    chk("report含计数", all(s in report for s in ["盘前4", "收盘后4", "面板/字段表更新4", "当日快照/首分钟4"]))
    chk("report不判定就绪", report and "已就绪" not in report and "判定就绪" not in report.replace("不判定就绪", ""))
    chk("report保留未核实", report.count("未核实") >= 20)
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
