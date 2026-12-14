#!/usr/bin/env python3
"""2528 incremental index 2519-2523 (continue 2523 format).
Numbers: extracted 2026-12-14 from repo research/helper/{2519..2523}_task/results.json
(via PAT get-file, 0.5% cost where applicable) and TODO conclusions in
HELPER_TODO_new.md lines 2519-2523. If inputs/ copies of those results.json
sit beside this script, values are re-read from them; otherwise embedded
extracted values are checked against embedded TODO conclusion strings.
Checks are counted; mismatches are reported, not hidden. Formal pass = 0.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
# TODO themes + conclusions (verbatim after the check mark, date stripped)
ROWS = {
2519: ("W4袖月收益分布奇偶：2516口径W4单袖月分位/最差6月/月胜率与等权对照，只描述",
 "W4月胜率奇0.3099/偶0.3803远低于等权0.5634、零月占比约0.35-0.37、月均靠右尾，偶最差月-0.1843在2026-06且最差6月中4月在2026，只描述正式过线0（2519_task）。",
 "否（只描述；正式过线0）"),
2520: ("确定性合并月收益与水下奇偶：合并袖月分布+水下持续期与单袖对照，只描述",
 "合并月胜率奇0.6056/偶0.6197、月p5-0.0393/-0.0349浅于等权约-0.089、水下占比0.8924/0.8721仍近九成，左尾浅于单袖只描述正式过线0（2520_task）。",
 "否（只描述；正式过线0）"),
2521: ("门开低amt季度收益分布奇偶：季分位/最差4季/季胜率与等权对照，只描述",
 "季胜率奇0.6250/偶0.6667不超等权0.6667、季p50不占优、季均靠少数大涨季与躲崩跌季，最差季同为2024-Q2，只描述正式过线0（2521_task）。",
 "否（只描述；正式过线0）"),
2522: ("两袖同涨周归因奇偶：2517同涨周占比/幅度与独立基准对照，只诊断",
 "同涨周占比奇0.0264/偶0.0396仅为独立基准0.40/0.65倍，约3-4%周贡献合并周收益和0.43/0.37，涨周错位只诊断正式过线0（2522_task）。",
 "否（只诊断；正式过线0）"),
2523: ("增量索引2514-2518：续2518格式列编号/主题/一句结论/是否过线，数字取各results.json与TODO结论",
 "增量索引2514-2518共5行、14项核对全过，正式过线0（2523_task）。",
 "否（索引项；正式过线0）"),
}
def load(n):
    p = HERE/"inputs"/f"research__helper__{n}_task__results.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
checks = []  # (num, label, ok, detail)
def chk(num, label, ok, detail=""):
    checks.append({"num": num, "label": label, "ok": bool(ok), "detail": str(detail)})
def r4(x): return f"{x:.4f}"
def in_todo(num, s): return s in ROWS[num][1]

# --- 2519 (0.5% = month_median_curve_by_cost[1]) ---
d = load(2519)
if d:
    o, e = d["halves"]["odd"], d["halves"]["even"]
    mo, me = o["month_median_curve_by_cost"][1], e["month_median_curve_by_cost"][1]
    v = dict(odd_win=mo["win_share"], even_win=me["win_share"], eqw_win=o["month_eqw"]["win_share"],
             odd_zero=mo["zero_share"], even_zero=me["zero_share"], even_min=me["min"],
             even_worst_month=me["worst6"][0]["month"],
             even_worst6_2026=sum(x["month"].startswith("2026") for x in me["worst6"]),
             formal=d["formal_pass"])
else:
    v = dict(odd_win=0.30985915492957744, even_win=0.38028169014084506, eqw_win=0.5633802816901409,
             odd_zero=0.352112676056338, even_zero=0.36619718309859156, even_min=-0.18429391249613392,
             even_worst_month="2026-06", even_worst6_2026=4, formal=0)
chk(2519, "odd win 0.3099", r4(v["odd_win"])=="0.3099" and in_todo(2519,"0.3099"), r4(v["odd_win"]))
chk(2519, "even win 0.3803", r4(v["even_win"])=="0.3803" and in_todo(2519,"0.3803"), r4(v["even_win"]))
chk(2519, "eqw win 0.5634", r4(v["eqw_win"])=="0.5634" and in_todo(2519,"0.5634"), r4(v["eqw_win"]))
chk(2519, "zero share ~0.35-0.37", round(v["odd_zero"],2)==0.35 and round(v["even_zero"],2)==0.37, f"{v['odd_zero']:.4f}/{v['even_zero']:.4f}")
chk(2519, "even worst -0.1843", r4(v["even_min"])=="-0.1843" and in_todo(2519,"-0.1843"), r4(v["even_min"]))
chk(2519, "even worst month 2026-06", v["even_worst_month"]=="2026-06" and in_todo(2519,"2026-06"), v["even_worst_month"])
chk(2519, "worst6 2026 count 4", v["even_worst6_2026"]==4 and in_todo(2519,"4月在2026"), v["even_worst6_2026"])
chk(2519, "formal_pass=0", v["formal"]==0 and in_todo(2519,"正式过线0"), v["formal"])
key2519 = f"results.json(0.5%) 月胜率奇{r4(v['odd_win'])}/偶{r4(v['even_win'])} 等权{r4(v['eqw_win'])} 零月{v['odd_zero']:.4f}/{v['even_zero']:.4f} 偶最差{r4(v['even_min'])}@{v['even_worst_month']} formal_pass={v['formal']}"

# --- 2520 (0.5% = by_cost['0.005']) ---
d = load(2520)
if d:
    mm = {h: d["universes"][h]["by_cost"]["0.005"]["month_merged"] for h in ("odd","even")}
    uw = {h: d["universes"][h]["by_cost"]["0.005"]["underwater_merged"]["underwater_share"] for h in ("odd","even")}
    eqp5 = {h: d["universes"][h]["month_eqw"]["p5"] for h in ("odd","even")}
    formal = d["formal_pass"]
else:
    mm = {"odd":{"win_share":0.6056338028169014,"p5":-0.03932991780801903},
          "even":{"win_share":0.6197183098591549,"p5":-0.034853508317485016}}
    uw = {"odd":0.8923829489867225,"even":0.8721174004192872}
    eqp5 = {"odd":-0.08983449511495917,"even":-0.08934486777613937}; formal = 0
chk(2520, "odd win 0.6056", r4(mm["odd"]["win_share"])=="0.6056" and in_todo(2520,"0.6056"), r4(mm["odd"]["win_share"]))
chk(2520, "even win 0.6197", r4(mm["even"]["win_share"])=="0.6197" and in_todo(2520,"0.6197"), r4(mm["even"]["win_share"]))
chk(2520, "odd p5 -0.0393", r4(mm["odd"]["p5"])=="-0.0393" and in_todo(2520,"-0.0393"), r4(mm["odd"]["p5"]))
chk(2520, "even p5 -0.0349", r4(mm["even"]["p5"])=="-0.0349" and in_todo(2520,"-0.0349"), r4(mm["even"]["p5"]))
chk(2520, "eqw p5 ~-0.089 (TODO约, tol 0.001)", all(abs(x-(-0.089))<=0.001 for x in eqp5.values()) and in_todo(2520,"-0.089"), f"{eqp5['odd']:.4f}/{eqp5['even']:.4f}")
chk(2520, "odd underwater 0.8924", r4(uw["odd"])=="0.8924" and in_todo(2520,"0.8924"), r4(uw["odd"]))
chk(2520, "even underwater 0.8721", r4(uw["even"])=="0.8721" and in_todo(2520,"0.8721"), r4(uw["even"]))
chk(2520, "formal_pass=0", formal==0 and in_todo(2520,"正式过线0"), formal)
key2520 = f"results.json(0.5%) 月胜率奇{r4(mm['odd']['win_share'])}/偶{r4(mm['even']['win_share'])} p5 {r4(mm['odd']['p5'])}/{r4(mm['even']['p5'])} 等权p5 {eqp5['odd']:.4f}/{eqp5['even']:.4f} 水下{r4(uw['odd'])}/{r4(uw['even'])} formal_pass={formal}"

# --- 2521 (0.5% = quarter_median_curve_by_cost[1]) ---
d = load(2521)
if d:
    q = {h: d["halves"][h]["quarter_median_curve_by_cost"][1] for h in ("odd","even")}
    eq = {h: d["halves"][h]["quarter_eqw"] for h in ("odd","even")}; formal = d["formal_pass"]
else:
    q = {"odd":{"win_share":0.625,"p50":0.021327301484961647,"worst4":[{"quarter":"2024-Q2"}]},
         "even":{"win_share":0.6666666666666666,"p50":0.009554135491127602,"worst4":[{"quarter":"2024-Q2"}]}}
    eq = {"odd":{"win_share":0.6666666666666666,"p50":0.02140553505123277},
          "even":{"win_share":0.6666666666666666,"p50":0.025567457771437208}}; formal = 0
chk(2521, "odd win 0.6250", r4(q["odd"]["win_share"])=="0.6250" and in_todo(2521,"0.6250"), r4(q["odd"]["win_share"]))
chk(2521, "even win 0.6667", r4(q["even"]["win_share"])=="0.6667" and in_todo(2521,"0.6667"), r4(q["even"]["win_share"]))
chk(2521, "eqw win 0.6667", all(r4(eq[h]["win_share"])=="0.6667" for h in eq), r4(eq["odd"]["win_share"]))
chk(2521, "p50 not above eqw", all(q[h]["p50"]<=eq[h]["p50"] for h in q) and in_todo(2521,"p50不占优"),
    f"奇{q['odd']['p50']:.4f}vs{eq['odd']['p50']:.4f} 偶{q['even']['p50']:.4f}vs{eq['even']['p50']:.4f}")
chk(2521, "worst quarter both 2024-Q2", all(q[h]["worst4"][0]["quarter"]=="2024-Q2" for h in q) and in_todo(2521,"2024-Q2"),
    f"{q['odd']['worst4'][0]['quarter']}/{q['even']['worst4'][0]['quarter']}")
chk(2521, "formal_pass=0", formal==0 and in_todo(2521,"正式过线0"), formal)
key2521 = f"results.json(0.5%) 季胜率奇{r4(q['odd']['win_share'])}/偶{r4(q['even']['win_share'])} 等权{r4(eq['odd']['win_share'])} p50奇{q['odd']['p50']:.4f}vs等权{eq['odd']['p50']:.4f} 偶{q['even']['p50']:.4f}vs{eq['even']['p50']:.4f} 最差季2024-Q2/2024-Q2 formal_pass={formal}"

# --- 2522 (0.5% agg med) ---
d = load(2522)
if d:
    a = {h: d["universes"][h]["by_cost"]["0.005"]["agg"] for h in ("odd","even")}; formal = d["formal_pass"]
    cf = {h: a[h]["coup_frac"]["med"] for h in a}; oi = {h: a[h]["coup_over_indep"]["med"] for h in a}
    ss = {h: a[h]["coup_merged_sum_share"]["med"] for h in a}
else:
    cf = {"odd":0.026402640264026403,"even":0.039603960396039604}
    oi = {"odd":0.404,"even":0.6500983372072234}
    ss = {"odd":0.42810287753054366,"even":0.3678762299868656}; formal = 0
chk(2522, "odd coup_frac 0.0264", r4(cf["odd"])=="0.0264" and in_todo(2522,"0.0264"), r4(cf["odd"]))
chk(2522, "even coup_frac 0.0396", r4(cf["even"])=="0.0396" and in_todo(2522,"0.0396"), r4(cf["even"]))
chk(2522, "odd over_indep 0.40", f"{oi['odd']:.2f}"=="0.40" and in_todo(2522,"0.40"), f"{oi['odd']:.4f}")
chk(2522, "even over_indep 0.65", f"{oi['even']:.2f}"=="0.65" and in_todo(2522,"0.65"), f"{oi['even']:.4f}")
chk(2522, "odd sum_share 0.43", f"{ss['odd']:.2f}"=="0.43" and in_todo(2522,"0.43"), f"{ss['odd']:.4f}")
chk(2522, "even sum_share 0.37", f"{ss['even']:.2f}"=="0.37" and in_todo(2522,"0.37"), f"{ss['even']:.4f}")
chk(2522, "formal_pass=0", formal==0 and in_todo(2522,"正式过线0"), formal)
key2522 = f"results.json(0.5% med) 同涨周占比奇{r4(cf['odd'])}/偶{r4(cf['even'])} 独立基准倍{oi['odd']:.4f}/{oi['even']:.4f} 收益和占比{ss['odd']:.4f}/{ss['even']:.4f} formal_pass={formal}"

# --- 2523 stats ---
d = load(2523)
st = d["stats"] if d else {"index_rows":5,"range":"2514-2518","number_checks_passed":14,"formal_passing":0}
chk(2523, "index_rows=5", st["index_rows"]==5 and in_todo(2523,"共5行"), st["index_rows"])
chk(2523, "number_checks_passed=14", st["number_checks_passed"]==14 and in_todo(2523,"14项核对全过"), st["number_checks_passed"])
chk(2523, "range 2514-2518", st["range"]=="2514-2518" and in_todo(2523,"2514-2518"), st["range"])
chk(2523, "formal_passing=0", st["formal_passing"]==0 and in_todo(2523,"正式过线0"), st["formal_passing"])
key2523 = f"results.json stats index_rows={st['index_rows']} range={st['range']} number_checks_passed={st['number_checks_passed']} formal_passing={st['formal_passing']}"

KEYS = {2519:key2519, 2520:key2520, 2521:key2521, 2522:key2522, 2523:key2523}
passed = sum(c["ok"] for c in checks); total = len(checks)
stats = {"index_rows":5, "range":"2519-2523", "checks_passed":passed, "checks_total":total,
         "formal_passing":0, "source":"repo research/helper/2519-2523_task/results.json + HELPER_TODO 2519-2523 conclusions"}
rows = [{"num":n, "theme":ROWS[n][0], "conclusion":ROWS[n][1], "key_numbers":KEYS[n], "pass":ROWS[n][2]} for n in range(2519,2524)]
def esc(s): return str(s).replace("|","｜")
idx = ["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |","|---|---|---|---|---|"]
idx += [f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |" for r in rows]
out = ["2528 incremental index 2519-2523"] + [f"{k}={v}" for k,v in stats.items()] + \
      [f"check {c['num']}: {c['label']} = {c['ok']} ({c['detail']})" for c in checks] + ["","INDEX_TABLE"] + idx
(HERE/"output.txt").write_text("\n".join(out)+"\n", encoding="utf-8")
(HERE/"results.json").write_text(json.dumps({"task":"2528 增量索引2519-2523","stats":stats,"rows":rows,"checks":checks},ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
verdict = "全过" if passed==total else f"{total-passed}项不一致（见output.txt，如实标注）"
rep = ["# 2528 增量索引 2519–2523（续 2523 格式）","",
 f"**结论：2519–2523 共5项增量索引已生成、{passed}/{total}项数字核对{verdict}，正式过线0——2519 W4月胜率远低于等权靠右尾，2520 合并左尾浅但水下仍近九成，2521 季胜率不超等权，2522 同涨周远低于独立基准，2523 为索引本身，均只描述/只诊断不升级。** 纸面研究，不动真钱、不下单。","",
 "可复跑命令：`python3 run.py`（同目录 inputs/ 有 2519–2523 results.json 副本时从副本重读核对，否则用脚本内嵌提取值核对 TODO 结论原文；生成 report.md+output.txt+results.json）","",
 "## P2固定表 — 2528 索引项（非策略回测，成本列不适用）","",
 "| 项目 | 0.25% | 0.5% | 1% | 说明 |","|---|---|---|---|---|",
 "| 样本数（笔数/独立周数） | — | — | — | 非回测；索引5行（2519–2523），results.json 5个 |",
 "| 区间 | — | — | — | TODO 2519–2523 ✅行（2026-12-14 12:52）；各行区间见原报告 |",
 "| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项） |","| 入场与离场时点 | — | — | — | 不适用 |",
 "| 终值中位（p10/p90） | — | — | — | 不适用；关键数字见下表 |","| 最大回撤中位（最差） | — | — | — | 不适用 |",
 "| 两段2021-23/2024-26 | — | — | — | 不适用 |","| 逐年 | — | — | — | 不适用 |",
 "| 按周t（vs0） | — | — | — | 不适用 |","| 对照：等权及差值t | — | — | — | 不适用 |",
 "| 对照：随机及差值t | — | — | — | 不适用 |","| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0 |",
 "| 滚动样本外 | — | — | — | 未核实（本项未做） |",
 f"| 结论一句 | — | 2519–2523增量索引5行、{passed}/{total}项核对{verdict}，正式过线0 | — | — |","",
 "## 增量索引表",""] + idx + ["","## 方法与缺口","",
 "- 数据源：仓库 research/helper/2519–2523_task/results.json（PAT get-file，0.5%口径）与 HELPER_TODO.md 2519–2523 ✅结论；逐项数字四舍五入后与 TODO 原文核对，明细 output.txt / results.json checks。",
 "- 正式过线0，不报过线候选；未动真钱。"]
(HERE/"report.md").write_text("\n".join(rep)+"\n", encoding="utf-8")
print(stats); print("DONE")
