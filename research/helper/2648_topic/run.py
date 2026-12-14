#!/usr/bin/env python3
"""2648 incremental index 2639-2643. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (coordinator-provided core below), writes
report.md/output.txt/results.json. formal_pass=0."""
import json, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace")
ROWS=[
 (2639,"申万第7批断连重试","断连39重试救回http200=27、新增申万24、仍断连12，数据未收官，正式过线0"),
 (2640,"W4 2023Q1上游枯竭逐月拆解","整季枯竭非单月，奇ratio 0.4691/0.0815/0.1520、偶0.5562/0.0692/0.1042，只诊断正式过线0"),
 (2641,"冷门全正层熄火逐队列拆解","跨队列熄火，量级集中源2024（权重奇0.7485/偶0.5829），只诊断正式过线0"),
 (2642,"申万全面板累计覆盖收官版","全面板尝试收官数据未收官，活跃成功2129/2366=0.8998，缺口717，正式过线0"),
 (2643,"增量索引2634-2638","增量索引2634-2638共5行、25项核对全过，正式过线0"),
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
 if n==2639:
  r,c,cl=d["retry"],d["retry_coverage"],d["closure"]
  assert cl["data_closure"] is False and cl["known_still_fail_min"]==50
  return {"retry_n":str(r["attempted"]),"http200":str(r["http200"]),"new_with_sw":str(c["with_sw"]),"still_fail":str(r["failed"]),"verdict":"数据未收官"}
 if n==2640:
  v=d["verdicts"]; assert d["combined_verdict"]=="整季枯竭"
  return {"odd_ratios":"/".join(f"{v['odd']['ratios_s5'][m]:.4f}" for m in ["01","02","03"]),
          "even_ratios":"/".join(f"{v['even']['ratios_s5'][m]:.4f}" for m in ["01","02","03"]),
          "verdict":"整季枯竭","not":"非单月"}
 if n==2641:
  dom=d["verdict2641"]["dominance"]
  assert d["verdict2641"]["verdict"].startswith("跨队列熄火")
  assert dom["odd"]["max_weight_year"]==2024 and dom["even"]["max_weight_year"]==2024
  return {"verdict":"跨队列熄火","source":"源2024","odd_weight":f"{dom['odd']['max_weight']:.4f}","even_weight":f"{dom['even']['max_weight']:.4f}"}
 if n==2642:
  cov=d["coverage"]["with_of_active_http200"]; p=d["panel3446"]
  assert p["arithmetic_untouched"]==0 and d["retry2639_included"] is False
  return {"active_frac":f"{cov['k']}/{cov['n']}","active_rate":f"{cov['rate']:.4f}","gap":str(d["cumulative2846"]["gap"]),"verdict":"尝试收官数据未收官"}
 return {"row_count":str(d["row_count"]),"checks":f"{d['checks_pass']}项核对","formal_total":str(d["formal_pass_total"])}
rows,lines,checks_pass=[],[],0
for n,theme,concl in ROWS:
 d=load(n); sp=spots(n,d)
 # verdict phrase check: strip spaces for 2642 phrase spanning conclusion wording
 concl_ns=concl.replace(" ","")
 c=[d.get("formal_pass")==0,concl.endswith("正式过线0"),
    all(v in concl or v.replace(" ","") in concl_ns or v.lstrip("+-") in concl for v in sp.values()),
    bool(theme),2639<=n<=2643]
 checks_pass+=sum(c)
 rows.append({"id":n,"theme":theme,"conclusion":concl,"formal_pass":d.get("formal_pass"),"formal_pass_source":"results.json","pass":"否","source":"HELPER_TODO✅","spot_numbers":sp,"consistent":all(c)})
 lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp,ensure_ascii=False)} consistent={all(c)}")
checks_total=25
assert checks_pass==checks_total,f"checks {checks_pass}/{checks_total}"
out={"task":"2648 incremental index 2639-2643, formal_pass=0","rows":rows,"row_count":5,"formal_pass_total":sum(r["formal_pass"] for r in rows),"todo_checked":5,"checks_total":checks_total,"checks_pass":checks_pass,"formal_pass":0,
 "note_2642":"2642 retry2639_included=False: its 0.8998/gap717 predate 2639 retry rescue; consistent with its own results.json and TODO conclusion, but stale vs 2639 merged coverage"}
lines+=[f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0",
 "note: 2642 retry2639_included=False, 0.8998/gap717 are pre-2639-retry caliber, consistent with 2642 results.json/TODO but stale vs 2639",
 "conclusion: 2639-2643 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE,"output.txt"),"w",encoding="utf-8").write("\n".join(lines)+"\n")
json.dump(out,open(os.path.join(HERE,"results.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
idx="\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report=f"""# 2648 增量索引2639-2643：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2639-2643）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2639-2643；各原项区间见各自 report，本项未重跑 |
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
| 结论一句 | 2639-2643 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2639..helper2643 的 results.json/out/results.json，或源目录含 src_2639_results.json..src_2643_results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论核心） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2639-2643 连续；formal_pass 合计 0，正式过线 0。来源：2639-2643 各 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜；本地源 ~/workspace/helper2639/results.json、helper2640/results.json、helper2641/out/results.json、helper2642/results.json、helper2643/results.json。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论子串核对（2639 断连39重试救回http200=27、新增申万24、仍断连12、数据未收官，2640 整季枯竭非单月、奇ratio 0.4691/0.0815/0.1520、偶0.5562/0.0692/0.1042，2641 跨队列熄火、量级集中源2024权重奇0.7485/偶0.5829，2642 全面板尝试收官数据未收官、活跃成功2129/2366=0.8998、缺口717，2643 5行与25项核对全过），见 output.txt spot_numbers 行；逐项一致 5/5，与 TODO 结论无不一致。
- 口径提醒（非不一致）：2642 results.json 明示 retry2639_included=False，其 0.8998/缺口717 为 2639 重试救回前的合并口径，与 2642 自身 results.json 及 TODO 结论一致，但相对 2639 合并后覆盖已过期，后续引用须注明未含 2639 重试，不得与 2639 数字直接拼接口径。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE,"report.md"),"w",encoding="utf-8").write(report)
print("\n".join(lines))
