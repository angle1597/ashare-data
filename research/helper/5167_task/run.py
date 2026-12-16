"""5167: 近档2笔与余21负笔对照审计(续5162),只审计不立过滤,formal_pass=0。
5162已证残余27中负笔23(gross<=0.0025)、dist025=gross-0.0025均值-0.069574/
中位-0.057709、近档|dist025|<0.01负笔仅seq=814(差-0.000164)与seq=902
(差-0.005810)、第三近seq=850差-0.020278;本项新增量:近档2笔(seq814/902)
vs余21负笔(负笔23剔近档2)的段分布、amt档(<1/>=1)、amt_ratio、gross/dist025
分布、入场出场/cap_ent/cand_prev_day/burst等构成对照。只审计、不立过滤、
不扫阈值(近档宽为5162描述口径,非规则搜索;n=2组只作构成描述、不作推断)。
台账/日线/特征/残余27/负笔23定义与断言对账逐字复用5162(同5157/5147):
 台账 ~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv
 日线 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
 (主板含退市,不复权,PIT isST;只读<=2026-11-30、台账代码;isST缺失fail-closed,amt缺失记NA)
 amt_ratio5_20=mean(amount,E前5行)/mean(amount,E前20行),不含E,末行=T。
 残余=逐段(按exit_date落段)amt可计算原池内,负协方差项(amt秩-均秩)(net05秩-均秩)
 升序(并列seq升序)剔top1+top2后的剩余笔(12/8/7=27);事后构成审计,不可事前执行。
断言对账5162:负笔23、dist025均值-0.069574/中位-0.057709、814差-0.000164、
 902差-0.005810、第三近850差-0.020278、残余27胜4/27净均-0.058731@0.5%。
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


# ---- 5167 新增量: 近档2笔(seq814/902) vs 余21负笔对照 ----
TCS=(0.0025,0.005,0.01)
def band(r): return "amt<1" if r["_f"][K]<1 else "amt>=1"
win4=sorted([r for r in resid_all if r["_gross"]>0.0025], key=lambda x:-x["_gross"])
neg23=sorted([r for r in resid_all if r["_gross"]<=0.0025], key=lambda x:-x["_gross"])
assert len(win4)==4 and len(neg23)==23
dists=[r["_gross"]-0.0025 for r in neg23]
assert abs(st.mean(dists)-(-0.069574))<1.5e-6, st.mean(dists)
assert abs(st.median(dists)-(-0.057709))<1.5e-6, st.median(dists)
byseq={r["seq"]:r for r in resid_all}
assert abs((byseq["814"]["_gross"]-0.0025)-(-0.000164))<1.5e-6
assert abs((byseq["902"]["_gross"]-0.0025)-(-0.005810))<1.5e-6
assert neg23[2]["seq"]=="850" and abs((neg23[2]["_gross"]-0.0025)-(-0.020278))<1.5e-6
near2=[byseq["814"],byseq["902"]]
assert all(abs(r["_gross"]-0.0025)<0.01 for r in near2)
rest21=[r for r in neg23 if r["seq"] not in ("814","902")]
assert len(rest21)==21 and all(abs(r["_gross"]-0.0025)>=0.01 for r in rest21)
print(f"ASSERT5162 OK: neg23=23 dist025_mean={st.mean(dists):+.6f} dist025_median={st.median(dists):+.6f} "
      f"seq814_dist025={byseq['814']['_gross']-0.0025:+.6f} seq902_dist025={byseq['902']['_gross']-0.0025:+.6f} "
      f"third_nearest_seq850_dist025={neg23[2]['_gross']-0.0025:+.6f} resid27_win@025=4/27 "
      f"net_mean05={st.mean([r['_net'] for r in resid_all]):+.6f}")
print("DEF near2: neg23 with |dist025|<0.01 (seq814/902); rest21: neg23 minus near2 (|dist025|>=0.01); "
      "dist025=gross-0.0025; n=2 group descriptive only, no inference")

def pctile(xs,q):  # linear interpolation, q in [0,1]
    ys=sorted(xs); pos=q*(len(ys)-1); lo=int(pos); hi=min(lo+1,len(ys)-1)
    return ys[lo]+(ys[hi]-ys[lo])*(pos-lo)
def summ(tag,gr):
    g=[r["_gross"] for r in gr]; d=[r["_gross"]-0.0025 for r in gr]; a=[r["_f"][K] for r in gr]
    print(f"{tag} n={len(gr)} seqs=" + ",".join(r['seq'] for r in gr))
    print(f"{tag}SEG " + " ".join(f"{lab}={sum(seg_of[r['seq']]==lab for r in gr)}/{len(gr)}"
          f"({sum(seg_of[r['seq']]==lab for r in gr)/len(gr):.4f})" for lab,*_ in SEGS))
    print(f"{tag}BAND amt<1={sum(band(r)=='amt<1' for r in gr)}/{len(gr)}"
          f"({sum(band(r)=='amt<1' for r in gr)/len(gr):.4f}) "
          f"amt>=1={sum(band(r)=='amt>=1' for r in gr)}/{len(gr)}"
          f"({sum(band(r)=='amt>=1' for r in gr)/len(gr):.4f})")
    print(f"{tag}AMT amt_ratio mean={st.mean(a):.6f} median={st.median(a):.6f} "
          f"min={min(a):.6f} max={max(a):.6f} p25={pctile(a,0.25):.6f} p75={pctile(a,0.75):.6f}")
    print(f"{tag}GROSS gross mean={st.mean(g):+.6f} median={st.median(g):+.6f} min={min(g):+.6f} "
          f"max={max(g):+.6f} p10={pctile(g,0.10):+.6f} p25={pctile(g,0.25):+.6f} "
          f"p75={pctile(g,0.75):+.6f} p90={pctile(g,0.90):+.6f} gt0={sum(x>0 for x in g)}/{len(gr)} "
          f"sum_gross={sum(g):+.6f}")
    print(f"{tag}DIST dist025 mean={st.mean(d):+.6f} median={st.median(d):+.6f} min={min(d):+.6f} "
          f"max={max(d):+.6f} p10={pctile(d,0.10):+.6f} p25={pctile(d,0.25):+.6f} "
          f"p75={pctile(d,0.75):+.6f} p90={pctile(d,0.90):+.6f} "
          f"gap025_mean={st.mean([-x for x in d]):.6f} gap025_median={st.median([-x for x in d]):.6f} "
          f"sum_dist025={sum(d):+.6f}")
    for tc in TCS:
        print(f"{tag}COST tc={tc:.4f} net_mean={st.mean([r['_gross']-tc for r in gr]):+.6f} "
              f"net_median={st.median([r['_gross']-tc for r in gr]):+.6f} "
              f"win={sum(r['_gross']-tc>0 for r in gr)}/{len(gr)}")
    print(f"{tag}ENTRY entry_min={min(r['entry_date'] for r in gr)} entry_max={max(r['entry_date'] for r in gr)} "
          f"exit_min={min(r['exit_date'] for r in gr)} exit_max={max(r['exit_date'] for r in gr)} "
          f"entry_months=" + ",".join(f"{m}:{sum(r['entry_date'][:7]==m for r in gr)}"
              for m in sorted(set(r['entry_date'][:7] for r in gr))) +
          f" hold_days=" + ",".join(sorted(set(r['hold_days'] for r in gr))) +
          f" defer_days=" + ",".join(sorted(set(r['defer_days'] for r in gr))) +
          f" burst1={sum(r['burst_signal_day']=='1' for r in gr)}/{len(gr)} "
          f"status_closed={sum(r['status']=='closed' for r in gr)}/{len(gr)}")
    cap=[float(r["cap_ent"]) for r in gr]; cand=[r["_cand"] for r in gr]
    print(f"{tag}LEDGER cap_ent mean={st.mean(cap):.6f} median={st.median(cap):.6f} "
          f"min={min(cap):.6f} max={max(cap):.6f} cand_prev_day mean={st.mean(cand):.4f} "
          f"median={st.median(cand):.4f} min={min(cand)} max={max(cand)} "
          f"codes=" + ",".join(r['code'] for r in gr))
    return dict(g=g,d=d,a=a,cap=cap,cand=cand)

print("\n== near2 (seq814/902) composition ==")
s_near=summ("NEAR2",near2)
print("\n== rest21 (neg23 minus near2) composition ==")
s_rest=summ("REST21",rest21)
print("\n== neg23 total (for share denominators) ==")
s_neg=summ("NEG23",neg23)

print("\n== near2 vs rest21 contrast (descriptive differences, near2 minus rest21) ==")
for lab,*_ in SEGS:
    print(f"CONTRASTSEG {lab} near2={sum(seg_of[r['seq']]==lab for r in near2)}/2 "
          f"rest21={sum(seg_of[r['seq']]==lab for r in rest21)}/21 "
          f"share_diff={sum(seg_of[r['seq']]==lab for r in near2)/2-sum(seg_of[r['seq']]==lab for r in rest21)/21:+.4f} "
          f"rest21_seqs=" + (",".join(r['seq'] for r in rest21 if seg_of[r['seq']]==lab) or "-"))
for bname in ("amt<1","amt>=1"):
    print(f"CONTRASTBAND {bname} near2={sum(band(r)==bname for r in near2)}/2 "
          f"rest21={sum(band(r)==bname for r in rest21)}/21 "
          f"share_diff={sum(band(r)==bname for r in near2)/2-sum(band(r)==bname for r in rest21)/21:+.4f} "
          f"rest21_seqs=" + ",".join(r['seq'] for r in rest21 if band(r)==bname))
print(f"CONTRAST amt_ratio_mean_diff={st.mean(s_near['a'])-st.mean(s_rest['a']):+.6f} "
      f"amt_ratio_median_diff={st.median(s_near['a'])-st.median(s_rest['a']):+.6f} "
      f"gross_mean_diff={st.mean(s_near['g'])-st.mean(s_rest['g']):+.6f} "
      f"gross_median_diff={st.median(s_near['g'])-st.median(s_rest['g']):+.6f} "
      f"dist025_mean_diff={st.mean(s_near['d'])-st.mean(s_rest['d']):+.6f} "
      f"dist025_median_diff={st.median(s_near['d'])-st.median(s_rest['d']):+.6f} "
      f"cap_ent_mean_diff={st.mean(s_near['cap'])-st.mean(s_rest['cap']):+.6f} "
      f"cap_ent_median_diff={st.median(s_near['cap'])-st.median(s_rest['cap']):+.6f} "
      f"cand_mean_diff={st.mean(s_near['cand'])-st.mean(s_rest['cand']):+.4f}")
# rank of near2 values inside neg23 (descriptive placement)
for sq in ("814","902"):
    r=byseq[sq]
    print(f"RANK seq={sq} gross_rank_neg23_desc={1+sum(x['_gross']>r['_gross'] for x in neg23)}/23 "
          f"amt_ratio_rank_neg23_desc={1+sum(x['_f'][K]>r['_f'][K] for x in neg23)}/23 "
          f"amt_ratio_rank_neg23_asc={1+sum(x['_f'][K]<r['_f'][K] for x in neg23)}/23 "
          f"cap_ent_rank_neg23_desc={1+sum(float(x['cap_ent'])>float(r['cap_ent']) for x in neg23)}/23 "
          f"cand_rank_neg23_desc={1+sum(x['_cand']>r['_cand'] for x in neg23)}/23 "
          f"entry_rank_neg23_asc={1+sum(x['entry_date']<r['entry_date'] for x in neg23)}/23")
# rest21 nearest/farthest and gap to near2
print(f"REST21EDGE nearest_seq={rest21[0]['seq']} dist025={rest21[0]['_gross']-0.0025:+.6f} "
      f"spacing_from_seq902={byseq['902']['_gross']-rest21[0]['_gross']:.6f} "
      f"farthest_seq={rest21[-1]['seq']} dist025={rest21[-1]['_gross']-0.0025:+.6f} "
      f"near2_share_of_neg23=2/23={2/23:.4f} rest21_share_of_neg23=21/23={21/23:.4f} "
      f"near2_sum_gross_share_of_neg23_sum={sum(s_near['g'])/sum(s_neg['g']):+.4f} "
      f"rest21_sum_gross_share_of_neg23_sum={sum(s_rest['g'])/sum(s_neg['g']):+.4f}")
# per-trade rows both groups (gross desc)
print("\n== per-trade rows: near2 then rest21 (gross desc within group) ==")
for tag,gr in (("NEAR2ROW",near2),("REST21ROW",rest21)):
    for i,r in enumerate(gr,1):
        print(f"{tag} rank_in_group={i}/{len(gr)} seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} "
              f"band={band(r)} amt_ratio={r['_f'][K]:.6f} entry={r['entry_date']} exit={r['exit_date']} "
              f"hold_days={r['hold_days']} defer_days={r['defer_days']} gross={r['_gross']:+.6f} "
              f"dist025={r['_gross']-0.0025:+.6f} dist05={r['_gross']-0.005:+.6f} dist10={r['_gross']-0.01:+.6f} "
              f"cap_ent={r['cap_ent']} burst_signal_day={r['burst_signal_day']} cand_prev_day={r['cand_prev_day']}")
# seg x band cross-tab both groups
print("\n== seg x amt-band cross-tab ==")
for tag,gr in (("NEAR2X",near2),("REST21X",rest21),("NEG23X",neg23)):
    for lab,*_ in SEGS:
        cells=[]
        for bname in ("amt<1","amt>=1"):
            cell=[r for r in gr if seg_of[r["seq"]]==lab and band(r)==bname]
            cells.append(f"{bname}={len(cell)}({','.join(r['seq'] for r in cell) or '-'})")
        print(f"{tag} {lab} " + " ".join(cells))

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
print("\nNOTE audit only (5167 near2 seq814/902 vs rest21 neg trades): near2=|dist025|<0.01 within neg23, "
      "rest21=neg23 minus near2; n=2 descriptive composition only, no inference, NOT a filter, "
      "no threshold scanned for a rule; dropping top1+top2 is post-hoc composition audit; "
      "control group and rolling OOS not rerun, unverified; amt NA seq=812 (5147)")
print("formal_pass=0")
