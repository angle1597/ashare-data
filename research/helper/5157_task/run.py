"""5157: 残余胜笔成本档距离审计(续5152),只审计不立过滤,formal_pass=0。
5152已证档内差成本不变、残余27仅seq=904一笔在0.5->1%翻转;本项新增量:残余27笔
逐笔gross与距0.25/0.5/1%三档距离(gross-tc,正=胜余量/负=距翻胜缺口)、各成本档
胜笔清单、seq=904翻转构成(gross落点/段/amt档/三档净值)、近档笔(距每档|gross-tc|
最小几笔)、胜数随成本连续变化临界点(每笔gross即其翻转成本,tc<gross胜/tc>=gross负)。
台账/日线/特征/残余27笔定义与断言对账逐字复用5152(同5147/5142/5132):
 台账 ~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv
 日线 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
 (主板含退市,不复权,PIT isST;只读<=2026-11-30、台账代码;isST缺失fail-closed,amt缺失记NA)
 amt_ratio5_20=mean(amount,E前5行)/mean(amount,E前20行),不含E,末行=T。
 残余=逐段(按exit_date落段)amt可计算原池内,负协方差项(amt秩-均秩)(net05秩-均秩)
 升序(并列seq升序)剔top1+top2后的剩余笔(12/8/7=27);事后构成审计,不可事前执行。
断言对账5152/5147:残余n=12/8/7胜2/12,0/8,2/7净均-0.044500/-0.079364/-0.059545;
 池化27胜4/27净均-0.058731;三成本净均-0.056231/-0.058731/-0.063731胜4/4/3;
 胜笔gross seq904+0.006124/816+0.027358/907+0.027948/807+0.030534(5152 WINLIST)。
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

# ---- 5157 新增量: 逐笔gross与距三档距离 ----
TCS=(0.0025,0.005,0.01)
def band(r): return "amt<1" if r["_f"][K]<1 else "amt>=1"
print("\n== 5157 resid27 per-trade gross and distance to cost tiers (dist=gross-tc) ==")
for r in sorted(resid_all, key=lambda x:-x["_gross"]):
    print(f"TRADE seq={r['seq']} code={r['code']} seg={seg_of[r['seq']]} band={band(r)} "
          f"amt_ratio={r['_f'][K]:.6f} gross={r['_gross']:+.6f} "
          f"dist025={r['_gross']-0.0025:+.6f} dist05={r['_gross']-0.005:+.6f} dist10={r['_gross']-0.01:+.6f} "
          f"win025={int(r['_gross']>0.0025)} win05={int(r['_gross']>0.005)} win10={int(r['_gross']>0.01)}")
# 断言胜笔gross对账5152 WINLIST
exp_win={"904":0.006124,"816":0.027358,"907":0.027948,"807":0.030534}
got={r["seq"]:r["_gross"] for r in resid_all if r["_gross"]>0.0025}
assert set(got)==set(exp_win) and all(abs(got[s]-v)<1.5e-6 for s,v in exp_win.items()), got
print("ASSERT5152win OK: win@025 seq/gross=" + ",".join(f"{s}:{got[s]:+.6f}" for s in sorted(got,key=lambda s:got[s])))

print("\n== win list per cost tier ==")
for tc in TCS:
    w=sorted([r for r in resid_all if r["_gross"]>tc], key=lambda x:x["_gross"])
    print(f"WINAT tc={tc:.4f} win={len(w)}/27 net_mean={st.mean([r['_gross']-tc for r in resid_all]):+.6f} "
          f"seqs=" + ",".join(f"{r['seq']}:{r['_gross']:+.6f}:{seg_of[r['seq']]}:{band(r)}:margin={r['_gross']-tc:+.6f}" for r in w))
    for lab,*_ in SEGS:
        gr=resid_by_seg[lab]; ww=[r for r in gr if r["_gross"]>tc]
        print(f"WINSEG tc={tc:.4f} {lab} win={len(ww)}/{len(gr)} seqs=" + (",".join(r['seq'] for r in sorted(ww,key=lambda x:x['_gross'])) or "-"))
    for bname in ("amt<1","amt>=1"):
        gr=[r for r in resid_all if band(r)==bname]; ww=[r for r in gr if r["_gross"]>tc]
        print(f"WINBAND tc={tc:.4f} {bname} win={len(ww)}/{len(gr)} seqs=" + (",".join(r['seq'] for r in sorted(ww,key=lambda x:x['_gross'])) or "-"))

print("\n== seq=904 flip composition ==")
r904=[r for r in resid_all if r["seq"]=="904"]
assert len(r904)==1; r=r904[0]
print(f"SEQ904 seq=904 code={r['code']} seg={seg_of['904']} band={band(r)} amt_ratio={r['_f'][K]:.6f} "
      f"entry={r['entry_date']} exit={r['exit_date']} gross={r['_gross']:+.6f} "
      f"net025={r['_gross']-0.0025:+.6f} net05={r['_gross']-0.005:+.6f} net10={r['_gross']-0.01:+.6f} "
      f"bin=(0.005,0.01] flips_at_tc=gross={r['_gross']:.6f} (win iff tc<gross)")
print(f"SEQ904 rank_in_resid27_by_gross_desc={1+sum(x['_gross']>r['_gross'] for x in resid_all)}/27 "
      f"only_flip_025to10={sum(0.0025<x['_gross']<=0.01 for x in resid_all)}/27 "
      f"flip_025to05={sum(0.0025<x['_gross']<=0.005 for x in resid_all)} flip_05to10={sum(0.005<x['_gross']<=0.01 for x in resid_all)}")
# 其余胜笔距1%余量与904对比; 负笔最高gross(距0.25%最近的未胜)
others=sorted([x for x in resid_all if x["_gross"]>0.01], key=lambda x:x["_gross"])
print(f"WINALL3 gross_gt_1pct n={len(others)}/27 " + ",".join(f"seq={x['seq']}:gross={x['_gross']:+.6f}:margin10={x['_gross']-0.01:+.6f}:{seg_of[x['seq']]}:{band(x)}" for x in others))
losers=sorted([x for x in resid_all if x["_gross"]<=0.0025], key=lambda x:-x["_gross"])
print(f"LOSEALL3 gross_le_025pct n={len(losers)}/27 top5_by_gross=" + ",".join(
    f"seq={x['seq']}:gross={x['_gross']:+.6f}:gap025={0.0025-x['_gross']:+.6f}:{seg_of[x['seq']]}:{band(x)}" for x in losers[:5]))

print("\n== near-tier trades: smallest |gross-tc| per tier (top5) ==")
for tc in TCS:
    near=sorted(resid_all, key=lambda x:abs(x["_gross"]-tc))[:5]
    print(f"NEAR tc={tc:.4f} " + " | ".join(
        f"seq={x['seq']}:{x['code']}:gross={x['_gross']:+.6f}:dist={x['_gross']-tc:+.6f}:absdist={abs(x['_gross']-tc):.6f}:{seg_of[x['seq']]}:{band(x)}" for x in near))
# 距任一档最近
near_any=sorted(resid_all, key=lambda x:min(abs(x["_gross"]-tc) for tc in TCS))[:5]
print("NEARANY top5 " + " | ".join(
    f"seq={x['seq']}:gross={x['_gross']:+.6f}:mindist={min(abs(x['_gross']-tc) for tc in TCS):.6f}:nearest_tc={min(TCS,key=lambda tc:abs(x['_gross']-tc)):.4f}" for x in near_any))
# 距离分布汇总: 胜余量/负缺口分档计数(描述,非阈值扫描:仅三档本身)
for tc in TCS:
    d=[x["_gross"]-tc for x in resid_all]
    print(f"DIST tc={tc:.4f} pos={sum(v>0 for v in d)}/27 neg={sum(v<=0 for v in d)}/27 "
          f"max_margin={max(d):+.6f} min_dist={min(d):+.6f} median_dist={st.median(d):+.6f} mean_dist={st.mean(d):+.6f}")

print("\n== critical points: win count as function of continuous tc (flip at tc=gross) ==")
# tc从-inf升: 每过一笔gross胜数-1; 只列gross>-0.02的临界点及三档处胜数,全27笔临界点全列于CRITALL
crit=sorted(resid_all, key=lambda x:-x["_gross"])
wins=27
print(f"CRITSTART tc_below_min_gross win=27/27 tc_at_or_above_max_gross win=0/27 min_gross={min(x['_gross'] for x in resid_all):+.6f} max_gross={max(x['_gross'] for x in resid_all):+.6f}")
for i,x in enumerate(crit):
    print(f"CRIT rank={i+1} flip_tc=gross={x['_gross']:+.6f} seq={x['seq']} code={x['code']} seg={seg_of[x['seq']]} band={band(x)} "
          f"win_tc_just_below={i+1}/27 win_tc_at_or_above={i}/27")
for tc in (0.0,0.0025,0.005,0.01,0.02,0.03):
    print(f"WINCOUNT_AT tc={tc:.4f} win={sum(x['_gross']>tc for x in resid_all)}/27")
# 临界点间隔(相邻gross差)最大空档,尤其三档附近
gs=sorted([x["_gross"] for x in resid_all], reverse=True)
gaps=[(gs[i]-gs[i+1],gs[i+1],gs[i]) for i in range(len(gs)-1)]
gaps.sort(reverse=True)
print("CRITGAP top5_adjacent_gross_gaps=" + ",".join(f"gap={g:.6f}:between=({lo:+.6f},{hi:+.6f}]" for g,lo,hi in gaps[:5]))
for tc in TCS:
    above=min([x["_gross"] for x in resid_all if x["_gross"]>tc], default=None)
    below=max([x["_gross"] for x in resid_all if x["_gross"]<=tc], default=None)
    print(f"TIERBRACKET tc={tc:.4f} nearest_gross_above={above:+.6f} margin={above-tc:+.6f} "
          f"nearest_gross_at_or_below={below:+.6f} gap={tc-below:+.6f} bracket_width={above-below:.6f}")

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
print("\nNOTE audit only (5157 residual win distance to cost tiers): dist=gross-tc; win iff tc<gross, "
      "so each trade gross is its exact flip cost; residual27 wins 4/4/3 at 0.25/0.5/1%, sole flip "
      "seq=904 gross in (0.5%,1%]; dropping top1+top2 is post-hoc composition audit, NOT a filter; "
      "no threshold scanned (critical points are the trades own gross values, descriptive); control "
      "group and rolling OOS not rerun, unverified; amt NA seq=812 (5147)")
print("formal_pass=0")
