"""5162: 残余负笔近档构成审计(续5157),只审计不立过滤,formal_pass=0。
5157已证残余27胜4/4/3@0.25/0.5/1%、唯一翻转seq=904;本项新增量:负笔定义
=残余27中gross<=0.0025(即@0.25%未胜,共23笔;胜笔=gross>0.0025共4笔),
23负笔距0.25%档距离dist=gross-0.0025(恒<=0,gap=-dist为距翻胜缺口)分布
(分位/直方分箱/逐笔降序)、seq=814(dist=-0.000164)与seq=902(dist=-0.005810)
构成(代码/段/amt档/amt_ratio/gross/三档dist/入场出场等台账字段)、近档笔
(|dist|<0.01)清单与构成、与4胜笔近档对照。只审计、不立过滤、不扫阈值
(分箱/近档宽为描述口径,非规则搜索)。
台账/日线/特征/残余27笔定义与断言对账逐字复用5157(同5152/5147):
 台账 ~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv
 日线 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
 (主板含退市,不复权,PIT isST;只读<=2026-11-30、台账代码;isST缺失fail-closed,amt缺失记NA)
 amt_ratio5_20=mean(amount,E前5行)/mean(amount,E前20行),不含E,末行=T。
 残余=逐段(按exit_date落段)amt可计算原池内,负协方差项(amt秩-均秩)(net05秩-均秩)
 升序(并列seq升序)剔top1+top2后的剩余笔(12/8/7=27);事后构成审计,不可事前执行。
断言对账5157:残余27胜4/27@0.25%净均-0.058731@0.5%、三成本净均
 -0.056231/-0.058731/-0.063731胜4/4/3、胜笔gross 904/816/907/807、
 seq814 dist025=-0.000164、seq902 dist025=-0.005810。
可复跑: cd 本目录 && python3 run.py > output.txt (LEDGER_62/DAILY_3Y可覆盖)"""
import csv, gzip, math, os, statistics as st
from collections import defaultdict
from datetime import date

LEDGER = os.environ.get("LEDGER_62", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"))
DAILY = os.environ.get("DAILY_3Y", os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
for r in rows:
    r["_gross"] = float(r["gross_r"]); r["_net"] = r["_gross"] - 0.005
    r["_cand"] = int(r["cand_prev_day"])
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])

SEGS = [("2026-03seg", "2026-02-28", "2026-03-31", 15),
        ("2026-06seg", "2026-05-31", "2026-06-30", 10),
        ("2026-10seg", "2026-09-30", "2026-10-31", 9)]
seg34, seg_of = [], {}
for lab, d0, d1, exp_n in SEGS:
    ex = [r for r in closed if d0 < r["exit_date"] <= d1]
    assert len(ex) == exp_n, (lab, len(ex))
    for r in ex: seg_of[r["seq"]] = lab
    seg34 += ex
assert len(seg34) == 34 and sum(r["_net"] > 0 for r in seg34) == 6
assert abs(st.mean([r["_net"] for r in seg34]) - (-0.056879)) < 1.5e-6
assert abs(st.median([r["_net"] for r in seg34]) - (-0.047803)) < 1.5e-6
assert all(r["hold_days"] == "10" and r["defer_days"] == "0" for r in seg34)
print(f"ledger={LEDGER}\ndaily={DAILY}")
print(f"ledger rows={len(rows)} closed={len(closed)} open={len(rows)-len(closed)}")
print(f"ASSERT5147a OK: seg34 n=34 (15/10/9) win=6/34 net_mean={st.mean([r['_net'] for r in seg34]):+.6f} "
      f"net_median={st.median([r['_net'] for r in seg34]):+.6f} hold10/defer0 all")

codes = set(r["code"] for r in rows)
bars = defaultdict(list); nread = 0
with gzip.open(DAILY, "rt") as f:
    for d in csv.DictReader(f):
        nread += 1
        if d["symbol"] in codes and d["date"] <= "2026-11-30":
            bars[d["symbol"]].append(d)
for c in bars: bars[c].sort(key=lambda x: x["date"])
print(f"daily rows_read={nread} codes_kept={len(bars)}/{len(codes)} "
      f"bars_kept={sum(len(v) for v in bars.values())}")

def fnum(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def features(r):  # 与5147/5132/5127逐字同口径
    bs = bars.get(r["code"], [])
    idx = {b["date"]: i for i, b in enumerate(bs)}
    if r["entry_date"] not in idx: r["_why"] = "no_entry_bar"; return None
    e = idx[r["entry_date"]]
    if e < 61: r["_why"] = f"pre60_short(e={e})"; return None
    pre = bs[e-60:e]; pre20, pre5, T = pre[-20:], pre[-5:], pre[-1]
    if T["isST"] in ("", None): r["_why"] = "isST_T_missing_failclosed"; return None
    closes = [fnum(b["close"]) for b in pre]
    amts20 = [fnum(b["amount"]) for b in pre20]; amts5 = [fnum(b["amount"]) for b in pre5]
    turns20 = [fnum(b["turnover"]) for b in pre20]
    if any(v is None for v in closes): r["_why"] = "close_missing"; return None
    lo = min(fnum(b["low"]) for b in pre); hi = max(fnum(b["high"]) for b in pre)
    cT = closes[-1]
    amt20 = st.mean(amts20) if all(v is not None for v in amts20) else None
    amt5 = st.mean(amts5) if all(v is not None for v in amts5) else None
    up = lu = 0
    for b in pre20:
        pc, cl = fnum(b["prev_close"]), fnum(b["close"])
        if pc and cl:
            up += cl > pc; lu += (cl/pc - 1 >= 0.098)
    return dict(entry_close=fnum(bs[e]["close"]), close_T=cT,
             ret_pre20=cT/closes[-21]-1, ret_pre60=cT/closes[0]-1,
             pos60=(cT-lo)/(hi-lo) if hi > lo else None,
             dist_high60=cT/max(closes)-1,
             amt20=amt20, log10amt20=math.log10(amt20) if amt20 else None,
             turn20=st.mean(turns20) if all(v is not None for v in turns20) else None,
             amt_ratio5_20=(amt5/amt20 if amt5 and amt20 else None),
             updays20=up/20, lu20=float(lu), isST_T=float(T["isST"]),
             cand=float(r["_cand"]))

for r in closed: r["_f"] = features(r)
comp = [r for r in closed if r["_f"]]
seg34c = [r for r in seg34 if r["_f"]]
rest = [r for r in comp if r["seq"] not in seg_of]
rest26 = [r for r in rest if r["entry_date"][:4] == "2026"]
assert (len(comp), len(seg34c), len(rest), len(rest26)) == (439, 34, 405, 92)
print(f"FUNNEL closed={len(closed)} -> computable={len(comp)} "
      f"(entry {min(r['entry_date'] for r in comp)}..{max(r['entry_date'] for r in comp)}) "
      f"seg34={len(seg34c)}/34 rest={len(rest)} rest2026={len(rest26)}")
segs = {lab: [r for r in seg34c if seg_of[r["seq"]] == lab] for lab, *_ in SEGS}
K = "amt_ratio5_20"
def aval(gr): return [r for r in gr if r["_f"][K] is not None]
def vals(gr): return [r["_f"][K] for r in aval(gr)]

def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i]); rk = [0.0]*len(v); i = 0
    while i < len(order):
        j = i
        while j+1 < len(order) and v[order[j+1]] == v[order[i]]: j += 1
        for t in range(i, j+1): rk[order[t]] = (i+j)/2 + 1
        i = j+1
    return rk
def pearson(x, y):
    mx, my = st.mean(x), st.mean(y)
    den = math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
    return sum((a-mx)*(b-my) for a, b in zip(x, y))/den if den > 0 else float("nan")
def rho_of(gr):
    pairs = [(r["_f"][K], r["_net"]) for r in aval(gr)]
    return pearson(ranks([a for a, _ in pairs]), ranks([b for _, b in pairs])) if len(pairs) > 2 else float("nan")

# ---- 残余27笔构造(逐字复用5147) + 断言对账5147 ----
EXP_RESID = {"2026-03seg": (12, 2, -0.044500, -0.0769),
             "2026-06seg": (8, 0, -0.079364, -0.0476),
             "2026-10seg": (7, 2, -0.059545, 0.0000)}
resid_by_seg, resid_all, resid_alt10 = {}, [], None
for lab, *_ in SEGS:
    gr = aval(segs[lab]); n = len(gr)
    ar = ranks([r["_f"][K] for r in gr]); nr = ranks([r["_net"] for r in gr])
    m = (n + 1) / 2
    cov = [(a - m) * (b - m) for a, b in zip(ar, nr)]
    neg_idx = sorted([i for i in range(n) if cov[i] < 0], key=lambda i: (cov[i], int(gr[i]["seq"])))
    drop = neg_idx[:2]; keep = [gr[i] for i in range(n) if i not in set(drop)]
    exp = EXP_RESID[lab]
    assert len(keep) == exp[0] and sum(r["_net"] > 0 for r in keep) == exp[1], lab
    assert abs(st.mean([r["_net"] for r in keep]) - exp[2]) < 1.5e-6, lab
    assert abs(rho_of(keep) - exp[3]) < 5.5e-5, (lab, rho_of(keep))
    print(f"RESIDDROP {lab} dropped=" + ",".join(
        f"seq={gr[i]['seq']}:{gr[i]['code']}:amt={gr[i]['_f'][K]:.6f}:net05={gr[i]['_net']:+.6f}"
        for i in drop) + f" resid_n={len(keep)}")
    resid_by_seg[lab] = keep; resid_all += keep
    if len(neg_idx) > 2 and cov[neg_idx[2]] == cov[neg_idx[1]]:
        alt_drop = neg_idx[:1] + [neg_idx[2]]
        alt_keep = [gr[i] for i in range(n) if i not in set(alt_drop)]
        if lab == "2026-10seg": resid_alt10 = alt_keep
assert len(resid_all) == 27 and sum(r["_net"] > 0 for r in resid_all) == 4
assert abs(st.mean([r["_net"] for r in resid_all]) - (-0.058731)) < 1.5e-6
assert abs(st.median([r["_net"] for r in resid_all]) - (-0.049665)) < 1.5e-6
lt = [r for r in resid_all if r["_f"][K] < 1]; ge = [r for r in resid_all if r["_f"][K] >= 1]
assert (len(lt), sum(r["_net"] > 0 for r in lt)) == (19, 2)
assert (len(ge), sum(r["_net"] > 0 for r in ge)) == (8, 2)
assert abs(st.mean([r["_net"] for r in lt]) - (-0.068325)) < 1.5e-6
assert abs(st.mean([r["_net"] for r in ge]) - (-0.035945)) < 1.5e-6
for tc, exp_mean, exp_win in [(0.0025, -0.056231, 4), (0.005, -0.058731, 4), (0.01, -0.063731, 3)]:
    assert abs(st.mean([r["_gross"]-tc for r in resid_all]) - exp_mean) < 1.5e-6, tc
    assert sum(r["_gross"]-tc > 0 for r in resid_all) == exp_win, tc
na_seg = [r for r in seg34c if r["_f"][K] is None]
assert len(na_seg) == 1 and na_seg[0]["seq"] == "812"
print("ASSERT5147resid OK: resid n=12/8/7 win=2/12,0/8,2/7 net_mean=-0.044500/-0.079364/-0.059545 "
      "rho=-0.0769/-0.0476/+0.0000; pooled27 win=4/27 net_mean=-0.058731 net_median=-0.049665; "
      "band amt<1 n=19 win=2 net_mean=-0.068325, amt>=1 n=8 win=2 net_mean=-0.035945; "
      "pooled27 cost net_mean=-0.056231/-0.058731/-0.063731 win=4/4/3; NA seq=812 amt=NA fail-closed")

# 全池/剔三段池断言对账5147 RESID/RESIDCOST
for tag, gr, exp_n, exp_mean, exp_wins in [
        ("comp439", comp, 437, 0.013331, (232, 223, 213)),
        ("rest405_ex_seg34", rest, 404, 0.019093, (226, 217, 208))]:
    g = aval(gr); assert len(g) == exp_n, tag
    assert abs(st.mean([r["_net"] for r in g]) - exp_mean) < 1.5e-6, tag
    assert tuple(sum(r["_gross"]-tc > 0 for r in g) for tc in (0.0025, 0.005, 0.01)) == exp_wins, tag
print("ASSERT5147pool OK: comp amt n=437 net_mean05=+0.013331 win=232/223/213; "
      "rest amt n=404 net_mean05=+0.019093 win=226/217/208")

# ---- 5162 新增量: 23负笔距0.25%档距离与近档构成 ----
TCS=(0.0025,0.005,0.01)
def band(r): return "amt<1" if r["_f"][K]<1 else "amt>=1"
win4=sorted([r for r in resid_all if r["_gross"]>0.0025], key=lambda x:-x["_gross"])
neg23=sorted([r for r in resid_all if r["_gross"]<=0.0025], key=lambda x:-x["_gross"])
assert len(win4)==4 and len(neg23)==23
assert abs(st.mean([r["_net"] for r in resid_all])-(-0.058731))<1.5e-6
exp_win={"904":0.006124,"816":0.027358,"907":0.027948,"807":0.030534}
got={r["seq"]:r["_gross"] for r in win4}
assert set(got)==set(exp_win) and all(abs(got[s]-v)<1.5e-6 for s,v in exp_win.items()), got
byseq={r["seq"]:r for r in resid_all}
assert abs((byseq["814"]["_gross"]-0.0025)-(-0.000164))<1.5e-6
assert abs((byseq["902"]["_gross"]-0.0025)-(-0.005810))<1.5e-6
print("ASSERT5157 OK: resid27 win@025=4/27 neg23=23 net_mean05=-0.058731 "
      "win_gross=" + ",".join(f"{s}:{got[s]:+.6f}" for s in sorted(got,key=lambda s:got[s])) +
      f" seq814_dist025={byseq['814']['_gross']-0.0025:+.6f} seq902_dist025={byseq['902']['_gross']-0.0025:+.6f}")
print("DEF neg23: gross<=0.0025 (@0.25% not win); win4: gross>0.0025; dist025=gross-0.0025 (neg23 dist<=0); gap025=-dist025")

print("\n== 5162 neg23 per-trade distance to 0.25% tier (gross desc) ==")
for i,r in enumerate(neg23,1):
    d=r["_gross"]-0.0025
    print(f"NEG rank={i}/23 seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} "
          f"amt_ratio={r['_f'][K]:.6f} entry={r['entry_date']} exit={r['exit_date']} gross={r['_gross']:+.6f} "
          f"dist025={d:+.6f} gap025={-d:.6f} dist05={r['_gross']-0.005:+.6f} dist10={r['_gross']-0.01:+.6f}")

def pctile(xs,q):  # linear interpolation, q in [0,1]
    ys=sorted(xs); pos=q*(len(ys)-1); lo=int(pos); hi=min(lo+1,len(ys)-1)
    return ys[lo]+(ys[hi]-ys[lo])*(pos-lo)
dists=[r["_gross"]-0.0025 for r in neg23]; gaps=[-d for d in dists]
print("\n== neg23 dist025 distribution ==")
print(f"NEGDIST n=23 mean={st.mean(dists):+.6f} stdev={st.stdev(dists):.6f} min={min(dists):+.6f} "
      f"p10={pctile(dists,0.10):+.6f} p25={pctile(dists,0.25):+.6f} median={st.median(dists):+.6f} "
      f"p75={pctile(dists,0.75):+.6f} p90={pctile(dists,0.90):+.6f} max={max(dists):+.6f}")
print(f"NEGGAP n=23 mean={st.mean(gaps):.6f} stdev={st.stdev(gaps):.6f} min={min(gaps):.6f} "
      f"p10={pctile(gaps,0.10):.6f} p25={pctile(gaps,0.25):.6f} median={st.median(gaps):.6f} "
      f"p75={pctile(gaps,0.75):.6f} p90={pctile(gaps,0.90):.6f} max={max(gaps):.6f}")
print(f"NEGGROSS n=23 mean={st.mean([r['_gross'] for r in neg23]):+.6f} median={st.median([r['_gross'] for r in neg23]):+.6f} "
      f"gt0={sum(r['_gross']>0 for r in neg23)}/23 le0={sum(r['_gross']<=0 for r in neg23)}/23 "
      f"sum_gross={sum(r['_gross'] for r in neg23):+.6f} sum_dist025={sum(dists):+.6f}")
# histogram (descriptive fixed bins on gap)
bins=[(0.0,0.001,"[0,0.001)"),(0.001,0.01,"[0.001,0.01)"),(0.01,0.02,"[0.01,0.02)"),
      (0.02,0.05,"[0.02,0.05)"),(0.05,0.10,"[0.05,0.10)"),(0.10,float("inf"),"[0.10,inf)")]
print("== neg23 gap025 histogram (descriptive bins) ==")
for lo,hi,lab in bins:
    gr=[r for r in neg23 if lo <= -(r["_gross"]-0.0025) < hi]
    print(f"HIST gap025{lab} n={len(gr)}/23 share={len(gr)/23:.4f} seqs=" + (",".join(r['seq'] for r in gr) or "-"))
# adjacent gaps near tier (desc gross)
print("== neg23 adjacent gross spacing (top of neg23) ==")
for i in range(min(6,len(neg23)-1)):
    a,b2=neg23[i],neg23[i+1]
    print(f"ADJ rank={i+1}->{i+2} seq={a['seq']}->{b2['seq']} gross={a['_gross']:+.6f}->{b2['_gross']:+.6f} spacing={a['_gross']-b2['_gross']:.6f}")
sp=sorted([(neg23[i]["_gross"]-neg23[i+1]["_gross"],neg23[i]["seq"],neg23[i+1]["seq"]) for i in range(22)],reverse=True)
print("ADJMAX top3=" + ",".join(f"spacing={v:.6f}:seq={a}->{b}" for v,a,b in sp[:3]))
# seg / band breakdown
print("\n== neg23 by segment and amt band ==")
for lab,*_ in SEGS:
    gr=[r for r in neg23 if seg_of[r["seq"]]==lab]; dd=[r["_gross"]-0.0025 for r in gr]
    wr=[r for r in win4 if seg_of[r["seq"]]==lab]
    print(f"NEGSEG {lab} neg={len(gr)} win={len(wr)} resid={len(gr)+len(wr)} dist_mean={st.mean(dd):+.6f} "
          f"dist_median={st.median(dd):+.6f} dist_max={max(dd):+.6f} dist_min={min(dd):+.6f} "
          f"near_absdist_lt001={sum(abs(d)<0.01 for d in dd)}/{len(gr)} seqs_near=" +
          (",".join(r['seq'] for r in gr if abs(r['_gross']-0.0025)<0.01) or "-"))
for bname in ("amt<1","amt>=1"):
    gr=[r for r in neg23 if band(r)==bname]; dd=[r["_gross"]-0.0025 for r in gr]
    wr=[r for r in win4 if band(r)==bname]
    print(f"NEGBAND {bname} neg={len(gr)} win={len(wr)} resid={len(gr)+len(wr)} dist_mean={st.mean(dd):+.6f} "
          f"dist_median={st.median(dd):+.6f} dist_max={max(dd):+.6f} dist_min={min(dd):+.6f} "
          f"amt_ratio_median={st.median([r['_f'][K] for r in gr]):.6f} "
          f"near_absdist_lt001={sum(abs(d)<0.01 for d in dd)}/{len(gr)} seqs_near=" +
          (",".join(r['seq'] for r in gr if abs(r['_gross']-0.0025)<0.01) or "-"))

print("\n== seq=814 / seq=902 composition (all ledger fields) ==")
for sq in ("814","902"):
    r=byseq[sq]
    print(f"SEQ{sq} seq={r['seq']} code={r['code']} seg={seg_of[sq]} band={band(r)} amt_ratio={r['_f'][K]:.6f} "
          f"entry={r['entry_date']} exit={r['exit_date']} hold_days={r['hold_days']} defer_days={r['defer_days']} "
          f"gross={r['_gross']:+.6f} net_r_05_ledger={r['net_r_05']} cap_ent={r['cap_ent']} "
          f"burst_signal_day={r['burst_signal_day']} cand_prev_day={r['cand_prev_day']} status={r['status']} "
          f"dist025={r['_gross']-0.0025:+.6f} gap025={0.0025-r['_gross']:.6f} "
          f"dist05={r['_gross']-0.005:+.6f} dist10={r['_gross']-0.01:+.6f} "
          f"rank_neg23_by_gross_desc={1+sum(x['_gross']>r['_gross'] for x in neg23)}/23 "
          f"rank_resid27_by_gross_desc={1+sum(x['_gross']>r['_gross'] for x in resid_all)}/27 "
          f"flip_tc=gross={r['_gross']:+.6f} (win iff tc<gross)")
r814,r902=byseq["814"],byseq["902"]
print(f"PAIR814_902 gross_diff={r814['_gross']-r902['_gross']:.6f} dist025_diff={(r814['_gross']-0.0025)-(r902['_gross']-0.0025):+.6f} "
      f"gap_ratio_902_over_814={(0.0025-r902['_gross'])/(0.0025-r814['_gross']):.4f} "
      f"amt_ratio_diff={r814['_f'][K]-r902['_f'][K]:+.6f} same_seg={int(seg_of['814']==seg_of['902'])} same_band={int(band(r814)==band(r902))}")

print("\n== near-tier trades |dist025|<0.01 ==")
near_neg=[r for r in neg23 if abs(r["_gross"]-0.0025)<0.01]
near_win=[r for r in win4 if abs(r["_gross"]-0.0025)<0.01]
near_all=sorted(near_neg+near_win, key=lambda x:-x["_gross"])
print(f"NEAR001 neg={len(near_neg)}/23 win={len(near_win)}/4 resid={len(near_all)}/27")
for r in near_all:
    print(f"NEAR seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} amt_ratio={r['_f'][K]:.6f} "
          f"gross={r['_gross']:+.6f} dist025={r['_gross']-0.0025:+.6f} absdist={abs(r['_gross']-0.0025):.6f} "
          f"side={'win' if r['_gross']>0.0025 else 'neg'} entry={r['entry_date']} exit={r['exit_date']}")
for lab,*_ in SEGS:
    print(f"NEARSEG {lab} near={sum(seg_of[r['seq']]==lab for r in near_all)}/{len(near_all)} "
          f"neg_near={sum(seg_of[r['seq']]==lab for r in near_neg)} win_near={sum(seg_of[r['seq']]==lab for r in near_win)}")
for bname in ("amt<1","amt>=1"):
    print(f"NEARBAND {bname} near={sum(band(r)==bname for r in near_all)}/{len(near_all)} "
          f"neg_near={sum(band(r)==bname for r in near_neg)} win_near={sum(band(r)==bname for r in near_win)}")
far_neg=[r for r in neg23 if abs(r["_gross"]-0.0025)>=0.01]
print(f"FAR neg_absdist_ge001={len(far_neg)}/23 nearest_far_seq={far_neg[0]['seq']} dist025={far_neg[0]['_gross']-0.0025:+.6f} "
      f"gap025={0.0025-far_neg[0]['_gross']:.6f} (3rd neg by gross)")

print("\n== win4 near-tier contrast ==")
for r in sorted(win4, key=lambda x:x["_gross"]):
    print(f"WIN seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} amt_ratio={r['_f'][K]:.6f} "
          f"entry={r['entry_date']} exit={r['exit_date']} gross={r['_gross']:+.6f} dist025={r['_gross']-0.0025:+.6f} "
          f"dist05={r['_gross']-0.005:+.6f} dist10={r['_gross']-0.01:+.6f} near001={int(abs(r['_gross']-0.0025)<0.01)}")
wd=[r["_gross"]-0.0025 for r in win4]
print(f"WINDIST n=4 mean={st.mean(wd):+.6f} median={st.median(wd):+.6f} min={min(wd):+.6f} max={max(wd):+.6f} "
      f"near001={sum(abs(d)<0.01 for d in wd)}/4 far_ge001={sum(abs(d)>=0.01 for d in wd)}/4")
print(f"CONTRAST neg23_dist_median={st.median(dists):+.6f} win4_dist_median={st.median(wd):+.6f} "
      f"median_diff={st.median(wd)-st.median(dists):.6f} neg23_near_share={len(near_neg)}/23={len(near_neg)/23:.4f} "
      f"win4_near_share={len(near_win)}/4={len(near_win)/4:.4f} "
      f"nearest_neg_absdist={min(abs(d) for d in dists):.6f}(seq814) nearest_win_absdist={min(abs(d) for d in wd):.6f}(seq904) "
      f"bracket_width_814_to_904={byseq['904']['_gross']-r814['_gross']:.6f}")

# ---- P2对照量(同5152) ----
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
for tc in TCS:
    print(f"COST tc={tc:.4f} seg34_net_mean={st.mean([r['_gross']-tc for r in seg34]):+.6f} "
          f"seg34_win={sum(r['_gross']-tc>0 for r in seg34)}/34 "
          f"all913_net_mean={st.mean([r['_gross']-tc for r in closed]):+.6f} "
          f"all913_win={sum(r['_gross']-tc>0 for r in closed)}/913")
for lab, gr in [("2021-23", [r for r in closed if r["entry_date"][:4] in ("2021","2022","2023")]),
                ("2024-26", [r for r in closed if r["entry_date"][:4] in ("2024","2025","2026")]),
                ("2026entry", [r for r in closed if r["entry_date"][:4] == "2026"])]:
    wk = defaultdict(list)
    for r in gr: wk[r["_wk"]].append(r["_net"])
    wr = [st.mean(v) for v in wk.values()]
    print(f"SEGMENT {lab} n={len(gr)} win={sum(r['_net']>0 for r in gr)}/{len(gr)} "
          f"net_mean={st.mean([r['_net'] for r in gr]):+.6f} weeks={len(wr)} week_equal_t={tstat(wr):+.4f} "
          f"week_neg={sum(x<0 for x in wr)}/{len(wr)}")
wk = defaultdict(list)
for r in closed: wk[r["_wk"]].append(r["_net"])
wr = [st.mean(v) for v in wk.values()]
print(f"WEEKALL weeks={len(wr)} week_equal_t={tstat(wr):+.4f} week_neg={sum(x<0 for x in wr)}/{len(wr)} "
      f"(10d overlapping holds, descriptive only)")
print("\nNOTE audit only (5162 residual neg23 near-tier composition): neg23=gross<=0.0025, dist025=gross-0.0025; "
      "only seq814/902 within |dist|<0.01 on neg side, win side only seq904; dropping top1+top2 is post-hoc "
      "composition audit, NOT a filter; histogram/near width descriptive, no threshold scanned for a rule; "
      "control group and rolling OOS not rerun, unverified; amt NA seq=812 (5147)")
print("formal_pass=0")
