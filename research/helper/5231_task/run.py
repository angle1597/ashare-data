#!/usr/bin/env python3
"""5231 548/632暴露调整对照敏感性(续5226,5222同窗). 只审计, formal_pass=0.
复用5226记录数字(四舍五入4位,原样引): 同窗2021-01-04~2026-11-30共1431交易日;
等权ALL毛1.3631,漂移换手净0.25/0.5/1%三档1.3227/1.2836/1.2087;
篮子中位548 2.0577/1.9259/1.6865,632 1.6237/1.5274/1.3511;
持仓日548 145/632 130(30种子恒定),闲置1286/1301,f加权有效日当量137.3/124.4;
等权在持仓日复合548 1.4129/632 1.0968,闲置日0.9647/1.2427(乘积还原毛1.3631).
本项只做算术变换,不重跑引擎:
(1)暴露日年化: 终值^(252/暴露日)-1,252交易日=1年(假设口径,明示);
   篮子用持仓日与f加权日当量两口径,等权用1431日及篮子持仓/闲置日子集.
(2)闲置现金计息假设: 年化0%/1%/2%(纯假设,非实测利率),按252日折日息,
   全闲置日整仓NAV计息因子=(1+r)^(闲置日/252)(逐日乘NAV,时点无关,精确);
   f残余现金变体用有效闲置日当量=1431-f加权日当量,近似(忽略残余比例随NAV路径).
(3)比值区间: 篮子计息后终值/等权净(同名义费率档),三费率档x三计息假设共9格取区间,
   及0.5%主档三计息假设区间;另给对等权毛参照.
(4)暴露差分解(log): ln(篮子/等权毛)=ln(篮子/等权持仓日复合)-ln(等权闲置日复合),
   后项即闲置暴露贡献(548躲跌为正/632错涨为负);计息贡献=ln(计息因子).
时点差/f<1/单股顺序vs分散/多重检验等5226保留项不变,比值非alpha."""
import math

ND = 1431            # 同窗交易日(5226)
YR = 252             # 交易日/年,年化假设口径
EW_GROSS = 1.3631
COSTS = (0.0025, 0.005, 0.01)
EW_NET = {0.0025: 1.3227, 0.005: 1.2836, 0.01: 1.2087}
RATES = (0.0, 0.01, 0.02)   # 闲置计息年化假设,非实测
POOLS = {  # 篮子中位三档, 持仓日, f加权日当量, 等权持仓日复合, 等权闲置日复合
    "548": dict(basket={0.0025: 2.0577, 0.005: 1.9259, 0.01: 1.6865},
                inv=145, fw=137.3, ew_inv=1.4129, ew_idle=0.9647, nev=153, ntr=29),
    "632": dict(basket={0.0025: 1.6237, 0.005: 1.5274, 0.01: 1.3511},
                inv=130, fw=124.4, ew_inv=1.0968, ew_idle=1.2427, nev=35, ntr=26),
}
# 5226锚断言: 净对净比三档与拆分乘积(4位输入,容差2e-4)
ANCHOR = {"548": (1.5556, 1.5005, 1.3953), "632": (1.2275, 1.1900, 1.1178)}
for tag, p in POOLS.items():
    assert abs(p["ew_inv"] * p["ew_idle"] - EW_GROSS) < 5e-4, tag
    for c, a in zip(COSTS, ANCHOR[tag]):
        assert abs(p["basket"][c] / EW_NET[c] - a) < 2e-4, (tag, c)

def ann(term, days):
    """暴露日年化: term^(252/days)-1."""
    return term ** (YR / days) - 1

print(f"WINDOW 2021-01-04..2026-11-30 days={ND} years252={ND/YR:.4f} "
      f"EW_gross={EW_GROSS} EW_ann252={ann(EW_GROSS, ND)*100:+.2f}%/yr "
      + " ".join(f"EW_net{c*100:g}%={EW_NET[c]}(ann{ann(EW_NET[c], ND)*100:+.2f}%)" for c in COSTS))
for tag, p in POOLS.items():
    idle = ND - p["inv"]; eff_idle = ND - p["fw"]
    b = p["basket"][0.005]
    print(f"POOL {tag} events={p['nev']} trades_med={p['ntr']} inv_days={p['inv']} idle_days={idle} "
          f"exposure={p['inv']/ND*100:.2f}% fw_day_equiv={p['fw']} eff_exposure={p['fw']/ND*100:.2f}% "
          f"eff_idle_equiv={eff_idle:.1f}")
    print(f"POOL {tag} ANN252 basket@0.5%={b} calendar_ann={ann(b, ND)*100:+.2f}%/yr "
          f"exposure_day_ann(inv{p['inv']}d)={ann(b, p['inv'])*100:+.1f}%/exp-yr "
          f"eff_ann(fw{p['fw']}d)={ann(b, p['fw'])*100:+.1f}%/exp-yr | "
          f"EW_on_inv_days={p['ew_inv']} ann={ann(p['ew_inv'], p['inv'])*100:+.1f}%/exp-yr "
          f"EW_on_idle_days={p['ew_idle']} ann={ann(p['ew_idle'], idle)*100:+.2f}%/yr "
          f"EW_all_ann={ann(EW_GROSS, ND)*100:+.2f}%/yr")
    print(f"POOL {tag} LOG_PER_DAY basket_inv={math.log(b)/p['inv']*10000:+.1f}bp/d "
          f"EW_inv_days={math.log(p['ew_inv'])/p['inv']*10000:+.1f}bp/d "
          f"EW_idle_days={math.log(p['ew_idle'])/idle*10000:+.2f}bp/d "
          f"EW_all={math.log(EW_GROSS)/ND*10000:+.2f}bp/d")
    # 闲置计息: 全闲置日(精确)与f残余变体(近似)
    for r in RATES:
        fac = (1 + r) ** (idle / YR); fac_eff = (1 + r) ** (eff_idle / YR)
        print(f"POOL {tag} IDLE_INT r={r*100:g}%/yr(假设) factor_idle={fac:.4f} "
              f"basket@0.5%_adj={b*fac:.4f} ratio_vs_EWnet0.5%={b*fac/EW_NET[0.005]:.4f} "
              f"ratio_vs_EWgross={b*fac/EW_GROSS:.4f} | eff_variant factor={fac_eff:.4f} "
              f"adj={b*fac_eff:.4f} ratio_vs_EWnet0.5%={b*fac_eff/EW_NET[0.005]:.4f}")
    # 比值区间: 3费率档 x 3计息假设(全闲置日口径),对同档等权净
    grid = {(c, r): p["basket"][c] * (1 + r) ** (idle / YR) / EW_NET[c]
            for c in COSTS for r in RATES}
    for c in COSTS:
        print(f"POOL {tag} RATIO_GRID c={c*100:g}% " +
              " ".join(f"r{r*100:g}%={grid[(c, r)]:.4f}" for r in RATES))
    lo, hi = min(grid.values()), max(grid.values())
    main = [grid[(0.005, r)] for r in RATES]
    print(f"POOL {tag} RATIO_INTERVAL 9格(3费率x3计息,vs同档EW净)=[{lo:.4f},{hi:.4f}] "
          f"主档0.5%三计息=[{min(main):.4f},{max(main):.4f}] "
          f"计息2%抬升比值@0.5%={main[2]-main[0]:+.4f}")
    # 暴露差log分解(对等权毛,0.5%档)
    tot = math.log(b / EW_GROSS); sel = math.log(b / p["ew_inv"]); expo = -math.log(p["ew_idle"])
    assert abs(sel + expo - tot) < 5e-4
    print(f"POOL {tag} DECOMP ln(basket/EWgross)={tot:+.4f} = ln(basket/EW_inv_days)={sel:+.4f} "
          f"+ idle_exposure_contrib(-ln EW_idle)={expo:+.4f} "
          f"(占总log {expo/tot*100:+.1f}%) | counterfactual_idle_earns_EW: "
          f"basket*EW_idle={b*p['ew_idle']:.4f} ratio_vs_EWgross={b/p['ew_inv']:.4f} "
          f"| idle_int2%_log_contrib={math.log((1.02)**(idle/YR)):+.4f}")

print("CAVEAT 暴露日年化把约一成天数的单股顺序收益外推到252暴露日/年,不可实现(信号稀缺,非连续可投),"
      "只作暴露口径对照;闲置计息0/1/2%为假设非实测利率,全闲置日因子精确、f残余变体近似;"
      "输入为5226四舍五入4位记录值,末位±0.0001级;时点差(篮子开盘买vs等权收盘对收盘含en全日)、"
      "换手基数差、单股vs分散、多重检验(试次548/632)、2022簇/样本薄、无真OOS、纸面0/30等保留不变,比值非alpha")
print("formal_pass=0 (只审计暴露调整敏感性,无新候选,不升级548/632,不报过线)")
