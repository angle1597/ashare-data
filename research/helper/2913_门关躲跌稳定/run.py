#!/usr/bin/env python3
"""2913 门关躲跌逐年稳定性：只用 2909 output.txt 已有逐年数字做集中度/剔年/奇偶一致性诊断。
不重跑引擎、不改门规则、不扫阈值。输入优先读 ../prior/2909_躲跌门状态_output.txt 的
GATE_SPLIT / STATE_ALL 行；文件缺失时用下方逐字转录值（源同上，4位小数）。"""
import re, os, sys
from collections import defaultdict

YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
GROUPS = ["FULL1", "ODD", "EVEN"]

# 转录兜底：2909 output.txt GATE_SPLIT gate_closed_mean / empty_mean / gate_closed_days_med / gate_closed_perday
# 及 STATE_ALL gate_closed_eqwlog（全区间门关等权log，种子无关）
FALLBACK = {
 ("FULL1","FULL"): dict(gate=0.2047, empty=0.2457, days=400, perday=0.00051, state=-0.2608),
 ("FULL1",2021): dict(gate=-0.0639, empty=-0.0703, days=60, perday=-0.00106, state=0.1186),
 ("FULL1",2022): dict(gate=0.0137, empty=0.0223, days=56, perday=0.00024, state=0.0035),
 ("FULL1",2023): dict(gate=-0.0150, empty=-0.0029, days=81, perday=-0.00018, state=0.0254),
 ("FULL1",2024): dict(gate=0.1927, empty=0.1819, days=79, perday=0.00244, state=-0.2871),
 ("FULL1",2025): dict(gate=-0.0614, empty=-0.0614, days=33, perday=-0.00186, state=0.0612),
 ("FULL1",2026): dict(gate=0.1385, empty=0.1760, days=91, perday=0.00152, state=-0.1824),
 ("ODD","FULL"): dict(gate=0.1991, empty=0.2078, days=398, perday=0.0005, state=-0.2794),
 ("ODD",2021): dict(gate=-0.0737, empty=-0.0513, days=58, perday=-0.00127, state=0.1232),
 ("ODD",2022): dict(gate=-0.0081, empty=-0.0029, days=56, perday=-0.00015, state=-0.0380),
 ("ODD",2023): dict(gate=-0.0215, empty=-0.0093, days=71, perday=-0.0003, state=0.0254),
 ("ODD",2024): dict(gate=0.1800, empty=0.1276, days=79, perday=0.00228, state=-0.2509),
 ("ODD",2025): dict(gate=-0.0488, empty=-0.0530, days=37, perday=-0.00132, state=0.0455),
 ("ODD",2026): dict(gate=0.1713, empty=0.1967, days=98, perday=0.00175, state=-0.1845),
 ("EVEN","FULL"): dict(gate=0.1434, empty=0.1719, days=405, perday=0.00035, state=-0.2044),
 ("EVEN",2021): dict(gate=-0.0507, empty=-0.0861, days=60, perday=-0.00084, state=0.1133),
 ("EVEN",2022): dict(gate=0.0030, empty=0.0528, days=54, perday=0.00005, state=0.0422),
 ("EVEN",2023): dict(gate=0.0144, empty=0.0200, days=86, perday=0.00017, state=0.0265),
 ("EVEN",2024): dict(gate=0.0885, empty=0.0648, days=79, perday=0.00112, state=-0.2780),
 ("EVEN",2025): dict(gate=-0.0488, empty=-0.0564, days=35, perday=-0.00139, state=0.0570),
 ("EVEN",2026): dict(gate=0.1370, empty=0.1767, days=91, perday=0.00151, state=-0.1655),
}

def load():
    here = os.path.dirname(os.path.abspath(__file__))
    cand = [os.path.join(here, "..", "prior", "2909_躲跌门状态_output.txt"),
            os.path.join(here, "2909_躲跌门状态_output.txt")]
    path = next((p for p in cand if os.path.exists(p)), None)
    if path is None:
        print("SOURCE fallback_transcribed_from_2909_output (prior file not found)")
        return dict(FALLBACK)
    data = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"(GATE_SPLIT|STATE_ALL) (FULL1|ODD|EVEN) (FULL|\d{4}) (.*)", line)
        if not m:
            continue
        kind, grp, per, rest = m.groups()
        per = "FULL" if per == "FULL" else int(per)
        kv = dict(re.findall(r"(\w+)=(-?[\d.]+(?:e-?\d+)?)", rest))
        d = data.setdefault((grp, per), {})
        if kind == "GATE_SPLIT":
            d.update(gate=float(kv["gate_closed_mean"]), empty=float(kv["empty_mean"]),
                     days=int(float(kv["gate_closed_days_med"])),
                     perday=float(kv["gate_closed_perday"]))
        else:
            d["state"] = float(kv["gate_closed_eqwlog"])
    # 与转录值逐项核对（防解析错位）
    for k, v in FALLBACK.items():
        for f in ("gate", "empty", "state"):
            assert abs(data[k][f] - v[f]) < 5e-5, (k, f, data[k][f], v[f])
    print(f"SOURCE parsed {os.path.normpath(path)} GATE_SPLIT+STATE_ALL rows={len(data)} crosscheck_vs_transcribed=OK")
    return data

def sgn(x):
    return "+" if x > 0 else ("-" if x < 0 else "0")

def main():
    D = load()
    print("NOTE inputs are 4-decimal rounded means from 2909; sums may differ from FULL by <=0.001 rounding")
    for g in GROUPS:
        full = D[(g, "FULL")]["gate"]
        ys = {y: D[(g, y)]["gate"] for y in YEARS}
        tot_y = sum(ys.values())
        pos = sum(v for v in ys.values() if v > 0)
        neg = sum(v for v in ys.values() if v < 0)
        abssum = sum(abs(v) for v in ys.values())
        ranked = sorted(ys.items(), key=lambda kv: -kv[1])
        top1y, top1v = ranked[0]; top2 = ranked[:2]
        hhi_abs = sum((abs(v) / abssum) ** 2 for v in ys.values())
        print(f"\n== {g} gate_closed_mean FULL={full:+.4f} sum_years={tot_y:+.4f} round_diff={tot_y-full:+.4f} "
              f"empty_FULL={D[(g,'FULL')]['empty']:+.4f} gate_days_med={D[(g,'FULL')]['days']}")
        for y in YEARS:
            d = D[(g, y)]
            print(f"YEAR {g} {y} gate={d['gate']:+.4f} share_of_FULL={d['gate']/full*100:+.1f}% "
                  f"share_of_pos_years={d['gate']/pos*100 if d['gate']>0 else 0:+.1f}% "
                  f"share_of_abs={abs(d['gate'])/abssum*100:.1f}% days_med={d['days']} perday={d['perday']:+.5f} "
                  f"empty={d['empty']:+.4f}")
        print(f"CONC {g} pos_years_sum={pos:+.4f} neg_years_sum={neg:+.4f} abs_sum={abssum:.4f} "
              f"n_pos_years={sum(1 for v in ys.values() if v>0)}/6 n_neg_years={sum(1 for v in ys.values() if v<0)}/6 "
              f"HHI_abs={hhi_abs:.4f} eff_years_abs={1/hhi_abs:.2f}")
        print(f"CONC {g} top1={top1y} {top1v:+.4f} top1_share_FULL={top1v/full*100:.1f}% top1_share_pos={top1v/pos*100:.1f}% "
              f"top2={'+'.join(str(y) for y,_ in top2)} {sum(v for _,v in top2):+.4f} "
              f"top2_share_FULL={sum(v for _,v in top2)/full*100:.1f}% top2_share_pos={sum(v for _,v in top2)/pos*100:.1f}%")
        for drop in ([2024], [2026], [2024, 2026], [top1y]):
            rest = full - sum(ys[y] for y in drop)
            print(f"DROP {g} drop={'+'.join(map(str,drop))} rest_gate={rest:+.4f} sign={sgn(rest)} "
                  f"rest_share_of_FULL={rest/full*100:+.1f}%")
        # 2024 专问（任务指定）
        print(f"Q2024 {g} gate2024={ys[2024]:+.4f} share_FULL={ys[2024]/full*100:.1f}% "
              f"ex2024={full-ys[2024]:+.4f} ex2024_sign={sgn(full-ys[2024])} "
              f"empty2024_share_emptyFULL={D[(g,2024)]['empty']/D[(g,'FULL')]['empty']*100:.1f}%")
        # 两段
        s1 = sum(ys[y] for y in (2021, 2022, 2023)); s2 = sum(ys[y] for y in (2024, 2025, 2026))
        print(f"SEG {g} 2021-23_gate={s1:+.4f} 2024-26_gate={s2:+.4f}")
        # 全区间门关状态（种子无关）：若门关日全空仓的躲跌潜力 = -state
        st_full = -D[(g, "FULL")]["state"]
        st = {y: -D[(g, y)]["state"] for y in YEARS}
        print(f"STATE {g} all_gate_days_dodge_potential_FULL={st_full:+.4f} sum_years={sum(st.values()):+.4f} "
              + " ".join(f"{y}={st[y]:+.4f}" for y in YEARS))
        print(f"STATE {g} 2024_share={st[2024]/st_full*100:.1f}% ex2024={st_full-st[2024]:+.4f} sign={sgn(st_full-st[2024])} "
              f"2024+2026_share={(st[2024]+st[2026])/st_full*100:.1f}% ex2024_2026={st_full-st[2024]-st[2026]:+.4f}")
        # 捕获率：实际空仓门关贡献 / 全门关日潜力（仅潜力为正年可读）
        for y in YEARS:
            if st[y] > 0.01:
                print(f"CAPTURE {g} {y} actual_gate={ys[y]:+.4f} potential={st[y]:+.4f} capture={ys[y]/st[y]*100:.1f}%")
    # 奇偶一致性
    print("\n== ODD/EVEN sign consistency (gate_closed_mean)")
    unanimous = 0
    for y in YEARS:
        signs = {g: sgn(D[(g, y)]["gate"]) for g in GROUPS}
        agree_oe = signs["ODD"] == signs["EVEN"]
        unan = len(set(signs.values())) == 1
        unanimous += unan
        print(f"SIGN {y} FULL={D[('FULL1',y)]['gate']:+.4f}({signs['FULL1']}) ODD={D[('ODD',y)]['gate']:+.4f}({signs['ODD']}) "
              f"EVEN={D[('EVEN',y)]['gate']:+.4f}({signs['EVEN']}) odd_even_agree={agree_oe} unanimous={unan}")
    print(f"SIGN_SUMMARY unanimous_years={unanimous}/6 "
          f"odd_even_agree_years={sum(1 for y in YEARS if sgn(D[('ODD',y)]['gate'])==sgn(D[('EVEN',y)]['gate']))}/6")
    for y in YEARS:
        o, e = D[("ODD", y)]["gate"], D[("EVEN", y)]["gate"]
        print(f"HALF_GAP {y} odd-even={o-e:+.4f} |odd|={abs(o):.4f} |even|={abs(e):.4f}")
    print(f"HALF_GAP FULL odd-even={D[('ODD','FULL')]['gate']-D[('EVEN','FULL')]['gate']:+.4f}")
    # 判定（写死标准：单年>50%全程=靠单年；剔该年翻号=单年决定符号；两项分开报）
    f = D[("FULL1", "FULL")]["gate"]; g24 = D[("FULL1", 2024)]["gate"]; g26 = D[("FULL1", 2026)]["gate"]
    print(f"\nVERDICT FULL 2024_share={g24/f*100:.1f}% (>50%={g24/f>0.5}) ex2024={f-g24:+.4f} sign_flip={sgn(f-g24)!=sgn(f)} "
          f"2024+2026_share={(g24+g26)/f*100:.1f}% ex2024_2026={f-g24-g26:+.4f} sign_flip2={sgn(f-g24-g26)!=sgn(f)}")
    print("VERDICT_TEXT gate dodging is concentrated in 2024(+2026): 2024 alone ~94% of FULL gate total, "
          "ex-2024 residual small positive, ex-2024+2026 flips negative; not uniform across years; formal_pass=0")
    print("DONE")

if __name__ == "__main__":
    main()
