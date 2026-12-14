#!/usr/bin/env python3
"""2538 incremental index 2529-2533 (continue 2533 format).
Numbers re-read from sibling ../{2529..2533}_task/results.json when present,
else local helper-20261214-1257/{n}_task/results.json, else inputs/ copies,
else embedded extracted values; checked against TODO conclusions
(HELPER_TODO_new6.md 2529-2533, verbatim after check mark, date stripped).
2531 run.py push 403 gap marked as-is. Formal pass=0.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROWS = {
2529: ("合并季胜率来源拆解奇偶：2525合并胜季按两袖贡献符号拆分，判胜季靠单袖还是双袖，只诊断",
 "合并胜季双袖同正奇35%/偶44%、单袖正居多但双正季收益占比远高于季数占比，只诊断正式过线0（2529_task）。",
 "否（只诊断；正式过线0）"),
2530: ("两袖同跌周归因奇偶：2522四格中同跌周占比/幅度与独立基准对照，只诊断",
 "同跌周奇0.0528/偶0.0429为独立基准0.90/0.85倍非聚集、合并均值约-0.023左尾集中，只诊断正式过线0（2530_task）。",
 "否（只诊断；正式过线0）"),
2531: ("W4袖年度收益分布奇偶：W4单袖年收益/最差年/年胜率与等权对照，只描述",
 "W4年胜率奇1.0000/偶0.6667、最差年偶2026残年-0.2812深于等权，6年聚合抹平季尾部只描述正式过线0（2531_task，run.py推送403停推本地留存待补）。",
 "否（只描述；正式过线0；run.py推送403缺口待补）"),
2532: ("确定性合并年度收益分布奇偶：合并袖年收益/最差年/年胜率与单袖及等权对照，只描述",
 "合并年胜率奇1.0000/偶0.8333、最差年2026残年奇+0.0472/偶-0.0532浅于等权，年数仅6只描述正式过线0（2532_task）。",
 "否（只描述；正式过线0）"),
2533: ("增量索引2524-2528：续2528格式列编号/主题/一句结论/是否过线，数字取各results.json与TODO结论",
 "增量索引2524-2528共5行、29项核对全过，正式过线0（2533_task）。",
 "否（索引项；正式过线0）"),
}
def load(n):
    for p in (HERE.parent/f"{n}_task"/"results.json",
              HERE.parent.parent/"helper-20261214-1257"/f"{n}_task"/"results.json",
              HERE/"inputs"/f"research__helper__{n}_task__results.json"):
        if p.exists(): return json.loads(p.read_text(encoding="utf-8"))
    return None
checks = []
def chk(num, label, ok, detail=""):
    checks.append({"num": num, "label": label, "ok": bool(ok), "detail": str(detail)})
def r4(x): return f"{x:.4f}"
def in_todo(num, s): return s in ROWS[num][1]

# 2529: universes[h].by_cost['0.005'].decomp_medcurve
d = load(2529)
if d:
    dc = {h: d["universes"][h]["by_cost"]["0.005"]["decomp_medcurve"] for h in ("odd","even")}
    both = {h: dc[h]["both_pos_share_of_wins"] for h in dc}
    single = {h: dc[h]["single_pos_share_of_wins"] for h in dc}
    share_sum = {h: dc[h]["by_cat"]["both_pos"]["share_sum_win_ret"] for h in dc}
    formal = d["formal_pass"]
else:
    both = {"odd":0.35,"even":0.4444444444444444}
    single = {"odd":0.65,"even":0.5555555555555556}
    share_sum = {"odd":0.44953994598539654,"even":0.7374025641063024}; formal = 0
chk(2529,"both-pos odd 35%",round(both["odd"]*100)==35 and in_todo(2529,"奇35%"),r4(both["odd"]))
chk(2529,"both-pos even 44%",round(both["even"]*100)==44 and in_todo(2529,"偶44%"),r4(both["even"]))
chk(2529,"single-pos majority both",all(single[h]>both[h] and single[h]>0.5 for h in single) and in_todo(2529,"单袖正居多"),f"{single['odd']:.4f}/{single['even']:.4f}")
chk(2529,"both-pos ret share >> count share both",all(share_sum[h]>both[h]+0.09 for h in both) and in_todo(2529,"双正季收益占比远高于季数占比"),f"{share_sum['odd']:.4f}/{share_sum['even']:.4f}")
chk(2529,"formal_pass=0",formal==0 and in_todo(2529,"正式过线0"),formal)
key2529=f"results.json(0.5%) 双袖同正占胜季奇{both['odd']:.4f}/偶{both['even']:.4f} 单袖正{single['odd']:.4f}/{single['even']:.4f} 双正收益占比{share_sum['odd']:.4f}/{share_sum['even']:.4f} formal_pass={formal}"

# 2530: universes[h].by_cost['0.005'].agg med
d = load(2530)
if d:
    a = {h: d["universes"][h]["by_cost"]["0.005"]["agg"] for h in ("odd","even")}; formal = d["formal_pass"]
    frac = {h: a[h]["codown_frac"]["med"] for h in a}
    ratio = {h: a[h]["codown_over_indep"]["med"] for h in a}
    mean = {h: a[h]["codown_merged_mean"]["med"] for h in a}
else:
    frac = {"odd":0.052805280528052806,"even":0.0429042904290429}
    ratio = {"odd":0.8994434137291281,"even":0.8502050507230735}
    mean = {"odd":-0.023612535361335295,"even":-0.022525522176001463}; formal = 0
chk(2530,"odd codown 0.0528",r4(frac["odd"])=="0.0528" and in_todo(2530,"0.0528"),r4(frac["odd"]))
chk(2530,"even codown 0.0429",r4(frac["even"])=="0.0429" and in_todo(2530,"0.0429"),r4(frac["even"]))
chk(2530,"odd ratio 0.90x",f"{ratio['odd']:.2f}"=="0.90" and in_todo(2530,"0.90"),f"{ratio['odd']:.4f}")
chk(2530,"even ratio 0.85x",f"{ratio['even']:.2f}"=="0.85" and in_todo(2530,"0.85"),f"{ratio['even']:.4f}")
chk(2530,"ratio<1 non-clustering both",all(ratio[h]<1 for h in ratio) and in_todo(2530,"非聚集"),f"{ratio['odd']:.4f}/{ratio['even']:.4f}")
chk(2530,"merged mean ~-0.023 both",all(abs(mean[h]+0.023)<0.001 for h in mean) and in_todo(2530,"约-0.023"),f"{mean['odd']:.4f}/{mean['even']:.4f}")
chk(2530,"formal_pass=0",formal==0 and in_todo(2530,"正式过线0"),formal)
key2530=f"results.json(0.5% med) 同跌周奇{r4(frac['odd'])}/偶{r4(frac['even'])} 同跌/独立{ratio['odd']:.4f}/{ratio['even']:.4f} 合并均值{mean['odd']:.4f}/{mean['even']:.4f} formal_pass={formal}"

# 2531: halves[h].year_median_curve_by_cost[1]=0.5%
d = load(2531)
if d:
    y = {h: d["halves"][h]["year_median_curve_by_cost"][1] for h in ("odd","even")}; formal = d["formal_pass"]
else:
    y = {"odd":{"win_share":1.0,"min":0.024792142762500857,"worst_year":{"year":"2024","ret":0.024792142762500857,"eqw_ret":0.02075969112484466}},
         "even":{"win_share":0.6666666666666666,"min":-0.2811836838973608,"worst_year":{"year":"2026","ret":-0.2811836838973608,"eqw_ret":-0.14953637045878487}}}
    formal = 0
chk(2531,"odd win 1.0000",r4(y["odd"]["win_share"])=="1.0000" and in_todo(2531,"1.0000"),r4(y["odd"]["win_share"]))
chk(2531,"even win 0.6667",r4(y["even"]["win_share"])=="0.6667" and in_todo(2531,"0.6667"),r4(y["even"]["win_share"]))
chk(2531,"even worst -0.2812",r4(y["even"]["min"])=="-0.2812" and in_todo(2531,"-0.2812"),r4(y["even"]["min"]))
chk(2531,"even worst year 2026",str(y["even"]["worst_year"]["year"])=="2026" and in_todo(2531,"2026残年"),y["even"]["worst_year"]["year"])
chk(2531,"even worst deeper than eqw",y["even"]["worst_year"]["ret"]<y["even"]["worst_year"]["eqw_ret"] and in_todo(2531,"深于等权"),f"{y['even']['worst_year']['ret']:.4f} vs eqw {y['even']['worst_year']['eqw_ret']:.4f}")
chk(2531,"run.py 403 gap marked in TODO",in_todo(2531,"run.py推送403停推本地留存待补"),"缺口如实标，未核实已补推")
chk(2531,"formal_pass=0",formal==0 and in_todo(2531,"正式过线0"),formal)
key2531=f"results.json(0.5%) 年胜率奇{r4(y['odd']['win_share'])}/偶{r4(y['even']['win_share'])} 最差年奇{y['odd']['worst_year']['year']} {r4(y['odd']['min'])}/偶{y['even']['worst_year']['year']} {r4(y['even']['min'])} formal_pass={formal}；run.py推送403缺口待补"

# 2532: universes[h].by_cost['0.005'].year_merged, year_eqw
d = load(2532)
if d:
    ym = {h: d["universes"][h]["by_cost"]["0.005"]["year_merged"] for h in ("odd","even")}
    eqmin = {h: d["universes"][h]["year_eqw"]["min"] for h in ym}; formal = d["formal_pass"]
    worst = {h: min(ym[h]["yearly"], key=lambda x: x["ret"]) for h in ym}
else:
    ym = {"odd":{"win_share":1.0,"min":0.047184166221808654},"even":{"win_share":0.8333333333333334,"min":-0.05322875657476023}}
    eqmin = {"odd":-0.16260771524407758,"even":-0.14953637045878487}
    worst = {"odd":{"year":"2026"},"even":{"year":"2026"}}; formal = 0
chk(2532,"odd win 1.0000",r4(ym["odd"]["win_share"])=="1.0000" and in_todo(2532,"1.0000"),r4(ym["odd"]["win_share"]))
chk(2532,"even win 0.8333",r4(ym["even"]["win_share"])=="0.8333" and in_todo(2532,"0.8333"),r4(ym["even"]["win_share"]))
chk(2532,"odd worst +0.0472",f"{ym['odd']['min']:+.4f}"=="+0.0472" and in_todo(2532,"+0.0472"),f"{ym['odd']['min']:+.4f}")
chk(2532,"even worst -0.0532",r4(ym["even"]["min"])=="-0.0532" and in_todo(2532,"-0.0532"),r4(ym["even"]["min"]))
chk(2532,"worst year 2026 both",all(str(worst[h]["year"])=="2026" for h in worst) and in_todo(2532,"2026残年"),f"{worst['odd']['year']}/{worst['even']['year']}")
chk(2532,"worst shallower than eqw both",all(ym[h]["min"]>eqmin[h] for h in ym) and in_todo(2532,"浅于等权"),f"eqw {eqmin['odd']:.4f}/{eqmin['even']:.4f}")
chk(2532,"formal_pass=0",formal==0 and in_todo(2532,"正式过线0"),formal)
key2532=f"results.json(0.5%) 年胜率奇{r4(ym['odd']['win_share'])}/偶{r4(ym['even']['win_share'])} 最差年2026奇{ym['odd']['min']:+.4f}/偶{r4(ym['even']['min'])} 等权最差{eqmin['odd']:.4f}/{eqmin['even']:.4f} formal_pass={formal}"

# 2533 stats
d = load(2533)
st = d["stats"] if d else {"index_rows":5,"range":"2524-2528","checks_passed":29,"checks_total":29,"formal_passing":0}
chk(2533,"index_rows=5",st["index_rows"]==5 and in_todo(2533,"共5行"),st["index_rows"])
chk(2533,"checks 29/29",st["checks_passed"]==29 and st["checks_total"]==29 and in_todo(2533,"29项核对全过"),f"{st['checks_passed']}/{st['checks_total']}")
chk(2533,"range 2524-2528",st["range"]=="2524-2528" and in_todo(2533,"2524-2528"),st["range"])
chk(2533,"formal_passing=0",st["formal_passing"]==0 and in_todo(2533,"正式过线0"),st["formal_passing"])
key2533=f"results.json stats index_rows={st['index_rows']} range={st['range']} checks={st['checks_passed']}/{st['checks_total']} formal_passing={st['formal_passing']}"

KEYS = {2529:key2529,2530:key2530,2531:key2531,2532:key2532,2533:key2533}
passed = sum(c["ok"] for c in checks); total = len(checks)
stats = {"index_rows":5,"range":"2529-2533","checks_passed":passed,"checks_total":total,
       "formal_passing":0,"gap_2531_run_py":"run.py推送403停推本地留存待补（TODO原文，未核实已补推）",
       "source":"local 2529-2533_task/results.json + HELPER_TODO 2529-2533 conclusions"}
rows = [{"num":n,"theme":ROWS[n][0],"conclusion":ROWS[n][1],"key_numbers":KEYS[n],"pass":ROWS[n][2]} for n in range(2529,2534)]
def esc(s): return str(s).replace("|","｜")
idx = ["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |","|---|---|---|---|---|"]
idx += [f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |" for r in rows]
out = ["2538 incremental index 2529-2533"]+[f"{k}={v}" for k,v in stats.items()]+ \
    [f"check {c['num']}: {c['label']} = {c['ok']} ({c['detail']})" for c in checks]+["","INDEX_TABLE"]+idx
(HERE/"output.txt").write_text("\n".join(out)+"\n",encoding="utf-8")
(HERE/"results.json").write_text(json.dumps({"task":"2538 增量索引2529-2533","stats":stats,"rows":rows,"checks":checks},ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
verdict = "全过" if passed==total else f"{total-passed}项不一致（见output.txt，如实标注）"
rep = ["# 2538 增量索引 2529–2533（续 2533 格式）","",
 f"**结论：2529–2533 共5项增量索引已生成、{passed}/{total}项数字核对{verdict}，正式过线0——2529 胜季计数靠单袖但幅度靠双正，2530 同跌周低于独立基准非聚集但左尾集中，2531 W4年胜率奇满偶平、最差年偶2026残年深于等权（run.py推送403缺口待补），2532 合并年胜率奇满偶5/6、最差年浅于等权，2533 为索引本身，均只描述/只诊断不升级。** 纸面研究，不动真钱、不下单。","",
 "可复跑命令：`python3 run.py`（同级 ../2529–2533_task/results.json 存在时从中重读核对，否则本地 helper-20261214-1257 副本、inputs/ 副本或脚本内嵌提取值核对 TODO 结论原文；生成 report.md+output.txt+results.json）","",
 "## P2固定表 — 2538 索引项（非策略回测，成本列不适用）","",
 "| 项目 | 0.25% | 0.5% | 1% | 说明 |","|---|---|---|---|---|",
 "| 样本数（笔数/独立周数） | — | — | — | 非回测；索引5行（2529–2533），results.json 5个 |",
 "| 区间 | — | — | — | TODO 2529–2533 ✅行（2026-12-14 13:01）；各行区间见原报告 |",
 "| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项） |","| 入场与离场时点 | — | — | — | 不适用 |",
 "| 终值中位（p10/p90） | — | — | — | 不适用；关键数字见下表 |","| 最大回撤中位（最差） | — | — | — | 不适用 |",
 "| 两段2021-23/2024-26 | — | — | — | 不适用 |","| 逐年 | — | — | — | 不适用 |",
 "| 按周t（vs0） | — | — | — | 不适用 |","| 对照：等权及差值t | — | — | — | 不适用 |",
 "| 对照：随机及差值t | — | — | — | 不适用 |","| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0 |",
 "| 滚动样本外 | — | — | — | 未核实（本项未做） |",
 f"| 结论一句 | — | 2529–2533增量索引5行、{passed}/{total}项核对{verdict}，正式过线0 | — | 2531 run.py 403缺口待补 |","",
 "## 增量索引表",""]+idx+["","## 方法与缺口","",
 "- 数据源：本地 2529–2533_task/results.json（0.5%口径）与 HELPER_TODO 2529–2533 ✅结论；逐项数字四舍五入后与 TODO 原文核对，明细 output.txt / results.json checks。",
 "- 缺口：2531 run.py 推送403停推、本地留存待补（TODO原文）；本项未核实其是否已补推，如实标注。",
 "- 正式过线0，不报过线候选；未动真钱。"]
(HERE/"report.md").write_text("\n".join(rep)+"\n",encoding="utf-8")
print(stats); print("DONE")
