#!/usr/bin/env python3
"""HELPER_TODO 1550: unmapped-industry completion audit (audit only).
Background 1535: cold-pool candidates 4928 stock-days, 62.93% unmapped to
Sina 48-industry current snapshot; excluding unmapped stratum terminal
value collapsed to 1.2454 (0.5% cost). This item audits WHO the unmapped
candidates are and WHAT mapping sources exist in repo angle1597/ashare-data.
No industry is imputed, no filter added, no backtest rerun, no parameter
search. Candidate definition identical to 1534/1535 (engine prefix reused):
 main board, price>=3, PIT isST excluded, no |ret|>25% in 60d, >=60 traded
 days in panel, finite 20d mean turnover; candidate = r20 top40% &
 amt20 (close*vol) lowest20% & drawdown-from-60d-high deepest20%;
 signal days S-1..E-2 with S=61,E=T-1 (same window as 1535 composition).
Mapping = Sina 48 current snapshot 2026-12-11 (helper-45 csv, excl. xingu),
static non-PIT, NOT Shenwan (unverified as PIT industry).
Repo check: PAT read-only get-file via gh_pat.py if present (403/429 -> stop
that section, record, no bypass); absence in a truncated listing is NOT
claimed as absence in repo.
Trials: 1 audit configuration, 0 backtest configs, 0 parameters searched;
background rule from ~15,000 prior sets (item62/1525, via 1535).
"""
import os, json, hashlib, subprocess, sys
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")

df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
print(f"COLUMNS {list(df.columns)} industry_column_present="
      f"{any(c in df.columns for c in ('industry','sector','sw','申万'))}")
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,TURN = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok,TURN,0.0),20)/np.maximum(rsum(turn_ok,20),1)
turn20[rsum(turn_ok,20) < 15] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
S = 61; E = T-1
sub = base_mask[S-1:E-1]                     # signal days, as 1535
sig_days = days[S-1:E-1]
print(f"SIGNAL window {sig_days[0]}..{sig_days[-1]} ({len(sig_days)} days)")

# --- mapping anatomy ---
print(f"INPUT industry_csv={IND_CSV} sha256[:16]="
      f"{hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}")
mem_all_df = pd.read_csv(IND_CSV, dtype=str)
xingu = mem_all_df[mem_all_df.sector_name == "次新股"]
mem = mem_all_df[mem_all_df.sector_name != "次新股"].copy()
sectors = sorted(mem.sector_name.unique()); sec_i = {s:k for k,s in enumerate(sectors)}
sym_i = {s[-6:]: j for j,s in enumerate(syms)}
ind = np.full(N,-1); dup = 0
for r in mem.itertuples():
    j = sym_i.get(r.code)
    if j is None: continue
    if ind[j] >= 0: dup += 1; continue
    ind[j] = sec_i[r.sector_name]
codes = np.array([s[-6:] for s in syms])
in_csv_any = np.array([c in set(mem_all_df.code) for c in codes])
in_xingu = np.array([c in set(xingu.code) for c in codes])
csv_not_panel = sorted(set(mem_all_df.code) - set(codes))
print(f"MAPPING rows_all={len(mem_all_df)} rows_excl_xingu={len(mem)} xingu_rows={len(xingu)} "
      f"sectors={len(sectors)} dup_ignored={dup} csv_codes_not_in_panel={len(csv_not_panel)}")
print(f"MAPPING panel_mapped={int((ind>=0).sum())}/{N} ({(ind>=0).mean():.4f}) "
      f"panel_unmapped={int((ind<0).sum())} ({(ind<0).mean():.4f})")
unm = ind < 0
print(f"MAPPING unmapped_reason xingu_only_or_also={int((unm & in_xingu).sum())} "
      f"absent_from_csv_entirely={int((unm & ~in_csv_any).sum())} "
      f"(xingu excluded by 45/1535 convention; absent = not in 2026-12-11 snapshot)")

csv_pref = mem_all_df.code.str[:3].value_counts().to_dict()
print("MAPPING csv_codes_by_prefix " + " ".join(
    f"{p}:{csv_pref.get(p,0)}" for p in ("600","601","603","605","000","001","002","003")))
sec_sizes = mem.groupby("sector_name").size()
print(f"MAPPING sector_sizes n={len(sec_sizes)} median={sec_sizes.median():.1f} "
      f"max={sec_sizes.max()} ({sec_sizes.idxmax()}) min={sec_sizes.min()}")

# --- candidate composition: stock-days and distinct stocks ---
tot = int(sub.sum()); unm_sd = int(sub[:, unm].sum()); map_sd = tot - unm_sd
cand_any = sub.any(0)
cand_unm = cand_any & unm; cand_map = cand_any & ~unm
print(f"FUNNEL elig_stockdays_signalwindow={int(elig[S-1:E-1].sum())} "
      f"elig_distinct={int(elig[S-1:E-1].any(0).sum())}")
print(f"FUNNEL cand_stockdays={tot} unmapped={unm_sd} ({unm_sd/tot:.4f}) mapped={map_sd} "
      f"({map_sd/tot:.4f}) [1535 check: 4928 / 3101 / 0.6293]")
print(f"DISTINCT cand_stocks={int(cand_any.sum())} unmapped={int(cand_unm.sum())} "
      f"({cand_unm.sum()/cand_any.sum():.4f}) mapped={int(cand_map.sum())} "
      f"({cand_map.sum()/cand_any.sum():.4f})")
print(f"DISTINCT cand_rate_among_panel unmapped_stocks_becoming_cand="
      f"{int(cand_unm.sum())}/{int(unm.sum())} ({cand_unm.sum()/unm.sum():.4f}) "
      f"mapped={int(cand_map.sum())}/{int((~unm).sum())} ({cand_map.sum()/(~unm).sum():.4f})")
per_stock = sub.sum(0)
for name, m in (("unmapped", cand_unm), ("mapped", cand_map)):
    v = per_stock[m]
    print(f"REPEAT {name} cand_days_per_stock median={np.median(v):.1f} mean={v.mean():.2f} "
          f"p90={np.percentile(v,90):.1f} max={v.max()} share_1day={(v==1).mean():.4f} "
          f"share_ge10days={(v>=10).mean():.4f}")
top_unm = np.argsort(-per_stock * cand_unm)[:10]
print("TOP10 unmapped cand stocks(code:days): " +
      " ".join(f"{codes[j]}:{per_stock[j]}" for j in top_unm if per_stock[j] > 0))
print(f"CONC top10_unmapped_share_of_unmapped_sd="
      f"{per_stock[top_unm].sum()/unm_sd:.4f} top10_mapped_share_of_mapped_sd="
      f"{np.sort(per_stock[cand_map])[-10:].sum()/map_sd:.4f}")

# by signal year
years = np.array([d[:4] for d in sig_days])
for y in sorted(set(years)):
    m = years == y; t_y = int(sub[m].sum()); u_y = int(sub[m][:, unm].sum())
    d_y = sub[m].any(0)
    print(f"YEAR {y} cand_sd={t_y} unmapped_sd={u_y} ({u_y/t_y:.4f}) "
          f"cand_distinct={int(d_y.sum())} unmapped_distinct={int((d_y & unm).sum())} "
          f"({(d_y & unm).sum()/max(d_y.sum(),1):.4f})")

# --- board / prefix ---
prefix = np.array([c[:3] for c in codes])
print("BOARD prefix: panel_n panel_unmapped_share cand_distinct cand_unm_distinct "
      "cand_unm_share_distinct cand_sd cand_unm_sd cand_unm_share_sd")
for p in ("600","601","603","605","000","001","002","003"):
    pm = prefix == p
    if pm.sum() == 0: continue
    cd = cand_any & pm; csd = int(sub[:, pm].sum()); usd = int(sub[:, pm & unm].sum())
    print(f"BOARD {p} panel={int(pm.sum())} panel_unm_share={unm[pm].mean():.4f} "
          f"cand_distinct={int(cd.sum())} cand_unm_distinct={int((cd & unm).sum())} "
          f"({(cd & unm).sum()/max(cd.sum(),1):.4f}) cand_sd={csd} unm_sd={usd} "
          f"({usd/max(csd,1):.4f})")
for name, pm in (("SH_6xx", np.array([c[0]=='6' for c in codes])),
                 ("SZ_0xx", np.array([c[0]=='0' for c in codes]))):
    cd = cand_any & pm; csd = int(sub[:, pm].sum()); usd = int(sub[:, pm & unm].sum())
    print(f"BOARD {name} panel={int(pm.sum())} panel_unm_share={unm[pm].mean():.4f} "
          f"cand_distinct={int(cd.sum())} cand_unm_share_distinct="
          f"{(cd & unm).sum()/max(cd.sum(),1):.4f} cand_sd={csd} unm_share_sd={usd/max(csd,1):.4f}")

# --- price / turnover / amt at signal (stock-day level) ---
sig_price = Cf[S-1:E-1]; sig_turn = turn20[S-1:E-1]; sig_amt = amt20[S-1:E-1]
for name, m in (("unmapped", unm), ("mapped", ~unm)):
    sel = sub & m[None, :]
    pr, tu, am = sig_price[sel], sig_turn[sel], sig_amt[sel]
    q = np.percentile(pr, [10,25,50,75,90])
    bins = [(3,5),(5,10),(10,20),(20,50),(50,1e9)]
    bstr = " ".join(f"{lo}-{hi if hi<1e8 else '+'}:{((pr>=lo)&(pr<hi)).mean():.4f}"
                    for lo,hi in bins)
    print(f"PRICE {name} sd={len(pr)} p10/25/50/75/90="
          f"{q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f}/{q[3]:.2f}/{q[4]:.2f} bins {bstr}")
    print(f"LIQ {name} turn20_med={np.median(tu):.4f} amt20_med={np.median(am):.0f} "
          f"amt20_p25/p75={np.percentile(am,25):.0f}/{np.percentile(am,75):.0f}")

# --- ST / panel-life characteristics (distinct candidate stocks) ---
ever_st = np.nanmax(np.where(np.isfinite(ISST), ISST, 0), axis=0) > 0
st_share = np.nansum(np.where(ISST==1,1,0),axis=0) / np.maximum(traded.sum(0),1)
isst_missing_share = (traded & ~np.isfinite(ISST)).sum(0) / np.maximum(traded.sum(0),1)
last_traded_idx = np.where(traded.any(0), T-1-np.argmax(traded[::-1],axis=0), -1)
first_traded_idx = np.argmax(traded,axis=0)
still = last_traded_idx >= T-6          # traded within last 5 panel days (proxy only)
cand_day_isst = ISST[S-1:E-1][sub]
print(f"ST cand_signalday_isST values={ {float(v): int((cand_day_isst==v).sum()) for v in np.unique(cand_day_isst[np.isfinite(cand_day_isst)])} } "
      f"missing={int((~np.isfinite(cand_day_isst)).sum())} (0 by eligibility construction)")
for name, m in (("unmapped", cand_unm), ("mapped", cand_map),
                ("panel_unmapped", unm), ("panel_mapped", ~unm)):
    print(f"LIFE {name} n={int(m.sum())} everST_share={ever_st[m].mean():.4f} "
          f"st_day_share_med={np.median(st_share[m]):.4f} "
          f"isst_missing_share_med={np.median(isst_missing_share[m]):.4f} "
          f"traded_in_last5_panel_days_share={still[m].mean():.4f} "
          f"first_panel_day_after_start_share={(first_traded_idx[m]>0).mean():.4f} "
          f"panel_traded_days_med={np.median(traded.sum(0)[m]):.0f}")
# reason split within unmapped candidates
for name, m in (("xingu_excluded", cand_unm & in_xingu),
                ("absent_from_csv", cand_unm & ~in_csv_any)):
    sd = int(sub[:, m].sum())
    print(f"REASON {name} cand_distinct={int(m.sum())} cand_sd={sd} "
          f"({sd/unm_sd:.4f} of unmapped sd) everST={ever_st[m].mean() if m.sum() else float('nan'):.4f} "
          f"still_trading_proxy={still[m].mean() if m.sum() else float('nan'):.4f}")

# --- repo mapping sources (PAT read-only) ---
def gh_get(path):
    if not os.path.exists(GH):
        return None, "gh_pat_missing"
    try:
        r = subprocess.run([sys.executable, GH, "get-file", "angle1597", "ashare-data", path],
                           capture_output=True, text=True, timeout=60)
    except Exception as e:
        return None, f"exec_fail:{e}"
    try:
        d = json.loads(r.stdout)
    except Exception:
        return None, f"parse_fail rc={r.returncode} out={r.stdout[:120]!r} err={r.stderr[:120]!r}"
    return d, None

repo = {}
paths = ["research/helper/45_sector_rotation/sina_industry_members.csv",
         "research/helper/452_sw_signal_map/sw_signal_map.csv",
         "research/helper/457_sw_gap/sw_gap27.csv",
         "research/helper/462_sw_gap20/records_f002v.csv",
         "research/helper/467_sw_std_substitute/std_summary.csv",
         "research/all/bk_members.py",
         "research/crawl_draft/board.py"]
for p in paths:
    d, err = gh_get(p)
    if d is None:
        print(f"REPO {p} UNVERIFIED {err}"); repo[p] = {"error": err}; continue
    st = d.get("status"); content = d.get("content") or ""
    if st in (403, 429):
        print(f"REPO {p} status={st} STOP_no_bypass"); repo[p] = {"status": st}; break
    lines = content.splitlines()
    print(f"REPO {p} status={st} chars={len(content)} lines={len(lines)} "
          f"head={lines[0][:120] if lines else ''!r}")
    repo[p] = {"status": st, "lines": len(lines), "chars": len(content)}
    if p.endswith("sina_industry_members.csv") and content:
        repo_codes = set(l.split(",")[0] for l in lines[1:] if l.strip())
        local_codes = set(mem_all_df.code)
        print(f"REPO sina_csv codes={len(repo_codes)} local_codes={len(local_codes)} "
              f"symdiff={len(repo_codes ^ local_codes)}")
    if p.endswith("sw_signal_map.csv") and content:
        import io
        swm = pd.read_csv(io.StringIO(content), dtype=str)
        swm_codes = set(swm.code)
        unm_cand_codes = set(codes[cand_unm]); map_cand_codes = set(codes[cand_map])
        hit = swm[swm.code.isin(unm_cand_codes)]
        print(f"REPO sw_signal_map stocks={len(swm)} overlap_unmapped_cand="
              f"{len(swm_codes & unm_cand_codes)}/{len(unm_cand_codes)} "
              f"overlap_mapped_cand={len(swm_codes & map_cand_codes)}/{len(map_cand_codes)} "
              f"hit_with_sw_rows_gt0={int((pd.to_numeric(hit.sw_rows,errors='coerce')>0).sum())} "
              f"hit_with_menlei={int(hit.menlei_last.notna().sum())} "
              f"(452: W4 signal stocks only, SW coverage 204/231, strict PIT 211/247)")
# directory listings: data dir (bk cache) + helper dir truncation note
for p in ("research/data", "research/helper"):
    d, err = gh_get(p)
    if d is None:
        print(f"REPO_DIR {p} UNVERIFIED {err}"); continue
    pl = d.get("payload") or []
    print(f"REPO_DIR {p} status={d.get('status')} entries={len(pl)}"
          + (" (API listing cap; absence beyond cap UNVERIFIED)" if len(pl) >= 1000 else ""))
    for x in pl:
        nm = x.get("path","")
        if any(k in nm.lower() for k in ("bk_member","industry","sector","_sw","sina")):
            print(f"REPO_DIR {p} match {x.get('type')} {nm} size={x.get('size')}")

print("JSON " + json.dumps({
    "cand_sd": tot, "unmapped_sd": unm_sd, "unmapped_sd_share": round(unm_sd/tot,4),
    "cand_distinct": int(cand_any.sum()), "unmapped_distinct": int(cand_unm.sum()),
    "unmapped_distinct_share": round(float(cand_unm.sum()/cand_any.sum()),4),
    "panel_n": N, "panel_unmapped": int(unm.sum()),
    "unmapped_xingu": int((cand_unm & in_xingu).sum()),
    "unmapped_absent_csv": int((cand_unm & ~in_csv_any).sum()),
    "repo": repo}, ensure_ascii=False))
print("TRIALS audit_configs=1 backtest_configs=0 params_searched=0; "
      "no imputation, no filter, background 1535 terminal values cited not rerun")
