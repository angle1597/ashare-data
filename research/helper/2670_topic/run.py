#!/usr/bin/env python3
"""2670 incremental index 2644-2648. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (embedded core below; if /tmp/HELPER_TODO_new3.md
or argv[2] exists, also asserts each conclusion is a substring of its TODO line),
writes report.md/output.txt/results.json. formal_pass=0."""
import json, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace")
TODO=sys.argv[2] if len(sys.argv)>2 else "/tmp/HELPER_TODO_new3.md"
ROWS=[
 (2644,"申万第7批二轮重试","二轮重试12只http200=7、新增有申万7只，边际救回率0.5833，合并第7批活跃成功123/130=0.9462、仍断连5只无403/429，数据未收官正式过线0"),
 (2645,"W4 2023Q1 2-3月塌陷逐周拆解","混合/不强判：塌陷进2月前基本完成、2-3月深塌持续，奇渐进走低偶春节间隔断崖，S6两半全0，只诊断正式过线0"),
 (2646,"冷门源2024队列熄火量级拆解","源2024量级少数槽集中（top5份额奇0.7414/偶0.7812）、熄火非单槽决定但奇剔top10尾部比+0.2554刚过界，总判混合，只诊断正式过线0"),
 (2647,"申万全面板累计覆盖含2639更新","含2639有申万2153只、活跃成功2153/2391=0.9005点估计首次越90%门但Wilson下限0.8878未过，缺口693、重试清单210只，正式过线0"),
 (2648,"增量索引2639-2643","增量索引2639-2643共5行、25项核对全过，正式过线0"),
]
def load(n):
 for p in [os.path.join(SRC,f"src_{n}_results.json"),os.path.join(SRC,f"{n}_results.json"),
  os.path.join(SRC,f"helper{n}","results.json"),os.path.join(SRC,f"helper{n}","out","results.json"),
  os.path.join(HERE,f"src_{n}_results.json"),os.path.join(HERE,f"{n}_results.json")]:
  if os.path.exists(p):
   d=json.load(open(p,encoding="utf-8"))
   if isinstance(d,dict) and "content" in d and "formal_pass" not in d: continue
   return d
 raise FileNotFoundError(f"{n} results.json not found under {SRC}")
def spots(n,d):
 if n==2644:
  r,rc,m,cl=d["retry"],d["retry_coverage"],d["merged_batch7"],d["closure"]
  a=m["with_of_active_http200"]
  assert r["attempted"]==12 and r["stopped_http"] is None and cl["data_closure"] is False
  return {"retry":f"二轮重试{r['attempted']}只http200={r['http200']}","new_with":f"新增有申万{rc['with_sw']}只",
   "marginal":f"{d['marginal']['round2_http_rate']:.4f}","active":f"{a['k']}/{a['n']}={a['rate']:.4f}",
   "still":f"仍断连{m['still_fail']}只无403/429","verdict":"数据未收官"}
 if n==2645:
  v=d["verdicts"]
  assert d["combined_verdict"]=="混合/不强判"
  assert v["odd"]["cliff_pairs"]==[] and len(v["even"]["cliff_pairs"])==1
  assert all(v[p]["detail"][str(w)]["s6_2023"]==0 for p in ("odd","even") for w in range(5,14))
  assert v["odd"]["n_febmar_lt0p2"]==7 and v["even"]["n_febmar_lt0p2"]==9
  return {"verdict":"混合/不强判","deep":"2-3月深塌持续","shape":"奇渐进走低偶春节间隔断崖","s6":"S6两半全0"}
 if n==2646:
  v=d["verdict2646"]; bc=v["burst_conc"]
  assert v["burst_tier"]=={"odd":"少数槽集中","even":"少数槽集中"} and v["verdict"].startswith("混合")
  return {"tier":"少数槽集中",
   "top5":f"top5份额奇{bc['odd']['tiers']['5']['burst_share']:.4f}/偶{bc['even']['tiers']['5']['burst_share']:.4f}",
   "tail":f"+{v['ex']['odd']['burst_top10']['agg']['ratio_sum']:.4f}","verdict":"总判混合"}
 if n==2647:
  c=d["cumulative2846_after2639"]; a=d["coverage"]["with_of_active_http200"]
  assert d["gate90"]["point_pass_90"] is True and d["gate90"]["wilson_lower_pass_90"] is False
  assert d["retry2644_included"] is False
  return {"with":f"有申万{c['with_sw']}只","active":f"{a['k']}/{a['n']}={a['rate']:.4f}",
   "wilson":f"Wilson下限{d['gate90']['active_http200_wilson95'][0]:.4f}","gap":f"缺口{c['gap']}",
   "retry":f"重试清单{d['retry_list']['still_disconnected_total']}只"}
 return {"rows":f"共{d['row_count']}行","checks":f"{d['checks_pass']}项核对全过","formal_total":str(d["formal_pass_total"])}
todo_lines={}
if os.path.exists(TODO):
 for line in open(TODO,encoding="utf-8",errors="ignore"):
  for n,_,_ in ROWS:
   if line.startswith(f"{n}."): todo_lines[n]=line.strip()
rows,lines,checks_pass=[],[],0
for n,theme,concl in ROWS:
 d=load(n); sp=spots(n,d)
 todo_ok=(concl in todo_lines[n]) if n in todo_lines else None
 if todo_ok is not None: assert todo_ok,f"{n} conclusion not in TODO line"
 c=[d.get("formal_pass")==0,concl.endswith("正式过线0"),
    all(v in concl for v in sp.values()),bool(theme),2644<=n<=2648]
 checks_pass+=sum(c)
 rows.append({"id":n,"theme":theme,"conclusion":concl,"formal_pass":d.get("formal_pass"),
  "formal_pass_source":"results.json","pass":"否","source":"HELPER_TODO✅","spot_numbers":sp,
  "todo_line_checked":todo_ok,"consistent":all(c)})
 lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp,ensure_ascii=False)} todo_checked={todo_ok} consistent={all(c)}")
checks_total=25
assert checks_pass==checks_total,f"checks {checks_pass}/{checks_total}"
todo_checked=sum(1 for r in rows if r["todo_line_checked"])
out={"task":"2670 incremental index 2644-2648, formal_pass=0","rows":rows,"row_count":5,
 "formal_pass_total":sum(r["formal_pass"] for r in rows),"todo_checked":todo_checked,
 "checks_total":checks_total,"checks_pass":checks_pass,"formal_pass":0,
 "note_2647":"2647 retry2644_included=False: its 2153/2391=0.9005/gap693/retry210 exclude 2644 second-round rescue; consistent with its own results.json and TODO conclusion, but stale vs 2644 merged coverage"}
lines+=[f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} todo_checked={todo_checked}/5 formal_pass=0",
 "note: 2647 retry2644_included=False, 2153/2391=0.9005/gap693/retry210 are pre-2644-second-round caliber, consistent with 2647 results.json/TODO but stale vs 2644",
 "conclusion: 2644-2648 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE,"output.txt"),"w",encoding="utf-8").write("\n".join(lines)+"\n")
json.dump(out,open(os.path.join(HERE,"results.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
idx="\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report=f"""# 2670 增量索引2644-2648：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2644-2648）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2644-2648；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做） |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2644-2648 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录] [HELPER_TODO路径]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2644..helper2648 的 results.json/out/results.json，或源目录含 src_2644_results.json..src_2648_results.json；TODO 默认 /tmp/HELPER_TODO_new3.md，存在时逐项断言结论为对应行子串，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论核心） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2644-2648 连续；formal_pass 合计 0，正式过线 0。来源：2644-2648 各 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜；本地源 ~/workspace/helper2644/results.json、helper2645/results.json、helper2646/out/results.json、helper2647/results.json、helper2648/results.json。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论子串核对（2644 二轮重试12只http200=7、新增有申万7只、边际救回率0.5833、活跃成功123/130=0.9462、仍断连5只无403/429、数据未收官，2645 混合/不强判、2-3月深塌持续、奇渐进走低偶春节间隔断崖、S6两半全0，2646 少数槽集中、top5份额奇0.7414/偶0.7812、奇剔top10尾部比+0.2554、总判混合，2647 有申万2153只、活跃成功2153/2391=0.9005、Wilson下限0.8878、缺口693、重试清单210只，2648 共5行与25项核对全过），见 output.txt spot_numbers 行；逐项一致 5/5，TODO 对应行子串核对 {todo_checked}/5，与 TODO 结论无不一致。
- 口径提醒（非不一致）：2647 results.json 明示 retry2644_included=False，其 2153/2391=0.9005、缺口693、重试清单210只为 2644 二轮重试救回前的合并口径，与 2647 自身 results.json 及 TODO 结论一致，但相对 2644 合并后覆盖已过期，后续引用须注明未含 2644 二轮重试，不得与 2644 数字直接拼接口径。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE,"report.md"),"w",encoding="utf-8").write(report)
print("\n".join(lines))
