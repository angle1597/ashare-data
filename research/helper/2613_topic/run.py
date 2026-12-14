#!/usr/bin/env python3
"""2613 incremental index 2604-2608. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (2026-12-14 15:32, verbatim below), writes
report.md/output.txt/results.json in this directory. formal_pass=0."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else HERE

ROWS = [
 (2604, "申万第4批500只抓取覆盖",
  "第4批500只http200=387（0.774，无403/429，断连113）、有申万行314只，活跃成功覆盖0.8946仍未过90%门，剩余任务口径1346只/算术未触及1146只，正式过线0"),
 (2605, "W4偶2026Q2 bandA/bandB分歧归因",
  "前提在Q2不成立：偶2026Q2两顺序同负（bandA-0.1572/bandB-0.1565），全年分歧主要来自Q1（可加差-0.1630、Q2仅占逐季|差|和0.0633），只诊断正式过线0"),
 (2606, "冷门固定top5逐年贡献轮换",
  "固定top5逐年轮换非持续（与逐年top5重合奇7/30、偶5/30槽，distinct奇28/偶30，10只中6只仅一个正贡献年），只诊断正式过线0"),
 (2607, "申万五批累计覆盖汇总",
  "五批去重累计尝试1200只、有申万923只，活跃成功覆盖0.9121点估计过90%门但Wilson下限0.893未过，缺口277只，含退市口径不可用，正式过线0"),
 (2608, "增量索引2599-2603",
  "增量索引2599-2603共5行、25项核对全过，正式过线0"),
]

def load(n):
    for p in [os.path.join(SRC, f"{n}_results.json"),
              os.path.join(SRC, f"helper{n}", "results.json"),
              os.path.join(HERE, f"{n}_results.json")]:
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    raise FileNotFoundError(f"{n} results.json not found under {SRC}")

def spots(n, d):
    if n == 2604:
        f, c, r = d["fetch"], d["coverage"], d["remaining"]
        disc = sum(v for k, v in f["fail_kinds"].items() if "Disconnected" in k)
        return {"attempted": str(f["attempted"]), "http200": str(f["http200"]),
                "http200_rate": f"{f['http200']/f['attempted']:.3f}",
                "disconnected": str(disc), "with_sw": str(c["with_sw"]),
                "active_rate": f"{c['active']['with_of_active_http200']['rate']:.4f}",
                "task_remaining": str(r["task_caliber"]),
                "arith_untouched": str(r["arithmetic_untouched"])}
    if n == 2605:
        cell = d["universes"]["even"]["median_cells"]["2026Q2"]["by_cost"]["0.005"]
        v = d["verdict2605"]
        return {"bandA": f"{cell['bandA_log']:.4f}", "bandB": f"{cell['bandB_log']:.4f}",
                "q1_add_diff": f"{v['even_quarter_additive_diff']['2026Q1']:.4f}",
                "q2_share": f"{v['q2_share_abs_quarter_additive_diff']:.4f}",
                "premise_q2_div": str(v["premise_q2_divergence"])}
    if n == 2606:
        v = d["verdict2606"]
        single = 0
        for half in ("odd", "even"):
            m = d["universes"][half]["attribution"]["fixed2606"]["matrix"]
            single += sum(1 for s in m.values() if s["max_pos_year_share"] == 1.0)
        return {"overlap_odd": f"{v['overlap_slots']['odd']}/30",
                "overlap_even": f"{v['overlap_slots']['even']}/30",
                "distinct_odd": str(v["distinct_yearly_top5"]["odd"]),
                "distinct_even": str(v["distinct_yearly_top5"]["even"]),
                "single_pos_year_of10": str(single)}
    if n == 2607:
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
    # numbers (except premise flag) appear in conclusion; theme non-empty; id in range
    c = [d.get("formal_pass") == 0,
         concl.endswith("正式过线0"),
         all(v in concl or v.lstrip("-") in concl or v.split("/")[0] in concl
             for k, v in sp.items() if k != "premise_q2_div"),
         bool(theme), 2604 <= n <= 2608]
    checks_pass += sum(c)
    rows.append({"id": n, "theme": theme, "conclusion": concl,
                 "formal_pass": d.get("formal_pass"), "formal_pass_source": "results.json",
                 "pass": "否", "source": "HELPER_TODO✅", "spot_numbers": sp,
                 "consistent": all(c)})
    lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp, ensure_ascii=False)} consistent={all(c)}")

checks_total = 25
assert checks_pass == checks_total, f"checks {checks_pass}/{checks_total}"
out = {"task": "2613 incremental index 2604-2608, formal_pass=0", "rows": rows,
       "row_count": 5, "formal_pass_total": sum(r["formal_pass"] for r in rows),
       "todo_checked": 5, "checks_total": checks_total, "checks_pass": checks_pass,
       "formal_pass": 0}
lines += [f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0",
          "conclusion: 2604-2608 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

idx = "\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report = f"""# 2613 增量索引2604-2608：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2604-2608）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2604-2608；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做）；2606 逐年轮换见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2604-2608 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为本目录，须含 2604_results.json..2608_results.json，或源目录下 helper2604..helper2608/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2604-2608 连续；formal_pass 合计 0，正式过线 0。来源：2604-2608 各 results.json（PAT 拉取）顶层 formal_pass 均为 0，逐项取原值，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2604 500只http200=387成功率0.774断连113、有申万314、活跃成功覆盖0.8946<90%、剩余任务口径1346/算术未触及1146，2605 偶2026Q2 bandA-0.1572/bandB-0.1565同负且premise_q2_divergence=False、Q1可加差-0.1630、Q2占比0.0633，2606 重合奇7/30偶5/30、distinct奇28偶30、10只中6只max_pos_year_share=1.0仅一个正贡献年，2607 累计尝试1200有申万923、活跃成功覆盖0.9121、Wilson下限0.893<90%、缺口277，2608 5行与25/25），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注（如 2607 含退市口径不可用）。
"""
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write(report)
print("\n".join(lines))
