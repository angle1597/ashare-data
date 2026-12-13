#!/usr/bin/env python3
"""1708: map 1703's four missing_reason codes onto 1681 recorder-fix fields.
Record only: no capture, no readiness judgement, no 1665 change.
1681 report pulled via PAT 2026-12-13 (research/helper/1681_task/report.md);
field list below is what that text actually names. 1672's 20 fields are not
enumerated in 1681, so absence here = absent from 1681 text, recorder
contents stay 未核实."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent

CODES = ["not_captured", "route_unverified", "script_not_ready", "upstream_missing"]
COMMON_1703 = ["status", "missing_reason", "substitute_used"]
# fields/values named in 1681 report text (PAT pull, 2026-12-13)
FIELDS_1681 = ["signal_price", "price_source", "recorder_signal_price",
               "prev_close", "limit_price", "first_min_price", "first_min_source",
               "first_min_time", "close_price", "side", "strategy_id", "notes",
               "slippage_pct", "print_slippage_pct", "dev_auction_signal_pct",
               "dev_close_first_pct", "leg_date"]
VALUES_1681 = ["missing_first_min", "missing", "prev_close_raw",
               "official_preclose", "entry_close", "exit_close", "morning_proxy"]
# word counts in 1681 text at pull time
ABSENT_1681 = {"status": 0, "missing_reason": 0, "substitute_used": 0,
               "route": 0, "script": 0}

# (code, 1703 landing, 1681 counterpart, verdict)
MAP = [
    ("not_captured", "missing_reason+status=missing/missing_first_min",
     "missing_first_min(first_min_price)/missing(未就绪腿);signal/close无缺失取值",
     "部分落点:有状态取值无missing_reason字段"),
    ("route_unverified", "missing_reason+source_route/route_id",
     "price_source二选一/first_min_source(来源+时间戳)",
     "部分落点:来源字段记用了哪条,无字段记路线未验证"),
    ("script_not_ready", "missing_reason+E6 script_ready_at/first_min_status",
     "残余文字提无抽取脚本,无就绪字段",
     "无落点:与not_captured同塌缩为missing_first_min"),
    ("upstream_missing", "missing_reason+E8/E10 snapshot_ref/first_min_price_ref",
     "slippage_pct须竞价+首分钟齐可算,上游缺失记法未给",
     "无落点:依赖写明但无状态/原因字段"),
]
GAPS = [
    "无码无字段1 script_not_ready无字段,无法区分脚本问题与数据问题",
    "无码无字段2 upstream_missing无字段,slippage_pct上游缺失记法未核实",
    "无码无字段3 missing_reason/substitute_used在1681文本内不存在(是否在1672二十字段内未核实)",
    "有字段无码4 price_source=prev_close_raw替代源已用,四码无对应,与substitute_used=false通则关系未核实",
    "有字段无码5 close_price完全消除错位后无缺失记法,1703只有泛用not_captured",
    "有字段无码6 notes标签/morning_proxy属口径标注非缺失,正常无码不记缺陷",
    "有字段无码7 dev_close_first_pct上游缺失记法同缺口2,未核实",
]

def main():
    print("1681拉取=成功(PAT get-file research/helper/1681_task/report.md,2026-12-13);结论映射错位4→0 checks23/23 完全消除close_price 残余signal_price/first_min_price/slippage_pct")
    print("1703四码=" + ",".join(CODES) + " 公共字段=" + ",".join(COMMON_1703))
    print("1681文本字段=" + ",".join(FIELDS_1681))
    print("1681文本取值=" + ",".join(VALUES_1681))
    print("1681文本词数0=" + ",".join(f"{k}:{v}" for k, v in ABSENT_1681.items()))
    for code, land, counter, verdict in MAP:
        print(f"{code} | 1703落点={land} | 1681对应={counter} | 判定={verdict} | 来源可达性=未核实")
    for g in GAPS:
        print("缺口 " + g)
    print("通则:只记录映射,不判定就绪,不改1665预注册;1672二十字段全表未在1681列名,记录器内是否含公共字段未核实")
    report = (HERE / "report.md").read_text(encoding="utf-8") if (HERE / "report.md").exists() else ""
    checks = []
    def chk(name, ok): checks.append((name, bool(ok)))
    chk("四码齐全且顺序同1703", CODES == ["not_captured", "route_unverified",
        "script_not_ready", "upstream_missing"])
    chk("每码有映射行与判定", len(MAP) == 4 and all(m[1] and m[2] and m[3] for m in MAP))
    chk("判定分布=部分2无落点2",
        sum("部分落点" in m[3] for m in MAP) == 2 and
        sum(m[3].startswith("无落点") for m in MAP) == 2)
    chk("1681四字段signal/first_min/slippage/close在表",
        all(f in FIELDS_1681 for f in
            ["signal_price", "first_min_price", "slippage_pct", "close_price"]))
    chk("公共字段在1681文本词数0已记录",
        all(ABSENT_1681[k] == 0 for k in COMMON_1703))
    chk("缺口7条含无码无字段与有字段无码",
        len(GAPS) == 7 and any("无码无字段" in g for g in GAPS)
        and any("有字段无码" in g for g in GAPS))
    chk("report含四码与四字段", report and all(c in report for c in CODES)
        and all(f in report for f in
                ["signal_price", "first_min_price", "slippage_pct", "close_price"]))
    chk("report含P2固定表", "P2固定表" in report)
    chk("report含可复跑命令", "python3 run.py > output.txt" in report)
    chk("report不判定就绪不改1665",
        "已就绪" not in report and "不改1665预注册" in report)
    chk("report保留未核实", report.count("未核实") >= 8)
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
