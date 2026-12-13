"""2106: cold-pool paper-tracking list per frozen 62 rule (2086_task/run.py
62 engine, 1844 arm verbatim definitions). Descriptive list only, trials=0,
no rule change, no backtest, no pass claim, paper only, not a buy instruction.

62 definition (verbatim logic): main-board prefixes; traded; nhist>=120;
bad60==0 (|R|>0.25 none in trailing 61d); r20/off60 finite; point-in-time
non-ST; RAW(close_bs)>=3; amt_raw(20d mean amt/100)>0; mask = pct(r20)>0.6
& pct(amt_raw)<=0.2 & pct(off60)<=0.2 within elig_b; market gate =
main-board EW level > its 20d MA on signal day t-1; cands[t] = mask[t-1]
& traded[t] & elig_b[t] if gate[t-1]; buy close t unless sealed limit-up
luS (R>=9.5% & close>=H*0.999), hold 10d (exit not applicable to list).

Panel latest day T: A = cands[T] (signal T-1, paper-buyable at close T);
B = mask[T] watch pool for next trading day (needs gate[T] + next-day
traded/elig_b/sealed-LU confirmation, not yet candidates).
Earnings overlay (task requirement, NOT part of 62): latest fin_bs row
pubDate<=T, netProfit (YTD cumulative) >=0 = not loss; <0 excluded from
final list; no record = unverified, kept and labelled.
"""
import os, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{W}/data/meta.csv", f"{W}/data/fin_bs.csv.gz",
          os.path.expanduser("~/workspace/2086_task/run.py")]:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    print(f"MANIFEST2106 sha256={h.hexdigest()} bytes={os.path.getsize(p)} path={p}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} latest={days[-1]} prev={days[-2]}")

# market gate (2086 verbatim)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# 62 eligibility + mask (2086 verbatim)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS / 100.0, 0.0), 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o + 0.5) / len(idx)
    return Pp
pr, pa, po = pct_within(r20, elig_b), pct_within(amt_raw, elig_b), pct_within(off60, elig_b)
mask = elig_b & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)

# anchor funnel on 2086 window (must match 2086/2102 print)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
cand_days = pool = 0
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cand_days += 1; pool += len(idx)
print(f"ANCHOR2106 gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={cand_days} cand_pool={pool} must=817/1430,736,5766")

# names + earnings
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {}
for _, row in meta.iterrows():
    code = str(row["code"]).replace(".", "")  # sh.600000 -> sh600000
    name_of[code] = str(row["name"])
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype={"code": str, "pubDate": str, "statDate": str})
fin = fin[fin.pubDate <= days[-1]].sort_values("pubDate")
latest_fin = {}
for _, row in fin.iterrows():
    latest_fin[str(row["code"]).replace(".", "")] = row  # last wins = latest pubDate
print(f"FIN2106 rows_le_latest={len(fin)} codes={len(latest_fin)} max_pubDate={fin.pubDate.max()} meta_codes={len(name_of)}")

t = T - 1  # latest panel day
print(f"GATE2106 above[{days[t-1]}]={bool(above[t-1])} lvl={lvl[t-1]:.6f} ma20={ma[t-1]:.6f} "
      f"above[{days[t]}]={bool(above[t])} lvl={lvl[t]:.6f} ma20={ma[t]:.6f}")
print(f"FUNNEL2106 day={days[t]} main={int(main.sum())} traded={int((main&traded[t]).sum())} "
      f"nonST_traded_main={int((main&traded[t]&~ISST[t]).sum())} elig_b={int(elig_b[t].sum())} "
      f"mask_latest={int(mask[t].sum())} mask_prev={int(mask[t-1].sum())}")

def describe(idx_list, day_idx, label, pending=False):
    rows = []
    for i in idx_list:
        i = int(i); sym = syms[i]
        fr = latest_fin.get(sym)
        if fr is None or not np.isfinite(fr["netProfit"]):
            earn, earn_txt = "unverified", "未核实(无财报记录)"
        elif fr["netProfit"] >= 0:
            earn, earn_txt = "profit", f"不亏 pub={fr['pubDate']} stat={fr['statDate']} netProfit={fr['netProfit']:.4g}"
        else:
            earn, earn_txt = "loss", f"亏损剔除 pub={fr['pubDate']} stat={fr['statDate']} netProfit={fr['netProfit']:.4g}"
        sealed = bool(luS[day_idx, i])
        lot_cost = RAW[day_idx, i] * 100
        if earn == "loss":
            feas = "不可入名单(最近财报亏损)"
        elif sealed:
            feas = "不可买(封死涨停,62规则跳过/pend)"
        elif not traded[day_idx, i]:
            feas = "不可买(当日未成交/停牌)"
        elif pending:
            feas = "待次日确认(当日已成交/非封死涨停;次日须仍traded+elig_b+非封死涨停,非买入指令)" + ("*财报未核实" if earn == "unverified" else "")
        elif earn == "unverified":
            feas = "纸面可买*财报未核实"
        else:
            feas = "纸面可买(收盘价假设,非买入指令)"
        rows.append(dict(i=i, sym=sym, code=sym[-6:], name=name_of.get(sym, "未核实(meta无)"),
                         price=float(RAW[day_idx, i]), adj_close=float(Cf[day_idx, i]),
                         ret=float(R[day_idx, i]), isST=bool(ISST[day_idx, i]), sealed=sealed,
                         traded=bool(traded[day_idx, i]), lot=float(lot_cost),
                         r20=float(r20[day_idx, i]), pr=float(pr[day_idx, i]),
                         amt_pct=float(pa[day_idx, i]), off60=float(off60[day_idx, i]),
                         off_pct=float(po[day_idx, i]), earn=earn, earn_txt=earn_txt, feas=feas))
        r = rows[-1]
        print(f"{label} {r['code']} {r['name']} price_raw={r['price']:.2f} ret_pct={r['ret']*100:+.2f} "
              f"isST={r['isST']} sealedLU={r['sealed']} traded={r['traded']} lot100_yuan={r['lot']:.0f} "
              f"r20_pct={r['r20']*100:+.2f} pct_r20={r['pr']:.3f} pct_amt20={r['amt_pct']:.3f} "
              f"off60_pct={r['off60']*100:+.2f} pct_off60={r['off_pct']:.3f} earn={r['earn_txt']} feas={r['feas']}")
    return rows

# A: cands[latest] per 62 (signal prev day, gate prev day)
A_idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0] if above[t-1] else np.array([], dtype=int)
print(f"A2106 signal_day={days[t-1]} buy_close_day={days[t]} gate_prev={bool(above[t-1])} n_raw={len(A_idx)}")
A = describe(A_idx, t, "A2106")
A_final = [r for r in A if r["earn"] != "loss"]
print(f"A2106_FINAL n={len(A_final)} excluded_loss={len(A)-len(A_final)} "
      f"sealed={sum(r['sealed'] for r in A_final)} unverified={sum(r['earn']=='unverified' for r in A_final)}")

# B: mask[latest] watch pool for next trading day
B_idx = np.where(mask[t])[0]
print(f"B2106 mask_day={days[t]} gate_latest={bool(above[t])} n_raw={len(B_idx)} note=next-day confirmation pending")
B = describe(B_idx, t, "B2106", pending=True)
B_final = [r for r in B if r["earn"] != "loss"]
print(f"B2106_FINAL n={len(B_final)} excluded_loss={len(B)-len(B_final)} "
      f"sealed_today={sum(r['sealed'] for r in B_final)} unverified={sum(r['earn']=='unverified' for r in B_final)}")

checks = []
checks.append(("anchor_funnel_2086", bool(int(above[s0:e0].sum()) == 817 and cand_days == 736 and pool == 5766)))
checks.append(("panel_latest_2026-12-08", bool(days[-1] == "2026-12-08")))
checks.append(("A_all_main_nonST_ge3_traded", bool(all(main[r["i"]] and not r["isST"] and r["price"] >= 3 and r["traded"] for r in A_final))))
checks.append(("B_all_main_nonST_ge3_traded", bool(all(main[r["i"]] and not r["isST"] and r["price"] >= 3 and r["traded"] for r in B_final))))
checks.append(("final_no_known_loss", bool(all(r["earn"] != "loss" for r in A_final + B_final))))
checks.append(("A_mask_prev_day", bool(all(mask[t-1, r["i"]] for r in A)) if A else bool(not above[t-1] or len(A_idx) == 0)))
checks.append(("B_mask_latest_day", bool(all(mask[t, r["i"]] for r in B))))
checks.append(("names_resolved_or_labelled", bool(all(r["name"] for r in A_final + B_final))))
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0")
print(f"SUMMARY2106 latest={days[-1]} A_final={len(A_final)} B_final={len(B_final)} "
      f"A_buyable={sum(r['feas'].startswith('纸面可买') for r in A_final)}")
