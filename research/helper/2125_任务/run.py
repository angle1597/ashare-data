#!/usr/bin/env python3
"""2125 W4观察退役条件收口:汇总2120/2114/2110/2117/92原文,自包含checks+算术.
不扫阈值、不换分半、不报过线;常量逐项标注出处,缺口标未核实."""
import math

# --- 源常量(出处见行尾) ---
# 2120 output.txt LINE2120/VERDICT2120
odd = dict(med=2.1283, seg=(1.8440,1.1216), p10=1.7870, incr=1.3869, boot_p10=0.9873, score=4)
even= dict(med=1.6787, seg=(1.8086,0.9316), p10=1.4756, incr=0.7368, boot_p10=0.8774, score=3)
full_med, full_2026 = 3.7996, 0.9424          # 2120 CELL FULL flat0.005
# 2114 output.txt MSENS/VERDICT2114
bonf = {482:(0.024099,0.088894), 2086:(0.104295,0.384715)}  # (点,CI上界)
# 92原文(/tmp/HELPER_TODO.md第147行):满50笔净均值<0.005退役、>=0.01且周t>2维持观察
n92, retire_lt, keep_ge, keep_t_gt = 50, 0.005, 0.01, 2
# 2117:滑点中位>0.15%降级(有效腿>=30且买卖各>=10,沿1665;W4层补同线=操作借用未核实)
slip_line, slip_min_legs, slip_min_side = 0.0015, 30, 10
# 2117判停:填充/可执行Wilson上界<90%判停,点<95%审计;里程碑30/43/97/385
exec_thr, audit_lt, milestones = 0.90, 0.95, (30,43,97,385)
# 2117频率(2113:1431日)
freq_band, freq_seq = 247/1431, 150/1431      # W4全band信号/顺序单票 每日

def lines(d):  # 2120五线原样重判(阈值跑前定死,不扫)
    return [d["med"]>1.44, d["seg"][0]>1 and d["seg"][1]>1, d["p10"]>1,
            d["incr"]>0.2, d["boot_p10"]>1]

def verdict92(mean, wk_t, n):
    if n < n92: return "未满50只记录不判定"
    if mean < retire_lt: return "退役"
    if mean >= keep_ge and wk_t > keep_t_gt: return "维持观察"
    return "中间区:92原文未规定(未核实,不扩写)"

def wilson(k,n,z=1.96):
    p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return c-h, c+h

print("SRC2120 odd_med=%.4f score=%d/5 boot_p10=%.4f even_med=%.4f score=%d/5 seg24_26=%.4f boot_p10=%.4f full_med=%.4f full_2026=%.4f"
      %(odd["med"],odd["score"],odd["boot_p10"],even["med"],even["score"],even["seg"][1],even["boot_p10"],full_med,full_2026))
print("SRC2114 bonf_m482=%.6f ci_hi=%.6f bonf_m2086=%.6f ci_hi=%.6f"%(bonf[482][0],bonf[482][1],bonf[2086][0],bonf[2086][1]))
print("SRC92 n=%d retire_mean_lt=%.3f keep_mean_ge=%.3f_and_wkt_gt=%d band=[0.96,0.97] rp60<=0.5 hold1d cost0.5%% from=2026-12-14"%(n92,retire_lt,keep_ge,keep_t_gt))
print("SRC2117 slip_median_gt=%.4f downgrade min_legs=%d buy_sell_each>=%d exec_wilson_hi_lt=%.2f stop audit_point_lt=%.2f milestones=%s"
      %(slip_line,slip_min_legs,slip_min_side,exec_thr,audit_lt,"/".join(map(str,milestones))))
print("SRC2110 readiness live_0925_workflow=NO first_min_extractor=NO w4_leg_recorder=NO w4_own_kill_line_in_1665=NO checks33/33 (2115已补记录器脚本干跑,未装工作流未真抓取,见2115行)")
# 纸面样本天数(下界,同日相关设计效应未核实)
for n in (30,43,50,97,385):
    print("DAYS n=%d band=%.1f seq=%.1f"%(n, n/freq_band, n/freq_seq))
# 92判定分区演示(构造值,只验逻辑不判真实样本;真实纸面样本=0笔未核实)
for mean,t in [(0.004,3.0),(0.005,3.0),(0.009,3.0),(0.010,2.0),(0.010,2.1),(0.020,1.0)]:
    print("ZONE92 mean=%.3f wk_t=%.1f n=50 -> %s"%(mean,t,verdict92(mean,t,50)))
print("ZONE92 n=49 mean=0.020 wk_t=3.0 -> %s"%verdict92(0.020,3.0,49))
# 2117 Wilson判停边界复算(W4适用同一执行线,分腿不合并)
for n in milestones:
    stop=max([k for k in range(n+1) if wilson(k,n)[1]<exec_thr], default=-1)
    ok=min([k for k in range(n+1) if wilson(k,n)[0]>=exec_thr], default=None)
    print("WILSON2117 n=%d stop_if_success<=%d ok_if_success>=%s"%(n,stop,ok))
gaps=["92中间区[0.005,0.01)及>=0.01但周t<=2动作未规定",
      "92净均值分子口径(全band信号vs顺序单票成交)未核实,127/152曾标须二选一",
      "92周t周数/聚合口径未核实(50笔跨周数随频率变)",
      "W4滑点线2110(1665未给不许借)vs2117(补0.15%借用线)冲突未裁定",
      "滑点真实水平/冲击/排队未核实,纸面样本0笔,记录器未装工作流未真抓取",
      "填充/可执行90%/95%为操作容忍线无收益实证(2117自标未核实)",
      "退市覆盖/isST戳义/宇宙构建时点沿2120未核实",
      "维持观察的升级路径:2120后无新预注册证据不得升级,新证据标准未核实"]
for i,g in enumerate(gaps,1): print("GAP%d %s"%(i,g))
checks={
 "odd_4of5_L5_fail": lines(odd)==[True,True,True,True,False] and sum(lines(odd))==odd["score"],
 "even_3of5_L2L5_fail": lines(even)==[True,False,True,True,False] and sum(lines(even))==even["score"],
 "both_not_5of5_no_pass": sum(lines(odd))<5 and sum(lines(even))<5,
 "bonf2086_nonsig": bonf[2086][0]>0.05,
 "bonf482_ci_hi_nonsig": bonf[482][1]>0.05,
 "zone92_retire": verdict92(0.004,3.0,50)=="退役",
 "zone92_keep": verdict92(0.010,2.1,50)=="维持观察",
 "zone92_mid_undefined": "未规定" in verdict92(0.009,3.0,50) and "未规定" in verdict92(0.010,2.0,50),
 "zone92_under50_no_judge": "不判定" in verdict92(0.020,3.0,49),
 "days50_band_lt_seq": 50/freq_band < 50/freq_seq,
 "wilson97_stop81_ok94": max(k for k in range(98) if wilson(k,97)[1]<0.90)==81
                          and min(k for k in range(98) if wilson(k,97)[0]>=0.90)==94,
 "gaps_ge6": len(gaps)>=6,
}
for k,v in checks.items(): print("CHECK %s %s"%(k,"PASS" if v else "FAIL"))
print("CHECKS2125 %d/%d PASS"%(sum(checks.values()),len(checks)))
print("VERDICT2125 W4=观察/纸面(不上调不报过线);退役触发=92满50净均值<0.005 或 2117执行判停(滑点线冲突未裁定前只记录);维持=92满50净均值>=0.01且周t>2且执行未判停;中间区未规定不扩写;trials=0")
