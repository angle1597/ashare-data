#!/usr/bin/env python3
"""5241 548/632临界利率负值幅度构成审计(续5236). 只审计, formal_pass=0.
沿5236公式/输入(四舍五入4位记录值,不重跑引擎): 同窗1431交易日,
等权净0.25/0.5/1%档1.3227/1.2836/1.2087; 篮子中位548 2.0577/1.9259/1.6865,
632 1.6237/1.5274/1.3511; 持仓日145/130, 闲置1286/1301.
临界率 r*=(E/B)^(252/idle)-1, R=B/E(终值比), 对数恒等式:
  L:=ln(1+r*) = -(252/idle)*ln R.   (负号与存在性只来自R>1; idle只缩放幅度)
两反事实分解(基线依赖,明示):
 (A) 终值比=1: L=0, r*=0 -- 无终值比优势则无负临界率,符号100%归R.
 (B) 闲置=等权全窗暴露1431日: L_full=-(252/1431)*lnR, r_full=exp(L_full)-1.
     L = L_full + (L-L_full); 第二项=闲置短于全窗(因145/130持仓日)的年化放大项.
     |L|份额: 全窗项 idle/1431, 放大项 1-idle/1431 (对数口径精确; pp差为反事实差,非加性份额).
     注:换基线(如idle=252)份额即变,故无唯一加性pp归因;乘性恒等式才是无基线事实.
另: 弹性 dL/dlnR=-252/idle; 闲置+100日反事实; 跨池L差Shapley分解(比效应/闲置效应,两序平均,和精确);
池内档间差闲置恒定故100%归终值比. 非alpha声明保留(5236): 比值含暴露/时点/换手基数/单股vs分散差."""
import math

ND, YR = 1431, 252
COSTS = (0.0025, 0.005, 0.01)
EW_NET = {0.0025: 1.3227, 0.005: 1.2836, 0.01: 1.2087}
POOLS = {
    "548": dict(basket={0.0025: 2.0577, 0.005: 1.9259, 0.01: 1.6865}, inv=145, nev=153, ntr=29),
    "632": dict(basket={0.0025: 1.6237, 0.005: 1.5274, 0.01: 1.3511}, inv=130, nev=35, ntr=26),
}
ANCHOR_R = {"548": (-8.30, -7.64, -6.32), "632": (-3.89, -3.31, -2.13)}  # 5236 r* %/yr

def L_of(R, idle): return -(YR / idle) * math.log(R)
def r_of(R, idle): return math.exp(L_of(R, idle)) - 1

print(f"WINDOW 2021-01-04..2026-11-30 days={ND} | L=ln(1+r*)=-(252/idle)*lnR, R=篮子/同档等权净")
res = {}
for tag, p in POOLS.items():
    idle = ND - p["inv"]
    print(f"POOL {tag} events={p['nev']} trades_med={p['ntr']} inv_days={p['inv']} idle_days={idle} "
          f"idle_years={idle/YR:.4f} scale252/idle={YR/idle:.4f} amplif1431/idle={ND/idle:.4f} "
          f"|L|份额 全窗项={idle/ND*100:.2f}% 放大项={(1-idle/ND)*100:.2f}%")
    for c, anch in zip(COSTS, ANCHOR_R[tag]):
        R = p["basket"][c] / EW_NET[c]
        L, r = L_of(R, idle), r_of(R, idle)
        assert abs(round(r * 100, 2) - anch) < 0.005, (tag, c, r)  # 对5236锚
        # 反事实A: R=1
        r_R1 = r_of(1.0, idle); assert r_R1 == 0.0
        # 反事实B: idle=1431(等权全窗)
        L_full, r_full = L_of(R, ND), r_of(R, ND)
        ampl = L - L_full
        assert abs(L_full + ampl - L) < 1e-15
        assert abs(abs(L_full) / abs(L) - idle / ND) < 1e-12
        # 闲置+100日
        r_p100 = r_of(R, idle + 100)
        res[(tag, c)] = dict(R=R, idle=idle, L=L, r=r)
        print(f"POOL {tag} DECOMP c={c*100:g}% R={R:.4f} lnR={math.log(R):+.4f} L={L:+.4f} r*={r*100:+.2f}%/yr | "
              f"反事实R=1: r*=0.00%/yr(符号全归R) | 反事实idle=1431: L_full={L_full:+.4f} r_full={r_full*100:+.2f}%/yr "
              f"放大项log={ampl:+.4f} pp差={(r-r_full)*100:+.2f}pp | "
              f"弹性dL/dlnR={-YR/idle:+.4f}(lnR+0.10=>L{-YR/idle*0.10:+.4f}) idle+100日r*={r_p100*100:+.2f}%/yr({(r_p100-r)*100:+.2f}pp)")
    # 池内档间: idle恒定
    dL = res[(tag, 0.01)]["L"] - res[(tag, 0.0025)]["L"]
    print(f"POOL {tag} TIER_DIFF 1%档-0.25%档 dL={dL:+.4f} dr*={(res[(tag,0.01)]['r']-res[(tag,0.0025)]['r'])*100:+.2f}pp "
          f"闲置贡献=0(恒定{idle}日) 终值比贡献=100%")

for c in COSTS:
    a, b = res[("548", c)], res[("632", c)]
    dL = a["L"] - b["L"]
    # Shapley: 比效应=0.5[(L(Ra,idleb)-L(Rb,idleb))+(L(Ra,idlea)-L(Rb,idlea))]; 闲置效应同理
    ratio_eff = 0.5 * ((L_of(a["R"], b["idle"]) - L_of(b["R"], b["idle"])) +
                       (L_of(a["R"], a["idle"]) - L_of(b["R"], a["idle"])))
    idle_eff = 0.5 * ((L_of(b["R"], a["idle"]) - L_of(b["R"], b["idle"])) +
                      (L_of(a["R"], a["idle"]) - L_of(a["R"], b["idle"])))
    assert abs(ratio_eff + idle_eff - dL) < 1e-15
    print(f"CROSS 548-632 c={c*100:g}% dL={dL:+.4f} dr*={(a['r']-b['r'])*100:+.2f}pp | Shapley 终值比效应={ratio_eff:+.4f}"
          f"({ratio_eff/dL*100:.1f}%) 闲置效应(1286vs1301日)={idle_eff:+.4f}({idle_eff/dL*100:.1f}%) 和验差={abs(ratio_eff+idle_eff-dL):.1e}")

print("CAVEAT 负号/存在性100%归终值比R>1(R=1反事实r*=0),闲置只以252/idle≈0.194~0.196缩放lnR定幅度;"
      "以全窗1431日为基线,|L|中全窗项占89.87%(548)/90.92%(632)、闲置短于全窗的放大项占10.13%/9.08%,"
      "换基线份额即变、无唯一加性pp归因.跨池548更负几乎全归终值比更大,闲置差15日仅贡献1.1~1.6%."
      "输入四舍五入4位,r*末位±0.01pp级;比值含暴露/时点/换手基数/单股vs分散差,非alpha;"
      "多重检验(试次548/632)、2022簇/样本薄、无真OOS、纸面0/30保留")
print("formal_pass=0 (只审计临界率负值幅度构成,无新候选,不升级548/632,不报过线)")
