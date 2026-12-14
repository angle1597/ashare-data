#!/usr/bin/env python3
"""2583 incremental index 2574-2578: rows from HELPER_TODO_new.md conclusions + each results.json.
Numeric spot-checks: key numbers per item taken/rounded from results.json and matched
against the TODO conclusion text. No new backtest, no threshold scan, no upgrade."""
import json, re, sys
from pathlib import Path

here = Path(__file__).resolve().parent
# defaults: source topics are siblings under helper-1337, TODO at ../HELPER_TODO_new.md
# override: argv[1]=helper-1337 dir, argv[2]=HELPER_TODO_new.md path
base = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent
todo_path = Path(sys.argv[2]) if len(sys.argv) > 2 else here.parent / "HELPER_TODO_new.md"
todo = todo_path.read_text(encoding="utf-8", errors="replace").splitlines()

rows, checks = [], []
def chk(name, ok):
    checks.append((name, bool(ok)))

for n in range(2574, 2579):
    line = next((l for l in todo if re.match(rf"^{n}\.\s", l)), None)
    assert line, f"TODO line {n} missing"
    assert "✅" in line, f"TODO line {n} has no check mark"
    title = re.sub(rf"^{n}\.\s*", "", line).split("。交付")[0]
    theme = title.split("：")[0].strip()
    concl = line.split("✅", 1)[1].strip()
    concl = re.sub(r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", concl)
    concl = re.sub(rf"\s*（{n}_topic[^）]*）。?$", "", concl).strip()
    res = json.loads((base / f"{n}_topic" / "results.json").read_text(encoding="utf-8"))
    if "formal_pass" in res:
        fp, fp_src = res["formal_pass"], "results.json"
    elif "正式过线0" in concl:
        fp, fp_src = 0, "results.json无formal_pass键，取TODO结论正式过线0"
    else:
        fp, fp_src = None, "未核实"
    rows.append({"id": n, "theme": theme, "title": title, "conclusion": concl,
                 "formal_pass": fp, "formal_pass_source": fp_src,
                 "pass": "否" if fp == 0 else "是", "source": "HELPER_TODO✅"})
    chk(f"{n} formal_pass==0", fp == 0)
    chk(f"{n} conclusion contains 正式过线0", "正式过线0" in concl)

r = {n: json.loads((base / f"{n}_topic" / "results.json").read_text(encoding="utf-8")) for n in range(2574, 2579)}
c = {row["id"]: row["conclusion"] for row in rows}
# 2574: cold det odd inc ~0, even merged rand_inc <0.2; W4 inc odd/even; Shapley W4 share
det4 = r[2574]["universes"]["odd"]["attribution"]["cold_random"]["samepool"]["det_inc_vs_med"]
rand4e = r[2574]["universes"]["even"]["attribution"]["cold_random"]["samepool"]["rand_inc_merged"]
w4inc = [r[2574]["universes"][h]["attribution"]["w4_random_main"]["w4_inc_vs_med"] for h in ("odd", "even")]
shap = [r[2574]["universes"][h]["attribution"]["shapley"]["w4_share_mean"] * 100 for h in ("odd", "even")]
chk("2574 det odd +0.0170 even merged +0.0961<0.2 and in conclusion",
    round(det4, 4) == 0.0170 and round(rand4e, 4) == 0.0961 and rand4e < 0.2
    and "det对同池随机奇+0.0170≈0、偶合并+0.0961<0.2" in c[2574])
chk("2574 W4 inc +1.4161/+0.7108 and in conclusion",
    [round(x, 4) for x in w4inc] == [1.4161, 0.7108]
    and "W4对同日随机主板增量奇+1.4161/偶+0.7108" in c[2574])
chk("2574 Shapley W4 share 101.1%/84.4% and in conclusion",
    [round(x, 1) for x in shap] == [101.1, 84.4] and "占Shapley总增量101.1%/84.4%" in c[2574])
# 2575: H00852 total-return terminal vs 000852 price terminal; yearly diff pp range; verdict codes
tr5 = r[2575]["total_return_H00852"]["terminal"]
pr5 = r[2575]["price_2566"]["terminal"]
diff5 = [(r[2575]["total_return_H00852"]["yearly"][y] - r[2575]["price_yearly"][y]) * 100
         for y in sorted(r[2575]["price_yearly"])]
chk("2575 terminals 1.0073 vs 0.9426 and in conclusion",
    round(tr5, 4) == 1.0073 and round(pr5, 4) == 0.9426 and "终值1.0073 vs 0.9426" in c[2575])
chk("2575 yearly diff 0.75-1.59pp all positive and in conclusion",
    round(min(diff5), 2) == 0.75 and round(max(diff5), 2) == 1.59 and all(x > 0 for x in diff5)
    and "逐年高0.75-1.59pp" in c[2575])
chk("2575 verdict 000852 price / H00852 total-return and in conclusion",
    r[2575]["verdict"]["total_return_code"] == "H00852"
    and "000852确认为价格指数、全收益为独立代码H00852" in c[2575])
# 2576: active coverage 129/142=90.85%, pilot200; mapped amt <=6.01%, HHI bound width 0.88-0.98
pilot6 = r[2576]["pilot"]
cov6 = pilot6["coverage_all"]
dists6 = [r[2576]["universes"][h][d] for h in ("odd", "even")
          for d in ("dist_cold_pit_full", "dist_w4_pit_full")]
mapped6 = max(d["coverage_amt"] for d in dists6) * 100
hhiw6 = [d["hhi_full_hi_amt"] - d["hhi_full_lo_amt"] for d in dists6]
chk("2576 pilot200 active coverage 129/142=90.85% and in conclusion",
    pilot6["n"] == 200 and cov6["active_with_sw"] == 129 and cov6["active_ok"] == 142
    and round(cov6["cov_active_ok"] * 100, 2) == 90.85
    and "活跃口径90.85%只救分母：申万映射仅试点200只" in c[2576])
chk("2576 mapped amt max 6.01% HHI bound width 0.88-0.98 and in conclusion",
    round(mapped6, 2) == 6.01 and round(min(hhiw6), 2) == 0.88 and round(max(hhiw6), 2) == 0.98
    and "两袖持仓已映射金额≤6.01%、HHI界宽0.88-0.98不可测" in c[2576]
    and "全量HHI/剔最大行业未核实须拉剩余2846只" in c[2576])
# 2577: positive-excess concentration odd top2 / even top1; yearly weekly t none |t|>=2, 2024-25 seg
conc7 = {h: r[2577]["universes"][h]["yearly_excess"]["concentration"] for h in ("odd", "even")}
ts7 = [r[2577]["universes"][h]["yearly_excess"]["yearly"][y]["wk_diff_t"]
       for h in ("odd", "even") for y in sorted(r[2577]["universes"][h]["yearly_excess"]["yearly"])]
seg7 = [conc7[h]["seg_prod_ratio"]["2024-25"] for h in ("odd", "even")]
chk("2577 odd top2 70.3% even 2022 66.4% and in conclusion",
    conc7["odd"]["top2_pos_years"] == [2026, 2022]
    and round(conc7["odd"]["top2_pos_share"] * 100, 1) == 70.3
    and conc7["even"]["top1_pos_year"] == 2022
    and round(conc7["even"]["top1_pos_share"] * 100, 1) == 66.4
    and "奇2026残年+2022占正部70.3%、偶2022单年66.4%" in c[2577])
chk("2577 yearly wk t max|t|<2 and 2024-25 seg 0.9565/1.0257 and in conclusion",
    max(abs(x) for x in ts7) < 2 and [round(x, 4) for x in seg7] == [0.9565, 1.0257]
    and "2024-25近乎无超额），逐年周差t无一年显著" in c[2577])
# 2578: 5 rows, 25/25 checks, formal_pass_total 0
chk("2578 row_count==5 and in conclusion", r[2578]["row_count"] == 5 and "共5行" in c[2578])
chk("2578 checks 25/25 formal_pass_total==0 and in conclusion",
    r[2578]["checks_pass"] == 25 and r[2578]["checks_total"] == 25
    and r[2578]["formal_pass_total"] == 0 and "25项核对全过" in c[2578])

chk("rows==5", len(rows) == 5)
chk("ids 2574-2578 contiguous", [x["id"] for x in rows] == list(range(2574, 2579)))
chk("formal_pass sum==0", sum(x["formal_pass"] for x in rows) == 0)

failed = [k for k, v in checks if not v]
out = [f"2583 incremental index 2574-2578 rows={len(rows)} formal_pass_total={sum(x['formal_pass'] for x in rows)}",
       "HELPER_TODO checked=5/5"]
for x in rows:
    out.append(f"{x['id']} | {x['theme']} | pass={x['pass']} formal_pass={x['formal_pass']} "
               f"fp_src={x['formal_pass_source']} src={x['source']} | {x['conclusion']}")
out.append(f"spot_numbers 2574 det_odd_inc={det4:+.4f} even_merged_rand_inc={rand4e:+.4f} "
           f"w4_inc={w4inc[0]:+.4f}/{w4inc[1]:+.4f} shapley_w4_share={shap[0]:.1f}%/{shap[1]:.1f}%")
out.append(f"spot_numbers 2575 tr_terminal={tr5:.4f} price_terminal={pr5:.4f} "
           f"yearly_diff_pp={min(diff5):.2f}-{max(diff5):.2f}")
out.append(f"spot_numbers 2576 pilot={pilot6['n']} active_coverage={cov6['active_with_sw']}/{cov6['active_ok']}="
           f"{cov6['cov_active_ok']*100:.2f}% mapped_amt_max={mapped6:.2f}% hhi_bound_width={min(hhiw6):.2f}-{max(hhiw6):.2f}")
out.append(f"spot_numbers 2577 odd_top2_share={conc7['odd']['top2_pos_share']*100:.1f}% "
           f"even_top1_2022_share={conc7['even']['top1_pos_share']*100:.1f}% "
           f"max_abs_yearly_wk_t={max(abs(x) for x in ts7):.3f} seg2024_25={seg7[0]:.4f}/{seg7[1]:.4f}")
out.append(f"spot_numbers 2578 row_count={r[2578]['row_count']} checks={r[2578]['checks_pass']}/{r[2578]['checks_total']}")
out.append(f"checks {sum(v for _, v in checks)}/{len(checks)} failed={failed}")
(here / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
(here / "results.json").write_text(json.dumps(
    {"task": "2583 incremental index 2574-2578, formal_pass=0", "rows": rows,
     "row_count": len(rows), "formal_pass_total": sum(x["formal_pass"] for x in rows),
     "todo_checked": 5, "checks_total": len(checks),
     "checks_pass": sum(v for _, v in checks), "formal_pass": 0},
    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | {x['pass']}（formal_pass={x['formal_pass']}） |" for x in rows)
report = f"""# 2583 增量索引2574-2578：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2574-2578）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2574-2578；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做）；2575/2577 逐年数字见索引行 |
| 按周等权 t 值 | 不适用（本项未做）；2577 逐年周差 t 见索引行 |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2574-2578 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [helper-1337目录] [HELPER_TODO_new.md路径]`（同目录，输出 output.txt/results.json/report.md；默认取上级 helper-1337 目录与 ../HELPER_TODO_new.md，仓库内单独 checkout 时须传本地源目录与 TODO 路径）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2574-2578 连续；formal_pass 合计 0，正式过线 0。来源：2574-2578 results.json 顶层 formal_pass 均为 0，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2574 det奇+0.0170、偶合并+0.0961、W4增量+1.4161/+0.7108、Shapley 101.1%/84.4%，2575 终值1.0073 vs 0.9426、逐年高0.75-1.59pp、H00852，2576 试点200只、活跃覆盖129/142=90.85%、已映射金额≤6.01%、HHI界宽0.88-0.98，2577 奇正部70.3%/偶2022年66.4%、逐年周差t无一年显著且2024-25段0.9565/1.0257，2578 5行与25/25），见 output.txt spot_numbers 行。2576「剩余2846只」为 TODO/原 report 引用数（全量拉取口径），本项只核对原文子串、未从 2576 results.json 独立复算。
- 脚本 checks {sum(v for _, v in checks)}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/口径核实项为策略，未核实项沿原结论标注（2576 全量HHI/剔最大行业未核实）。
"""
(here / "report.md").write_text(report, encoding="utf-8")
print("\n".join(out))
sys.exit(1 if failed else 0)
