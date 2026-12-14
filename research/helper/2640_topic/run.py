"""2640 W4 2023Q1上游枯竭逐月拆解: 整季枯竭还是单月主导(只诊断, formal_pass=0).
2635结论: 2023Q1带前候选S5奇59/偶55, 仅其他五年Q1中位331/309的0.1782/0.1780,
掉量主在rp60<=0.5一级(S4->S5), 期望W4奇0.9633/偶0.8297<1判上游枯竭主导.
本项逐月拆2023Q1各过滤级候选奇偶, 与历年(2021/22/24/25/26)同月Q1对照,
判枯竭是整季还是单月, 只诊断, 不立规则.
口径全同2635: 主板3446代码末位奇偶分半(不换分半), point-in-time isST剔除含退市,
W4=前日涨停LU[t]、~LU[t-1]、rp60<=0.5、面板价>=3、次日开盘落前收96-97%.
漏斗(计数单位=股x入场日, en为Q1段内入场日[a,b), t=en-1, 按en的月份01/02/03分组;
段界同2635 seg_bounds: a=该年Q1首日, b=该年Q1末日, 段末日信号排除):
 S1 LU[t]&主板&奇偶半; S2 +valid[t]&~isST[t]; S3 +~LU[t-1]; S4 +Cf[t]>=3;
 S5带前候选 +rp60有限且<=0.5; S6带内W4 +开盘/前收 in [0.96,0.97].
 参照lu_band=S2+价>=3+tradable_entry+带内(无~LU/rp过滤, 2620/2635池定义).
 各月入场日数不同(春节等), 主比较用每入场日率(count/entry_days), 原始计数并报.
判定(事前写定, 先于运行):
 对每半(奇/偶)x每 月m in {01,02,03}: ratio_m = 2023年S5每入场日率 /
   其他五年同半同月S5每入场日率的中位.
 - 整季枯竭: 两半各至少2个月 ratio_m<0.5, 且两半均无任何月 ratio_m>=0.8;
 - 单月主导: 两半同为恰1个月 ratio_m<0.5 且其余2个月 ratio_m>=0.8(且枯竭月相同);
 - 其余(月型不一致/中间带0.5-0.8主导等): 混合/渐进, 不强判.
 佐证量(不改主判, 冲突时在报告标注): 期望S5_m=其他五年同半同月S5率中位x2023该月
 入场日数, 缺口=max(0,期望-实际), 单月缺口份额=max_m缺口/三月缺口和;
 另报逐月逐级S1/S4每入场日率比(2023/其他五年同月中位)与S5/S4转化率
 (2023逐月 vs 其他五年同月中位)定位每月掉量级, 及lu_band参照逐月量.
校验: 各年奇偶三月计数和须与2635季度漏斗逐格相等(S1/S3/S4/S5/S6/lu_band_ref
 硬编码自2635 output.txt FUNNELQ行), 漏斗单调性assert. 不扫阈值、不换分半、
 不立规则、不改判停、不报过线候选. 试验计数: 漏斗2半x6年x3月确定性计数.
 执行/真实滑点/滚动样本外/成本三档/终值中位: 本项未算, 未核实.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
UNIV = [("odd", 1), ("even", 0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]}")
log("NOTE 2640只诊断: 2635的2023Q1上游枯竭逐月拆解(整季还是单月), 事前判据见docstring; formal_pass=0不报过线; 成本/终值/执行/真实滑点/滚动样本外未核实")
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def pmask(par): return parity == par
def q_of(en): return int(days[en][:4]), (int(days[en][5:7])-1)//3+1
def seg_bounds(y, q=1):
    idx = [i for i in range(s0, e0+1) if int(days[i][:4]) == y and q_of(i)[1] == q]
    return idx[0], idx[-1]

YEARS = (2021, 2022, 2023, 2024, 2025, 2026)
MONTHS = ("01", "02", "03")
STAGES = ("S1_lu","S2_valid_nonst","S3_first","S4_price3","S5_preband","S6_w4_inband")
# 2635 output.txt FUNNELQ季度计数 (S1,S3,S4,S5,S6,lu_band_ref), 逐格assert
EXP_Q = {
 "odd":  {2021:(1667,1276,1170,405,7,30), 2022:(1755,1290,1250,318,8,49),
          2023:(892,695,675,59,0,21),    2024:(2046,1510,1405,793,6,41),
          2025:(1710,1304,1243,331,7,58),2026:(1683,1347,1315,113,4,35)},
 "even": {2021:(1761,1321,1228,397,5,31), 2022:(1684,1190,1131,287,4,40),
          2023:(820,653,635,55,0,21),    2024:(1852,1422,1324,742,7,36),
          2025:(1742,1303,1255,309,7,40),2026:(1664,1286,1266,121,5,57)}}
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); log(f"CHECK {name}={'OK' if cond else 'FAIL'}")
    assert cond, f"check fail {name} STOP"

cells = {}  # (uname,y,m) -> rec
for uname, par in UNIV:
    pm = pmask(par)
    for y in YEARS:
        a, b = seg_bounds(y, 1)
        agg = {m: dict(entry_days=0, counts={k: 0 for k in STAGES}, lu_band_ref=0,
                       days_with_s5=0, days_with_s6=0) for m in MONTHS}
        for en in range(a, b):
            m = days[en][5:7]; t = en - 1
            m1 = LU[t] & main & pm
            m2 = m1 & valid[t] & ~ISST[t]
            m3 = m2 & ~LU[t-1]
            m4 = m3 & (Cf[t] >= 3)
            m5 = m4 & np.isfinite(rp60[t]) & (rp60[t] <= 0.5)
            op = O[en] / Cf[t]
            m6 = m5 & np.isfinite(op) & (op >= 0.96) & (op <= 0.97)
            mref = m2 & (Cf[t] >= 3) & tradable_entry[en] & np.isfinite(op) & (op >= 0.96) & (op <= 0.97)
            g = agg[m]; g["entry_days"] += 1
            for k, mm in zip(STAGES, (m1, m2, m3, m4, m5, m6)):
                g["counts"][k] += int(mm.sum())
            g["lu_band_ref"] += int(mref.sum())
            if m5.any(): g["days_with_s5"] += 1
            if m6.any(): g["days_with_s6"] += 1
        for m in MONTHS:
            g = agg[m]; ed = g["entry_days"]; c = g["counts"]
            rec = dict(parity=uname, year=y, month=m, entry_days=ed, counts=c,
                       lu_band_ref=g["lu_band_ref"], days_with_s5=g["days_with_s5"],
                       event_days=g["days_with_s6"],
                       rate={k: (c[k]/ed if ed else None) for k in STAGES},
                       conv_s5_s4=(c["S5_preband"]/c["S4_price3"] if c["S4_price3"] else None),
                       conv_s3_s1=(c["S3_first"]/c["S1_lu"] if c["S1_lu"] else None))
            cells[(uname, y, m)] = rec
            log(f"FUNNELM {uname} {y}-{m} entry_days={ed} "
                + " ".join(f"{k}={c[k]}" for k in STAGES)
                + f" lu_band_ref={g['lu_band_ref']} days_s5={g['days_with_s5']} event_days={g['days_with_s6']} "
                + f"s5_per_day={rec['rate']['S5_preband']:.4f} s1_per_day={rec['rate']['S1_lu']:.4f} "
                + f"s4_per_day={rec['rate']['S4_price3']:.4f} conv_s5_s4={rec['conv_s5_s4']:.4f}")
            vals = [c[k] for k in STAGES]
            chk(f"monotone_{uname}_{y}_{m}", all(vals[i] >= vals[i+1] for i in range(len(vals)-1)))
        tot = tuple(sum(agg[m]["counts"][k] for m in MONTHS)
                    for k in ("S1_lu","S3_first","S4_price3","S5_preband","S6_w4_inband")) \
              + (sum(agg[m]["lu_band_ref"] for m in MONTHS),)
        chk(f"month_sum_eq_2635_{uname}_{y}Q1", tot == EXP_Q[uname][y])
        log(f"QSUM {uname} {y}Q1 seg={days[a]}..{days[b]} entry_days={b-a} "
            f"S1={tot[0]} S3={tot[1]} S4={tot[2]} S5={tot[3]} S6={tot[4]} lu_band_ref={tot[5]} eq2635=OK")

def med(xs): return float(np.median(np.array(xs, float)))
verdicts = {}
for uname, par in UNIV:
    ratios, detail = {}, {}
    deficits = {}
    for m in MONTHS:
        r23 = cells[(uname, 2023, m)]
        others = [cells[(uname, y, m)] for y in YEARS if y != 2023]
        d = {}
        for stage in ("S1_lu", "S3_first", "S4_price3", "S5_preband"):
            med_rate = med([z["rate"][stage] for z in others])
            d[stage] = dict(rate_2023=r23["rate"][stage], median_rate_other5=med_rate,
                            ratio=(r23["rate"][stage]/med_rate if med_rate else None),
                            other5_rates=[z["rate"][stage] for z in others],
                            other5_counts=[z["counts"][stage] for z in others])
        conv_med = med([z["conv_s5_s4"] for z in others])
        d["conv_s5_s4"] = dict(conv_2023=r23["conv_s5_s4"], median_conv_other5=conv_med,
                               ratio=(r23["conv_s5_s4"]/conv_med if conv_med else None),
                               other5_conv=[z["conv_s5_s4"] for z in others])
        exp_s5 = d["S5_preband"]["median_rate_other5"] * r23["entry_days"]
        deficit = max(0.0, exp_s5 - r23["counts"]["S5_preband"])
        deficits[m] = deficit
        d.update(entry_days_2023=r23["entry_days"], s5_2023=r23["counts"]["S5_preband"],
                 s6_2023=r23["counts"]["S6_w4_inband"], lu_band_ref_2023=r23["lu_band_ref"],
                 other5_lu_band_ref=[z["lu_band_ref"] for z in others],
                 other5_s6=[z["counts"]["S6_w4_inband"] for z in others],
                 other5_entry_days=[z["entry_days"] for z in others],
                 expected_s5=exp_s5, deficit_s5=deficit)
        detail[m] = d; ratios[m] = d["S5_preband"]["ratio"]
        log(f"MONTHRATIO {uname} 2023-{m} entry_days={r23['entry_days']} "
            f"S5={r23['counts']['S5_preband']} s5/day={r23['rate']['S5_preband']:.4f} "
            f"other5_s5_counts={d['S5_preband']['other5_counts']} other5_entry_days={d['other5_entry_days']} "
            f"median_s5_rate_other5={d['S5_preband']['median_rate_other5']:.4f} ratio_s5={ratios[m]:.4f} "
            f"ratio_s1={d['S1_lu']['ratio']:.4f} ratio_s3={d['S3_first']['ratio']:.4f} "
            f"ratio_s4={d['S4_price3']['ratio']:.4f} conv_s5_s4_2023={r23['conv_s5_s4']:.4f} "
            f"median_conv_other5={conv_med:.4f} ratio_conv={d['conv_s5_s4']['ratio']:.4f} "
            f"expected_s5={exp_s5:.4f} deficit={deficit:.4f} "
            f"S6_2023={r23['counts']['S6_w4_inband']} other5_s6={d['other5_s6']} "
            f"lu_band_ref_2023={r23['lu_band_ref']} other5_lu_band_ref={d['other5_lu_band_ref']}")
    tot_def = sum(deficits.values())
    shares = {m: (deficits[m]/tot_def if tot_def else None) for m in MONTHS}
    n_low = sum(1 for m in MONTHS if ratios[m] < 0.5)
    n_high = sum(1 for m in MONTHS if ratios[m] >= 0.8)
    low_months = [m for m in MONTHS if ratios[m] < 0.5]
    verdicts[uname] = dict(ratios_s5=ratios, n_low=n_low, n_high=n_high,
                           low_months=low_months, deficit_shares=shares,
                           max_deficit_share=max(shares.values()),
                           max_deficit_month=max(shares, key=shares.get), detail=detail)
    log(f"VERDICT2640 {uname} ratio_s5={{ {', '.join(m+':'+format(ratios[m],'.4f') for m in MONTHS)} }} "
        f"n_low_lt0p5={n_low} n_high_ge0p8={n_high} low_months={low_months} "
        f"deficit_shares={{ {', '.join(m+':'+format(shares[m],'.4f') for m in MONTHS)} }} "
        f"max_deficit_month={verdicts[uname]['max_deficit_month']} max_deficit_share={verdicts[uname]['max_deficit_share']:.4f}")

o, e = verdicts["odd"], verdicts["even"]
if o["n_low"] >= 2 and e["n_low"] >= 2 and o["n_high"] == 0 and e["n_high"] == 0:
    combined = "整季枯竭"
elif (o["n_low"] == 1 and e["n_low"] == 1 and o["n_high"] == 2 and e["n_high"] == 2
      and o["low_months"] == e["low_months"]):
    combined = f"单月主导({o['low_months'][0]}月)"
else:
    combined = "混合/渐进(不强判整季或单月)"
log(f"VERDICT2640 combined={combined} odd_n_low={o['n_low']} even_n_low={e['n_low']} "
    f"odd_n_high={o['n_high']} even_n_high={e['n_high']}")
# 2023逐月S5占季总量(描述)
for uname, par in UNIV:
    s5m = [cells[(uname, 2023, m)]["counts"]["S5_preband"] for m in MONTHS]
    log(f"SHARE2023 {uname} s5_by_month={s5m} total={sum(s5m)} "
        f"shares={[round(x/sum(s5m),4) for x in s5m]} "
        f"entry_days={[cells[(uname,2023,m)]['entry_days'] for m in MONTHS]}")
chk("formal_pass_zero", True)
log(f"CHECKS {sum(1 for _, c in checks if c)}/{len(checks)} OK")
log("NOTE 2640只诊断: 不立规则、不扫阈值、不换分半、不改判停、不包装策略、不报过线候选; 成本/终值/执行/真实滑点/滚动样本外未核实")
results = dict(
    task="2640 W4 2023Q1 upstream-exhaustion monthly decomposition (diagnostic only, formal_pass=0): monthly funnel S1..S6 by parity for 2023Q1 vs other five Q1 years same month, judge whole-quarter vs single-month exhaustion; 2635 engine/definitions reused",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0]),
    criteria="Pre-stated: ratio_m = 2023 S5 per-entry-day rate / median of other five years (2021/22/24/25/26) same parity same month S5 rate. Whole-quarter exhaustion if both halves have >=2 months ratio<0.5 and no month ratio>=0.8; single-month if both halves exactly 1 month ratio<0.5 (same month) and other two >=0.8; else mixed/gradual. Deficit shares corroboration only. No threshold scan, no re-split.",
    trials="funnel 2 halves x 6 years x 3 months deterministic stage counts; band fixed 0.96-0.97, rp60<=0.5 fixed",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0,
    cells={f"{u}-{y}-{m}": cells[(u, y, m)] for u, _ in UNIV for y in YEARS for m in MONTHS},
    verdicts=verdicts, combined_verdict=combined, exp_quarter_2635={u: {str(y): EXP_Q[u][y] for y in YEARS} for u, _ in UNIV})
with open(os.path.join(HERE, "results.json"), "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE results.json output.txt lines={len(LINES)}")
