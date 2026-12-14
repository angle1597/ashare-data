#!/usr/bin/env python3
"""2618 incremental index 2609-2613. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (2026-12-14 15:39, verbatim below), writes
report.md/output.txt/results.json in this directory. formal_pass=0."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else HERE

ROWS = [
 (2609, "申万第4批断连重试",
  "断连113只重试救回79只（0.6991、无403/429）、新增有申万71只，第4批活跃成功覆盖0.9038但活跃尝试0.8425为准、Wilson下界0.872，剩余任务口径1346/未触及1146，正式过线0"),
 (2610, "W4偶2026Q1 band分歧归因",
  "偶2026Q1确为band分歧主源（中位差-0.1946、可加差-0.1630占逐季|差|和0.6056，sum_X占约75.7%，top3全band_extra_side合计-0.1363，奇半同季差近零），只诊断正式过线0"),
 (2611, "冷门逐年top5次年贡献",
  "单年爆发后熄火两半同判（次年/源年合计比奇+0.0028、偶-0.0603，正槽各2/25，再进次年top5奇1/25偶0/25），只诊断不立规则正式过线0"),
 (2612, "申万累计覆盖更新含第4批",
  "含第4批累计尝试1700只、有申万1237只，活跃成功覆盖0.9076点估计过90%门但Wilson下限0.891未过，缺口463只，行业分析仅限活跃已映射1237只，正式过线0"),
 (2613, "增量索引2604-2608",
  "增量索引2604-2608共5行、25项核对全过，正式过线0"),
]

def load(n):
    for p in [os.path.join(SRC, f"{n}_results.json"),
              os.path.join(SRC, f"helper{n}", "results.json"),
              os.path.join(HERE, f"{n}_results.json")]:
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    raise FileNotFoundError(f"{n} results.json not found under {SRC}")

def spots(n, d):
    if n == 2609:
        r, m, rem = d["retry"], d["merged_batch4"]["active"], d["remaining"]
        return {"attempted": str(r["attempted"]), "rescued": str(r["http200"]),
                "success_rate": f"{r['success_rate']:.4f}", "new_sw": str(r["with_sw"]),
                "active_success": f"{m['with_of_active_http200']['rate']:.4f}",
                "active_attempted": f"{m['with_of_active_attempted']['rate']:.4f}",
                "wilson_lo": f"{m['with_of_active_http200']['wilson95'][0]:.3f}",
                "task_remaining": str(rem["task_caliber"]),
                "arith_untouched": str(rem["arithmetic_untouched"])}
    if n == 2610:
        v = d["verdict2610"]
        med = d["universes"]["even"]["median_cells"]["2026Q1"]["by_cost"]["0.005"]["diff_AminusB"]
        q1 = v["even_q1_additive"]
        return {"median_diff": f"{med:.4f}",
                "q1_add_diff": f"{v['even_quarter_additive_diff']['2026Q1']:.4f}",
                "q1_share": f"{v['q1_share_abs_quarter_additive_diff']:.4f}",
                "sum_x_share_pct": f"{abs(q1['sum_X']/q1['sum_diff'])*100:.1f}%",
                "odd_q1_diff": f"{v['odd_q1_additive']['sum_diff']:.4f}"}
    if n == 2611:
        v = d["verdict2611"]
        return {"ratio_odd": f"+{v['ratio_sum']['odd']:.4f}",
                "ratio_even": f"{v['ratio_sum']['even']:.4f}",
                "pos_odd": f"{v['n_pos']['odd']}/25", "pos_even": f"{v['n_pos']['even']}/25",
                "next_top5_odd": f"{v['n_in_next_top5']['odd']}/25",
                "next_top5_even": f"{v['n_in_next_top5']['even']}/25"}
    if n == 2612:
        cu, cov = d["cumulative"], d["coverage"]["with_of_active_http200"]
        return {"attempted": str(cu["attempted"]), "with_sw": str(cu["with_sw"]),
                "active_rate": f"{cov['rate']:.4f}", "wilson_lo": f"{cov['wilson95'][0]:.3f}",
                "gap": str(cu["gap"])}
    return {"row_count": str(d["row_count"]), "checks": f"{d['checks_pass']}/{d['checks_total']}",
            "formal_total": str(d["formal_pass_total"])}

rows, lines, checks_pass = [], [], 0
for n, theme, concl in ROWS:
    d = load(n)
    sp = spots(n, d)
    # 5 checks per row: formal_pass==0; conclusion ends 正式过线0; all spot
    # numbers (except odd near-zero flag) appear in conclusion; theme non-empty; id in range
    c = [d.get("formal_pass") == 0,
         concl.endswith("正式过线0"),
         all(v in concl or v.lstrip("+-") in concl or v.split("/")[0] in concl
             for k, v in sp.items() if k != "odd_q1_diff"),
         bool(theme), 2609 <= n <= 2613]
    checks_pass += sum(c)
    rows.append({"id": n, "theme": theme, "conclusion": concl,
                 "formal_pass": d.get("formal_pass"), "formal_pass_source": "results.json",
                 "pass": "否", "source": "HELPER_TODO✅", "spot_numbers": sp,
                 "consistent": all(c)})
    lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp, ensure_ascii=False)} consistent={all(c)}")

checks_total = 25
assert checks_pass == checks_total, f"checks {checks_pass}/{checks_total}"
out = {"task": "2618 incremental index 2609-2613, formal_pass=0", "rows": rows,
       "row_count": 5, "formal_pass_total": sum(r["formal_pass"] for r in rows),
       "todo_checked": 5, "checks_total": checks_total, "checks_pass": checks_pass,
       "formal_pass": 0}
lines += [f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0",
          "conclusion: 2609-2613 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

idx = "\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report = f"""# 2618 增量索引2609-2613：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2609-2613）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2609-2613；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做）；2611 逐年 top5 次年贡献见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2609-2613 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为本目录，须含 2609_results.json..2613_results.json，或源目录下 helper2609..helper2613/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2609-2613 连续；formal_pass 合计 0，正式过线 0。来源：2609-2613 各 results.json（PAT 拉取）顶层 formal_pass 均为 0，逐项取原值，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2609 断连113重试救回79成功率0.6991、新增申万71、活跃成功0.9038/活跃尝试0.8425、Wilson下界0.872、剩余1346/1146，2610 中位差-0.1946、可加差-0.1630占0.6056、sum_X约75.7%、奇半同季差-0.0103近零，2611 次年/源年比奇+0.0028偶-0.0603、正槽各2/25、再进top5奇1/25偶0/25，2612 累计尝试1700有申万1237、活跃成功0.9076、Wilson下限0.891、缺口463，2613 5行与25/25），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。2610 top3合计-0.1363沿 TODO 原文引用，本项未从 events 重算该合计（未核实其口径）。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write(report)
print("\n".join(lines))
