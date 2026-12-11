#!/usr/bin/env python3
"""132: appendix每条注记 vs 93/95/97/98/125原结论(HELPER_TODO打勾行+各report)逐数核对,
生成合并预览(原DEAD_ENDS逐字+appendix逐字追加,不改原文件)。本地,不推GitHub。"""
import re, pathlib, hashlib
BASE = pathlib.Path(__file__).parent
SRC = BASE / "src"
def read(n): return (SRC / n).read_text(encoding="utf-8")
dead = read("research_helper_DEAD_ENDS.md")
appx = read("research_helper_130_dead_ends_check_appendix.md")
todo = read("HELPER_TODO.md")
reports = {k: read(f"research_helper_{k}_report.md") for k in
           ["93_panic_leg","95_unlock_ban","97_data_deadline","98_benchmark_recalib","125_breakeven_coverage"]}
corpus = todo + "\n" + "\n".join(reports.values())

bullets = [l for l in appx.splitlines() if l.startswith("- ")]
print(f"appendix bullets={len(bullets)} (83/85合一条;计工单=6: 83,85,93,95,98,125; 97为83/85来源无独立条)")
print(f"DEAD_ENDS chars={len(dead)} sha256={hashlib.sha256(dead.encode()).hexdigest()[:16]} appendix chars={len(appx)}")

# 1) appendix每个数字token须在原结论语料中逐字出现(日期/编号除外单独列)
print("\n[数字逐字核对] token -> 原语料出现次数")
bad = []
for b in bullets:
    for tok in re.findall(r"[+-]?\d+\.\d+%?|[+-]?\d+%", b):
        n = corpus.count(tok) + corpus.count(tok.lstrip("+"))
        print(f"  {tok}: {n}  <- {b[:40]}...")
        if n == 0: bad.append(tok)
for tok in ["43项","15项","28项","未来20日","N≥15000","2021–2026"]:
    print(f"  {tok}: {corpus.count(tok)}  <- 整数/区间token")
print("未在原语料出现的数字:", bad or "无")

# 2) 关键短语逐字核对
phrases = ["判别失败","88 整体降级","不留观察加仓腿","只作风险提示","不正式接入","不过三条件",
           "维持观察不升级","补齐前一律不得升级","直接关闭","误杀不显著","两段同正","去最高3事件仍>0"]
print("\n[关键短语] appendix含 / 原语料含(去空格比)")
norm = lambda s: s.replace(" ","").replace("　","")
for p in phrases:
    print(f"  {p}: appendix={norm(p) in norm(appx)} corpus={norm(p) in norm(corpus)}")

# 3) appendix独有措辞(原结论无)——越界候选,人工判定见report
print("\n[appendix独有措辞检查]")
for p in ["不重试","不再列卡点未测","不再列","证伪","永久","不要再做"]:
    print(f"  {p}: appendix={p in appx} corpus93/95/97/98/125+TODO={p in corpus}")

# 4) 原结论要点在appendix的覆盖/遗漏
print("\n[遗漏检查] 原要点 -> appendix是否含")
for p in ["2026-12-31","预注册首版1格","到期","2.6853","1.63%","1.462%","校正下限","无过线候选","北向","回购","激励"]:
    print(f"  {p}: appendix={p in appx} corpus={p in corpus}")

# 5) DEAD_ENDS原文与appendix的冲突点
print("\n[合并冲突] DEAD_ENDS引言仍列83/85为卡点未测:", "83互动易、85新闻情绪" in dead and "卡点未测" in dead)
print("DEAD_ENDS已含93/95/98/125注记:", {k: (k in dead) for k in ["0.906","-0.2248","0.352%","28项"]})
print("DEAD_ENDS条数行:", [l for l in dead.splitlines() if l.startswith("条数")])

# 6) 生成合并预览: 横幅 + 原文逐字 + appendix逐字(仅追加,不删引言83/85)
banner = ("<!-- 合并预览(第132项,本地生成,未推GitHub,未改research/helper/DEAD_ENDS.md原文件):\n"
          "     下方为DEAD_ENDS.md原文逐字 + 130_dead_ends_check/appendix.md逐字追加。\n"
          "     已知未决: 原文引言仍把83/85列为「卡点未测」,与appendix「直接关闭」并存,正式合并时须二选一改引言。 -->\n\n")
preview = banner + dead.rstrip("\n") + "\n\n" + appx.strip("\n") + "\n"
(BASE / "DEAD_ENDS_merged_preview.md").write_text(preview, encoding="utf-8")
# 校验预览确实逐字包含原文与appendix
assert dead.rstrip("\n") in preview and appx.strip("\n") in preview
print(f"\npreview chars={len(preview)} 逐字包含原文与appendix=True -> DEAD_ENDS_merged_preview.md")
print("VERDICT numbers_all_verbatim=%s new_falsification_numbers=%s" % (not bad, bad or "none"))
