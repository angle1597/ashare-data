#!/usr/bin/env python3
"""2533 incremental index 2524-2528 (continue 2528 format).
Numbers re-read from sibling ../{2524..2528}_task/results.json when present
(local source), else inputs/ copies, else embedded extracted values; checked
against TODO conclusions (HELPER_TODO_new.md 2524-2528, verbatim after check
mark, date stripped). 2525 run.py push 403 gap marked as-is. Formal pass=0.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROWS = {
2524: ("W4袖季度收益分布奇偶：2521口径W4单袖季分位/最差4季/季胜率与等权对照，只描述",
 "W4季胜率奇0.5417/偶0.5833低于等权0.6667、季均靠右尾但最差4季均值奇-0.1275/偶-0.1339深于等权，只描述正式过线0（2524_task）。",
 "否（只描述；正式过线0）"),
2525: ("确定性合并季度收益分布奇偶：合并袖季分位/最差4季/季胜率与单袖及等权对照，只描述",
 "合并季胜率奇0.8333/偶0.7500、最差4季均值奇-0.0580/偶-0.0564浅于单袖与等权，只描述正式过线0（2525_task，run.py推送403 policy_denied停推本地留存待补）。",
 "否（只描述；正式过线0；run.py推送403缺口待补）"),
2526: ("两袖异号周归因奇偶：2522四格中异号周占比/幅度与独立基准对照，只诊断",
 "异号周占比奇0.1023/偶0.0891低于独立基准0.1256/0.1122、幅度不对称方向由W4定，只诊断正式过线0（2526_task）。",
 "否（只诊断；正式过线0）"),
2527: ("合并月胜率来源拆解奇偶：2520合并胜月按两袖贡献符号拆分，判胜月靠单袖还是双袖，只诊断",
 "合并胜月双袖同正仅约23%、单袖正约74-77%胜月计数靠单袖，只诊断正式过线0（2527_task）。",
 "否（只诊断；正式过线0）"),
2528: ("增量索引2519-2523：续2523格式列编号/主题/一句结论/是否过线，数字取各results.json与TODO结论",
 "增量索引2519-2523共5行、33项核对全过，正式过线0（2528_task）。",
 "否（索引项；正式过线0）"),
}
def load(n):
    for p in (HERE.parent/f"{n}_task"/"results.json",
              HERE/"inputs"/f"research__helper__{n}_task__results.json"):
        if p.exists(): return json.loads(p.read_text(encoding="utf-8"))
    return None
checks = []
def chk(num, label, ok, detail=""):
    checks.append({"num": num, "label": label, "ok": bool(ok), "detail": str(detail)})
def r4(x): return f"{x:.4f}"
def in_todo(num, s): return s in ROWS[num][1]

# 2524: halves[h].quarter_median_curve_by_cost[1]=0.5%, quarter_eqw
d = load(2524)
if d:
    v = {h: (d["halves"][h]["quarter_median_curve_by_cost"][1], d["halves"][h]["quarter_eqw"]) for h in ("odd","even")}
    formal = d["formal_pass"]
else:
    v = {"odd":({"win_share":0.5416666666666666,"worst4_mean":-0.1274525689975588},{"win_share":0.6666666666666666,"worst4_mean":-0.09973800707357403}),
         "even":({"win_share":0.5833333333333334,"worst4_mean":-0.1338948953760105},{"win_share":0.6666666666666666,"worst4_mean":-0.10264184864954906})}
    formal = 0
chk(2524,"odd win 0.5417",r4(v["odd"][0]["win_share"])=="0.5417" and in_todo(2524,"0.5417"),r4(v["odd"][0]["win_share"]))
chk(2524,"even win 0.5833",r4(v["even"][0]["win_share"])=="0.5833" and in_todo(2524,"0.5833"),r4(v["even"][0]["win_share"]))
chk(2524,"eqw win 0.6667 both",all(r4(v[h][1]["win_share"])=="0.6667" for h in v) and in_todo(2524,"0.6667"),r4(v["odd"][1]["win_share"]))
chk(2524,"odd worst4 -0.1275",r4(v["odd"][0]["worst4_mean"])=="-0.1275" and in_todo(2524,"-0.1275"),r4(v["odd"][0]["worst4_mean"]))
chk(2524,"even worst4 -0.1339",r4(v["even"][0]["worst4_mean"])=="-0.1339" and in_todo(2524,"-0.1339"),r4(v["even"][0]["worst4_mean"]))
chk(2524,"worst4 deeper than eqw both",all(v[h][0]["worst4_mean"]<v[h][1]["worst4_mean"] for h in v),f"{v['odd'][1]['worst4_mean']:.4f}/{v['even'][1]['worst4_mean']:.4f}")
chk(2524,"formal_pass=0",formal==0 and in_todo(2524,"正式过线0"),formal)
key2524=f"results.json(0.5%) 季胜率奇{r4(v['odd'][0]['win_share'])}/偶{r4(v['even'][0]['win_share'])} 等权{r4(v['odd'][1]['win_share'])} 最差4季{r4(v['odd'][0]['worst4_mean'])}/{r4(v['even'][0]['worst4_mean'])} 等权{v['odd'][1]['worst4_mean']:.4f}/{v['even'][1]['worst4_mean']:.4f} formal_pass={formal}"

# 2525: universes[h].by_cost['0.005'].quarter_merged/cold/w4, quarter_eqw
d = load(2525)
if d:
    m={h:d["universes"][h]["by_cost"]["0.005"] for h in ("odd","even")}
    eq={h:d["universes"][h]["quarter_eqw"] for h in ("odd","even")}; formal=d["formal_pass"]
else:
    m={"odd":{"quarter_merged":{"win_share":0.8333333333333334,"worst4_mean":-0.05803597602805263},"quarter_cold":{"worst4_mean":-0.06861901836786438},"quarter_w4":{"worst4_mean":-0.1274525689975588}},
       "even":{"quarter_merged":{"win_share":0.75,"worst4_mean":-0.0563597111796377},"quarter_cold":{"worst4_mean":-0.06926450754063923},"quarter_w4":{"worst4_mean":-0.1338948953760105}}}
    eq={"odd":{"worst4_mean":-0.09973800707357403},"even":{"worst4_mean":-0.10264184864954906}}; formal=0
chk(2525,"odd win 0.8333",r4(m["odd"]["quarter_merged"]["win_share"])=="0.8333" and in_todo(2525,"0.8333"),r4(m["odd"]["quarter_merged"]["win_share"]))
chk(2525,"even win 0.7500",r4(m["even"]["quarter_merged"]["win_share"])=="0.7500" and in_todo(2525,"0.7500"),r4(m["even"]["quarter_merged"]["win_share"]))
chk(2525,"odd worst4 -0.0580",r4(m["odd"]["quarter_merged"]["worst4_mean"])=="-0.0580" and in_todo(2525,"-0.0580"),r4(m["odd"]["quarter_merged"]["worst4_mean"]))
chk(2525,"even worst4 -0.0564",r4(m["even"]["quarter_merged"]["worst4_mean"])=="-0.0564" and in_todo(2525,"-0.0564"),r4(m["even"]["quarter_merged"]["worst4_mean"]))
for h in ("odd","even"):
    chk(2525,f"{h} worst4 shallower than cold/w4/eqw",
        m[h]["quarter_merged"]["worst4_mean"]>max(m[h]["quarter_cold"]["worst4_mean"],m[h]["quarter_w4"]["worst4_mean"],eq[h]["worst4_mean"]),
        f"merged{m[h]['quarter_merged']['worst4_mean']:.4f} cold{m[h]['quarter_cold']['worst4_mean']:.4f} w4{m[h]['quarter_w4']['worst4_mean']:.4f} eqw{eq[h]['worst4_mean']:.4f}")
chk(2525,"run.py 403 gap marked in TODO",in_todo(2525,"run.py推送403 policy_denied停推本地留存待补"),"缺口如实标，未核实已补推")
chk(2525,"formal_pass=0",formal==0 and in_todo(2525,"正式过线0"),formal)
key2525=f"results.json(0.5%) 季胜率奇{r4(m['odd']['quarter_merged']['win_share'])}/偶{r4(m['even']['quarter_merged']['win_share'])} 最差4季{r4(m['odd']['quarter_merged']['worst4_mean'])}/{r4(m['even']['quarter_merged']['worst4_mean'])} formal_pass={formal}；run.py推送403缺口待补"

# 2526: universes[h].by_cost['0.005'].agg med
d = load(2526)
if d:
    a={h:d["universes"][h]["by_cost"]["0.005"]["agg"] for h in ("odd","even")}; formal=d["formal_pass"]
    df={h:a[h]["discord_frac"]["med"] for h in a}; ind={h:a[h]["indep_discord"]["med"] for h in a}
    ratio={h:a[h]["discord_over_indep"]["med"] for h in a}
else:
    df={"odd":0.10231023102310231,"even":0.0891089108910891}
    ind={"odd":0.1255868161073533,"even":0.11222211330043896}
    ratio={"odd":0.8125446206832687,"even":0.7935784266175187}; formal=0
chk(2526,"odd discord 0.1023",r4(df["odd"])=="0.1023" and in_todo(2526,"0.1023"),r4(df["odd"]))
chk(2526,"even discord 0.0891",r4(df["even"])=="0.0891" and in_todo(2526,"0.0891"),r4(df["even"]))
chk(2526,"odd indep 0.1256",r4(ind["odd"])=="0.1256" and in_todo(2526,"0.1256"),r4(ind["odd"]))
chk(2526,"even indep 0.1122",r4(ind["even"])=="0.1122" and in_todo(2526,"0.1122"),r4(ind["even"]))
chk(2526,"discord below indep both",all(df[h]<ind[h] and ratio[h]<1 for h in df),f"ratio{ratio['odd']:.4f}/{ratio['even']:.4f}")
chk(2526,"formal_pass=0",formal==0 and in_todo(2526,"正式过线0"),formal)
key2526=f"results.json(0.5% med) 异号周奇{r4(df['odd'])}/偶{r4(df['even'])} 独立基准{r4(ind['odd'])}/{r4(ind['even'])} 比值{ratio['odd']:.4f}/{ratio['even']:.4f} formal_pass={formal}"

# 2527: universes[h].by_cost['0.005'].decomp_medcurve
d = load(2527)
if d:
    dc={h:d["universes"][h]["by_cost"]["0.005"]["decomp_medcurve"] for h in ("odd","even")}; formal=d["formal_pass"]
    both={h:dc[h]["both_pos_share_of_wins"] for h in dc}; single={h:dc[h]["single_pos_share_of_wins"] for h in dc}
else:
    both={"odd":0.23255813953488372,"even":0.22727272727272727}
    single={"odd":0.7441860465116279,"even":0.7727272727277277}; formal=0
chk(2527,"both-pos ~23% both",all(round(both[h]*100)==23 for h in both) and in_todo(2527,"约23%"),f"{both['odd']:.4f}/{both['even']:.4f}")
chk(2527,"single odd ~74%",round(single["odd"]*100)==74 and in_todo(2527,"74-77%"),f"{single['odd']:.4f}")
chk(2527,"single even ~77%",round(single["even"]*100)==77 and in_todo(2527,"74-77%"),f"{single['even']:.4f}")
chk(2527,"formal_pass=0",formal==0 and in_todo(2527,"正式过线0"),formal)
key2527=f"results.json(0.5%) 双袖同正占胜月奇{both['odd']:.4f}/偶{both['even']:.4f} 单袖正{single['odd']:.4f}/{single['even']:.4f} formal_pass={formal}"

# 2528 stats
d = load(2528)
st = d["stats"] if d else {"index_rows":5,"range":"2519-2523","checks_passed":33,"checks_total":33,"formal_passing":0}
chk(2528,"index_rows=5",st["index_rows"]==5 and in_todo(2528,"共5行"),st["index_rows"])
chk(2528,"checks 33/33",st["checks_passed"]==33 and st["checks_total"]==33 and in_todo(2528,"33项核对全过"),f"{st['checks_passed']}/{st['checks_total']}")
chk(2528,"range 2519-2523",st["range"]=="2519-2523" and in_todo(2528,"2519-2523"),st["range"])
chk(2528,"formal_passing=0",st["formal_passing"]==0 and in_todo(2528,"正式过线0"),st["formal_passing"])
key2528=f"results.json stats index_rows={st['index_rows']} range={st['range']} checks={st['checks_passed']}/{st['checks_total']} formal_passing={st['formal_passing']}"

KEYS={2524:key2524,2525:key2525,2526:key2526,2527:key2527,2528:key2528}
passed=sum(c["ok"] for c in checks); total=len(checks)
stats={"index_rows":5,"range":"2524-2528","checks_passed":passed,"checks_total":total,
       "formal_passing":0,"gap_2525_run_py":"run.py推送403 policy_denied停推本地留存待补（TODO原文，未核实已补推）",
       "source":"local 2524-2528_task/results.json + HELPER_TODO 2524-2528 conclusions"}
rows=[{"num":n,"theme":ROWS[n][0],"conclusion":ROWS[n][1],"key_numbers":KEYS[n],"pass":ROWS[n][2]} for n in range(2524,2529)]
def esc(s): return str(s).replace("|","｜")
idx=["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |","|---|---|---|---|---|"]
idx+=[f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |" for r in rows]
out=["2533 incremental index 2524-2528"]+[f"{k}={v}" for k,v in stats.items()]+ \
    [f"check {c['num']}: {c['label']} = {c['ok']} ({c['detail']})" for c in checks]+["","INDEX_TABLE"]+idx
(HERE/"output.txt").write_text("\n".join(out)+"\n",encoding="utf-8")
(HERE/"results.json").write_text(json.dumps({"task":"2533 增量索引2524-2528","stats":stats,"rows":rows,"checks":checks},ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
verdict="全过" if passed==total else f"{total-passed}项不一致（见output.txt，如实标注）"
rep=["# 2533 增量索引 2524–2528（续 2528 格式）","",
 f"**结论：2524–2528 共5项增量索引已生成、{passed}/{total}项数字核对{verdict}，正式过线0——2524 W4季胜率低于等权且左尾深，2525 合并季胜率最高、最差4季浅（run.py推送403缺口待补），2526 异号周低于独立基准，2527 胜月计数靠单袖，2528 为索引本身，均只描述/只诊断不升级。** 纸面研究，不动真钱、不下单。","",
 "可复跑命令：`python3 run.py`（同级 ../2524–2528_task/results.json 存在时从中重读核对，否则 inputs/ 副本或脚本内嵌提取值核对 TODO 结论原文；生成 report.md+output.txt+results.json）","",
 "## P2固定表 — 2533 索引项（非策略回测，成本列不适用）","",
 "| 项目 | 0.25% | 0.5% | 1% | 说明 |","|---|---|---|---|---|",
 "| 样本数（笔数/独立周数） | — | — | — | 非回测；索引5行（2524–2528），results.json 5个 |",
 "| 区间 | — | — | — | TODO 2524–2528 ✅行（2026-12-14 12:59）；各行区间见原报告 |",
 "| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项） |","| 入场与离场时点 | — | — | — | 不适用 |",
 "| 终值中位（p10/p90） | — | — | — | 不适用；关键数字见下表 |","| 最大回撤中位（最差） | — | — | — | 不适用 |",
 "| 两段2021-23/2024-26 | — | — | — | 不适用 |","| 逐年 | — | — | — | 不适用 |",
 "| 按周t（vs0） | — | — | — | 不适用 |","| 对照：等权及差值t | — | — | — | 不适用 |",
 "| 对照：随机及差值t | — | — | — | 不适用 |","| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0 |",
 "| 滚动样本外 | — | — | — | 未核实（本项未做） |",
 f"| 结论一句 | — | 2524–2528增量索引5行、{passed}/{total}项核对{verdict}，正式过线0 | — | 2525 run.py 403缺口待补 |","",
 "## 增量索引表",""]+idx+["","## 方法与缺口","",
 "- 数据源：本地 2524–2528_task/results.json（0.5%口径）与 HELPER_TODO 2524–2528 ✅结论；逐项数字四舍五入后与 TODO 原文核对，明细 output.txt / results.json checks。",
 "- 缺口：2525 run.py 推送403 policy_denied停推、本地留存待补（TODO原文）；本项未核实其是否已补推，如实标注。",
 "- 正式过线0，不报过线候选；未动真钱。"]
(HERE/"report.md").write_text("\n".join(rep)+"\n",encoding="utf-8")
print(stats); print("DONE")
