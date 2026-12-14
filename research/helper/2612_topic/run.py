#!/usr/bin/env python3
"""2612 申万累计覆盖更新含第4批: 合并2607(2565/2582/2590/2595/2599) + 2604第4批500, 重算累计. 诊断非回测."""
import json, math, os
HERE=os.path.dirname(os.path.abspath(__file__))
# 2607 cumulative (source: research/helper/2607_topic/results.json, PAT拉取核对)
prev=dict(attempted=1200,http200=1118,with_sw=923,still_disconnected=82,empty=107,other=88,
          active_attempted=1092,active_http200=1012,active_with=923,
          nonactive_attempted=108,nonactive_http200=106,nonactive_with=0)
# 2604 batch4 (source: research/helper/2604_topic/results.json/report.md)
b4=dict(attempted=500,http200=387,with_sw=314,still_disconnected=113,empty=36,other=37,
        active_attempted=457,active_http200=351,active_with=314)
b4['nonactive_attempted']=b4['attempted']-b4['active_attempted']  # 43
b4['nonactive_http200']=b4['http200']-b4['active_http200']        # 36
b4['nonactive_with']=b4['with_sw']-b4['active_with']              # 0
assert b4['with_sw']+b4['empty']+b4['other']==b4['http200']==387
assert prev['with_sw']+prev['empty']+prev['other']==prev['http200']
# 2604 frame.overlap_prior=0 (与done600+试点+第2+第3批重叠0), 故直接相加不重复计数
cum={k:prev[k]+b4[k] for k in prev}
cum['gap']=cum['attempted']-cum['with_sw']
cum['active_gap']=cum['active_attempted']-cum['active_with']
cum['active_still_disconnected']=cum['active_attempted']-cum['active_http200']
cum['active_no_sw_of_http200']=cum['active_http200']-cum['active_with']
assert cum['still_disconnected']+cum['empty']+cum['other']==cum['gap']
assert cum['active_still_disconnected']+cum['active_no_sw_of_http200']==cum['active_gap']
def wilson(k,n,z=1.96):
    if n==0: return [0.0,0.0]
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(max(0,c-h),4),round(min(1,c+h),4)]
def cov(k,n):
    return dict(k=k,n=n,rate=round(k/n,4) if n else 0,wilson95=wilson(k,n),
                need_for_90pct=max(0,math.ceil(0.9*n-1e-9)-k),pp_gap_to_90=round((0.9-k/n)*100,2) if n else None)
coverage=dict(
 with_of_attempted=cov(cum['with_sw'],cum['attempted']),
 with_of_http200=cov(cum['with_sw'],cum['http200']),
 with_of_active_attempted=cov(cum['active_with'],cum['active_attempted']),
 with_of_active_http200=cov(cum['active_with'],cum['active_http200']),
 with_of_nonactive_http200=cov(cum['nonactive_with'],cum['nonactive_http200']),
 http200_of_attempted=cov(cum['http200'],cum['attempted']))
gap_shares={k:round(cum[k]/cum['gap'],4) for k in ('still_disconnected','empty','other')}
remaining=dict(panel=3446,attempted_cumulative=cum['attempted'],done600_excluded=600,
 not_in_cumulative=3446-cum['attempted'],arithmetic_untouched=3446-600-cum['attempted'],
 task_caliber=3446-600-cum['attempted']+200,
 note="task_caliber=算术未触及+试点200重复计数(承2607纠正口径); not_in含done600其覆盖未核实")
assert remaining['arithmetic_untouched']==1146 and remaining['task_caliber']==1346  # 与2604 remaining一致
upper=dict(attempted_if_all_still_rescued_with=round((cum['with_sw']+cum['still_disconnected'])/cum['attempted'],4),
 active_attempted_if_all_still_rescued_with=round((cum['active_with']+cum['active_still_disconnected'])/cum['active_attempted'],4))
res=dict(prev2607=prev,batch4_2604=b4,cumulative=cum,coverage=coverage,gap_shares=gap_shares,
 remaining=remaining,upper_bounds=upper,formal_pass=0,
 kind="申万累计覆盖更新含第4批诊断, 非回测",trials="configs=1 backtest=0 params=0")
lines=[]
lines.append(f"CUMULATIVE attempted={cum['attempted']} http200={cum['http200']} with_sw={cum['with_sw']} gap={cum['gap']} still_disconnected={cum['still_disconnected']} empty={cum['empty']} other={cum['other']}")
lines.append(f"GAP_SHARES still_disconnected={gap_shares['still_disconnected']} empty={gap_shares['empty']} other={gap_shares['other']}")
lines.append(f"ACTIVE active_attempted={cum['active_attempted']} active_http200={cum['active_http200']} active_with={cum['active_with']} active_gap={cum['active_gap']} active_still_disconnected={cum['active_still_disconnected']} active_no_sw_of_http200={cum['active_no_sw_of_http200']}")
lines.append(f"NONACTIVE attempted={cum['nonactive_attempted']} http200={cum['nonactive_http200']} with_sw={cum['nonactive_with']}")
for name,c in coverage.items():
    lines.append(f"COV {name} {c['k']}/{c['n']}={c['rate']} wilson95={c['wilson95']} need_for_90pct={c['need_for_90pct']} pp_gap_to_90={c['pp_gap_to_90']}")
lines.append(f"REMAINING panel=3446 attempted{cum['attempted']} not_in_cumulative={remaining['not_in_cumulative']} arithmetic_untouched={remaining['arithmetic_untouched']} task_caliber={remaining['task_caliber']} done600_coverage=未核实")
lines.append(f"UPPER attempted_if_all_still_rescued_with={upper['attempted_if_all_still_rescued_with']} active_attempted_if_all_still_rescued_with={upper['active_attempted_if_all_still_rescued_with']}")
lines.append("DONE formal_pass=0")
out="\n".join(lines)+"\n"
open(os.path.join(HERE,"output.txt"),"w").write(out)
json.dump(res,open(os.path.join(HERE,"results.json"),"w"),ensure_ascii=False,indent=1)
print(out,end="")
