"""5187: 最深3笔内集中度审计(续5182),只审计不立过滤,formal_pass=0。
5182已证最大格7笔最深3(852,857,859)sum=-0.374388占格+0.6681、余4(850,853,854,858)sum=-0.186005占格+0.3319;本项新增量:最深3内拆最深1笔852与次深2笔857,859逐笔构成/份额/均值中位/三成本胜数/amt/entry,并与格内余4笔并列对照。只审计、不立过滤、不扫阈值。台账/日线/特征/残余/负笔/近档/余21/最大格/余14/最深3/余4定义与断言逐字复用5182。断言对账5182关键数字。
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


# ---- 5177 新增量: 最大交叉格(6月amt<1,7笔)逐笔 vs 余14对照 ----
TCS=(0.0025,0.005,0.01)
def pctile(xs,q):
    ys=sorted(xs); pos=q*(len(ys)-1); lo=int(pos); hi=min(lo+1,len(ys)-1)
    return ys[lo]+(ys[hi]-ys[lo])*(pos-lo)
# 断言对账5167/5172
assert [sum(seg_of[r['seq']]==lab for r in rest21) for lab,*_ in SEGS]==[9,8,4]
assert (sum(band(r)=='amt<1' for r in rest21),sum(band(r)=='amt>=1' for r in rest21))==(16,5)
assert abs(st.mean([r['_gross'] for r in rest21])-(-0.073415))<1.5e-6
assert abs(st.median([r['_gross'] for r in rest21])-(-0.060976))<1.5e-6
assert abs(sum(r['_gross'] for r in rest21)-(-1.541722))<1.5e-6
assert abs(st.mean([r['_gross']-0.0025 for r in rest21])-(-0.075915))<1.5e-6
assert abs(sum(r['_gross']-0.0025 for r in rest21)-(-1.594222))<1.5e-6
assert abs(st.mean([r['_gross'] for r in near2])-(-0.000487))<1.5e-6
assert abs(sum(r['_gross'] for r in near2)-(-0.000974))<1.5e-6
exp_cross={("2026-03seg","amt<1"):7,("2026-03seg","amt>=1"):2,("2026-06seg","amt<1"):7,
 ("2026-06seg","amt>=1"):1,("2026-10seg","amt<1"):2,("2026-10seg","amt>=1"):2}
for (lab,b),n in exp_cross.items():
    assert sum(seg_of[r['seq']]==lab and band(r)==b for r in rest21)==n,(lab,b)
print("ASSERT5167 OK: rest21 seg=9/8/4 band amt<1=16 amt>=1=5 cross=7/2,7/1,2/2 "
      "gross_mean=-0.073415 gross_median=-0.060976 sum_gross=-1.541722 "
      "dist025_mean=-0.075915 sum_dist025=-1.594222 near2_gross_mean=-0.000487 sum_gross=-0.000974")

R21_G=sum(r['_gross'] for r in rest21); R21_D=sum(r['_gross']-0.0025 for r in rest21)
NEG_G=sum(r['_gross'] for r in neg23)
# 最大格: 六交叉格中 |sum_gross| 最大者(5172: 6月amt<1); 并列笔数7者另有3月amt<1
cells={(lab,b):[r for r in rest21 if seg_of[r['seq']]==lab and band(r)==b]
       for lab,*_ in SEGS for b in ("amt<1","amt>=1")}
maxkey=max(cells,key=lambda k:abs(sum(r['_gross'] for r in cells[k])))
assert maxkey==("2026-06seg","amt<1"),maxkey
maxcell=cells[maxkey]  # rest21已gross降序, 过滤保序
assert [r['seq'] for r in maxcell]==["850","853","854","858","859","857","852"]
CELL_G=sum(r['_gross'] for r in maxcell); CELL_D=sum(r['_gross']-0.0025 for r in maxcell)
assert abs(CELL_G-(-0.560393))<1.5e-6 and abs(CELL_G/R21_G-0.3635)<5.5e-5
assert abs(st.mean([r['_gross'] for r in maxcell])-(-0.080056))<1.5e-6
assert abs(st.median([r['_gross'] for r in maxcell])-(-0.081566))<1.5e-6
assert abs(min(r['_gross'] for r in maxcell)-(-0.163763))<1.5e-6
assert abs(max(r['_gross'] for r in maxcell)-(-0.017778))<1.5e-6
assert abs(CELL_D-(-0.577893))<1.5e-6 and abs(CELL_D/R21_D-0.3625)<5.5e-5
assert abs(st.mean([r['_f'][K] for r in maxcell])-0.822527)<1.5e-6
assert abs(st.median([r['_f'][K] for r in maxcell])-0.817010)<1.5e-6
cellseqs=set(r['seq'] for r in maxcell)
rest14=[r for r in rest21 if r['seq'] not in cellseqs]
assert len(rest14)==14 and not (cellseqs & set(r['seq'] for r in rest14))
assert abs(sum(r['_gross'] for r in rest14)-(R21_G-CELL_G))<1e-9
print(f"ASSERT5172 OK: maxcell=2026-06seg|amt<1 n=7/21 seqs=850,853,854,858,859,857,852 "
      f"sum_gross={CELL_G:+.6f} share_rest21={CELL_G/R21_G:+.4f} gross_mean={st.mean([r['_gross'] for r in maxcell]):+.6f} "
      f"gross_median={st.median([r['_gross'] for r in maxcell]):+.6f} sum_dist025={CELL_D:+.6f} "
      f"share_rest21_dist={CELL_D/R21_D:+.4f}; rest21 sum_gross={R21_G:+.6f}; rest14 n=14 sum_gross={sum(r['_gross'] for r in rest14):+.6f}")
print("DEF maxcell7: rest21 seg=2026-06seg & band=amt<1 (largest |sum_gross| of 6 cross cells, 5172); "
      "rest14: rest21 minus maxcell7; shares vs cell sum, rest14 sum and rest21 sum_gross/sum_dist025 "
      "(all negative, share positive); post-hoc audit only, no filter, no threshold scanned")

def cell(tag,label,gr,den_n=21):
    if not gr:
        print(f"{tag} {label} n=0/{den_n}(0.0000) seqs=- gross_sum=+0.000000 dist025_sum=+0.000000 "
              f"share_rest21_sum_gross=+0.0000 share_rest21_sum_dist025=+0.0000"); return
    g=[r['_gross'] for r in gr]; d=[x-0.0025 for x in g]; a=[r['_f'][K] for r in gr]
    print(f"{tag} {label} n={len(gr)}/{den_n}({len(gr)/den_n:.4f}) seqs=" + ",".join(r['seq'] for r in gr))
    print(f"{tag}GROSS {label} mean={st.mean(g):+.6f} median={st.median(g):+.6f} min={min(g):+.6f} max={max(g):+.6f} "
          f"p10={pctile(g,0.10):+.6f} p25={pctile(g,0.25):+.6f} p75={pctile(g,0.75):+.6f} p90={pctile(g,0.90):+.6f} "
          f"gt0={sum(x>0 for x in g)}/{len(gr)} sum_gross={sum(g):+.6f} "
          f"share_rest21_sum_gross={sum(g)/R21_G:+.4f} share_neg23_sum_gross={sum(g)/NEG_G:+.4f}")
    print(f"{tag}DIST {label} dist025_mean={st.mean(d):+.6f} median={st.median(d):+.6f} min={min(d):+.6f} max={max(d):+.6f} "
          f"p10={pctile(d,0.10):+.6f} p25={pctile(d,0.25):+.6f} p75={pctile(d,0.75):+.6f} p90={pctile(d,0.90):+.6f} "
          f"gap_mean={st.mean([-x for x in d]):.6f} sum_dist025={sum(d):+.6f} share_rest21_sum_dist025={sum(d)/R21_D:+.4f}")
    print(f"{tag}AMT {label} amt_ratio mean={st.mean(a):.6f} median={st.median(a):.6f} min={min(a):.6f} max={max(a):.6f}")
    for tc in TCS:
        print(f"{tag}COST {label} tc={tc:.4f} net_mean={st.mean([x-tc for x in g]):+.6f} "
              f"net_median={st.median([x-tc for x in g]):+.6f} win={sum(x-tc>0 for x in g)}/{len(gr)}")
    print(f"{tag}ENTRY {label} entry={min(r['entry_date'] for r in gr)}..{max(r['entry_date'] for r in gr)} "
          f"exit={min(r['exit_date'] for r in gr)}..{max(r['exit_date'] for r in gr)} "
          f"hold=" + ",".join(sorted(set(r['hold_days'] for r in gr))) +
          f" defer=" + ",".join(sorted(set(r['defer_days'] for r in gr))) +
          f" burst1={sum(r['burst_signal_day']=='1' for r in gr)}/{len(gr)}")

print("\n== maxcell7 vs rest14 vs rest21 (denominator) ==")
cell("MAXCELL7","2026-06seg|amt<1",maxcell)
cell("REST14","rest21_minus_maxcell7",rest14)
cell("REST21","ALL",rest21)
# 对照差值(描述量)
for nm,f in [("gross_mean",lambda gr:st.mean([r['_gross'] for r in gr])),
             ("gross_median",lambda gr:st.median([r['_gross'] for r in gr])),
             ("dist025_mean",lambda gr:st.mean([r['_gross']-0.0025 for r in gr])),
             ("amt_ratio_mean",lambda gr:st.mean([r['_f'][K] for r in gr])),
             ("amt_ratio_median",lambda gr:st.median([r['_f'][K] for r in gr]))]:
    print(f"DIFF {nm} maxcell7={f(maxcell):+.6f} rest14={f(rest14):+.6f} diff_cell_minus_rest14={f(maxcell)-f(rest14):+.6f}")
R14_G=sum(r['_gross'] for r in rest14); R14_D=sum(r['_gross']-0.0025 for r in rest14)
print(f"SHARECHECK maxcell7+rest14 n_sum={len(maxcell)+len(rest14)} sum_gross={CELL_G+R14_G:+.6f} "
      f"share_sum={(CELL_G+R14_G)/R21_G:+.4f} sum_dist025={CELL_D+R14_D:+.6f} share_sum={(CELL_D+R14_D)/R21_D:+.4f} "
      f"maxcell_share={CELL_G/R21_G:+.4f} rest14_share={R14_G/R21_G:+.4f}")
assert len(maxcell)+len(rest14)==21 and abs(CELL_G+R14_G-R21_G)<1e-9 and abs(CELL_D+R14_D-R21_D)<1e-9

print("\n== rest14 composition by seg/band/cell (compact) ==")
for kind,groups in [("seg",[(lab,[r for r in rest14 if seg_of[r['seq']]==lab]) for lab,*_ in SEGS]),
                    ("band",[(b,[r for r in rest14 if band(r)==b]) for b in ("amt<1","amt>=1")]),
                    ("cell",[(f"{lab}|{b}",[r for r in rest14 if seg_of[r['seq']]==lab and band(r)==b])
                             for lab,*_ in SEGS for b in ("amt<1","amt>=1")])]:
    for lab,gr in groups:
        sg=sum(r['_gross'] for r in gr)
        print(f"REST14COMP {kind} {lab} n={len(gr)}/14({len(gr)/14:.4f}) seqs=" +
              (",".join(r['seq'] for r in gr) if gr else "-") +
              f" sum_gross={sg:+.6f} share_rest14_sum_gross={sg/R14_G:+.4f} share_rest21_sum_gross={sg/R21_G:+.4f} "
              f"gross_mean={(st.mean([r['_gross'] for r in gr]) if gr else 0.0):+.6f}")

print("\n== per-trade rows maxcell7 (gross desc) ==")
cum=0.0
for i,r in enumerate(maxcell,1):
    cum+=r['_gross']
    print(f"MAXCELLROW rank={i}/7 seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} "
          f"amt_ratio={r['_f'][K]:.6f} entry={r['entry_date']} exit={r['exit_date']} gross={r['_gross']:+.6f} "
          f"dist025={r['_gross']-0.0025:+.6f} share_cell_sum_gross={r['_gross']/CELL_G:+.4f} "
          f"share_cell_sum_dist025={(r['_gross']-0.0025)/CELL_D:+.4f} share_rest21_sum_gross={r['_gross']/R21_G:+.4f} "
          f"cum_share_cell_sum_gross={cum/CELL_G:+.4f} cap_ent={r['cap_ent']} cand_prev_day={r['cand_prev_day']}")
# 格内集中度: 最深1/2/3笔
deep=sorted(maxcell,key=lambda r:r['_gross'])
for k in (1,2,3):
    sg=sum(r['_gross'] for r in deep[:k])
    print(f"CONC deepest{k} seqs=" + ",".join(r['seq'] for r in deep[:k]) +
          f" sum_gross={sg:+.6f} share_cell_sum_gross={sg/CELL_G:+.4f} share_rest21_sum_gross={sg/R21_G:+.4f}")
shallow=sorted(maxcell,key=lambda r:-r['_gross'])
for k in (1,2,3):
    sg=sum(r['_gross'] for r in shallow[:k])
    print(f"CONC shallowest{k} seqs=" + ",".join(r['seq'] for r in shallow[:k]) +
          f" sum_gross={sg:+.6f} share_cell_sum_gross={sg/CELL_G:+.4f} share_rest21_sum_gross={sg/R21_G:+.4f}")

print("\n== per-trade rows rest14 (gross desc) ==")
for i,r in enumerate(rest14,1):
    print(f"REST14ROW rank={i}/14 seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} "
          f"amt_ratio={r['_f'][K]:.6f} entry={r['entry_date']} exit={r['exit_date']} gross={r['_gross']:+.6f} "
          f"dist025={r['_gross']-0.0025:+.6f} share_rest14_sum_gross={r['_gross']/R14_G:+.4f} "
          f"share_rest21_sum_gross={r['_gross']/R21_G:+.4f} cap_ent={r['cap_ent']} cand_prev_day={r['cand_prev_day']}")

# ---- 5182 新增量: 最大格最深3笔 vs 格内余4笔 ----
deep3=sorted(maxcell,key=lambda r:r['_gross'])[:3]  # gross升序:852,857,859
deep3_desc=sorted(deep3,key=lambda r:-r['_gross'])  # 859,857,852
rest4=[r for r in maxcell if r['seq'] not in set(x['seq'] for x in deep3)]  # 保maxcell gross降序
assert [r['seq'] for r in deep3]==["852","857","859"],[r['seq'] for r in deep3]
assert [r['seq'] for r in rest4]==["850","853","854","858"],[r['seq'] for r in rest4]
D3_G=sum(r['_gross'] for r in deep3); D3_D=sum(r['_gross']-0.0025 for r in deep3)
R4_G=sum(r['_gross'] for r in rest4); R4_D=sum(r['_gross']-0.0025 for r in rest4)
assert abs(D3_G-(-0.374388))<1.5e-6 and abs(D3_G/CELL_G-0.6681)<5.5e-5 and abs(D3_G/R21_G-0.2428)<5.5e-5
assert abs(R4_G-(-0.186005))<1.5e-6 and abs(D3_G+R4_G-CELL_G)<1e-9 and abs(D3_D+R4_D-CELL_D)<1e-9
assert abs(st.mean([r['_gross'] for r in maxcell])-(-0.080056))<1.5e-6
assert abs(st.median([r['_gross'] for r in maxcell])-(-0.081566))<1.5e-6
assert abs(sum(r['_gross'] for r in rest14)-(-0.981329))<1.5e-6
print(f"ASSERT5177 OK: maxcell7 sum_gross={CELL_G:+.6f} share_rest21={CELL_G/R21_G:+.4f} "
      f"gross_mean={st.mean([r['_gross'] for r in maxcell]):+.6f} gross_median={st.median([r['_gross'] for r in maxcell]):+.6f} "
      f"sum_dist025={CELL_D:+.6f} share_rest21_dist={CELL_D/R21_D:+.4f} rest14_sum_gross={sum(r['_gross'] for r in rest14):+.6f} "
      f"deepest3 seqs=852,857,859 sum_gross={D3_G:+.6f} share_cell={D3_G/CELL_G:+.4f} share_rest21={D3_G/R21_G:+.4f}")
print("DEF deep3: maxcell7 three smallest gross (852,857,859, post-hoc depth order); "
      "rest4inCell: maxcell7 minus deep3 (850,853,854,858); shares vs cell7 sum, rest21 sum_gross/sum_dist025 "
      "(all negative, share positive); post-hoc audit only, no filter, no threshold scanned")
def grp5182(tag,label,gr):
    g=[r['_gross'] for r in gr]; d=[x-0.0025 for x in g]; a=[r['_f'][K] for r in gr]
    print(f"{tag} {label} n={len(gr)}/7({len(gr)/7:.4f}) n_rest21={len(gr)}/21({len(gr)/21:.4f}) seqs=" + ",".join(r['seq'] for r in gr))
    print(f"{tag}GROSS {label} mean={st.mean(g):+.6f} median={st.median(g):+.6f} min={min(g):+.6f} max={max(g):+.6f} "
          f"p10={pctile(g,0.10):+.6f} p25={pctile(g,0.25):+.6f} p75={pctile(g,0.75):+.6f} p90={pctile(g,0.90):+.6f} "
          f"gt0={sum(x>0 for x in g)}/{len(gr)} sum_gross={sum(g):+.6f} share_cell_sum_gross={sum(g)/CELL_G:+.4f} "
          f"share_rest21_sum_gross={sum(g)/R21_G:+.4f} share_neg23_sum_gross={sum(g)/NEG_G:+.4f}")
    print(f"{tag}DIST {label} dist025_mean={st.mean(d):+.6f} median={st.median(d):+.6f} min={min(d):+.6f} max={max(d):+.6f} "
          f"p10={pctile(d,0.10):+.6f} p25={pctile(d,0.25):+.6f} p75={pctile(d,0.75):+.6f} p90={pctile(d,0.90):+.6f} "
          f"gap_mean={st.mean([-x for x in d]):.6f} sum_dist025={sum(d):+.6f} share_cell_sum_dist025={sum(d)/CELL_D:+.4f} "
          f"share_rest21_sum_dist025={sum(d)/R21_D:+.4f}")
    print(f"{tag}AMT {label} amt_ratio mean={st.mean(a):.6f} median={st.median(a):.6f} min={min(a):.6f} max={max(a):.6f}")
    for tc in TCS:
        print(f"{tag}COST {label} tc={tc:.4f} net_mean={st.mean([x-tc for x in g]):+.6f} "
              f"net_median={st.median([x-tc for x in g]):+.6f} win={sum(x-tc>0 for x in g)}/{len(gr)}")
    print(f"{tag}ENTRY {label} entry={min(r['entry_date'] for r in gr)}..{max(r['entry_date'] for r in gr)} "
          f"exit={min(r['exit_date'] for r in gr)}..{max(r['exit_date'] for r in gr)} "
          f"hold=" + ",".join(sorted(set(r['hold_days'] for r in gr))) +
          f" defer=" + ",".join(sorted(set(r['defer_days'] for r in gr))) +
          f" burst1={sum(r['burst_signal_day']=='1' for r in gr)}/{len(gr)}")
print("\n== deep3 vs rest4inCell vs maxcell7 (denominator) ==")
grp5182("DEEP3","maxcell_deepest3",deep3_desc)
grp5182("REST4","maxcell_minus_deep3",rest4)
grp5182("MAXCELL7B","2026-06seg|amt<1",maxcell)
for nm,f in [("gross_mean",lambda gr:st.mean([r['_gross'] for r in gr])),
             ("gross_median",lambda gr:st.median([r['_gross'] for r in gr])),
             ("dist025_mean",lambda gr:st.mean([r['_gross']-0.0025 for r in gr])),
             ("dist025_median",lambda gr:st.median([r['_gross']-0.0025 for r in gr])),
             ("amt_ratio_mean",lambda gr:st.mean([r['_f'][K] for r in gr])),
             ("amt_ratio_median",lambda gr:st.median([r['_f'][K] for r in gr]))]:
    print(f"DIFF5182 {nm} deep3={f(deep3):+.6f} rest4={f(rest4):+.6f} diff_deep3_minus_rest4={f(deep3)-f(rest4):+.6f}")
print(f"SHARECHECK5182 deep3+rest4 n_sum={len(deep3)+len(rest4)} sum_gross={D3_G+R4_G:+.6f} "
      f"share_cell_sum={(D3_G+R4_G)/CELL_G:+.4f} sum_dist025={D3_D+R4_D:+.6f} share_cell_dist_sum={(D3_D+R4_D)/CELL_D:+.4f} "
      f"deep3_share_cell={D3_G/CELL_G:+.4f} rest4_share_cell={R4_G/CELL_G:+.4f} "
      f"deep3_share_rest21={D3_G/R21_G:+.4f} rest4_share_rest21={R4_G/R21_G:+.4f}")
print("\n== per-trade rows deep3 (gross desc) and rest4 (gross desc) ==")
for tag,gr,gsum,dsum in [("DEEP3ROW",deep3_desc,D3_G,D3_D),("REST4ROW",rest4,R4_G,R4_D)]:
    cum=0.0
    for i,r in enumerate(gr,1):
        cum+=r['_gross']
        print(f"{tag} rank={i}/{len(gr)} seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} "
              f"amt_ratio={r['_f'][K]:.6f} entry={r['entry_date']} exit={r['exit_date']} gross={r['_gross']:+.6f} "
              f"dist025={r['_gross']-0.0025:+.6f} share_group_sum_gross={r['_gross']/gsum:+.4f} "
              f"share_group_sum_dist025={(r['_gross']-0.0025)/dsum:+.4f} share_cell_sum_gross={r['_gross']/CELL_G:+.4f} "
              f"share_cell_sum_dist025={(r['_gross']-0.0025)/CELL_D:+.4f} share_rest21_sum_gross={r['_gross']/R21_G:+.4f} "
              f"share_rest21_sum_dist025={(r['_gross']-0.0025)/R21_D:+.4f} cum_share_group_sum_gross={cum/gsum:+.4f} "
              f"cap_ent={r['cap_ent']} cand_prev_day={r['cand_prev_day']}")
# 组内集中度与边界间隙(描述量)
print(f"GAP5182 deep3_shallowest859_gross={byseq['859']['_gross']:+.6f} rest4_deepest858_gross={byseq['858']['_gross']:+.6f} "
      f"gap_859_minus_858={byseq['859']['_gross']-byseq['858']['_gross']:+.6f} "
      f"deep3_range={max(r['_gross'] for r in deep3)-min(r['_gross'] for r in deep3):.6f} "
      f"rest4_range={max(r['_gross'] for r in rest4)-min(r['_gross'] for r in rest4):.6f}")
for tag,gr in [("deep3",deep3),("rest4",rest4)]:
    dd=sorted(gr,key=lambda r:r['_gross'])
    for k in range(1,len(gr)+1):
        sg=sum(r['_gross'] for r in dd[:k])
        print(f"CONC5182 {tag}_deepest{k} seqs=" + ",".join(r['seq'] for r in dd[:k]) +
              f" sum_gross={sg:+.6f} share_group={sg/sum(r['_gross'] for r in gr):+.4f} share_cell={sg/CELL_G:+.4f} share_rest21={sg/R21_G:+.4f}")


# ---- 5187 新增量: 最深3内 最深1笔 vs 次深2笔, 与格内余4笔并列 ----
deep1=[byseq["852"]]; next2_desc=[byseq["859"],byseq["857"]]  # gross降序
next2=sorted(next2_desc,key=lambda r:r['_gross'])  # 857,859
assert [r['seq'] for r in sorted(deep3,key=lambda r:r['_gross'])]==["852","857","859"]
assert deep1[0]['_gross']==min(r['_gross'] for r in maxcell)
assert set(r['seq'] for r in deep1+next2)==set(r['seq'] for r in deep3)
assert not (set(r['seq'] for r in deep1+next2) & set(r['seq'] for r in rest4))
D1_G=sum(r['_gross'] for r in deep1); D1_D=sum(r['_gross']-0.0025 for r in deep1)
N2_G=sum(r['_gross'] for r in next2); N2_D=sum(r['_gross']-0.0025 for r in next2)
# 对账5182: deep3/rest4/cell
assert abs(D3_G-(-0.374388))<1.5e-6 and abs(D3_G/CELL_G-0.6681)<5.5e-5
assert abs(R4_G-(-0.186005))<1.5e-6 and abs(R4_G/CELL_G-0.3319)<5.5e-5
assert abs(D1_G+N2_G-D3_G)<1e-9 and abs(D1_D+N2_D-D3_D)<1e-9
assert abs(D1_G+N2_G+R4_G-CELL_G)<1e-9 and abs(D1_D+N2_D+R4_D-CELL_D)<1e-9
print(f"ASSERT5182 OK: deep3 sum_gross={D3_G:+.6f} share_cell={D3_G/CELL_G:+.4f} share_rest21={D3_G/R21_G:+.4f} "
      f"gross_mean={st.mean([r['_gross'] for r in deep3]):+.6f} gross_median={st.median([r['_gross'] for r in deep3]):+.6f}; "
      f"rest4 sum_gross={R4_G:+.6f} share_cell={R4_G/CELL_G:+.4f} share_rest21={R4_G/R21_G:+.4f} "
      f"gross_mean={st.mean([r['_gross'] for r in rest4]):+.6f} gross_median={st.median([r['_gross'] for r in rest4]):+.6f}; "
      f"cell7 sum_gross={CELL_G:+.6f}")
print("DEF deep1: deepest single trade in maxcell7/deep3 (852); next2: deep3 minus deep1 (857,859); "
      "rest4inCell unchanged (850,853,854,858); shares vs deep3 sum, cell7 sum, rest21 sum_gross/sum_dist025 "
      "(all negative, share positive); post-hoc audit only, no filter, no threshold scanned")
def grp5187(tag,label,gr):
    g=[r['_gross'] for r in gr]; d=[x-0.0025 for x in g]; a=[r['_f'][K] for r in gr]
    print(f"{tag} {label} n={len(gr)} n_cell={len(gr)}/7({len(gr)/7:.4f}) n_rest21={len(gr)}/21({len(gr)/21:.4f}) seqs=" + ",".join(r['seq'] for r in gr))
    print(f"{tag}GROSS {label} mean={st.mean(g):+.6f} median={st.median(g):+.6f} min={min(g):+.6f} max={max(g):+.6f} "
          f"p10={pctile(g,0.10):+.6f} p25={pctile(g,0.25):+.6f} p75={pctile(g,0.75):+.6f} p90={pctile(g,0.90):+.6f} "
          f"gt0={sum(x>0 for x in g)}/{len(gr)} sum_gross={sum(g):+.6f} share_deep3_sum_gross={sum(g)/D3_G:+.4f} "
          f"share_cell_sum_gross={sum(g)/CELL_G:+.4f} share_rest21_sum_gross={sum(g)/R21_G:+.4f} share_neg23_sum_gross={sum(g)/NEG_G:+.4f}")
    print(f"{tag}DIST {label} dist025_mean={st.mean(d):+.6f} median={st.median(d):+.6f} min={min(d):+.6f} max={max(d):+.6f} "
          f"p10={pctile(d,0.10):+.6f} p25={pctile(d,0.25):+.6f} p75={pctile(d,0.75):+.6f} p90={pctile(d,0.90):+.6f} "
          f"gap_mean={st.mean([-x for x in d]):.6f} sum_dist025={sum(d):+.6f} share_deep3_sum_dist025={sum(d)/D3_D:+.4f} "
          f"share_cell_sum_dist025={sum(d)/CELL_D:+.4f} share_rest21_sum_dist025={sum(d)/R21_D:+.4f}")
    print(f"{tag}AMT {label} amt_ratio mean={st.mean(a):.6f} median={st.median(a):.6f} min={min(a):.6f} max={max(a):.6f}")
    for tc in TCS:
        print(f"{tag}COST {label} tc={tc:.4f} net_mean={st.mean([x-tc for x in g]):+.6f} "
              f"net_median={st.median([x-tc for x in g]):+.6f} win={sum(x-tc>0 for x in g)}/{len(gr)}")
    print(f"{tag}ENTRY {label} entry={min(r['entry_date'] for r in gr)}..{max(r['entry_date'] for r in gr)} "
          f"exit={min(r['exit_date'] for r in gr)}..{max(r['exit_date'] for r in gr)} "
          f"hold=" + ",".join(sorted(set(r['hold_days'] for r in gr))) +
          f" defer=" + ",".join(sorted(set(r['defer_days'] for r in gr))) +
          f" burst1={sum(r['burst_signal_day']=='1' for r in gr)}/{len(gr)}")
print("\n== deep1 vs next2 vs rest4inCell (parallel) vs deep3/cell7 (denominators) ==")
grp5187("DEEP1","maxcell_deepest1",deep1)
grp5187("NEXT2","deep3_minus_deep1",next2_desc)
grp5187("REST4B","maxcell_minus_deep3",rest4)
grp5187("DEEP3B","maxcell_deepest3",deep3_desc)
for nm,f in [("gross_mean",lambda gr:st.mean([r['_gross'] for r in gr])),
             ("gross_median",lambda gr:st.median([r['_gross'] for r in gr])),
             ("dist025_mean",lambda gr:st.mean([r['_gross']-0.0025 for r in gr])),
             ("dist025_median",lambda gr:st.median([r['_gross']-0.0025 for r in gr])),
             ("amt_ratio_mean",lambda gr:st.mean([r['_f'][K] for r in gr])),
             ("amt_ratio_median",lambda gr:st.median([r['_f'][K] for r in gr]))]:
    print(f"DIFF5187 {nm} deep1={f(deep1):+.6f} next2={f(next2):+.6f} rest4={f(rest4):+.6f} "
          f"diff_deep1_minus_next2={f(deep1)-f(next2):+.6f} diff_next2_minus_rest4={f(next2)-f(rest4):+.6f} "
          f"diff_deep1_minus_rest4={f(deep1)-f(rest4):+.6f}")
print(f"SHARECHECK5187 deep1+next2 n_sum={len(deep1)+len(next2)} sum_gross={D1_G+N2_G:+.6f} share_deep3_sum={(D1_G+N2_G)/D3_G:+.4f} "
      f"deep1_share_deep3={D1_G/D3_G:+.4f} next2_share_deep3={N2_G/D3_G:+.4f} deep1_share_cell={D1_G/CELL_G:+.4f} "
      f"next2_share_cell={N2_G/CELL_G:+.4f} rest4_share_cell={R4_G/CELL_G:+.4f} "
      f"deep1_share_rest21={D1_G/R21_G:+.4f} next2_share_rest21={N2_G/R21_G:+.4f} rest4_share_rest21={R4_G/R21_G:+.4f}")
print(f"SHARECHECK5187B deep1+next2+rest4 n_sum={len(deep1)+len(next2)+len(rest4)} sum_gross={D1_G+N2_G+R4_G:+.6f} "
      f"share_cell_sum={(D1_G+N2_G+R4_G)/CELL_G:+.4f} sum_dist025={D1_D+N2_D+R4_D:+.6f} share_cell_dist_sum={(D1_D+N2_D+R4_D)/CELL_D:+.4f}")
print("\n== per-trade rows deep1 / next2 (gross desc) / rest4 (gross desc) ==")
for tag,gr,gsum,dsum in [("DEEP1ROW",deep1,D1_G,D1_D),("NEXT2ROW",next2_desc,N2_G,N2_D),("REST4BROW",rest4,R4_G,R4_D)]:
    cum=0.0
    for i,r in enumerate(gr,1):
        cum+=r['_gross']
        print(f"{tag} rank={i}/{len(gr)} seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} "
              f"amt_ratio={r['_f'][K]:.6f} entry={r['entry_date']} exit={r['exit_date']} gross={r['_gross']:+.6f} "
              f"dist025={r['_gross']-0.0025:+.6f} share_group_sum_gross={r['_gross']/gsum:+.4f} "
              f"share_group_sum_dist025={(r['_gross']-0.0025)/dsum:+.4f} share_deep3_sum_gross={r['_gross']/D3_G:+.4f} "
              f"share_deep3_sum_dist025={(r['_gross']-0.0025)/D3_D:+.4f} share_cell_sum_gross={r['_gross']/CELL_G:+.4f} "
              f"share_cell_sum_dist025={(r['_gross']-0.0025)/CELL_D:+.4f} share_rest21_sum_gross={r['_gross']/R21_G:+.4f} "
              f"share_rest21_sum_dist025={(r['_gross']-0.0025)/R21_D:+.4f} cum_share_group_sum_gross={cum/gsum:+.4f} "
              f"cap_ent={r['cap_ent']} cand_prev_day={r['cand_prev_day']}")
print(f"GAP5187 deep1_852_gross={byseq['852']['_gross']:+.6f} next2_deepest857_gross={byseq['857']['_gross']:+.6f} "
      f"gap_852_minus_857={byseq['852']['_gross']-byseq['857']['_gross']:+.6f} "
      f"next2_shallowest859_gross={byseq['859']['_gross']:+.6f} rest4_deepest858_gross={byseq['858']['_gross']:+.6f} "
      f"gap_859_minus_858={byseq['859']['_gross']-byseq['858']['_gross']:+.6f} "
      f"next2_range={max(r['_gross'] for r in next2)-min(r['_gross'] for r in next2):.6f} "
      f"deep3_range={max(r['_gross'] for r in deep3)-min(r['_gross'] for r in deep3):.6f} "
      f"rest4_range={max(r['_gross'] for r in rest4)-min(r['_gross'] for r in rest4):.6f}")
for tag,gr in [("next2",next2),("rest4",rest4),("deep3",sorted(deep3,key=lambda r:r['_gross']))]:
    dd=sorted(gr,key=lambda r:r['_gross'])
    for k in range(1,len(gr)+1):
        sg=sum(r['_gross'] for r in dd[:k])
        print(f"CONC5187 {tag}_deepest{k} seqs=" + ",".join(r['seq'] for r in dd[:k]) +
              f" sum_gross={sg:+.6f} share_group={sg/sum(r['_gross'] for r in gr):+.4f} share_deep3={sg/D3_G:+.4f} share_cell={sg/CELL_G:+.4f} share_rest21={sg/R21_G:+.4f}")


def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs)>1 and st.stdev(xs)>0 else float("nan")
for tc in TCS:
    print(f"COST tc={tc:.4f} seg34_net_mean={st.mean([r['_gross']-tc for r in seg34]):+.6f} "
          f"seg34_win={sum(r['_gross']-tc>0 for r in seg34)}/34 "
          f"all913_net_mean={st.mean([r['_gross']-tc for r in closed]):+.6f} "
          f"all913_win={sum(r['_gross']-tc>0 for r in closed)}/913")
for lab,gr in [("2021-23",[r for r in closed if r["entry_date"][:4] in ("2021","2022","2023")]),
               ("2024-26",[r for r in closed if r["entry_date"][:4] in ("2024","2025","2026")]),
               ("2026entry",[r for r in closed if r["entry_date"][:4]=="2026"])]:
    wk=defaultdict(list)
    for r in gr: wk[r["_wk"]].append(r["_net"])
    wr=[st.mean(v) for v in wk.values()]
    print(f"SEGMENT {lab} n={len(gr)} win={sum(r['_net']>0 for r in gr)}/{len(gr)} "
          f"net_mean={st.mean([r['_net'] for r in gr]):+.6f} weeks={len(wr)} week_equal_t={tstat(wr):+.4f} "
          f"week_neg={sum(x<0 for x in wr)}/{len(wr)}")
wk=defaultdict(list)
for r in closed: wk[r["_wk"]].append(r["_net"])
wr=[st.mean(v) for v in wk.values()]
print(f"WEEKALL weeks={len(wr)} week_equal_t={tstat(wr):+.4f} week_neg={sum(x<0 for x in wr)}/{len(wr)} "
      f"(10d overlapping holds, descriptive only)")
print("\nNOTE audit only (5187 deep1 vs next2 vs rest4inCell,续5182): post-hoc composition audit, "
      "NOT a filter, no threshold scanned; control group and rolling OOS not rerun, unverified; amt NA seq=812 (5147)")
print("formal_pass=0")
