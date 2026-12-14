"""2645 W4 2023Q1 2-3月塌陷逐周拆解: 渐进还是断崖(只诊断, formal_pass=0).
2640结论: 2023Q1整季枯竭, 1月最轻(S5率比奇0.4691/偶0.5562)、2月0.0815/0.0692、
3月0.1520/0.1042塌陷. 本项逐周拆2023年2-3月各过滤级候选奇偶, 与1月及历年Q1同周
对照, 判塌陷渐进还是断崖, 只诊断不立规则.
口径全同2640/2635: 主板3446代码末位奇偶分半(不换分半), point-in-time isST剔除含退市,
W4=前日涨停LU[t]、~LU[t-1]、rp60<=0.5、面板价>=3、次日开盘落前收96-97%.
漏斗(股x入场日, en为Q1段内入场日[a,b), t=en-1, 段界同2635/2640):
 S1 LU[t]&主板&奇偶半; S2 +valid&非ST; S3 +~LU[t-1]; S4 +价>=3;
 S5带前 +rp60<=0.5; S6带内 +开盘比[0.96,0.97]; 参照lu_band同2640.
周定义(自然周): 入场日en的ISO周号(Mon-Sun), 整周不按月切分. 2023年2-3月周=
含2023-02-01..03-30入场日的ISO W05..W13(W05含01-30/31入场日, 注明);
1月基线周=W01..W04(W04春节可能0入场日, ratio记N/A). 历年对照=其他五年
(2021/22/24/25/26)同ISO周号、同半, 主比较每入场日率, 中位只取该周入场日>0的年份
(报n_years). 各周入场日数不等(春节/假期), 原始计数并报.
判定(事前写定, 先于运行; 阈值沿2640的0.5低/0.8正常, 深塌0.2约2640季比0.178量级):
 ratio_w = 2023该周S5每入场日率 / 其他五年同半同ISO周S5率中位.
 序列取1月基线有数据周+W05..W13, 只看ratio有定义的周, 相邻指序列相邻(跨春节空周注明).
 - 断崖: 两半均存在相邻对 r_before>=0.5 且 r_after<0.2 且降幅>=0.4, 且该对之后
   2-3月各周ratio均<0.5(无恢复), 且断崖对的r_after周落在W05..W13或为W05本身
   (即塌陷发生在进入2-3月时/其间, 非1月内已完成);
 - 渐进: 两半均无上述断崖对, 且两半在首个ratio<0.2周之前至少有2周ratio在[0.2,0.5)
   (中间带阶梯), 且最大相邻降幅<0.4;
 - 已塌持续: 两半W05 ratio均<0.5且2-3月无一周>=0.5, 且不满足断崖/渐进
   (进入2月时已塌、其后持续低位, 塌陷时点在1月或春节间隔内, 本项周粒度不可分辨);
 - 其余(两半型不一致等): 混合/不强判.
 佐证(不改主判): 逐周S1/S4率比与S5/S4转化比定位掉量级; 2-3月S5缺口
 (期望=同周中位率x2023入场日)逐周份额; 最大相邻降幅周.
校验: 各年奇偶全部ISO周计数和=2635季度漏斗逐格; 2023 W05..W13计数与
2640的02+03月计数差=01-30/31两入场日贡献(脚本内逐日算出并assert恒等);
漏斗单调性assert. 不扫阈值、不换分半、不立规则、不报过线候选.
试验计数: 漏斗2半x6年xQ1各ISO周确定性计数. 成本/终值/执行/滑点/滚动样本外未核实.
"""
import datetime, hashlib, json, os, warnings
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
log("NOTE 2645只诊断: 2640的2023Q1 2-3月塌陷逐ISO自然周拆解(渐进/断崖/已塌持续), 事前判据见docstring; formal_pass=0不报过线; 成本/终值/执行/真实滑点/滚动样本外未核实")
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def q_of(en): return (int(days[en][5:7])-1)//3+1
def seg_bounds(y, q=1):
    idx = [i for i in range(s0, e0+1) if int(days[i][:4]) == y and q_of(i) == q]
    return idx[0], idx[-1]
def iso_week(datestr): return datetime.date.fromisoformat(datestr).isocalendar()[1]

YEARS = (2021, 2022, 2023, 2024, 2025, 2026)
STAGES = ("S1_lu","S2_valid_nonst","S3_first","S4_price3","S5_preband","S6_w4_inband")
EXP_Q = {
 "odd":  {2021:(1667,1276,1170,405,7,30), 2022:(1755,1290,1250,318,8,49),
          2023:(892,695,675,59,0,21),    2024:(2046,1510,1405,793,6,41),
          2025:(1710,1304,1243,331,7,58),2026:(1683,1347,1315,113,4,35)},
 "even": {2021:(1761,1321,1228,397,5,31), 2022:(1684,1190,1131,287,4,40),
          2023:(820,653,635,55,0,21),    2024:(1852,1422,1324,742,7,36),
          2025:(1742,1303,1255,309,7,40),2026:(1664,1286,1266,121,5,57)}}
# 2640 output.txt 2023逐月 (S1,S3,S4,S5,S6,lu_band) 02月/03月, 用于恒等校验
EXP_M23 = {"odd": {"02": (306,230,223,11,0,9), "03": (249,201,199,19,0,7)},
           "even": {"02": (277,221,216,9,0,8), "03": (224,175,168,10,0,7)}}
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); log(f"CHECK {name}={'OK' if cond else 'FAIL'}")
    assert cond, f"check fail {name} STOP"

def day_masks(en, pm):
    t = en - 1
    m1 = LU[t] & main & pm
    m2 = m1 & valid[t] & ~ISST[t]
    m3 = m2 & ~LU[t-1]
    m4 = m3 & (Cf[t] >= 3)
    m5 = m4 & np.isfinite(rp60[t]) & (rp60[t] <= 0.5)
    op = O[en] / Cf[t]
    m6 = m5 & np.isfinite(op) & (op >= 0.96) & (op <= 0.97)
    mref = m2 & (Cf[t] >= 3) & tradable_entry[en] & np.isfinite(op) & (op >= 0.96) & (op <= 0.97)
    return (m1, m2, m3, m4, m5, m6), mref

cells = {}  # (uname,y,week) -> rec
for uname, par in UNIV:
    pm = parity == par
    for y in YEARS:
        a, b = seg_bounds(y, 1)
        agg = {}
        for en in range(a, b):
            wk = iso_week(days[en])
            g = agg.setdefault(wk, dict(entry_days=0, counts={k: 0 for k in STAGES},
                                         lu_band_ref=0, days_with_s5=0, event_days=0,
                                         first=days[en], last=days[en]))
            masks, mref = day_masks(en, pm)
            g["entry_days"] += 1; g["last"] = days[en]
            for k, mm in zip(STAGES, masks): g["counts"][k] += int(mm.sum())
            g["lu_band_ref"] += int(mref.sum())
            if masks[4].any(): g["days_with_s5"] += 1
            if masks[5].any(): g["event_days"] += 1
        for wk in sorted(agg):
            g = agg[wk]; ed = g["entry_days"]; c = g["counts"]
            rec = dict(parity=uname, year=y, iso_week=wk, entry_days=ed, counts=c,
                       lu_band_ref=g["lu_band_ref"], days_with_s5=g["days_with_s5"],
                       event_days=g["event_days"], first_entry=g["first"], last_entry=g["last"],
                       rate={k: c[k]/ed for k in STAGES},
                       conv_s5_s4=(c["S5_preband"]/c["S4_price3"] if c["S4_price3"] else None))
            cells[(uname, y, wk)] = rec
            if y == 2023:
                log(f"FUNNELW {uname} 2023-W{wk:02d} {g['first']}..{g['last']} entry_days={ed} "
                    + " ".join(f"{k}={c[k]}" for k in STAGES)
                    + f" lu_band_ref={g['lu_band_ref']} days_s5={g['days_with_s5']} event_days={g['event_days']} "
                    + f"s5_per_day={rec['rate']['S5_preband']:.4f} s1_per_day={rec['rate']['S1_lu']:.4f} "
                    + f"s4_per_day={rec['rate']['S4_price3']:.4f} conv_s5_s4={rec['conv_s5_s4']:.4f}")
            vals = [c[k] for k in STAGES]
            chk(f"monotone_{uname}_{y}_W{wk:02d}", all(vals[i] >= vals[i+1] for i in range(len(vals)-1)))
        tot = tuple(sum(agg[wk]["counts"][k] for wk in agg)
                    for k in ("S1_lu","S3_first","S4_price3","S5_preband","S6_w4_inband")) \
              + (sum(agg[wk]["lu_band_ref"] for wk in agg),)
        chk(f"week_sum_eq_2635_{uname}_{y}Q1", tot == EXP_Q[uname][y])
        log(f"QSUM {uname} {y}Q1 seg={days[a]}..{days[b]} entry_days={b-a} weeks={sorted(agg)} "
            f"S1={tot[0]} S3={tot[1]} S4={tot[2]} S5={tot[3]} S6={tot[4]} lu_band_ref={tot[5]} eq2635=OK")
    # 2023 W05..W13 vs 2640 02+03月: 差 = 01-30/31两入场日贡献
    pm = parity == par
    jan_tail = [en for en in range(*[seg_bounds(2023,1)[0], seg_bounds(2023,1)[1]])
                if days[en] in ("2023-01-30", "2023-01-31")]
    tail = [0]*6
    for en in jan_tail:
        masks, mref = day_masks(en, pm)
        vals = [int(masks[i].sum()) for i in (0,2,3,4,5)] + [int(mref.sum())]
        tail = [x+v for x, v in zip(tail, vals)]
        log(f"JANTAIL {uname} {days[en]} S1={vals[0]} S3={vals[1]} S4={vals[2]} S5={vals[3]} S6={vals[4]} lu_band_ref={vals[5]}")
    wsum = tuple(sum(cells[(uname,2023,wk)]["counts"][k] for wk in range(5,14))
                 for k in ("S1_lu","S3_first","S4_price3","S5_preband","S6_w4_inband")) \
           + (sum(cells[(uname,2023,wk)]["lu_band_ref"] for wk in range(5,14)),)
    msum = tuple(EXP_M23[uname]["02"][i] + EXP_M23[uname]["03"][i] for i in range(6))
    chk(f"w05_w13_eq_2640_feb_mar_plus_jantail_{uname}",
        wsum == tuple(msum[i] + tail[i] for i in range(6)))
    log(f"WSUM {uname} 2023W05-W13 S1={wsum[0]} S3={wsum[1]} S4={wsum[2]} S5={wsum[3]} S6={wsum[4]} "
        f"lu_band_ref={wsum[5]} feb_mar_2640={msum} jan30_31_tail={tuple(tail)}")

def med(xs): return float(np.median(np.array(xs, float)))
FEBMAR = list(range(5, 14)); JAN = [1, 2, 3, 4]
verdicts = {}
for uname, par in UNIV:
    detail, ratios = {}, {}
    for wk in JAN + FEBMAR:
        r23 = cells.get((uname, 2023, wk))
        others = [cells[(uname, y, wk)] for y in YEARS if y != 2023 and (uname, y, wk) in cells]
        d = dict(iso_week=wk, entry_days_2023=(r23["entry_days"] if r23 else 0),
                 first_entry_2023=(r23["first_entry"] if r23 else None),
                 last_entry_2023=(r23["last_entry"] if r23 else None),
                 n_years_other=len(others),
                 other_years=[z["year"] for z in others],
                 other_entry_days=[z["entry_days"] for z in others])
        for stage in ("S1_lu", "S4_price3", "S5_preband"):
            med_rate = med([z["rate"][stage] for z in others]) if others else None
            d[stage] = dict(count_2023=(r23["counts"][stage] if r23 else None),
                            rate_2023=(r23["rate"][stage] if r23 else None),
                            median_rate_other=med_rate,
                            ratio=((r23["rate"][stage]/med_rate) if (r23 and med_rate) else None),
                            other_counts=[z["counts"][stage] for z in others],
                            other_rates=[z["rate"][stage] for z in others])
        conv_med = med([z["conv_s5_s4"] for z in others if z["conv_s5_s4"] is not None]) if others else None
        d["conv_s5_s4"] = dict(conv_2023=(r23["conv_s5_s4"] if r23 else None),
                               median_conv_other=conv_med,
                               ratio=((r23["conv_s5_s4"]/conv_med) if (r23 and conv_med) else None),
                               other_conv=[z["conv_s5_s4"] for z in others])
        d.update(s6_2023=(r23["counts"]["S6_w4_inband"] if r23 else None),
                 other_s6=[z["counts"]["S6_w4_inband"] for z in others],
                 lu_band_ref_2023=(r23["lu_band_ref"] if r23 else None),
                 other_lu_band_ref=[z["lu_band_ref"] for z in others],
                 expected_s5=((d["S5_preband"]["median_rate_other"]*r23["entry_days"])
                              if (r23 and d["S5_preband"]["median_rate_other"] is not None) else None))
        d["deficit_s5"] = (max(0.0, d["expected_s5"]-r23["counts"]["S5_preband"])
                           if d["expected_s5"] is not None else None)
        detail[wk] = d; ratios[wk] = d["S5_preband"]["ratio"]
        if r23:
            log(f"WEEKRATIO {uname} 2023-W{wk:02d} {r23['first_entry']}..{r23['last_entry']} "
                f"entry_days={r23['entry_days']} S5={r23['counts']['S5_preband']} "
                f"s5/day={r23['rate']['S5_preband']:.4f} other_s5_counts={d['S5_preband']['other_counts']} "
                f"other_entry_days={d['other_entry_days']} n_years={len(others)} "
                f"median_s5_rate_other={d['S5_preband']['median_rate_other']:.4f} ratio_s5={ratios[wk]:.4f} "
                f"ratio_s1={d['S1_lu']['ratio']:.4f} ratio_s4={d['S4_price3']['ratio']:.4f} "
                f"conv_s5_s4_2023={r23['conv_s5_s4']:.4f} median_conv_other={conv_med:.4f} "
                f"ratio_conv={d['conv_s5_s4']['ratio']:.4f} expected_s5={d['expected_s5']:.4f} "
                f"deficit={d['deficit_s5']:.4f} S6_2023={d['s6_2023']} other_s6={d['other_s6']} "
                f"lu_band_ref_2023={d['lu_band_ref_2023']} other_lu_band_ref={d['other_lu_band_ref']}")
        else:
            log(f"WEEKRATIO {uname} 2023-W{wk:02d} entry_days=0 ratio_s5=N/A other_entry_days={d['other_entry_days']}")
    seq = [(wk, ratios[wk]) for wk in JAN + FEBMAR if ratios[wk] is not None]
    drops = [(seq[i][0], seq[i+1][0], seq[i][1]-seq[i+1][1]) for i in range(len(seq)-1)]
    max_drop = max(drops, key=lambda x: x[2])
    cliff_pairs = [(seq[i][0], seq[i+1][0], seq[i][1], seq[i+1][1])
                   for i in range(len(seq)-1)
                   if seq[i][1] >= 0.5 and seq[i+1][1] < 0.2 and seq[i][1]-seq[i+1][1] >= 0.4
                   and seq[i+1][0] in FEBMAR
                   and all(ratios[wk] < 0.5 for wk in FEBMAR if wk >= seq[i+1][0] and ratios[wk] is not None)]
    first_deep = next((wk for wk, r in seq if r < 0.2), None)
    mid_before_deep = [wk for wk, r in seq if 0.2 <= r < 0.5 and (first_deep is None or wk < first_deep)]
    febmar_ratios = {wk: ratios[wk] for wk in FEBMAR}
    n_febmar_ge05 = sum(1 for r in febmar_ratios.values() if r is not None and r >= 0.5)
    n_febmar_lt02 = sum(1 for r in febmar_ratios.values() if r is not None and r < 0.2)
    deficits = {wk: detail[wk]["deficit_s5"] for wk in FEBMAR}
    tot_def = sum(v for v in deficits.values() if v)
    shares = {wk: (deficits[wk]/tot_def if deficits[wk] is not None and tot_def else None) for wk in FEBMAR}
    verdicts[uname] = dict(ratios={str(k): v for k, v in ratios.items()}, seq=seq,
                           drops=drops, max_drop=max_drop, cliff_pairs=cliff_pairs,
                           first_deep_week=first_deep, mid_weeks_before_deep=mid_before_deep,
                           n_febmar_ge0p5=n_febmar_ge05, n_febmar_lt0p2=n_febmar_lt02,
                           deficit_shares={str(k): v for k, v in shares.items()},
                           max_deficit_week=max(shares, key=lambda k: shares[k] or -1),
                           max_deficit_share=max(v for v in shares.values() if v is not None),
                           detail={str(k): v for k, v in detail.items()})
    log(f"VERDICT2645 {uname} ratio_s5={{ {', '.join('W%02d:%s' % (wk, format(ratios[wk],'.4f') if ratios[wk] is not None else 'N/A') for wk in JAN+FEBMAR)} }} "
        f"cliff_pairs={[(a,b,round(c,4),round(e,4)) for a,b,c,e in cliff_pairs]} "
        f"max_adjacent_drop=W{max_drop[0]:02d}->W{max_drop[1]:02d}:{max_drop[2]:.4f} "
        f"first_deep_week={first_deep} mid_weeks_before_deep={mid_before_deep} "
        f"febmar_n_ge0p5={n_febmar_ge05} febmar_n_lt0p2={n_febmar_lt02} "
        f"max_deficit_week=W{verdicts[uname]['max_deficit_week']:02d} max_deficit_share={verdicts[uname]['max_deficit_share']:.4f}")

o, e = verdicts["odd"], verdicts["even"]
if o["cliff_pairs"] and e["cliff_pairs"]:
    combined = "断崖"
elif (not o["cliff_pairs"] and not e["cliff_pairs"]
      and len(o["mid_weeks_before_deep"]) >= 2 and len(e["mid_weeks_before_deep"]) >= 2
      and o["max_drop"][2] < 0.4 and e["max_drop"][2] < 0.4):
    combined = "渐进"
elif (o["ratios"]["5"] is not None and e["ratios"]["5"] is not None
      and o["ratios"]["5"] < 0.5 and e["ratios"]["5"] < 0.5
      and o["n_febmar_ge0p5"] == 0 and e["n_febmar_ge0p5"] == 0):
    combined = "已塌持续(进入2月已塌,2-3月无恢复周)"
else:
    combined = "混合/不强判"
log(f"VERDICT2645 combined={combined} odd_cliff={len(o['cliff_pairs'])} even_cliff={len(e['cliff_pairs'])} "
    f"odd_mid_before_deep={len(o['mid_weeks_before_deep'])} even_mid_before_deep={len(e['mid_weeks_before_deep'])} "
    f"odd_max_drop={o['max_drop'][2]:.4f} even_max_drop={e['max_drop'][2]:.4f} "
    f"odd_W05={o['ratios']['5']:.4f} even_W05={e['ratios']['5']:.4f} "
    f"odd_febmar_ge0p5={o['n_febmar_ge0p5']} even_febmar_ge0p5={e['n_febmar_ge0p5']}")
for uname, par in UNIV:
    s5w = [cells[(uname,2023,wk)]["counts"]["S5_preband"] for wk in FEBMAR]
    log(f"SHARE2023 {uname} s5_febmar_weeks_W05-W13={s5w} total={sum(s5w)} "
        f"entry_days={[cells[(uname,2023,wk)]['entry_days'] for wk in FEBMAR]} "
        f"s6_febmar={[cells[(uname,2023,wk)]['counts']['S6_w4_inband'] for wk in FEBMAR]}")
chk("formal_pass_zero", True)
log(f"CHECKS {sum(1 for _, c in checks if c)}/{len(checks)} OK")
log("NOTE 2645只诊断: 不立规则、不扫阈值、不换分半、不改判停、不包装策略、不报过线候选; 成本/终值/执行/真实滑点/滚动样本外未核实")
results = dict(
    task="2645 W4 2023Q1 Feb-Mar collapse weekly decomposition (diagnostic only, formal_pass=0): ISO-week funnel S1..S6 by parity, 2023 W05-W13 vs Jan baseline W01-W04 and other five Q1 years same ISO week, judge gradual vs cliff vs already-collapsed-sustained; 2640/2635 engine/definitions reused",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0]),
    criteria="Pre-stated in docstring: ratio_w=2023 S5 per-entry-day rate / median other five years same parity same ISO week (years with entry_days>0). Cliff: both halves an adjacent pair r_before>=0.5, r_after<0.2, drop>=0.4, r_after week in W05-W13, no later Feb-Mar week >=0.5. Gradual: no cliff pair, both halves >=2 mid weeks [0.2,0.5) before first deep (<0.2) week, max adjacent drop<0.4. Already-collapsed-sustained: both halves W05<0.5 and no Feb-Mar week >=0.5 and neither above. Else mixed. No threshold scan, no re-split.",
    trials="funnel 2 halves x 6 years x Q1 ISO weeks deterministic stage counts; band 0.96-0.97, rp60<=0.5 fixed",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0,
    cells={f"{u}-{y}-W{wk:02d}": cells[(u, y, wk)] for (u, y, wk) in sorted(cells)},
    verdicts=verdicts, combined_verdict=combined,
    exp_quarter_2635={u: {str(y): EXP_Q[u][y] for y in YEARS} for u, _ in UNIV})
with open(os.path.join(HERE, "results.json"), "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE results.json output.txt lines={len(LINES)}")
