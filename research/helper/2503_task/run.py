#!/usr/bin/env python3
"""2503 incremental index 2494-2498 (continuing 2498 format).
Numbers from ~/workspace/helper2494..2498/results.json explicit paths,
cross-checked against TODO conclusions in HELPER_TODO_new2.md.
Formal passing=0. No GitHub push. Generates report.md+output.txt+results.json.
"""
import json,re,sys
from pathlib import Path
WS=Path.home()/"workspace"; HERE=WS/"helper2503"
TODO=Path(sys.argv[1]) if len(sys.argv)>1 else WS/"goals/goal-4/hidden_files/helper-1227-1214/HELPER_TODO_new2.md"
NUMS=list(range(2494,2499))
def esc(s): return str(s).replace("|","｜").replace("\n"," ").strip()
def parse_todo(text):
 rows={}
 for line in text.splitlines():
  m=re.match(r"^(\d+)\.\s*(.*)$",line)
  if not m: continue
  num,rest=int(m.group(1)),m.group(2)
  if num not in NUMS: continue
  assert "✅" in rest,f"{num} not checked"
  topic,concl=rest.split("✅",1)
  topic=re.sub(r"\s*交付\s*research/helper/\S+.*$","",topic).strip()
  theme=re.split(r"。",topic)[0].strip()
  concl=re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*","",concl).strip()
  rows[num]={"num":num,"theme":theme,"conclusion":concl}
 assert sorted(rows)==NUMS,sorted(set(NUMS)-set(rows))
 return rows
def load(n):
 p=WS/f"helper{n}"/"results.json"; assert p.exists(),p
 return json.loads(p.read_text(encoding="utf-8"))
def f4(x): return f"{x:.4f}"
def key_numbers(n):
 if n==2494:
  d=load(n); parts=[]
  for h in ("odd","even"):
   u=d["universes"][h]; med=u["spliced"]["0.005"]["med"]
   parts.append(f"{h} five_spliced_pass={u['five_spliced_pass']}/5 spliced.0.005.med={f4(med)} eqw_spliced={f4(u['eqw_spliced_terminal'])} wk_t_vsEQW={f4(u['spliced']['0.005']['wk_t_vsEQW_med'])}")
  assert d["universes"]["odd"]["five_spliced_pass"]==4 and d["universes"]["even"]["five_spliced_pass"]==5
  assert d["universes"]["odd"]["spliced"]["0.005"]["med"]<1.44
  assert d["verdict_loyo"]["single_year_supported_label"] is False and d["formal_pass"]==0
  parts.append("verdict_loyo.single_year_supported_label=False formal_pass=0")
  return "；".join(parts),[("odd45","奇4/5"),("oddmed","1.2395<1.44"),("even55","偶5/5"),("loyo","LOYO未触发单年撑起"),("era","年代依赖降级注记")]
 if n==2495:
  d=load(n); common=d["verdict"]["common_slip_star"]["cost0.005_vs_eqw"]["common"]
  assert abs(common*100-0.4267)<0.0001
  parts=[f"verdict.common_slip_star.cost0.005_vs_eqw.common={common*100:.4f}%"]
  for h in ("odd","even"):
   c=d["variants"]["open_low"][h]["costs"]["cost0.005_slip0.003"]
   assert c["med"]>c["eqw_terminal"] and abs(c["wk_t_vsEQW_med"])<1.96
   parts.append(f"{h} costs.cost0.005_slip0.003.med={f4(c['med'])}>eqw={f4(c['eqw_terminal'])} wk_t={f4(c['wk_t_vsEQW_med'])}")
  c1=d["variants"]["open_low"]["odd"]["costs"]["cost0.01_slip0.0"]
  assert c1["med"]<c1["eqw_terminal"] and d["formal_pass"]==0
  parts.append(f"odd costs.cost0.01_slip0.0.med={f4(c1['med'])}<eqw={f4(c1['eqw_terminal'])} formal_pass=0")
  return "；".join(parts),[("common","共同平衡0.4267%@0.5%成本"),("slip03","滑点0.3%两半仍高于等权"),("t","周t不显著"),("odd1","1%档奇滑点0已破等权")]
 if n==2496:
  d=load(n)
  lo=d["explicit"]["comm_lo_wan2.5_post20230828"]["explicit_total_pct"]
  hi=d["explicit"]["comm_hi_wan5_post20230828"]["explicit_total_pct"]
  smin=min(s["total_pct"] for s in d["scenarios"]); smax=max(s["total_pct"] for s in d["scenarios"])
  cross=d["rates_pct"]["cross2489_total"]
  assert abs(lo-0.102)<1e-9 and abs(hi-0.152)<1e-9 and abs(smax-0.352)<1e-9 and cross==[0.9,1.11]
  assert "未核实" in d["unverified"]
  txt=(f"explicit.comm_lo_post={lo:.4f}% comm_hi_post={hi:.4f}% scenarios.total=[{smin:.4f},{smax:.4f}]% "
       f"rates_pct.cross2489_total=[{cross[0]:.2f},{cross[1]:.2f}]% unverified=真实滑点未核实")
  return txt,[("explicit","显性往返成本0.1020-0.1520%"),("scenario","加滑点情景总0.1020-0.3520%"),("cross","跨点总0.90-1.11%"),("unv","真实滑点未核实")]
 if n==2497:
  d=load(n); parts=[]
  for h in ("full","odd","even"):
   bc=d["universes"][h]["by_cost"]["0.005"]
   med=bc["post_roll20_fwd"]["20"]["first"]["med"]
   ratio=bc["post_first_remaining"]["w4_nav_ratio_end_over_trigger"]["med"]
   assert med>0
   parts.append(f"{h} post_roll20_fwd.20.first.med={f4(med)} post_first_remaining.w4_nav_ratio.med={f4(ratio)}")
  assert abs(d["universes"]["full"]["by_cost"]["0.005"]["post_first_remaining"]["w4_nav_ratio_end_over_trigger"]["med"]-1.59)<0.01
  assert abs(d["universes"]["odd"]["by_cost"]["0.005"]["post_first_remaining"]["w4_nav_ratio_end_over_trigger"]["med"]-1.58)<0.01
  return "；".join(parts),[("false","首触为误报型早读数"),("pos","首触后20笔净均中位全/奇/偶均为正"),("ratio","错过NAV比约1.59/1.58"),("diag","只诊断不立规则")]
 if n==2498:
  d=load(n); s=d["stats"]
  assert s["index_rows"]==5 and s["number_checks_passed"]==21 and s["formal_passing"]==0 and s["range"]=="2489-2493"
  return (f"stats.index_rows={s['index_rows']} number_checks_passed={s['number_checks_passed']} range={s['range']} formal_passing={s['formal_passing']}",
          [("rows","共5行"),("checks","21项数字核对全过")])
 raise ValueError(n)
PASS_NOTE={2494:"否（剔2025奇4/5，年代依赖降级注记；正式过线0）",
2495:"否（只压力不改规则、周t不显著；正式过线0）",
2496:"否（成本估算，真实滑点未核实；正式过线0）",
2497:"否（只诊断不立规则；正式过线0）",
2498:"否（索引项；正式过线0）"}
def main():
 text=TODO.read_text(encoding="utf-8",errors="replace"); rows=parse_todo(text)
 out_lines=[]; results_rows=[]; n_checks=0
 for n in NUMS:
  r=rows[n]; key,checks=key_numbers(n)
  for label,needle in checks:
   ok=needle in r["conclusion"]; n_checks+=1
   out_lines.append(f"check {n} {label}: {needle} in TODO conclusion = {ok}")
   assert ok,f"{n} {label}: {needle} not in {r['conclusion']}"
  r["key_numbers"]=key; r["pass"]=PASS_NOTE[n]; results_rows.append(r)
 stats={"todo_bytes":len(text.encode()),"index_rows":len(results_rows),"range":"2494-2498","local_results_json_files":5,"number_checks_passed":n_checks,"formal_passing":0}
 idx=["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |","|---|---|---|---|---|"]
 for r in results_rows: idx.append(f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |")
 out=["2503 incremental index 2494-2498 (continuing 2498 format)"]+[f"{k}={v}" for k,v in stats.items()]+out_lines+["","INDEX_TABLE"]+idx
 HERE.mkdir(parents=True,exist_ok=True)
 (HERE/"output.txt").write_text("\n".join(out)+"\n",encoding="utf-8")
 (HERE/"results.json").write_text(json.dumps({"task":"2503 增量索引2494-2498","stats":stats,"rows":results_rows},ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
 rep=[f"# 2503 增量索引 2494–2498（续 2498 格式）","",
 f"**结论：2494–2498 共5项增量索引已生成、{n_checks}项关键数字与 TODO ✅结论核对一致，正式过线0——2494 剔2025拼接奇4/5（1.2395<1.44）偶5/5加年代依赖降级注记，2495 买入滑点共同平衡0.4267%@0.5%但周t不显著且1%奇已破等权，2496 显性往返0.1020-0.1520%加滑点情景至0.3520%距2489跨点0.90-1.11%尚远且真实滑点未核实，2497 roll20首触误报型（首触后20笔净均中位全/奇/偶均为正、停袖错过NAV比约1.59/1.58），2498 为索引本身，均不升级。** 未改 HELPER_TODO，未推送，未动真钱、不下单。","",
 "可复跑命令：`cd ~/workspace/helper2503 && python3 run.py`（读 HELPER_TODO_new2.md 与 ~/workspace/helper2494..2498/results.json，生成 report.md+output.txt+results.json；断言5行均已打勾、关键数字与TODO结论一致）","",
 "## P2固定表 — 2503 索引项（非策略回测，成本列不适用）","",
 "| 项目 | 0.25% | 0.5% | 1% | 说明 |","|---|---|---|---|---|"]
 p2=[("样本数（笔数/独立周数）","非回测；索引5行（2494–2498），本地 results.json 5个"),
 ("区间",f"TODO {TODO}（{stats['todo_bytes']}字节）；各行区间见其原报告，未核实不重算"),
 ("宇宙与ST/退市口径","不适用（索引项）；各行口径见其原报告"),("入场与离场时点","不适用（索引项）"),
 ("终值中位（p10/p90）","不适用；各行关键数字见下表（results.json路径标注）"),("最大回撤中位（最差）","不适用"),
 ("两段2021-23/2024-26","不适用"),("逐年","不适用"),("按周t（vs0）","不适用"),
 ("对照：等权及差值t","不适用"),("对照：随机及差值t","不适用"),
 ("五线判定（0.5%主判）","不适用；正式过线0（2494剔2025奇4/5降级注记）"),
 ("滚动样本外","未核实（本项未做）"),("结论一句",f"2494–2498增量索引5行已生成、{n_checks}项核对一致，正式过线0")]
 for item,note in p2:
  rep.append(f"| {item} | — | {note} | — | — |" if item=="结论一句" else f"| {item} | — | — | — | {note} |")
 rep+=["","## 增量索引表（续2498：编号/主题/一句结论/是否过线＋关键数字核对列）",""]+idx+["","## 方法与缺口","",
 f"- 数据源：{TODO} 中2494–2498结论行；本地 ~/workspace/helper2494..2498/results.json（5个）。",
 "- 解析：编号2494–2498行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；5行均已打勾，断言通过。",
 "- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），断言值/短语出现在 TODO 结论原文中；内部断言含2494奇4/5偶5/5且奇<1.44、2495共同平衡0.4267%且滑点0.3%两半>等权周t不显著、2496情景上限0.3520%<跨点下限0.90%、2497三宇宙首触后20笔中位>0；明细见 output.txt。",
 "- 是否过线：正式过线0；2494/2495带年代/选择偏差注记，不报过线候选。",
 "- 交付：本地 ~/workspace/helper2503/（report.md、run.py、output.txt、results.json）。未推送 GitHub，未改其他文件，未动真钱。"]
 (HERE/"report.md").write_text("\n".join(rep)+"\n",encoding="utf-8")
 for k,v in stats.items(): print(f"{k}={v}")
 print(f"index_rows={len(idx)-2} report_bytes={(HERE/'report.md').stat().st_size}\nDONE")
if __name__=="__main__": main()
