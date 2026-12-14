#!/usr/bin/env python3
"""2608 增量索引2599-2603：核对各results.json formal_pass与关键数字，生成report/output/results。
用法: python3 run.py [源目录]  # 源目录含 helper2599..helper2603/results.json
默认源目录: ~/workspace
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/workspace")

ROWS = [
 (2599, "申万第3批断连重试",
  "断连144只重试救回102只（0.7083、无403/429）、有申万87只，第3批活跃成功覆盖0.8941仍未过90%门，剩余任务口径1846只，正式过线0"),
 (2600, "W4偶2026Q2负季归因",
  "偶2026Q2双事件主导但底色仍负（9事件7负、top2占负部0.6499、剔top2可加和+0.0033而LOEO中位-0.0031），只诊断正式过线0"),
 (2601, "冷门池集中度逐年",
  "冷门集中度段池化share_pos近段加重（奇0.2603→0.3060、偶0.2230→0.2956）但share_net反降冲突明示，只诊断正式过线0"),
 (2602, "W4偶2026无垫填充复核",
  "偶2026无垫为信号质量单季问题非成本非填充（毛带log-0.0609已负、成本拖累仅-0.0019、日填充0.8235未塌陷、逐季3正1负），只压力正式过线0"),
 (2603, "增量索引2594-2598",
  "增量索引2594-2598共5行、25项核对全过，正式过线0"),
]

def load(i):
    with open(os.path.join(SRC, f"helper{i}", "results.json")) as f:
        return json.load(f)

def spots(i, r):
    if i == 2599:
        return {"attempted": str(r["fetch"]["attempted"]),
                "http200": str(r["fetch"]["http200"]),
                "success_rate": f"{r['fetch']['success_rate']:.4f}",
                "stopped_http": str(r["fetch"].get("stopped_http")),
                "with_sw": str(r["coverage_retry"]["with_sw"]),
                "active_cov": f"{r['updated_batch3_500']['active']['with_of_active_http200']['rate']:.4f}",
                "remaining_task": str(r["remaining"]["task_caliber"])}
    if i == 2600:
        s = r["universes"]["even"]["event2600"]["quarters"]["2026Q2"]["0.005"]["summary"]
        lo = r["universes"]["even"]["event2600"]["loeo"]["0.005"]["ex_top"]["ex_top2"]["shap_log"]
        return {"n_events": str(s["n_events"]), "neg_ev": str(s["neg_ev"]),
                "top2_share_neg": f"{s['top2_share_neg']:.4f}",
                "ex_top2": f"{s['ex_top2']:+.4f}", "loeo_ex_top2": f"{lo:+.4f}"}
    if i == 2601:
        o = r["universes"]["odd"]["attribution"]["pool_conc2601"]["contrast_2024_26_vs_2021_23"]
        e = r["universes"]["even"]["attribution"]["pool_conc2601"]["contrast_2024_26_vs_2021_23"]
        return {"odd_pos_early": f"{o['share_pos_early']:.4f}", "odd_pos_recent": f"{o['share_pos_recent']:.4f}",
                "even_pos_early": f"{e['share_pos_early']:.4f}", "even_pos_recent": f"{e['share_pos_recent']:.4f}",
                "odd_net_diff": f"{o['share_net_diff']:+.4f}", "even_net_diff": f"{e['share_net_diff']:+.4f}"}
    if i == 2602:
        v = r["verdict2602"]
        return {"gross_band_log": f"{v['gross_band_log']:.4f}",
                "cost_drag": f"{v['cost_drag_0_to_05']:.4f}",
                "fill_day_med": f"{v['fill_day_med_2026']:.4f}",
                "pos_q": str(v["pos_q"]), "fill_collapse": str(v["fill_collapse"])}
    return {"row_count": str(r["row_count"]), "checks": f"{r['checks_pass']}/{r['checks_total']}",
            "formal_total": str(r["formal_pass_total"])}

EXPECT = {
 2599: ["144", "102", "0.7083", "403/429", "87", "0.8941", "90%", "1846"],
 2600: ["9事件7负", "0.6499", "+0.0033", "-0.0031"],
 2601: ["0.2603", "0.3060", "0.2230", "0.2956"],
 2602: ["-0.0609", "-0.0019", "0.8235", "3正1负"],
 2603: ["5行", "25项"],
}

checks, lines, rows_out = [], [], []
for i, theme, concl in ROWS:
    r = load(i); sp = spots(i, r)
    lines.append(f"spot_numbers {i}: " + " ".join(f"{k}={v}" for k, v in sp.items()))
    c1 = r.get("formal_pass") == 0
    c2 = "正式过线0" in concl
    if i == 2599:
        c3 = (sp == {"attempted": "144", "http200": "102", "success_rate": "0.7083",
                     "stopped_http": "None", "with_sw": "87", "active_cov": "0.8941",
                     "remaining_task": "1846"}
              and float(sp["active_cov"]) < 0.90 and all(e in concl for e in EXPECT[i]))
    elif i == 2600:
        c3 = (sp == {"n_events": "9", "neg_ev": "7", "top2_share_neg": "0.6499",
                     "ex_top2": "+0.0033", "loeo_ex_top2": "-0.0031"}
              and all(e in concl for e in EXPECT[i]))
    elif i == 2601:
        c3 = (sp["odd_pos_early"] == "0.2603" and sp["odd_pos_recent"] == "0.3060"
              and sp["even_pos_early"] == "0.2230" and sp["even_pos_recent"] == "0.2956"
              and float(sp["odd_net_diff"]) < 0 and float(sp["even_net_diff"]) < 0
              and all(e in concl for e in EXPECT[i]))
    elif i == 2602:
        c3 = (sp == {"gross_band_log": "-0.0609", "cost_drag": "-0.0019",
                     "fill_day_med": "0.8235", "pos_q": "3", "fill_collapse": "False"}
              and all(e in concl for e in EXPECT[i]))
    else:
        c3 = sp["row_count"] == "5" and sp["checks"] == "25/25" and sp["formal_total"] == "0" \
             and all(e in concl for e in EXPECT[i])
    c4 = len(theme) > 0 and i in range(2599, 2604)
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
lines.append(f"rows=5 ids=2599-2603 formal_pass_total={sum(x['formal_pass'] for x in rows_out)} consistent={sum(x['consistent'] for x in rows_out)}/5")
lines.append(f"checks {n_pass}/{len(checks)}")
out = "\n".join(lines) + "\n"
open(os.path.join(HERE, "output.txt"), "w").write(out)
print(out, end="")
assert n_pass == len(checks) == 25, "checks not all pass"

res = {"task": "2608 incremental index 2599-2603, formal_pass=0", "rows": rows_out,
       "row_count": 5, "formal_pass_total": 0, "todo_checked": 5,
       "checks_total": len(checks), "checks_pass": n_pass, "formal_pass": 0}
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=2)

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | 否（formal_pass=0） |"
                for x in rows_out)
report = f"""# 2608 增量索引2599-2603：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2599-2603）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2599-2603；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做）；2601 段池化见索引行 |
| 逐年 | 不适用（本项未做）；2602 逐季见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2599-2603 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2599..helper2603/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2599-2603 连续；formal_pass 合计 0，正式过线 0。来源：2599-2603 本地落盘 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2599 断连144救回102成功率0.7083无403/429、有申万87、活跃成功覆盖0.8941<90%、剩余任务口径1846，2600 9事件7负、top2占负部0.6499、剔top2可加和+0.0033、LOEO中位-0.0031，2601 share_pos奇0.2603→0.3060/偶0.2230→0.2956且share_net两半反降，2602 毛带log-0.0609、成本拖累-0.0019、日填充0.8235未塌陷、逐季3正，2603 5行与25/25），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。
- 口径纠正标注（不改原文）：2599 结论中「剩余任务口径1846只」已被 2607 纠正——任务口径1846含试点200重复计数、算术未触及1646；本索引 2599 行结论原文照引、数字不改，后续引用剩余量应以 2607 纠正口径为准。
- 脚本 checks {n_pass}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w").write(report)
print("wrote report.md results.json output.txt")
