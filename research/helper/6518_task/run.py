rows=[
 ("62 burst-day冷票","PIT isST/amount缺口22336行解封(新源过2824验收,6498)+16:40逐日落行接线(6517)","未核实(解封日未知)","0/30 HOLD","滑点kill:中位单边>0.15%;@1%成本1.0177 ex-sh605058 0.9544"),
 ("548 epsTTM负转正x低位冷票","fin_bs新鲜披露(pubDate>2026-11-02增量源,6496无)+四月披露窗","2027-04-01(距104天,6508)","0/30 HOLD","58.48%披露在4月;10日+50%命中0.65%"),
 ("632 中标后增持计划x低位冷票","PIT isST缺口解封+日更公告增量源(6513无可核实源)","未核实","0/30 HOLD","滑点容忍薄:临界约0.070%,>0.035%只标记")]
for r in rows: print("candidate",r[0],"| unblock:",r[1],"| earliest:",r[2],"| paper:",r[3],"| note:",r[4])
print("common: none is a ten-day doubling picker; all paper-only; no real money before 30 counted legs + slippage judge")
print("verdict: 三候选解封条件总表已列62/632待isST解封548待2027-04四月窗全HOLD 0/30,formal_pass=0")
print("formal_pass=0")
