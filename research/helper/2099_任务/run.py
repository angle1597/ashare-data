"""2099 data-quality audit: adjustment consistency, missing days, extreme
returns, OHLC logic, zero/negative prices, volume anomalies.
Descriptive only, trials=0, no rule change, no pass claim (292).
Panel cache_full5_v2 (OCHLV,days,syms) + bs_aligned_v2 (isST,amt,close_bs;
actual path ~/workspace/18w-work/bs_aligned_v2.npz). Returns R/Cf/bad exactly
as 2086 run.py lines 33-37. Main board = 2086 prefix rule.
"""
import os, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
P1, P2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
d = np.load(P1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(P2, allow_pickle=True)
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMT = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
M = np.broadcast_to(main, (T, N))
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)          # 2086:33
Cf = C.copy()                                             # 2086:34-35
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0  # 2086:36
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)        # 2086:37
finC, finR = np.isfinite(C), np.isfinite(RAW)
checks = []
def chk(name, cond): checks.append((name, bool(cond)))
def pct(a, qs=(0,1,5,25,50,75,95,99,100)):
    a = a[np.isfinite(a)]
    return " ".join(f"p{q}={np.percentile(a,q):.6g}" for q in qs) if len(a) else "empty"
def cnt(name, mask, denom):
    n = int(mask.sum()); print(f"COUNT {name} n={n} denom={denom} share={n/denom:.6f}"); return n

print(f"PANEL T={T} N={N} cells={T*N} {days[0]}..{days[-1]} main={int(main.sum())} nonmain={int((~main).sum())}")
chk("align_days_syms", list(bs["days"].astype(str)) == days and list(bs["syms"].astype(str)) == syms)
chk("main_all", main.all())
for nm, X in zip("OCHLV", [O,C,H,L,V]):
    cnt(f"finite_{nm}", np.isfinite(X), T*N); cnt(f"nan_{nm}", ~np.isfinite(X), T*N)
cnt("finite_close_bs", finR, T*N); cnt("finite_amt", np.isfinite(AMT), T*N)
cnt("traded_2086", traded, T*N); cnt("isST_true", ISST, T*N)

# ---- 1 adjustment consistency: ratio C/close_bs ----
both = finC & finR & (C > 0) & (RAW > 0)
ratio = np.where(both, C/np.where(RAW==0, np.nan, RAW), np.nan)
print(f"RATIO both_pos n={int(both.sum())} share_cells={both.mean():.6f} {pct(ratio)}")
for lo, hi, nm in [(0.999,1.001,"abs_dev_le_0.1pct"),(0.99,1.01,"abs_dev_le_1pct"),
                   (0.9,1.1,"abs_dev_le_10pct")]:
    cnt(f"ratio_{nm}", both & (ratio>=lo) & (ratio<=hi), int(both.sum()))
cnt("ratio_lt_0.5", both & (ratio<0.5), int(both.sum()))
cnt("ratio_gt_2", both & (ratio>2), int(both.sum()))
for lo,hi in [(0,0.5),(0.5,0.9),(0.9,0.99),(0.99,0.999),(0.999,1.001),(1.001,9)]:
    cnt(f"ratio_bin_{lo}_{hi}", both & (ratio>=lo) & (ratio<hi if hi<9 else ratio>=lo), int(both.sum()))
print("NEVER_VALID_EX " + " ".join(syms[i] for i in range(N) if not finC[:,i].any())[:200])
cnt("C_finite_RAW_nan", finC & ~finR, T*N)
cnt("C_nan_RAW_finite", ~finC & finR, T*N)
cnt("both_nan", ~finC & ~finR, T*N)
# jumps on consecutive panel days, both days both_pos
jb = both[1:] & both[:-1]
jump = np.where(jb, ratio[1:]/ratio[:-1]-1, np.nan)
print(f"RATIO_JUMP consec n={int(jb.sum())} {pct(jump)}")
for th in (0.001, 0.01, 0.05, 0.10, 0.20):
    cnt(f"ratio_jump_abs_gt_{th}", jb & (np.abs(jump)>th), int(jb.sum()))
cnt("ratio_jump_pos_gt_1pct", jb & (jump>0.01), int(jb.sum()))
cnt("ratio_jump_neg_lt_-1pct", jb & (jump<-0.01), int(jb.sum()))
# adjusted vs raw daily return gap (consec, both sources positive both days)
radj = np.where(jb, C[1:]/C[:-1]-1, np.nan); rraw = np.where(jb, RAW[1:]/RAW[:-1]-1, np.nan)
gap = radj - rraw
print(f"RET_GAP adj_minus_raw consec n={int(jb.sum())} {pct(gap)}")
for th in (0.001, 0.01, 0.05):
    cnt(f"ret_gap_abs_gt_{th}", jb & (np.abs(gap)>th), int(jb.sum()))
# largest jumps examples
jj = np.where(jb, np.abs(jump), -1).ravel(); top = np.argsort(jj)[-5:][::-1]
for k in top:
    t, i = divmod(int(k), N)
    print(f"EX_jump {days[t+1]} {syms[i]} jump={jump[t,i]:.4f} ratio_prev={ratio[t,i]:.4f} ratio={ratio[t+1,i]:.4f} C={C[t+1,i]:.4f} RAW={RAW[t+1,i]:.4f}")

# ---- 2 missing days ----
miss_share_stock = (~finC).mean(0)
print(f"MISS_STOCK share_of_T {pct(miss_share_stock)}")
for th in (0, 0.1, 0.3, 0.5, 0.8):
    print(f"MISS_STOCK gt_{th} n={int((miss_share_stock>th).sum())} share={float((miss_share_stock>th).mean()):.6f}")
print(f"MISS_STOCK never_valid n={int((finC.sum(0)==0).sum())} always_valid n={int((finC.sum(0)==T).sum())}")
# interior missing within first..last valid span
first = np.where(finC.any(0), np.argmax(finC,0), -1)
last = np.where(finC.any(0), T-1-np.argmax(finC[::-1],0), -1)
span = np.where(first>=0, last-first+1, 0); interior_miss = span - finC.sum(0)
interior_share = np.where(span>0, interior_miss/np.maximum(span,1), np.nan)
print(f"MISS_INTERIOR cells={int(interior_miss.sum())} share_cells={interior_miss.sum()/(T*N):.6f} per_stock_share {pct(interior_share)}")
for th in (0, 0.05, 0.2, 0.5):
    print(f"MISS_INTERIOR stock_share_gt_{th} n={int((interior_share>th).sum())}")
pre = np.maximum(first,0).sum(); post = np.where(last>=0, T-1-last, T).sum()
print(f"MISS pre_first_cells={int(pre)} post_last_cells={int(post)} interior_cells={int(interior_miss.sum())} total_nanC={int((~finC).sum())}")
chk("miss_decomp", pre+post+interior_miss.sum() == (~finC).sum())
valid_per_day = finC.sum(1); traded_per_day = traded.sum(1)
print(f"DAY validC {pct(valid_per_day.astype(float))} traded {pct(traded_per_day.astype(float))}")
for th in (0, 100, 1000, 2000, 3000):
    print(f"DAY validC_le_{th} n={int((valid_per_day<=th).sum())} share={float((valid_per_day<=th).mean()):.6f}")
kmin = int(np.argmin(valid_per_day)); kmax = int(np.argmax(valid_per_day))
print(f"DAY min_valid {days[kmin]} n={int(valid_per_day[kmin])} max_valid {days[kmax]} n={int(valid_per_day[kmax])}")
# longest interior gap per stock (approx via run scan on transpose, vectorised-ish loop over stocks)
maxgap = np.zeros(N, int)
for i in range(N):
    if first[i] < 0: continue
    seg = finC[first[i]:last[i]+1, i]
    # longest False run
    idx = np.flatnonzero(np.diff(np.concatenate(([1], seg.view(np.int8), [1]))))
    if len(idx) >= 2: maxgap[i] = int(np.max(idx[1::2]-idx[::2]))
print(f"MISS_MAXGAP days {pct(maxgap.astype(float))}")
for th in (5, 20, 60, 250):
    print(f"MISS_MAXGAP gt_{th} n={int((maxgap>th).sum())}")

# ---- 3 extreme returns (2086 Cf/R caliber; t>=1) ----
tt = np.zeros((T,N), bool); tt[1:] = True
for th in (0.25, 0.30):
    m = tt & M & (np.abs(R) > th)
    cnt(f"extreme_main_absR_gt_{th}", m, int((tt&M).sum()))
    cnt(f"extreme_main_pos_gt_{th}", tt & M & (R > th), int((tt&M).sum()))
    cnt(f"extreme_main_neg_lt_-{th}", tt & M & (R < -th), int((tt&M).sum()))
    cnt(f"extreme_main_traded_absR_gt_{th}", m & traded, int((tt&M&traded).sum()))
    cnt(f"extreme_all_absR_gt_{th}", tt & (np.abs(R) > th), int(tt.sum()))
    yrs = {}
    for y in sorted(set(x[:4] for x in days)):
        sel = np.array([x[:4]==y for x in days])[:,None]
        yrs[y] = int((m & sel).sum())
    print(f"EXTREME_BY_YEAR gt_{th} " + " ".join(f"{y}={v}" for y,v in yrs.items()))
cnt("bad_2086_all", bad, T*N); cnt("bad_2086_main_tge1", bad & tt & M, int((tt&M).sum()))
chk("bad_eq_extreme25_main", int((bad&tt&M).sum()) == int((tt&M&(np.abs(R)>0.25)).sum()))
# extreme but ratio jump small (real move / resumption) vs ratio jump large
ext25 = (np.abs(R[1:]) > 0.25) & M[1:]
cnt("ext25_consec_both_ratio_jump_abs_le_1pct", ext25 & jb & (np.abs(jump)<=0.01), int(ext25.sum()))
cnt("ext25_consec_both_ratio_jump_abs_gt_1pct", ext25 & jb & (np.abs(jump)>0.01), int(ext25.sum()))
cnt("ext25_no_consec_both", ext25 & ~jb, int(ext25.sum()))
# gap length before extreme (days since prev finite C)
prev_finite_gap = np.zeros((T,N), int); lastfin = np.full(N, -10**9)
for t in range(T):
    prev_finite_gap[t] = t - lastfin
    lastfin = np.where(finC[t], t, lastfin)
eg = prev_finite_gap[1:][ext25 & finC[1:]]
print(f"EXT25 gap_since_prev_finiteC n={len(eg)} {pct(eg.astype(float))} gap_eq1={int((eg==1).sum())} gap_gt1={int((eg>1).sum())} gap_gt20={int((eg>20).sum())}")
rr = np.where(tt & M, np.abs(R), -1).ravel(); top = np.argsort(rr)[-5:][::-1]
for k in top:
    t, i = divmod(int(k), N)
    print(f"EX_extreme {days[t]} {syms[i]} R={R[t,i]:.4f} C={C[t,i]:.4f} Cf_prev={Cf[t-1,i]:.4f} RAW={RAW[t,i]:.4f} V={V[t,i]:.6g} isST={bool(ISST[t,i])}")

# ---- 4 OHLC logic ----
allfin = np.isfinite(O)&np.isfinite(C)&np.isfinite(H)&np.isfinite(L)
cnt("ohlc_all_finite", allfin, T*N)
cnt("H_lt_L", allfin & (H<L), int(allfin.sum()))
cnt("O_outside_HL_exact", allfin & ((O>H)|(O<L)), int(allfin.sum()))
cnt("C_outside_HL_exact", allfin & ((C>H)|(C<L)), int(allfin.sum()))
for tol in (0.001, 0.01):
    cnt(f"O_outside_HL_tol_{tol}", allfin & ((O>H*(1+tol))|(O<L*(1-tol))), int(allfin.sum()))
    cnt(f"C_outside_HL_tol_{tol}", allfin & ((C>H*(1+tol))|(C<L*(1-tol))), int(allfin.sum()))
cnt("H_eq_L", allfin & (H==L), int(allfin.sum()))
cnt("O_eq_H_eq_L_eq_C", allfin & (O==H)&(H==L)&(L==C), int(allfin.sum()))
partial = (np.isfinite(O)|np.isfinite(C)|np.isfinite(H)|np.isfinite(L)) & ~allfin
cnt("ohlc_partial_finite", partial, T*N)
for nm, X in zip("OCHL", [O,C,H,L]):
    cnt(f"{nm}_finite_le0", np.isfinite(X)&(X<=0), int(np.isfinite(X).sum()))
    cnt(f"{nm}_finite_eq0", np.isfinite(X)&(X==0), int(np.isfinite(X).sum()))
    cnt(f"{nm}_finite_lt0", np.isfinite(X)&(X<0), int(np.isfinite(X).sum()))
cnt("RAW_finite_le0", finR&(RAW<=0), int(finR.sum()))

# ---- 5 volume / amount anomalies ----
finV = np.isfinite(V)
cnt("V_finite_le0", finV&(V<=0), int(finV.sum()))
cnt("V_finite_eq0", finV&(V==0), int(finV.sum()))
cnt("V_finite_lt0", finV&(V<0), int(finV.sum()))
cnt("C_finite_V_nan", finC&~finV, T*N)
cnt("C_finite_V_le0", finC&finV&(V<=0), int(finC.sum()))
cnt("C_nan_V_pos", ~finC&finV&(V>0), T*N)
cnt("traded_amt_nan", traded&~np.isfinite(AMT), int(traded.sum()))
cnt("traded_amt_le0", traded&np.isfinite(AMT)&(AMT<=0), int(traded.sum()))
cnt("amt_pos_V_le0_or_nan", np.isfinite(AMT)&(AMT>0)&(~finV|(V<=0)), T*N)
cnt("amt_finite_lt0", np.isfinite(AMT)&(AMT<0), int(np.isfinite(AMT).sum()))
print(f"V_pos_dist {pct(np.where(finV&(V>0), V, np.nan))}")
print(f"AMT_pos_dist {pct(np.where(np.isfinite(AMT)&(AMT>0), AMT, np.nan))}")
# V spike vs own trailing median is expensive; use ratio to 60d trailing mean (excl today) on traded
cs = np.cumsum(np.where(traded, V, 0.0), 0); cn = np.cumsum(traded.astype(float), 0)
base = np.full_like(V, np.nan)
base[60:] = (cs[59:-1]-np.vstack([np.zeros((1,N)), cs[:-61]])) / np.maximum(cn[59:-1]-np.vstack([np.zeros((1,N)), cn[:-61]]), 1)
vratio = np.where(traded & np.isfinite(base) & (base>0), V/base, np.nan)
print(f"V_SPIKE ratio_to_prior60d_mean_traded n={int(np.isfinite(vratio).sum())} {pct(vratio)}")
for th in (10, 50, 100):
    cnt(f"V_spike_gt_{th}x", np.isfinite(vratio)&(vratio>th), int(np.isfinite(vratio).sum()))

# ---- handling references in 2086 ----
src = open(os.path.expanduser("~/workspace/2086_task/run.py")).read().splitlines()
for ln in (33,34,35,36,37,76,82,86,87,125):
    print(f"REF2086 L{ln}: {src[ln-1].strip()}")
for p in (P1, P2):
    b = open(p,'rb').read(); print(f"MANIFEST2099 {p} sha256={hashlib.sha256(b).hexdigest()} bytes={len(b)}")
chk("ratio_both_pos_le_cells", both.sum() <= T*N)
chk("ext30_le_ext25", int((tt&M&(np.abs(R)>0.30)).sum()) <= int((tt&M&(np.abs(R)>0.25)).sum()))
chk("ohlc_HltL_le_allfin", int((allfin&(H<L)).sum()) <= int(allfin.sum()))
chk("day_valid_sum_eq_finC", int(valid_per_day.sum()) == int(finC.sum()))
chk("stock_miss_sum_eq_nanC", int((~finC).sum(0).sum()) == int((~finC).sum()))
for nm, ok in checks: print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)} trials_param=0")
