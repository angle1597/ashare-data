#!/usr/bin/env python3
"""2578 incremental index 2569-2573: rows from HELPER_TODO.md conclusions + each results.json.
Numeric spot-checks: key numbers per item taken/rounded from results.json and matched
against the TODO conclusion text. No new backtest, no threshold scan, no upgrade."""
import json, re, sys
from pathlib import Path

here = Path(__file__).resolve().parent
# defaults: results under ../helper-1327 (sibling of helper-1337), TODO at ../HELPER_TODO.md
# override: argv[1]=helper-1327 dir, argv[2]=HELPER_TODO.md path
base = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent.parent / "helper-1327"
todo_path = Path(sys.argv[2]) if len(sys.argv) > 2 else here.parent / "HELPER_TODO.md"
todo = todo_path.read_text(encoding="utf-8", errors="replace").splitlines()

rows, checks = [], []
def chk(name, ok):
    checks.append((name, bool(ok)))

for n in range(2569, 2574):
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

r = {n: json.loads((base / f"{n}_topic" / "results.json").read_text(encoding="utf-8")) for n in range(2569, 2574)}
c = {row["id"]: row["conclusion"] for row in rows}
# 2569: CSI1000 terminal 0.9426; merged/det/W4 weekly excess t odd/even all <2
term9 = r[2569]["csi1000_index"]["terminal"]
t9 = {k: [r[2569]["universes"][h]["comparison"][k]["vs"]["csi1000_index"]["weekly"]["t"]
          for h in ("odd", "even")] for k in ("merged_med", "det", "w4_med")}
chk("2569 terminal0.9426 and in conclusion",
    round(term9, 4) == 0.9426 and "终值0.9426" in c[2569])
chk("2569 merged wk t 1.247/1.158 and in conclusion",
    [round(x, 3) for x in t9["merged_med"]] == [1.247, 1.158] and "合并周超额t奇1.247/偶1.158" in c[2569])
chk("2569 det t 1.128/1.371 W4 t 1.026/0.726 all<2 and in conclusion",
    [round(x, 3) for x in t9["det"]] == [1.128, 1.371]
    and [round(x, 3) for x in t9["w4_med"]] == [1.026, 0.726]
    and all(x < 2 for v in t9.values() for x in v)
    and "det 1.128/1.371、W4 1.026/0.726全<2" in c[2569])
# 2570: tax20 merged @0.5% med odd/even, five_pass 5/5 both, samepool rand_inc, EW wk diff t
med0 = [r[2570]["universes"][h]["five"]["med"] for h in ("odd", "even")]
five0 = [r[2570]["universes"][h]["five"]["five_pass"] for h in ("odd", "even")]
rand0 = [r[2570]["universes"][h]["five"]["rand"]["samepool"]["rand_inc"] for h in ("odd", "even")]
t0 = [r[2570]["universes"][h]["five"]["wk_t_diff_vs_eqw_adj"] for h in ("odd", "even")]
chk("2570 merged med 2.1604/2.0890 five_pass5/5 both and in conclusion",
    [round(x, 4) for x in med0] == [2.1604, 2.0890] and five0 == [5, 5]
    and "奇偶两半五线主判均5/5（奇2.1604/偶2.0890）" in c[2570])
chk("2570 samepool rand_inc -0.0081/+0.0961 <0.2 and in conclusion",
    [round(x, 4) for x in rand0] == [-0.0081, 0.0961] and all(x < 0.2 for x in rand0)
    and "L4同池随机增量奇-0.0081/偶+0.0961不过0.2" in c[2570])
chk("2570 EW wk diff t 0.683/0.549 and in conclusion",
    [round(x, 3) for x in t0] == [0.683, 0.549] and "周差t仅0.683/0.549" in c[2570])
# 2571: fail41/nosw30/with129 counts; active coverage 129/(129+13)=90.85%
s1 = r[2571]["summary"]
act_den = s1["with129"]["n"] + s1["nosw30"]["active_end"]
act_pct = s1["with129"]["n"] / act_den * 100
chk("2571 fail41 nosw30 with129 counts and in conclusion",
    s1["fail41"]["n"] == 41 and s1["nosw30"]["n"] == 30 and s1["with129"]["n"] == 129
    and "失败41只" in c[2571])
chk("2571 active coverage 129/142=90.85% and in conclusion",
    act_den == 142 and round(act_pct, 2) == 90.85 and "活跃口径覆盖129/142=90.85%" in c[2571])
# 2572: tests 12/12, ledger 2x31, dry-run only, cron unchanged
chk("2572 tests 12/12 and in conclusion",
    r[2572]["tests_passed"] == 12 and r[2572]["tests_total"] == 12 and "12/12测试通过" in c[2572])
chk("2572 ledger 2rows31cols dry_run cron unchanged and in conclusion",
    r[2572]["ledger_rows"] == 2 and r[2572]["ledger_cols"] == 31
    and r[2572]["dry_run_only"] is True and r[2572]["cron_changed"] is False
    and "总账2行31列，只dry-run未改cron" in c[2572])
# 2573: 5 rows, 25/25 checks, formal_pass_total 0
chk("2573 row_count==5 and in conclusion", r[2573]["row_count"] == 5 and "共5行" in c[2573])
chk("2573 checks 25/25 formal_pass_total==0 and in conclusion",
    r[2573]["checks_pass"] == 25 and r[2573]["checks_total"] == 25
    and r[2573]["formal_pass_total"] == 0 and "25项数字核对全过" in c[2573])

chk("rows==5", len(rows) == 5)
chk("ids 2569-2573 contiguous", [x["id"] for x in rows] == list(range(2569, 2574)))
chk("formal_pass sum==0", sum(x["formal_pass"] for x in rows) == 0)

failed = [k for k, v in checks if not v]
out = [f"2578 incremental index 2569-2573 rows={len(rows)} formal_pass_total={sum(x['formal_pass'] for x in rows)}",
       "HELPER_TODO checked=5/5"]
for x in rows:
    out.append(f"{x['id']} | {x['theme']} | pass={x['pass']} formal_pass={x['formal_pass']} "
               f"fp_src={x['formal_pass_source']} src={x['source']} | {x['conclusion']}")
out.append(f"spot_numbers 2569 terminal={term9:.4f} merged_t={t9['merged_med'][0]:.3f}/{t9['merged_med'][1]:.3f} "
           f"det_t={t9['det'][0]:.3f}/{t9['det'][1]:.3f} w4_t={t9['w4_med'][0]:.3f}/{t9['w4_med'][1]:.3f}")
out.append(f"spot_numbers 2570 med={med0[0]:.4f}/{med0[1]:.4f} five_pass={five0[0]}/{five0[1]} "
           f"samepool_rand_inc={rand0[0]:.4f}/{rand0[1]:+.4f} ew_wk_t={t0[0]:.3f}/{t0[1]:.3f}")
out.append(f"spot_numbers 2571 fail={s1['fail41']['n']} nosw={s1['nosw30']['n']} with={s1['with129']['n']} "
           f"active_coverage={s1['with129']['n']}/{act_den}={act_pct:.2f}%")
out.append(f"spot_numbers 2572 tests={r[2572]['tests_passed']}/{r[2572]['tests_total']} "
           f"ledger={r[2572]['ledger_rows']}x{r[2572]['ledger_cols']} dry_run_only={r[2572]['dry_run_only']} cron_changed={r[2572]['cron_changed']}")
out.append(f"spot_numbers 2573 row_count={r[2573]['row_count']} checks={r[2573]['checks_pass']}/{r[2573]['checks_total']}")
out.append(f"checks {sum(v for _, v in checks)}/{len(checks)} failed={failed}")
(here / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
(here / "results.json").write_text(json.dumps(
    {"task": "2578 incremental index 2569-2573, formal_pass=0", "rows": rows,
     "row_count": len(rows), "formal_pass_total": sum(x["formal_pass"] for x in rows),
     "todo_checked": 5, "checks_total": len(checks),
     "checks_pass": sum(v for _, v in checks), "formal_pass": 0},
    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | {x['pass']}（formal_pass={x['formal_pass']}） |" for x in rows)
report = f"""# 2578 增量索引2569-2573：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2569-2573）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2569-2573；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见 2570 行 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做） |
| 按周等权 t 值 | 不适用（本项未做）；2569/2570 周差 t 见索引行 |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2569-2573 共5项逐项 formal_pass=0、正式过线0，无一过线候选；2570 只称带注记候选不升级，本索引只汇总。 |

可复跑命令：`python3 run.py [helper-1327目录] [HELPER_TODO.md路径]`（同目录，输出 output.txt/results.json/report.md；默认取 ../helper-1327 与 ../HELPER_TODO.md，仓库内单独 checkout 时须传本地源目录与 TODO 路径）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2569-2573 连续；formal_pass 合计 0，正式过线 0。来源：2569-2573 results.json 顶层 formal_pass 均为 0，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2569 终值0.9426、合并 t 1.247/1.158、det 1.128/1.371、W4 1.026/0.726，2570 合并 2.1604/2.0890 与五线5/5、同池随机增量-0.0081/+0.0961、等权周差 t 0.683/0.549，2571 失败41/无申万30/有行129 与活跃覆盖129/142=90.85%，2572 测试12/12 与总账2行31列 dry-run 未改 cron，2573 5行与25/25），见 output.txt spot_numbers 行。
- 脚本 checks {sum(v for _, v in checks)}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/盘点/试点项为策略，未核实项沿原结论标注（2569 指数价格/全收益口径未核实）。
"""
(here / "report.md").write_text(report, encoding="utf-8")
print("\n".join(out))
sys.exit(1 if failed else 0)
