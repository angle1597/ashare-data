"""1782 data-quality patrol: suspension/resumption jumps + ex-rights/adjustment misalignment.
Sources (read-only, no network):
  data-3y: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
           2023-12-12..2026-12-11, 727 trading days (manifest.md alongside)
  cache:   ~/workspace/18w-work/data/cache_full5_v2.npz  (O/H/L/C/V, 1500x3446,
           2020-09-28..2026-12-08) + bs_aligned_v2.npz (isST/amt/close_bs=RAW)
Definitions (audit only, no backtest, no parameter search, no passing verdict):
  - Trading calendar = distinct dates in data-3y. Traded row = volume finite & >0
    (2127 present-but-no-trade flat rows exist, so row-gaps alone undercount).
    Internal gap = successive TRADED rows of a stock with >=1 missed trading day
    between them (first/last traded row excluded, so listing/delisting edges are
    not counted); missed days split into absent rows vs no-trade filled rows.
    Reason for a gap (suspension vs other) is NOT in the files -> unverified;
    rows are "resumption candidates".
  - Resumption jump = open/prev_row_close-1 and close/prev_row_close-1.
  - Adjustment factor f = cache C / RAW close_bs on overlap 2023-12-12..2026-12-08.
    f-change event = |f_t/f_{t-1}-1|>0.1% on consecutive calendar rows both finite.
    Cash-dividend ex-dates / official preclose are NOT in the files -> unverified.
  - data-3y close cross-checked cell-by-cell vs cache C and RAW (tol 0.005 yuan).
  - prev_close in data-3y checked vs previous row close of same stock.
Samples are deterministic: largest |jump| / evenly spaced, no cherry-picking.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from collections import Counter

D3 = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
W = os.path.expanduser("~/workspace/18w-work")

df = pd.read_csv(D3, dtype={"code": str})
df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
cal = sorted(df.date.unique()); cal_idx = {d: i for i, d in enumerate(cal)}
df["t"] = df.date.map(cal_idx)
print(f"DATA3Y rows={len(df)} stocks={df.symbol.nunique()} days={len(cal)} "
      f"{cal[0]}..{cal[-1]} sources={df.source.value_counts().to_dict()}")
print(f"BASIC dup_date_symbol={int(df.duplicated(['date','symbol']).sum())} "
      f"vol_nan={int(df.volume.isna().sum())} vol0={int((df.volume==0).sum())} "
      f"close_nan={int(df.close.isna().sum())} "
      f"H_lt_maxOC={int((df.high<df[['open','close']].max(1)-1e-9).sum())} "
      f"L_gt_minOC={int((df.low>df[['open','close']].min(1)+1e-9).sum())} "
      f"nonpos_ohlc={int((df[['open','high','low','close']]<=0).sum().sum())} "
      f"isST_nan={int(df.isST.isna().sum())}")

# ---------- successive TRADED-row transitions per stock ----------
df["traded"] = df.volume.notna() & (df.volume > 0)
df["pos"] = df.groupby("symbol", sort=False).cumcount()
# row-level prev (for prev_close column check + sina segment check)
ga = df.groupby("symbol", sort=False)
df["prev_close_allrow"] = ga.close.shift(1); df["missed_allrow"] = df.t - ga.t.shift(1) - 1
df["close_jump_allrow"] = df.close / df["prev_close_allrow"] - 1
tdf = df[df.traded].copy()
g = tdf.groupby("symbol", sort=False)
tdf["prev_date"] = g.date.shift(1); tdf["prev_close_row"] = g.close.shift(1)
tdf["prev_t"] = g.t.shift(1); tdf["prev_isST"] = g.isST.shift(1); tdf["prev_pos"] = g.pos.shift(1)
tdf["missed"] = tdf.t - tdf.prev_t - 1       # missed trading days before this row
tdf["filled"] = tdf.pos - tdf.prev_pos - 1   # no-trade rows present in between
tdf["absent"] = tdf.missed - tdf.filled
tdf["open_jump"] = tdf.open / tdf.prev_close_row - 1
tdf["close_jump"] = tdf.close / tdf.prev_close_row - 1
tr = tdf[tdf.prev_date.notna()].copy()
print(f"TRADED rows={int(df.traded.sum())} notrade_rows={int((~df.traded).sum())}")
print(f"TRANSITIONS traded_total={len(tr)} consecutive(missed=0)={int((tr.missed==0).sum())} "
      f"gap(missed>=1)={int((tr.missed>=1).sum())} "
      f"rowgap_only_would_be={int((df.missed_allrow>=1).sum())}")

# ---------- 1) suspension / resumption ----------
gap = tr[tr.missed >= 1].copy()
print(f"GAP events={len(gap)} stocks={gap.symbol.nunique()} "
      f"missed_days_total={int(gap.missed.sum())}")
for lo, hi, lab in [(1,1,"1"),(2,5,"2-5"),(6,20,"6-20"),(21,60,"21-60"),(61,10**9,"61+")]:
    s = gap[(gap.missed>=lo)&(gap.missed<=hi)]
    print(f"GAPLEN {lab}: events={len(s)} stocks={s.symbol.nunique()} "
          f"|close_jump|>10.5%={int((s.close_jump.abs()>0.105).sum())} "
          f">20%={int((s.close_jump.abs()>0.20).sum())} "
          f"med_abs_close_jump={s.close_jump.abs().median():.4f}")
print(f"GAP by resume_year={dict(sorted(Counter(gap.date.str[:4]).items()))}")
print(f"GAP_COMPOSITION missed={int(gap.missed.sum())} absent_rows={int(gap.absent.sum())} "
      f"notrade_filled_rows={int(gap.filled.sum())} "
      f"events_pure_absent={int((gap.filled==0).sum())} events_pure_filled={int((gap.absent==0).sum())} "
      f"events_mixed={int(((gap.filled>0)&(gap.absent>0)).sum())}")
big = gap[gap.close_jump.abs() > 0.105]
print(f"GAP_OPEN_EQ_PREVCLOSE exact={int((gap.open==gap.prev_close_row).sum())}/{len(gap)} "
      f"among_|close_jump|>10.5%={int((big.open==big.prev_close_row).sum())}/{len(big)} "
      f"(stale-filled open vs real auction print: unverified)")
for th in (0.055, 0.105, 0.20, 0.30, 0.50):
    print(f"GAP_JUMP |close_jump|>{th}: {int((gap.close_jump.abs()>th).sum())} "
          f"({(gap.close_jump.abs()>th).mean()*100:.2f}% of gaps) "
          f"up={int((gap.close_jump>th).sum())} down={int((gap.close_jump<-th).sum())} "
          f"|open_jump|>{th}: {int((gap.open_jump.abs()>th).sum())}")
print(f"GAP_JUMP quantiles close_jump: " +
      " ".join(f"p{int(q*100)}={gap.close_jump.quantile(q):.4f}" for q in (0,.01,.05,.5,.95,.99,1)))
# ST status around gap (isST NaN in sina segment -> unknown)
both = gap[gap.isST.notna() & gap.prev_isST.notna()]
print(f"GAP_ST known_both={len(both)} prevST_resumeST={int(((both.prev_isST==1)&(both.isST==1)).sum())} "
      f"prevST_resumeNonST={int(((both.prev_isST==1)&(both.isST==0)).sum())} "
      f"prevNonST_resumeST={int(((both.prev_isST==0)&(both.isST==1)).sum())} "
      f"prevNonST_resumeNonST={int(((both.prev_isST==0)&(both.isST==0)).sum())} "
      f"unknown_ST={len(gap)-len(both)}")
print("GAP_SAMPLE largest |close_jump| top15:")
for _, r in gap.reindex(gap.close_jump.abs().sort_values(ascending=False).index).head(15).iterrows():
    print(f"  {r.symbol} {r.prev_date}->{r.date} missed={int(r.missed)} "
          f"prev_close={r.prev_close_row:.2f} open={r.open:.2f} close={r.close:.2f} "
          f"open_jump={r.open_jump:+.3f} close_jump={r.close_jump:+.3f} "
          f"isST {r.prev_isST}->{r.isST} vol={r.volume:.0f}" if pd.notna(r.volume) else
          f"  {r.symbol} {r.prev_date}->{r.date} missed={int(r.missed)} "
          f"prev_close={r.prev_close_row:.2f} open={r.open:.2f} close={r.close:.2f} "
          f"open_jump={r.open_jump:+.3f} close_jump={r.close_jump:+.3f} isST {r.prev_isST}->{r.isST} vol=NaN")
print("GAP_SAMPLE longest missed top10:")
for _, r in gap.sort_values(["missed","date"], ascending=[False,True]).head(10).iterrows():
    print(f"  {r.symbol} {r.prev_date}->{r.date} missed={int(r.missed)} "
          f"close_jump={r.close_jump:+.3f} isST {r.prev_isST}->{r.isST}")
# present-but-no-trade rows
nt = df[df.volume.isna() | (df.volume == 0)]
print(f"NOTRADE_ROWS vol_nan_or_0={len(nt)} stocks={nt.symbol.nunique()} "
      f"by_year={dict(sorted(Counter(nt.date.str[:4]).items()))} "
      f"flat_OHLC={int(((nt.open==nt.high)&(nt.high==nt.low)&(nt.low==nt.close)).sum())}")
# stocks absent at end / start (edges, not gaps)
last = df.groupby("symbol").date.max(); first = df.groupby("symbol").date.min()
print(f"EDGE last_row_before_final_day={int((last<cal[-1]).sum())} "
      f"first_row_after_first_day={int((first>cal[0]).sum())} "
      f"(listing/delisting/suspension reason unverified)")

# ---------- 2) consecutive-day jumps beyond limit (ex-rights / error suspects) ----------
con = tr[tr.missed == 0].copy()
for lab, s in [("nonST", con[con.isST == 0]), ("ST", con[con.isST == 1]),
               ("ST_unknown_sina", con[con.isST.isna()])]:
    lim = 0.055 if lab == "ST" else 0.105
    over = s[s.close_jump.abs() > lim]
    print(f"CONSEC {lab}: n={len(s)} |close_jump|>{lim}={len(over)} "
          f"({len(over)/max(len(s),1)*100:.3f}%) up={int((over.close_jump>lim).sum())} "
          f"down={int((over.close_jump<-lim).sum())} |close_jump|>20%={int((s.close_jump.abs()>0.20).sum())}")
sto = con[(con.isST == 1) & (con.close_jump.abs() > 0.055)]
print(f"CONSEC_ST_OVER prevST={int((sto.prev_isST==1).sum())} prevNonST={int((sto.prev_isST==0).sum())} "
      f"prev_close<1yuan={int((sto.prev_close_row<1).sum())} 1-3yuan={int(((sto.prev_close_row>=1)&(sto.prev_close_row<3)).sum())} "
      f">=3yuan={int((sto.prev_close_row>=3).sum())} "
      f"|close_jump| quantiles p50={sto.close_jump.abs().median():.4f} p99={sto.close_jump.abs().quantile(.99):.4f} "
      f"max={sto.close_jump.abs().max():.4f} (tick-size/ex-div/status-change cause unverified)")
over = con[(con.close_jump.abs() > 0.105) & (con.isST != 1)]
print("CONSEC_SAMPLE largest |close_jump| nonST/unknown top15:")
for _, r in over.reindex(over.close_jump.abs().sort_values(ascending=False).index).head(15).iterrows():
    print(f"  {r.symbol} {r.prev_date}->{r.date} prev_close={r.prev_close_row:.2f} "
          f"open={r.open:.2f} close={r.close:.2f} open_jump={r.open_jump:+.3f} "
          f"close_jump={r.close_jump:+.3f} isST={r.isST} src={r.source}")

# prev_close column vs previous row close
pc = df[df.prev_close.notna() & df.prev_close_allrow.notna()]
diff = (pc.prev_close - pc.prev_close_allrow).abs()
print(f"PREVCLOSE checked={len(pc)} mismatch>0.005={int((diff>0.005).sum())} "
      f"max_diff={diff.max():.4f} prev_close_nan_all={int(df.prev_close.isna().sum())} "
      f"(prev_close is derived prior close per manifest, official preclose absent)")

# ---------- 3) cache factor f = C/RAW, overlap window ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert days == [str(x)[:10] for x in bs["days"]] and syms == [str(s) for s in bs["syms"]]
s0, e0 = days.index("2023-12-12"), days.index("2026-12-08")
C = d["C"][s0:e0+1]; O = d["O"][s0:e0+1]; H = d["H"][s0:e0+1]; L = d["L"][s0:e0+1]
RAW = bs["close_bs"][s0:e0+1].astype(float); ISST = bs["isST"][s0:e0+1]
V = d["V"][s0:e0+1]; CTR = np.isfinite(V) & (V > 0)
odays = days[s0:e0+1]
print(f"CACHE panel={d['C'].shape} {days[0]}..{days[-1]} overlap={C.shape} {odays[0]}..{odays[-1]}")
f = C / RAW
fin = np.isfinite(f)
print(f"FACTOR finite={int(fin.sum())} f>1.001={int(np.nansum(f>1.001))} "
      f"f<=0={int(np.nansum(f<=0))} f<0.5={int(np.nansum(f<0.5))} "
      f"ratio~1(|f-1|<0.01)={int(np.nansum(np.abs(f-1)<0.01))} "
      f"({np.nansum(np.abs(f-1)<0.01)/fin.sum()*100:.2f}% of finite)")
chg = f[1:] / f[:-1] - 1
adjr = C[1:] / C[:-1] - 1; rawr = RAW[1:] / RAW[:-1] - 1
bothf = np.isfinite(chg) & CTR[1:] & CTR[:-1]   # consecutive calendar days, both traded
for th in (1e-4, 1e-3, 0.01, 0.05):
    print(f"FCHG |chg|>{th}: {int((np.abs(chg[bothf])>th).sum())} "
          f"up={int((chg[bothf]>th).sum())} down={int((chg[bothf]<-th).sum())}")
print(f"FCHG_BAND 0.01%<|chg|<=5%: {int((bothf&(np.abs(chg)>1e-4)&(np.abs(chg)<=0.05)).sum())} "
      f"5%<|chg|<=11%: {int((bothf&(np.abs(chg)>0.05)&(np.abs(chg)<=0.11)).sum())} "
      f"(no small factor steps: cash-dividend adjustment absent from f, inference, unverified)")
ev = bothf & (np.abs(chg) > 0.001)
ti, ii = np.where(ev)
print(f"FCHG_EVENT n={len(ti)} stocks={len(set(ii.tolist()))} "
      f"by_year={dict(sorted(Counter(odays[t+1][:4] for t in ti).items()))} "
      f"by_month={dict(sorted(Counter(odays[t+1][5:7] for t in ti).items()))}")
print(f"FCHG_EVENT chg quantiles: " +
      " ".join(f"p{int(q*100)}={np.quantile(chg[ev],q):.4f}" for q in (0,.01,.5,.99,1)))
print(f"FCHG_EVENT adj_ret |.|>10.5%={int((ev&(np.abs(adjr)>0.105)).sum())} "
      f"raw_ret |.|>10.5%={int((ev&(np.abs(rawr)>0.105)).sum())} "
      f"adj_ret quantiles: " +
      " ".join(f"p{int(q*100)}={np.quantile(adjr[ev],q):+.4f}" for q in (0,.01,.5,.99,1)))
# factor change across a suspension gap (prev finite row not previous calendar day):
# last finite f per stock carried forward; event if resumption f differs >0.1%
gap_ev = []
for i in range(f.shape[1]):
    col = f[:, i]; idx = np.where(np.isfinite(col) & CTR[:, i])[0]
    if len(idx) < 2: continue
    for a, b in zip(idx[:-1], idx[1:]):
        if b - a > 1 and abs(col[b]/col[a] - 1) > 0.001:
            gap_ev.append((b, i, b - a - 1, col[b]/col[a] - 1,
                           C[b, i]/C[a, i] - 1, RAW[b, i]/RAW[a, i] - 1))
print(f"FCHG_ACROSS_GAP n={len(gap_ev)} (factor changed while absent; "
      f"ex-date inside suspension unverified)")
for b, i, missed, fc, ar, rr in sorted(gap_ev, key=lambda x: -abs(x[3]))[:10]:
    print(f"  {syms[i]} resume={odays[b]} missed={missed} fchg={fc:+.3f} "
          f"adj_jump={ar:+.3f} raw_jump={rr:+.3f}")
print("FCHG_SAMPLE evenly spaced 12 of events:")
order = np.argsort([odays[t+1] for t in ti])
for k in [int((j+0.5)*len(ti)/12) for j in range(12)]:
    t, i = ti[order[k]], ii[order[k]]
    print(f"  {syms[i]} {odays[t]}->{odays[t+1]} RAW {RAW[t,i]:.2f}->{RAW[t+1,i]:.2f} "
          f"C {C[t,i]:.4f}->{C[t+1,i]:.4f} f {f[t,i]:.4f}->{f[t+1,i]:.4f} "
          f"fchg={chg[t,i]:+.3f} adj_ret={adjr[t,i]:+.3f} raw_ret={rawr[t,i]:+.3f}")
print("FCHG_SAMPLE largest |adj_ret| on event days top8:")
flat = np.argsort(-np.abs(np.where(ev, adjr, 0)), axis=None)[:8]
for o in flat:
    t, i = np.unravel_index(o, adjr.shape)
    print(f"  {syms[i]} {odays[t+1]} adj_ret={adjr[t,i]:+.3f} raw_ret={rawr[t,i]:+.3f} "
          f"fchg={chg[t,i]:+.3f} RAW {RAW[t,i]:.2f}->{RAW[t+1,i]:.2f} C {C[t,i]:.3f}->{C[t+1,i]:.3f}")
# no factor change but adj jump beyond limit, consecutive calendar rows
nof = bothf & (np.abs(chg) <= 0.001)
print(f"NOFCHG_BIGJUMP |adj_ret|>10.5%={int((nof&(np.abs(adjr)>0.105)).sum())} "
      f">20%={int((nof&(np.abs(adjr)>0.20)).sum())} "
      f"of which ST_next_day={int((nof&(np.abs(adjr)>0.105)&ISST[1:]).sum())} "
      f"(IPO/resumption/limit-free days vs error: unverified, no listing-date file)")

# ---------- 4) data-3y vs cache cell alignment (overlap, local segment) ----------
sym_i = {s: i for i, s in enumerate(syms)}; day_i = {d_: t for t, d_ in enumerate(odays)}
loc = df[df.source == "local_v2_cache"].copy()
loc["ti"] = loc.date.map(day_i); loc["ii"] = loc.symbol.map(sym_i)
ok = loc[loc.ti.notna() & loc.ii.notna()]
ti_v = ok.ti.values.astype(int); ii_v = ok.ii.values.astype(int)
for col, mat in [("open", O), ("high", H), ("low", L), ("close", C)]:
    mv = mat[ti_v, ii_v]; dv = np.abs(ok[col].values - mv)
    print(f"ALIGN data3y_{col} vs cache: n={len(ok)} finite_cache={int(np.isfinite(mv).sum())} "
          f"mismatch>0.005={int(np.nansum(dv>0.005))} max_diff={np.nanmax(dv):.6f}")
raw_v = RAW[ti_v, ii_v]; dc = np.abs(ok.close.values - C[ti_v, ii_v]); dr = np.abs(ok.close.values - raw_v)
print(f"ALIGN close match_C_only={int(((dc<=0.005)&(dr>0.005)).sum())} "
      f"match_RAW_only={int(((dr<=0.005)&(dc>0.005)).sum())} "
      f"match_both={int(((dc<=0.005)&(dr<=0.005)).sum())} "
      f"match_neither={int(((dc>0.005)&(dr>0.005)).sum())}")
sina = df[df.source == "sina_kline"]
print(f"SINA segment rows={len(sina)} {sina.date.min()}..{sina.date.max()} "
      f"no cache RAW/factor to check (unverified); "
      f"close_jump consecutive |.|>10.5%={int(((sina.missed_allrow==0)&(sina.close_jump_allrow.abs()>0.105)).sum())} "
      f"gap_resume_rows={int((sina.missed_allrow>=1).sum())}")
print("VERDICT audit_only no_backtest no_param_search trials=0 "
      "suspension_reason=unverified cash_dividend_exdates=unverified "
      "official_preclose=absent listing_dates=unverified")
