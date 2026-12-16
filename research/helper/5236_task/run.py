#!/usr/bin/env python3
"""5236 548/632闲置计息临界利率审计(续5231). 只审计, formal_pass=0.
复用5231/5226记录数字(四舍五入4位,原样引,不重跑引擎): 同窗2021-01-04~2026-11-30共1431交易日;
等权ALL毛1.3631,漂移换手净0.25/0.5/1%三档1.3227/1.2836/1.2087;
篮子中位548 2.0577/1.9259/1.6865,632 1.6237/1.5274/1.3511;
持仓日548 145/632 130,闲置1286/1301,f加权有效日当量137.3/124.4(有效闲置当量1293.7/1306.6);
等权持仓日复合548 1.4129/632 1.0968,闲置日0.9647/1.2427.
计息口径沿5231: 全闲置日整仓NAV按252日折息,因子=(1+r)^(idle/252),r为年化假设率(可为负,>-100%);
f残余变体以有效闲置日当量替代idle(近似).
求两组临界r(解析式+二分法数值验,容差1e-10):
(1)比值=1临界(各费率档,对同档等权净): B_c*(1+r)^(idle/252)=EWnet_c
   => r*=(EWnet_c/B_c)^(252/idle)-1. B_c>EWnet_c故r*<0: 闲置现金须被课以负息才抹平比值.
   附@0.5%对等权毛参照(与5231 log分解同基).
(2)暴露差抵消临界(@0.5%对等权毛分解,5231): 闲置暴露贡献expo=-ln(EW_idle),
   计息log贡献=(idle/252)*ln(1+r); 抵消即expo+计息log=0
   => (1+r)^(idle/252)=EW_idle => r**=EW_idle^(252/idle)-1,
   恒等于等权在闲置日的252日年化(5231已报-0.70%/+4.30%,此处作恒等校验).
   548 expo>0(躲跌)故r**<0;632 expo<0(错涨)故r**>0,须正计息才补回错过的闲置日等权涨幅.
另报: r=0/1/2%假设下计息log对|expo|的覆盖率、临界r距0%/2%假设端的距离(pp).
临界r只是把5231比值区间反解为利率标尺,不构成alpha证据;时点差/换手基数差/单股vs分散/
多重检验/2022簇/样本薄/无真OOS/纸面0/30等保留不变."""
import math

ND = 1431
YR = 252
EW_GROSS = 1.3631
COSTS = (0.0025, 0.005, 0.01)
EW_NET = {0.0025: 1.3227, 0.005: 1.2836, 0.01: 1.2087}
POOLS = {
    "548": dict(basket={0.0025: 2.0577, 0.005: 1.9259, 0.01: 1.6865},
                inv=145, fw=137.3, ew_inv=1.4129, ew_idle=0.9647, nev=153, ntr=29),
    "632": dict(basket={0.0025: 1.6237, 0.005: 1.5274, 0.01: 1.3511},
                inv=130, fw=124.4, ew_inv=1.0968, ew_idle=1.2427, nev=35, ntr=26),
}
ANCHOR = {"548": (1.5556, 1.5005, 1.3953), "632": (1.2275, 1.1900, 1.1178)}  # 5226净对净比
for tag, p in POOLS.items():
    assert abs(p["ew_inv"] * p["ew_idle"] - EW_GROSS) < 5e-4, tag
    for c, a in zip(COSTS, ANCHOR[tag]):
        assert abs(p["basket"][c] / EW_NET[c] - a) < 2e-4, (tag, c)

def bisect(f, lo=-0.999999, hi=10.0, tol=1e-13):
    """f单调递增且f(lo)<0<f(hi)时二分求根."""
    flo, fhi = f(lo), f(hi)
    assert flo < 0 < fhi, (flo, fhi)
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)

print(f"WINDOW 2021-01-04..2026-11-30 days={ND} years252={ND/YR:.4f} EW_gross={EW_GROSS} "
      + " ".join(f"EW_net{c*100:g}%={EW_NET[c]}" for c in COSTS)
      + " | 计息因子=(1+r)^(idle/252),r年化假设(可负)")
for tag, p in POOLS.items():
    idle = ND - p["inv"]; eff_idle = ND - p["fw"]
    print(f"POOL {tag} events={p['nev']} trades_med={p['ntr']} inv_days={p['inv']} idle_days={idle} "
          f"eff_idle_equiv={eff_idle:.1f} EW_inv_days={p['ew_inv']} EW_idle_days={p['ew_idle']}")
    # (1) 比值=1临界r,各费率档对同档等权净
    for c in COSTS:
        B, E = p["basket"][c], EW_NET[c]
        r_star = (E / B) ** (YR / idle) - 1
        r_num = bisect(lambda r: B * (1 + r) ** (idle / YR) / E - 1)
        r_eff = (E / B) ** (YR / eff_idle) - 1
        ratio_chk = B * (1 + r_star) ** (idle / YR) / E
        assert abs(r_star - r_num) < 1e-10 and abs(ratio_chk - 1) < 1e-12, (tag, c)
        print(f"POOL {tag} CRIT_RATIO1 c={c*100:g}% basket={B} EWnet={E} ratio_r0={B/E:.4f} "
              f"r*={(r_star)*100:+.2f}%/yr (解析) 数值验r={r_num*100:+.4f}% 差={abs(r_star-r_num):.2e} "
              f"代回比值={ratio_chk:.12f} | f残余变体r*={r_eff*100:+.2f}%/yr | "
              f"距r=0假设端={0-r_star*100:.2f}pp 距r=2%端={2-r_star*100:.2f}pp")
    # 附:@0.5%对等权毛(5231 log分解同基,总log超额归零临界)
    B = p["basket"][0.005]
    r_gross = (EW_GROSS / B) ** (YR / idle) - 1
    r_gross_num = bisect(lambda r: B * (1 + r) ** (idle / YR) / EW_GROSS - 1)
    assert abs(r_gross - r_gross_num) < 1e-10
    print(f"POOL {tag} CRIT_RATIO1_GROSS c=0.5% basket={B} EWgross={EW_GROSS} ratio_r0={B/EW_GROSS:.4f} "
          f"r*={r_gross*100:+.2f}%/yr 数值验差={abs(r_gross-r_gross_num):.2e}")
    # (2) 暴露差log抵消临界r
    expo = -math.log(p["ew_idle"]); tot = math.log(B / EW_GROSS); sel = math.log(B / p["ew_inv"])
    assert abs(sel + expo - tot) < 5e-4
    r_off = p["ew_idle"] ** (YR / idle) - 1
    r_off_num = bisect(lambda r: expo + (idle / YR) * math.log1p(r))
    r_off_eff = p["ew_idle"] ** (YR / eff_idle) - 1
    resid = expo + (idle / YR) * math.log1p(r_off)
    assert abs(r_off - r_off_num) < 1e-10 and abs(resid) < 1e-12, tag
    print(f"POOL {tag} CRIT_EXPO_OFFSET ln_total={tot:+.4f} sel={sel:+.4f} expo(-lnEW_idle)={expo:+.4f} "
          f"r**={r_off*100:+.2f}%/yr (解析=EW闲置日年化) 数值验r={r_off_num*100:+.4f}% 差={abs(r_off-r_off_num):.2e} "
          f"代回expo+计息log={resid:+.2e} | f残余变体r**={r_off_eff*100:+.2f}%/yr")
    for r in (0.0, 0.01, 0.02):
        ilog = (idle / YR) * math.log1p(r)
        cover = ilog / abs(expo) * 100 if expo != 0 else float("nan")
        print(f"POOL {tag} EXPO_COVER r={r*100:g}%/yr(假设) 计息log={ilog:+.4f} "
              f"expo+计息log={expo+ilog:+.4f} |计息log|/|expo|={cover:.1f}% "
              f"({'同号叠加非抵消' if expo > 0 and r > 0 else '反号抵消' if expo < 0 and r > 0 else '零计息'})")

print("CAVEAT 临界r为5231比值/log分解的反解标尺:比值=1临界r两池三档全为负(-8.30%~-2.13%/yr),"
      "即r>=0的任何闲置计息假设下比值恒>1,比值>1不依赖计息假设;但比值本身含暴露差/时点差/"
      "换手基数差/单股vs分散,非alpha.暴露抵消临界548为负(躲跌收益须负息才抹平)、632为+4.30%/yr"
      "(高于5231的0~2%假设带,2%计息log仅覆盖|expo|约47%).输入为5231/5226四舍五入4位记录值,"
      "临界r末位约±0.01pp级;真实可得闲置利率/计息摩擦未核实;多重检验(试次548/632)、2022簇/"
      "样本薄、无真OOS、纸面0/30保留不变")
print("formal_pass=0 (只审计闲置计息临界利率,无新候选,不升级548/632,不报过线)")
