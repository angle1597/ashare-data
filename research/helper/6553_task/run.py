#!/usr/bin/env python3
"""6553: six-line blocker summary table. Prints frozen counts, no new checks."""
rows=[
 ("62","0/30","isST缺口+无16:40落行者","PIT回填源+单写者授权","16:40后C1-C8"),
 ("548","0/30","fin_bs至2026-11-02,四月窗","2027-04-01+新鲜源","窗前备账"),
 ("632","0/30","isST缺口+无公告增量源","isST解封+公告源","新源出现时"),
 ("W4","0/50","可判0天,0.387笔/日","isST解封后计数","每10笔/月末"),
 ("96项","1/20","schedule延迟+fetch抹历史风险","外部dispatch+fetch修复","16:45后核对"),
 ("评分榜","在册2缺版1","逐日采集未接线","12-21起采集落行","12-21 15:00"),
]
for r in rows: print("|".join(r))
print("new_pass_candidate=none formal_pass=0")
