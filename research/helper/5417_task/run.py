#!/usr/bin/env python3
"""5417 纸面跟踪进度表:只记录,读本地文件核对62/548/632纸面状态,不入账不改冻结。"""
import re, pathlib
W=pathlib.Path.home()/"workspace"
def read(p):
    p=W/p; assert p.exists(),p; return p.read_text(errors="ignore")
r5398=read("5398_task/report.md"); r5396=read("5396_task/report.md")
t548=read("topic-qturn-lowcold.md"); t632=read("topic-bidincseq-lowcold.md")
thold=read("topic-paper-hold-datagate-20261216.md")
# 5398关键数实读
assert "sz001234" in r5398 and "2026-12-07" in r5398
m=re.search(r"累计净@0\.5% \|[^\n]*\n(?:\|[^\n]*\n)*?\| 2026-12-16 \| \+6 \|[^|]*\|[^|]*\| −0\.20% \| (−0\.70%)",r5398)
net=m.group(1) if m else None
assert net=="−0.70%",net
assert "sh603900、sz001234、sz002999" in r5398 and "HOLD 未入账" in r5398
assert "62 纸面仍 0/30" in r5398
assert "62/548/632 纸面 HOLD 0/30" in r5396
assert "纸面样本0" in t548 and "fin_bs最新pubDate仅2026-11-02" in t548
assert "与62/548并列纸面跟踪" in t632
assert "62/548/632纸面继续HOLD 0/30" in thold
# 本地纸面台账搜索(maxdepth2,排除venv/self_improvement):找62/548/632专用入账文件
cands=[]
for p in W.rglob("*"):
    if len(p.relative_to(W).parts)>2: continue
    if any(x in p.parts for x in ("venv-paper","self_improvement")): continue
    if re.search(r"paper|纸面|台账|ledger",p.name,re.I): cands.append(str(p.relative_to(W)))
dedicated=[c for c in cands if re.search(r"(^|[^0-9])(62|548|632)([^0-9]|$)",c)]
print(f"ledger_candidates_maxdepth2={len(cands)}")
for c in sorted(cands): print(" cand",c)
print(f"dedicated_62_548_632_ledger={dedicated}")
assert dedicated==[],dedicated
# 逐笔入账:无专用台账+三线报告均0/30 => 0笔
lines=[
 ("62","冷门池v2爆发日版","0/30","0","0笔(无入账)","不适用(无入账)","HOLD:isST缺口;最新可判定信号2026-12-07 sz001234假设盯市净@0.5% -0.70%(至12-16,不计入);12-08信号3只(sh603900/sz001234/sz002999)落缺口HOLD未入账"),
 ("548","季报epsTTM负转正x低位冷票","0/30","0","0笔(无入账)","不适用(无入账)","HOLD:fin_bs pubDate止2026-11-02无新鲜披露+isST缺口"),
 ("632","中标后31-365日增持x低位冷票","0/30","0","0笔(无入账)","不适用(无入账)","HOLD:isST缺口,无入账"),
]
print("candidate | tracked/30 | entries | per_trade_pnl | vs_equal_weight_benchmark | status")
for x in lines: print(" | ".join([x[0]+" "+x[1],x[2],x[3],x[4],x[5],x[6]]))
print("definition: 已跟踪/30分子=冻结口径下已入账纸面腿数(买卖腿,>=30腿再判滑点/降级);HOLD日/假设盯市日不计;故三线均0/30,已跟踪天数亦0(无入账日)")
print("benchmark_diff=NA_no_entries formal_pass=0")
print("ALL_ASSERTIONS_PASS")
