#!/usr/bin/env python3
"""2628 incremental index 2619-2623. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (2026-12-14 16:11, verbatim below), writes
report.md/output.txt/results.json in this directory. formal_pass=0.
2620/2621 results.json pulled from repo research/helper/{2620,2621}_topic/
(status 200) and verified byte-identical to local helper2620/out, helper2621/out."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else HERE

ROWS = [
 (2619, "申万第5批断连重试",
  "断连137只重试http200=93（0.6788，无403/429）、新增有申万77只，合并第5批活跃成功364/412=0.8835未过90%门、仍断连44只，正式过线0"),
 (2620, "W4偶Q1 band事件时序",
  "判后段聚集+band窗口内等距散布（5事件2026-02-24至03-27、跨度比0.4182、季前半0/5，band间隔8/9交易日CV0.0588、序列PBBPB），只诊断正式过线0"),
 (2621, "冷门源年非正层次年转正拆解",
  "两半同判高度集中但机制不同（奇2024队列净份额0.9246单队列主导，偶队列较散但top5正槽毛正份额奇0.5625/偶0.5232，剔top5净仍正），只诊断正式过线0"),
 (2622, "申万累计覆盖更新含第5批",
  "合并至2614累计尝试2200只、有申万1595只，活跃成功0.9057点估计过门但Wilson下限0.8912未过，缺口605只，仅活跃已映射子集可用，正式过线0"),
 (2623, "增量索引2614-2618",
  "增量索引2614-2618共5行、25项核对全过，正式过线0"),
]

def load(n):
    for p in [os.path.join(SRC, f"{n}_results.json"),
              os.path.join(SRC, f"helper{n}", "results.json"),
              os.path.join(SRC, f"helper{n}", "out", "results.json"),
              os.path.join(HERE, f"{n}_results.json")]:
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    raise FileNotFoundError(f"{n} results.json not found under {SRC}")

def spots(n, d):
    if n == 2619:
        r, m = d["retry"], d["merged_batch5"]
        assert r["stopped_http"] is None  # 无403/429
        a = m["active"]["with_of_active_http200"]
        return {"attempted": str(r["attempted"]), "http200": str(r["http200"]),
                "success_rate": f"{r['success_rate']:.4f}", "with_sw_new": str(r["with_sw"]),
                "active_frac": f"{a['k']}/{a['n']}", "active_rate": f"{a['rate']:.4f}",
                "still_failed": str(m["still_failed"])}
    if n == 2620:
        t = d["timing2620"]; j = t["judgement"]
        assert j["quarter_position"] == "后段聚集" and "等距" in j["band_within_window"]
        assert t["halves_events"] == [0, 5]  # 季前半0/5
        return {"judgement": "后段聚集", "n_events": str(len(t["events"])),
                "first_date": t["first_date"], "last_date": t["last_date"][5:],
                "span_ratio": f"{t['span_ratio']:.4f}", "first_half": "0/5",
                "band_gaps": "/".join(str(x) for x in t["band"]["gaps_trading"]["values"]),
                "band_gap_cv": f"{t['band']['gaps_trading']['cv']:.4f}",
                "sequence": t["sequence"]}
    if n == 2621:
        v = d["verdict2621"]; p = v["pooled"]
        assert v["verdict_half"]["odd"].startswith("高度集中")
        assert v["verdict_half"]["even"].startswith("高度集中")
        assert p["odd"]["net_ex_top5"] > 0 and p["even"]["net_ex_top5"] > 0  # 剔top5净仍正
        return {"verdict": "高度集中",
                "odd2024_share_net": f"{p['odd']['max_cohort_share_net']:.4f}",
                "odd2024_year": str(p["odd"]["max_cohort_year"]),
                "top5_odd": f"{p['odd']['top5']['share_gross_pos']:.4f}",
                "top5_even": f"{p['even']['top5']['share_gross_pos']:.4f}",
                "net_ex_top5_odd": f"+{p['odd']['net_ex_top5']:.4f}",
                "net_ex_top5_even": f"+{p['even']['net_ex_top5']:.4f}"}
    if n == 2622:
        cu, cov = d["cumulative"], d["coverage"]["with_of_active_http200"]
        return {"attempted": str(cu["attempted"]), "with_sw": str(cu["with_sw"]),
                "active_rate": f"{cov['rate']:.4f}", "wilson_lo": f"{cov['wilson95'][0]:.4f}",
                "gap": str(cu["gap"])}
    return {"row_count": str(d["row_count"]), "checks": f"{d['checks_pass']}/{d['checks_total']}",
            "formal_total": str(d["formal_pass_total"])}

# spot keys verified by sign/derivation, not substring of TODO conclusion
EXCLUDE = {"net_ex_top5_odd", "net_ex_top5_even"}
rows, lines, checks_pass = [], [], 0
for n, theme, concl in ROWS:
    d = load(n)
    sp = spots(n, d)
    # 5 checks per row: formal_pass==0; conclusion ends 正式过线0; all spot
    # numbers (except EXCLUDE) appear in conclusion; theme non-empty; id in range
    c = [d.get("formal_pass") == 0,
         concl.endswith("正式过线0"),
         all(v in concl or v.lstrip("+-") in concl or v.split("/")[0] in concl
             for k, v in sp.items() if k not in EXCLUDE),
         bool(theme), 2619 <= n <= 2623]
    checks_pass += sum(c)
    rows.append({"id": n, "theme": theme, "conclusion": concl,
                 "formal_pass": d.get("formal_pass"), "formal_pass_source": "results.json",
                 "pass": "否", "source": "HELPER_TODO✅", "spot_numbers": sp,
                 "consistent": all(c)})
    lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp, ensure_ascii=False)} consistent={all(c)}")

checks_total = 25
assert checks_pass == checks_total, f"checks {checks_pass}/{checks_total}"
out = {"task": "2628 incremental index 2619-2623, formal_pass=0", "rows": rows,
       "row_count": 5, "formal_pass_total": sum(r["formal_pass"] for r in rows),
       "todo_checked": 5, "checks_total": checks_total, "checks_pass": checks_pass,
       "formal_pass": 0}
lines += [f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0",
          "conclusion: 2619-2623 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

idx = "\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report = f"""# 2628 增量索引2619-2623：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2619-2623）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2619-2623；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做）；2621 逐队列集中度见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2619-2623 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为本目录，须含 2619_results.json..2623_results.json，或源目录下 helper2619..helper2623 的 results.json/out/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2619-2623 连续；formal_pass 合计 0，正式过线 0。来源：2619-2623 各 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜。2620/2621 的 results.json 已用 PAT 从仓库 research/helper/2620_topic/、2621_topic/ 拉取（status 200，2621 超1MB走 get-blob），与本地 helper2620/out、helper2621/out 逐字一致；2619/2622/2623 取本地 helper2619、helper2622、helper2623。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2619 重试137只http200=93成功率0.6788且stopped_http=None无403/429、新增有申万77、合并活跃成功364/412=0.8835、仍断连44，2620 判后段聚集、5事件2026-02-24至03-27、跨度比0.4182、季前半0/5、band间隔8/9交易日CV0.0588、序列PBBPB，2621 两半同判高度集中、奇2024队列净份额0.9246、top5正槽毛正份额奇0.5625/偶0.5232，2622 累计尝试2200有申万1595、活跃成功0.9057、Wilson下限0.8912、缺口605，2623 5行与25/25），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。2621「剔top5净仍正」派生核对：net_ex_top5 奇+0.0676/偶+0.0871 均>0（TODO 原文未给数值）。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write(report)
print("\n".join(lines))
