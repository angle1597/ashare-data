#!/usr/bin/env python3
"""2573 incremental index 2564-2568: rows from HELPER_TODO_verify.md CY/CZ conclusions + each results.json.
Numeric spot-checks: 1-2 key numbers per item recomputed/rounded from results.json and matched
against the TODO conclusion text. No new backtest, no threshold scan, no upgrade."""
import json, re, sys
from pathlib import Path

here = Path(__file__).resolve().parent
# default: parent helper-1327 dir; override via argv[1] (dir containing HELPER_TODO_verify.md + 2564_topic..2568_topic)
base = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent
todo = (base / "HELPER_TODO_verify.md").read_text(encoding="utf-8", errors="replace").splitlines()

rows, checks = [], []
def chk(name, ok):
    checks.append((name, bool(ok)))

for n in range(2564, 2569):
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
                 "pass": "否" if fp == 0 else "是", "source": "HELPER_TODO_verify✅"})
    chk(f"{n} formal_pass==0", fp == 0)
    chk(f"{n} conclusion contains 正式过线0", "正式过线0" in concl)

r = {n: json.loads((base / f"{n}_topic" / "results.json").read_text(encoding="utf-8")) for n in range(2564, 2569)}
c = {row["id"]: row["conclusion"] for row in rows}
# 2564: EW uplift, merge gross/tax uplift @0.5%, gross adj weekly diff t
eqw_up = [r[2564]["universes"][h]["eqw"]["uplift_ratio"] for h in ("odd", "even")]
merge_up, tax_up, t_adj = [], [], []
for h in ("odd", "even"):
    u = r[2564]["universes"][h]["sleeves"]
    bm = u["baseline"]["by_cost"]["0.005"]["merge_med"]
    merge_up.append(u["gross"]["by_cost"]["0.005"]["merge_med"] / bm)
    tax_up.append(u["tax20"]["by_cost"]["0.005"]["merge_med"] / bm)
    t_adj.append(u["gross"]["by_cost"]["0.005"]["wk_t_diff_vs_eqw_adj"])
chk("2564 eqw uplift 1.0786/1.0807 and in conclusion",
    [round(x, 4) for x in eqw_up] == [1.0786, 1.0807] and "×1.0786/×1.0807" in c[2564])
chk("2564 merge gross uplift 1.0131/1.0186 tax 1.0104/1.0149 and in conclusion",
    [round(x, 4) for x in merge_up] == [1.0131, 1.0186]
    and [round(x, 4) for x in tax_up] == [1.0104, 1.0149]
    and "×1.0131/×1.0186" in c[2564] and "×1.0104/×1.0149" in c[2564])
chk("2564 gross adj wk diff t 0.689/0.556 and in conclusion",
    [round(x, 3) for x in t_adj] == [0.689, 0.556] and "奇0.689/偶0.556" in c[2564])
# 2565: 159/200 success, SW coverage 81.13%, remaining 2846 ~100.6min, VARYDATE share 57.04%
f5, cov5, ex5, sw5 = r[2565]["fetch"], r[2565]["coverage"], r[2565]["extrapolate"], r[2565]["sw_rows"]
chk("2565 http200 159/200 failed41 success79.5% and in conclusion",
    f5["http200"] == 159 and f5["attempted"] == 200 and f5["failed"] == 41
    and round(f5["success_rate"] * 100, 1) == 79.5 and "成功159只（79.5%" in c[2565] and "41只" in c[2565])
chk("2565 with_sw rate 81.13% and in conclusion",
    cov5["with_sw"] == 129 and round(cov5["with_sw_rate_of_ok"] * 100, 2) == 81.13 and "81.13%" in c[2565])
chk("2565 remaining2846 100.6min varydate57.04% and in conclusion",
    r[2565]["frame"]["remaining"] == 2846 and ex5["remaining_2846_min"] == 100.6
    and round(sw5["share_2021_07_30"] * 100, 2) == 57.04
    and "2846只串行约100.6分钟" in c[2565] and "57.04%" in c[2565])
# 2566: 1522 rows 2020-09-01..2026-12-11, terminal 0.9426/mdd -0.4671, proxy 1.8803/1.9216
i6, cmp6 = r[2566]["index"], r[2566]["comparisons"]
chk("2566 rows1522 span and in conclusion",
    i6["rows"] == 1522 and i6["first"] == "2020-09-01" and i6["last"] == "2026-12-11"
    and "1522行2020-09-01..2026-12-11" in c[2566])
chk("2566 terminal0.9426 mdd-0.4671 proxy1.8803/1.9216 and in conclusion",
    round(i6["nav_terminal"], 4) == 0.9426 and round(i6["mdd"], 4) == -0.4671
    and round(cmp6["odd_proxy"]["bench_terminal"], 4) == 1.8803
    and round(cmp6["even_proxy"]["bench_terminal"], 4) == 1.9216
    and "终值0.9426/回撤-0.4671" in c[2566] and "1.8803/1.9216" in c[2566])
# 2567: real entries 1, no structured csv / missing structured fields
a7 = r[2567]["A_daily_pick_log"]
chk("2567 real_0932_entries==1 and in conclusion",
    r[2567]["anchor_2543"]["real_0932_entries"] == 1 and "仅1只" in c[2567])
chk("2567 no structured csv, missing fields>0, free-text/no-cron in conclusion",
    a7["has_structured_csv"] is False and len(a7["missing_structured_fields"]) > 0
    and "自由文本" in c[2567] and "只方案未改cron" in c[2567])
# 2568: 5 rows, 24/24 checks, formal_pass_total 0
chk("2568 row_count==5 and in conclusion", r[2568]["row_count"] == 5 and "共5行" in c[2568])
chk("2568 checks 24/24 formal_pass_total==0 and in conclusion",
    r[2568]["checks_pass"] == 24 and r[2568]["checks_total"] == 24
    and r[2568]["formal_pass_total"] == 0 and "24项数字核对全过" in c[2568])

chk("rows==5", len(rows) == 5)
chk("ids 2564-2568 contiguous", [x["id"] for x in rows] == list(range(2564, 2569)))
chk("formal_pass sum==0", sum(x["formal_pass"] for x in rows) == 0)

failed = [k for k, v in checks if not v]
out = [f"2573 incremental index 2564-2568 rows={len(rows)} formal_pass_total={sum(x['formal_pass'] for x in rows)}",
       "HELPER_TODO_verify checked=5/5"]
for x in rows:
    out.append(f"{x['id']} | {x['theme']} | pass={x['pass']} formal_pass={x['formal_pass']} "
               f"fp_src={x['formal_pass_source']} src={x['source']} | {x['conclusion']}")
out.append(f"spot_numbers 2564 eqw_uplift={eqw_up[0]:.4f}/{eqw_up[1]:.4f} merge_gross_uplift={merge_up[0]:.4f}/{merge_up[1]:.4f} "
           f"tax_uplift={tax_up[0]:.4f}/{tax_up[1]:.4f} t_adj={t_adj[0]:.3f}/{t_adj[1]:.3f}")
out.append(f"spot_numbers 2565 http200={f5['http200']}/{f5['attempted']} failed={f5['failed']} success_pct={f5['success_rate']*100:.1f} "
           f"with_sw={cov5['with_sw']} rate_pct={cov5['with_sw_rate_of_ok']*100:.2f} remaining={r[2565]['frame']['remaining']} "
           f"remaining_min={ex5['remaining_2846_min']} varydate_share_pct={sw5['share_2021_07_30']*100:.2f}")
out.append(f"spot_numbers 2566 rows={i6['rows']} span={i6['first']}..{i6['last']} terminal={i6['nav_terminal']:.4f} mdd={i6['mdd']:.4f} "
           f"proxy={cmp6['odd_proxy']['bench_terminal']:.4f}/{cmp6['even_proxy']['bench_terminal']:.4f}")
out.append(f"spot_numbers 2567 real_entries={r[2567]['anchor_2543']['real_0932_entries']} has_structured_csv={a7['has_structured_csv']} "
           f"missing_structured_fields={len(a7['missing_structured_fields'])}")
out.append(f"spot_numbers 2568 row_count={r[2568]['row_count']} checks={r[2568]['checks_pass']}/{r[2568]['checks_total']}")
out.append(f"checks {sum(v for _, v in checks)}/{len(checks)} failed={failed}")
(here / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
(here / "results.json").write_text(json.dumps(
    {"task": "2573 incremental index 2564-2568, formal_pass=0", "rows": rows,
     "row_count": len(rows), "formal_pass_total": sum(x["formal_pass"] for x in rows),
     "todo_verify_checked": 5, "checks_total": len(checks),
     "checks_pass": sum(v for _, v in checks), "formal_pass": 0},
    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | {x['pass']}（formal_pass={x['formal_pass']}） |" for x in rows)
report = f"""# 2573 增量索引2564-2568：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2564-2568）；HELPER_TODO_verify.md CY/CZ 节带✅ 5/5 |
| 区间 | 索引覆盖编号 2564-2568；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见 2564 行 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做）；2566 指数回撤见索引行 |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做） |
| 按周等权 t 值 | 不适用（本项未做）；2564 周差 t 见索引行 |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2564-2568 共5项逐项 formal_pass=0、正式过线0，无一过线候选；本索引只汇总不升级。 |

可复跑命令：`python3 run.py [helper-1327目录]`（同目录，输出 output.txt/results.json/report.md；仓库内单独 checkout 时须传本地 helper-1327 目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO_verify✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2564-2568 连续；formal_pass 合计 0，正式过线 0。来源：2564/2565/2566/2568 results.json 顶层 formal_pass=0；2567 无 formal_pass 键，取 TODO 结论正式过线0，均标注不猜。
- 每项 1-2 个关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2564 等权×1.0786/×1.0807、合并×1.0131/×1.0186 与 t 0.689/0.556，2565 成功159/200、申万覆盖81.13%、剩余2846只约100.6分钟、VARYDATE 57.04%，2566 1522行、终值0.9426/回撤-0.4671、代理1.8803/1.9216，2567 真实入场1只且无结构化 CSV，2568 5行与24/24），见 output.txt spot_numbers 行。
- 脚本 checks {sum(v for _, v in checks)}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/盘点/试点项为策略，未核实项沿原结论标注。
"""
(here / "report.md").write_text(report, encoding="utf-8")
print("\n".join(out))
sys.exit(1 if failed else 0)
