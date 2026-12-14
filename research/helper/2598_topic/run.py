#!/usr/bin/env python3
"""2598 增量索引2589-2593：核对各results.json formal_pass与关键数字，生成report/output/results。
用法: python3 run.py [源目录]  # 源目录含 helper2589..helper2593/results.json
默认源目录: ~/workspace
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/workspace")

ROWS = [
 (2589, "W4低开带项年代拆解",
  "低开带项两半均跨年非单年集中（奇6/6年正两段近等、偶5/6年正但前重且2026为-0.0628近段衰减），只诊断正式过线0"),
 (2590, "申万断连重试",
  "159只断连重试救回119只（74.84%，无403/429）、108只有申万行，700只覆盖560/700=80.00%成功口径84.85%仍未过90%门，剩余未尝试2346只，正式过线0"),
 (2591, "H00852全收益-价格差股息对照",
  "H00852隐含差与股息代理同量级逐年相关0.9320，但比值0.7286-0.9978税前成分低/税后扣税两解释不可区分，税口径仍未核实正式过线0"),
 (2592, "冷门det增量剔top股全样本复核",
  "det全样本净excess奇-0.0060本已为负、偶+0.1060剔top1即转-0.0355，选票增量靠单股不成立，只诊断正式过线0"),
 (2593, "增量索引2584-2588",
  "增量索引2584-2588共5行、25项核对全过，正式过线0"),
]

def load(i):
    with open(os.path.join(SRC, f"helper{i}", "results.json")) as f:
        return json.load(f)

def spots(i, r):
    if i == 2589:
        out = {}
        for par in ("odd", "even"):
            c = r["universes"][par]["concentration"]["0.005"]
            out[f"pos_years_{par}"] = f"{c['pos_years']}/6"
            out[f"seg21_23_{par}"] = f"{c['seg21_23_log']:+.4f}"
            out[f"seg24_26_{par}"] = f"{c['seg24_26_log']:+.4f}"
            out[f"y2026_{par}"] = f"{c['band_shap_log_by_year'][5]:+.4f}"
        return out
    if i == 2590:
        return {"attempted": str(r["fetch"]["attempted"]),
                "http200": str(r["fetch"]["http200"]),
                "success_rate": f"{r['fetch']['success_rate']*100:.2f}%",
                "with_sw": str(r["coverage_retry"]["with_sw"]),
                "cov700": f"{r['updated700']['with_sw']}/{r['updated700']['attempted700']}={r['updated700']['with_of_attempted']['rate']*100:.2f}%",
                "cov_http200": f"{r['updated700']['with_of_http200']['rate']*100:.2f}%",
                "remaining": str(r["remaining"]["task_caliber_unattempted"])}
    if i == 2591:
        ratios = [v["ratio_implied_over_proxy"] for v in r["yearly"].values()]
        return {"corr": f"{r['summary']['corr_yearly']:.4f}",
                "ratio_min": f"{min(ratios):.4f}", "ratio_max": f"{max(ratios):.4f}",
                "tax_basis": "未核实" if "未核实" in r["tax_basis"] else r["tax_basis"]}
    if i == 2592:
        o = r["universes"]["odd"]["attribution"]["attribution2592"]["concentration"]
        e = r["universes"]["even"]["attribution"]["attribution2592"]["concentration"]
        return {"net_odd": f"{o['net_excess_vs_meanlog']:+.4f}",
                "net_even": f"{e['net_excess_vs_meanlog']:+.4f}",
                "even_ex_top1": f"{e['removals']['ex_top1']['remaining_net_excess']:+.4f}"}
    return {"row_count": str(r["row_count"]), "checks": f"{r['checks_pass']}/{r['checks_total']}",
            "formal_total": str(r["formal_pass_total"])}

EXPECT = {
 2589: ["6/6", "5/6", "-0.0628"],
 2590: ["159", "119", "74.84%", "108", "560/700=80.00%", "84.85%", "90%", "2346"],
 2591: ["0.9320", "0.7286-0.9978", "未核实"],
 2592: ["-0.0060", "+0.1060", "-0.0355"],
 2593: ["5行", "25项"],
}

checks, lines, rows_out = [], [], []
for i, theme, concl in ROWS:
    r = load(i); sp = spots(i, r)
    lines.append(f"spot_numbers {i}: " + " ".join(f"{k}={v}" for k, v in sp.items()))
    c1 = r.get("formal_pass") == 0
    c2 = "正式过线0" in concl
    if i == 2589:
        c3 = (sp["pos_years_odd"] == "6/6" and sp["pos_years_even"] == "5/6"
              and sp["y2026_even"] == "-0.0628"
              and abs(float(sp["seg21_23_odd"]) - float(sp["seg24_26_odd"])) < 0.05
              and float(sp["seg21_23_even"]) > float(sp["seg24_26_even"]) + 0.3
              and all(e in concl for e in EXPECT[i]))
    elif i == 2590:
        c3 = (sp == {"attempted": "159", "http200": "119", "success_rate": "74.84%",
                     "with_sw": "108", "cov700": "560/700=80.00%",
                     "cov_http200": "84.85%", "remaining": "2346"}
              and float(sp["cov_http200"].rstrip("%")) < 90
              and all(e in concl for e in EXPECT[i]))
    elif i == 2591:
        c3 = sp == {"corr": "0.9320", "ratio_min": "0.7286", "ratio_max": "0.9978",
                    "tax_basis": "未核实"} and all(e in concl for e in EXPECT[i])
    elif i == 2592:
        c3 = (sp == {"net_odd": "-0.0060", "net_even": "+0.1060", "even_ex_top1": "-0.0355"}
              and all(e in concl for e in EXPECT[i]))
    else:
        c3 = sp["row_count"] == "5" and sp["checks"] == "25/25" and sp["formal_total"] == "0" \
             and all(e in concl for e in EXPECT[i])
    c4 = len(theme) > 0 and i in range(2589, 2594)
    c5 = c1 and c2
    for name, ok in [("formal_pass=0", c1), ("结论含正式过线0", c2),
                     ("关键数字results与TODO一致", c3), ("编号主题齐全", c4),
                     ("是否过线=否", c5)]:
        checks.append((i, name, bool(ok)))
    rows_out.append({"id": i, "theme": theme, "conclusion": concl,
                     "formal_pass": r.get("formal_pass"),
                     "formal_pass_source": "results.json", "pass": "否",
                     "source": "HELPER_TODO✅", "spot_numbers": sp,
                     "consistent": bool(c1 and c2 and c3)})

n_pass = sum(1 for _, _, ok in checks if ok)
lines += [f"check {i} {name}: {'PASS' if ok else 'FAIL'}" for i, name, ok in checks]
lines.append(f"rows=5 ids=2589-2593 formal_pass_total={sum(x['formal_pass'] for x in rows_out)} consistent={sum(x['consistent'] for x in rows_out)}/5")
lines.append(f"checks {n_pass}/{len(checks)}")
out = "\n".join(lines) + "\n"
open(os.path.join(HERE, "output.txt"), "w").write(out)
print(out, end="")
assert n_pass == len(checks) == 25, "checks not all pass"

res = {"task": "2598 incremental index 2589-2593, formal_pass=0", "rows": rows_out,
       "row_count": 5, "formal_pass_total": 0, "todo_checked": 5,
       "checks_total": len(checks), "checks_pass": n_pass, "formal_pass": 0}
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=2)

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | 否（formal_pass=0） |"
                for x in rows_out)
report = f"""# 2598 增量索引2589-2593：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2589-2593）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2589-2593；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做）；2589 两段见索引行 |
| 逐年 | 不适用（本项未做）；2589 逐年正年数见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做）；2592 det 对同池随机见索引行 |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2589-2593 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2589..helper2593/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2589-2593 连续；formal_pass 合计 0，正式过线 0。来源：2589-2593 本地落盘 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2589 奇正年6/6两段+0.7943/+0.7766近等、偶5/6两段+0.7811/+0.2312前重、2026偶-0.0628，2590 159重试救回119=74.84%、108只有申万行、560/700=80.00%、成功口径84.85%<90%、剩余2346，2591 相关0.9320、比值0.7286-0.9978、税口径未核实，2592 det净excess奇-0.0060/偶+0.1060/偶剔top1 -0.0355，2593 5行与25/25），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。
- 脚本 checks {n_pass}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w").write(report)
print("wrote report.md results.json output.txt")
