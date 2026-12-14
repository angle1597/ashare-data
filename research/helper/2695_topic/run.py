import json, re, pathlib
W=pathlib.Path.home()/"workspace"; H=W/"helper2695"
todo=(W/"goals/goal-4/hidden_files/helper-20261214-1757/HELPER_TODO.md").read_text(encoding="utf-8")
items={}
for line in todo.splitlines():
    m=re.match(r"^(\d+)\.\s",line)
    if m: items[int(m.group(1))]=line
checked=[n for n,l in items.items() if "✅" in l]
today=[n for n,l in items.items() if "✅ 2026-12-14" in l]
unchecked=sorted(set(items)-set(checked))
# verify 2691-2694 local results vs parent summary
r91=json.load(open(W/"helper2691/results.json")); r92=json.load(open(W/"helper2692/results.json"))
r93=json.load(open(W/"helper2693/results.json")); r94=json.load(open(W/"helper2694/results.json"))
med=lambda u: round(r91["universes"][u]["by_cost"]["0.005"]["terminal_median"],4)
checks={
 "2691_verdict": r91["verdict"], "2691_med_full_odd_even":[med("full"),med("odd"),med("even")],
 "2691_seg2426_full": round(r91["universes"]["full"]["by_cost"]["0.005"]["seg2024_26"],4),
 "2691_formal": r91["formal_pass_candidate"],
 "2692_rescue_rate": r92["rescue"]["rate_30"]["rate"],
 "2692_canonical": [r92["canonical_updated"]["panel3446_mapped"],3446,r92["canonical_updated"]["panel3446_rate"],r92["canonical_updated"]["unmapped"]],
 "2692_stop": r92["closing"]["stop_repull"], "2692_formal": r92["formal_pass"],
 "2693_unexplained":[r93["recon"]["unexplained_added"],r93["recon"]["unexplained_removed"]],
 "2693_wide_counts":[r93["cninfo_counts"]["2025全年"]["风险警示"],r93["cninfo_counts"]["2026年内至12-14"]["风险警示"]],
 "2693_formal": r93["formal_pass"],
 "2694_pages": r94["pages_needed"]["hs_a_num100"], "2694_hs_a_total": r94["hs_a_total"],
 "2694_fields": {k:r94["field_completeness"][k] for k in ("amount","turnoverratio","name")},
 "2694_formal": r94["formal_pass"],
}
assert checks["2691_med_full_odd_even"]==[1.4858,1.3686,1.4373] and checks["2691_seg2426_full"]==0.6067
assert checks["2692_rescue_rate"]==1.0 and checks["2692_canonical"]==[2951,3446,0.8564,495] and checks["2692_stop"]
assert checks["2693_unexplained"]==[[],[]] and checks["2693_wide_counts"]==[1138,1334]
assert checks["2694_pages"]==56 and all(checks[k]==0 for k in ("2691_formal","2692_formal","2693_formal","2694_formal"))
res={"items":len(items),"checked_in_snapshot":len(checked),"today_checked_in_snapshot":len(today),
 "unchecked_in_snapshot":unchecked,"projection_add":[2691,2692,2693,2694,2695],
 "today_checked_projected":len(today)+5,"checked_projected":len(checked)+5,
 "formal_pass":0,"trials":0,"backtests":0,"params":0,"network_calls":0,"checks_2691_2694":checks}
(H/"results.json").write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding="utf-8")
out=[f"items={len(items)} checked_snapshot={len(checked)} today_snapshot={len(today)} unchecked={unchecked}",
 f"projection +5 (2691-2695): today={len(today)+5} cumulative={len(checked)+5} formal_pass=0",
 f"2691 {checks['2691_verdict']} med={checks['2691_med_full_odd_even']} seg2024_26_full={checks['2691_seg2426_full']}",
 f"2692 rescue_rate={checks['2692_rescue_rate']} canonical={checks['2692_canonical']} stop_repull={checks['2692_stop']}",
 f"2693 unexplained={checks['2693_unexplained']} wide_counts_2025_2026={checks['2693_wide_counts']}",
 f"2694 pages={checks['2694_pages']} hs_a_total={checks['2694_hs_a_total']} fields={checks['2694_fields']}",
 "tomorrow_priority: 1 isST延段(公告重构全量/通道恢复) 2 amount/turnover每日快照落盘机制 3 主面板三字段补齐前fail-closed维持",
 "checks_all_pass=True"]
(H/"output.txt").write_text("\n".join(out)+"\n",encoding="utf-8")
print("\n".join(out))
