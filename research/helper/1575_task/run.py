#!/usr/bin/env python3
"""HELPER_TODO 1575: cause audit of stratum A (30 stocks with no Shenwan row):
panel listing/delisting bounds, ST segments, traded gaps; 600421 concentration
(55 candidate stock-days) attribution via eligibility exposure x leg hit-rates.
Audit only: no filling, no filter, no exclusion backtest; baseline replicated
only for P2 table. Listing/delisting/ST-reason/no-row-reason UNVERIFIED.
Candidate/engine verbatim 1534/1535/1550/1560/1565; SW rows reused from
1560+1565 local csv (no refetch); VARYDATE semantics UNVERIFIED.
Trials: 1 config (baseline replication) x 3 costs x 30 seeds,
all reported; base rule from ~15,000 prior sets.
"""
import base64, csv, hashlib, json, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
import numpy as np, pandas as pd
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
ROWS1560 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv")
INTERVAL = 0.5
D1565 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1217-1213/1565_task")
LOG = os.path.join(D1565, "fetch_log_1565.csv")
ROWS = os.path.join(D1565, "sw_rows_1565.csv")

df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close",
                             "volume", "isST", "turnover"])
print(f"COLUMNS {list(df.columns)} industry_column_present="
      f"{any(c in df.columns for c in ('industry','sector','sw'))}", flush=True)
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O, H, L, C, V, TURN, ISST = (mat("open"), mat("high"), mat("low"), mat("close"),
                             mat("volume"), mat("turnover"), mat("isST"))
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}", flush=True)
main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok, TURN, 0.0), 20) / np.maximum(rsum(turn_ok, 20), 1)
turn20[rsum(turn_ok, 20) < 15] = np.nan
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as swv
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:] = np.nanmax(swv(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 60) & (Cf >= 3) & (ISST == 0) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0) & (ISST == 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

print(f"INPUT industry_csv sha256[:16]="
      f"{hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}", flush=True)
mem_all = pd.read_csv(IND_CSV, dtype=str)
mem = mem_all[mem_all.sector_name != "次新股"]
mapped_codes = set(mem.code)
codes = np.array([s[-6:] for s in syms])
is_mapped = np.array([c in mapped_codes for c in codes])
S, E = 61, T - 1
sub = base_mask[S-1:E-1]; sig_days = days[S-1:E-1]
cand_any = sub.any(0)
print(f"SIGNAL window {sig_days[0]}..{sig_days[-1]} ({len(sig_days)} days)", flush=True)
print(f"CHECK cand_sd={int(sub.sum())} mapped_sd={int(sub[:,is_mapped].sum())} "
      f"unmapped_sd={int(sub[:,~is_mapped].sum())} cand_distinct={int(cand_any.sum())} "
      f"mapped_distinct={int((cand_any&is_mapped).sum())} "
      f"unmapped_distinct={int((cand_any&~is_mapped).sum())} "
      f"[1550/1560: 4928/1827/3101/630/255/375]", flush=True)
targets_mapped = sorted(codes[j] for j in range(N) if cand_any[j] and is_mapped[j])
targets_unm = sorted(codes[j] for j in range(N) if cand_any[j] and not is_mapped[j])
print(f"TARGETS mapped_to_fetch={len(targets_mapped)} "
      f"prefix={dict(sorted(Counter(c[:3] for c in targets_mapped).items()))}", flush=True)

# --- rows already have: 1560 (375 unmapped) + this run's incremental csv ---
rows_by = {}
def load_rows(path, source):
    n = 0
    if os.path.exists(path):
        for r in csv.DictReader(open(path)):
            rows_by.setdefault(r["code"], []).append(
                (r["VARYDATE"], r["F004V_menlei"], r["F005V"]))
            n += 1
    print(f"ROWS_LOAD {source} path_exists={os.path.exists(path)} rows={n}", flush=True)
    return n
n1560 = load_rows(ROWS1560, "1560_unmapped375")
have1560 = set(rows_by)
fetch_targets = list(targets_mapped)
if n1560 == 0:
    fetch_targets += [c for c in targets_unm if c not in have1560]
    print(f"ROWS1560 absent: fetch list extended to {len(fetch_targets)}", flush=True)

stopped = None
load_rows(ROWS, "1565_mapped255")
for c in rows_by:
    # dedup exact rows (1560/1565 overlap only if refetched), sort by date
    rows_by[c] = sorted(set(rows_by[c]))
log = {r["code"]: r for r in csv.DictReader(open(LOG))} if os.path.exists(LOG) else {}
ok_mapped = [c for c in targets_mapped if log.get(c, {}).get("http") == "200"]
err_mapped = [c for c in targets_mapped if log.get(c, {}).get("http") == "ERR"]
missing_mapped = [c for c in targets_mapped if c not in log]
with_sw_mapped = [c for c in ok_mapped if rows_by.get(c)]
no_sw_mapped = [c for c in ok_mapped if not rows_by.get(c)]
print(f"COVER_MAPPED targets={len(targets_mapped)} http200={len(ok_mapped)} "
      f"err={len(err_mapped)} not_fetched={len(missing_mapped)} "
      f"with_sw_row={len(with_sw_mapped)} no_sw_row={len(no_sw_mapped)}", flush=True)
print(f"NO_SW_ROW_MAPPED codes={','.join(no_sw_mapped) if no_sw_mapped else 'NONE'}", flush=True)
print(f"ERR_MAPPED codes={','.join(err_mapped) if err_mapped else 'NONE'}", flush=True)
print(f"NOT_FETCHED_MAPPED codes={','.join(missing_mapped) if missing_mapped else 'NONE'}",
      flush=True)
all_cand = sorted(targets_mapped + targets_unm)
with_sw_all = [c for c in all_cand if rows_by.get(c)]
print(f"COVER_ALL630 with_sw_row={len(with_sw_all)}/{len(all_cand)} "
      f"sw_rows_total={sum(len(rows_by.get(c,[])) for c in all_cand)} "
      f"multi_row={sum(len(rows_by.get(c,[]))>1 for c in all_cand)}", flush=True)

# --- unified SW PIT industry matrix (signal-day assignment, all panel days) ---
# ind_pit[t,j] = index into industries or -1; only candidate stocks assigned.
pit_name = {}  # (t,j) -> F004V for candidate stock-days
for j in range(N):
    if not cand_any[j]:
        continue
    srows = [(d, f4) for d, f4, f5 in rows_by.get(codes[j], []) if d]
    for tt in range(len(sig_days)):
        if sub[tt, j]:
            elig_rows = [f4 for d, f4 in srows if d <= sig_days[tt]]
            pit_name[(tt, j)] = elig_rows[-1] if elig_rows else ""
industries = sorted(set(v for v in pit_name.values() if v))
ind_i = {s: k for k, s in enumerate(industries)}
ind_pit = np.full((T, N), -2, dtype=int)  # -2 not candidate-day, -1 no PIT industry
for (tt, j), v in pit_name.items():
    ind_pit[S-1+tt, j] = ind_i[v] if v else -1
tot_sd = int(sub.sum())
pit_sd = sum(1 for v in pit_name.values() if v)
print(f"PIT_ALL_SD strict={pit_sd}/{tot_sd}={pit_sd/tot_sd:.4f} "
      f"no_pit_sd={tot_sd-pit_sd} industries_present={len(industries)} {industries}",
      flush=True)
comp = {s: int(((ind_pit[S-1:E-1] == k) & sub).sum()) for k, s in enumerate(industries)}
comp["UNMAPPED_SW"] = int(((ind_pit[S-1:E-1] == -1) & sub).sum())
for s in sorted(comp, key=lambda s: -comp[s]):
    print(f"COMP {s} cand_sd={comp[s]} share={comp[s]/tot_sd:.4f}", flush=True)

# --- 1570 decomposition: A=no SW row at all, B=has SW rows but first VARYDATE>signal ---
no_row_codes = sorted(c for c in all_cand if not rows_by.get(c))
strat = np.full((T, N), -2, dtype=int)
recs = []  # (signal_date, code, j, stratum)
for (tt, j), v in pit_name.items():
    if v:
        s_ = 0
    elif codes[j] in set(no_row_codes):
        s_ = 1
    else:
        s_ = 2
    strat[S-1+tt, j] = s_
    recs.append((sig_days[tt], codes[j], j, s_))
from collections import defaultdict
def cnt(s_): return sum(1 for r in recs if r[3] == s_)
def dst(s_): return len(set(r[1] for r in recs if r[3] == s_))
nA, nB, nP = cnt(1), cnt(2), cnt(0)
print(f"DECOMP no_pit_sd={nA+nB} A_no_sw_row_sd={nA} ({nA/(nA+nB):.4f} of noPIT, {nA/tot_sd:.4f} of cand) "
      f"A_stocks={dst(1)} B_pre_first_row_sd={nB} ({nB/(nA+nB):.4f} of noPIT, {nB/tot_sd:.4f} of cand) "
      f"B_stocks={dst(2)} PIT_sd={nP} noPIT_distinct_stocks={len(set(r[1] for r in recs if r[3]>0))} "
      f"A_in_30={len(no_row_codes)} check_A_plus_B={nA+nB}", flush=True)
print(f"DECOMP mapped_split A_sd_mapped={sum(1 for r in recs if r[3]==1 and is_mapped[r[2]])} "
      f"B_sd_mapped={sum(1 for r in recs if r[3]==2 and is_mapped[r[2]])} "
      f"B_sd_unmapped={sum(1 for r in recs if r[3]==2 and not is_mapped[r[2]])} "
      f"A_sd_unmapped={sum(1 for r in recs if r[3]==1 and not is_mapped[r[2]])}", flush=True)
# B stocks also have PIT days?
b_codes = sorted(set(r[1] for r in recs if r[3] == 2))
for c in b_codes:
    sd_b = [r[0] for r in recs if r[1] == c and r[3] == 2]
    sd_p = [r[0] for r in recs if r[1] == c and r[3] == 0]
    fr = sorted(rows_by[c])[0]
    print(f"B_STOCK {c} mapped={bool(is_mapped[si[[s for s in syms if s[-6:]==c][0]]])} "
          f"noPIT_sd={len(sd_b)} {min(sd_b)}..{max(sd_b)} PIT_sd={len(sd_p)} "
          f"first_varydate={fr[0]} first_row_F004V={fr[1]}(future_row_not_used_for_those_days) "
          f"sw_rows={len(rows_by[c])}", flush=True)
if b_codes:
    gaps = []
    for r in recs:
        if r[3] == 2:
            gaps.append((pd.Timestamp(sorted(rows_by[r[1]])[0][0]) - pd.Timestamp(r[0])).days)
    print(f"B_GAP days_signal_to_first_varydate median={np.median(gaps):.0f} min={min(gaps)} max={max(gaps)}", flush=True)
# A per-stock
sina_of = {}
for _, row in mem.iterrows():
    sina_of.setdefault(row.code, []).append(row.sector_name)
log1565 = {r["code"]: r for r in csv.DictReader(open(LOG))} if os.path.exists(LOG) else {}
a_counts = Counter(r[1] for r in recs if r[3] == 1)
print(f"A_FETCH records0={sum(1 for c in no_row_codes if log1565.get(c,{}).get('records')=='0')} "
      f"records_gt0_no_sw={sum(1 for c in no_row_codes if log1565.get(c,{}).get('records') not in ('0',None,''))} "
      f"records_dist={dict(sorted(Counter(log1565.get(c,{}).get('records') for c in no_row_codes).items()))}", flush=True)
for c, k in sorted(a_counts.items(), key=lambda x: (-x[1], x[0])):
    sd = [r[0] for r in recs if r[1] == c]
    print(f"A_STOCK {c} cand_sd={k} share_noPIT={k/(nA+nB):.4f} signals {min(sd)}..{max(sd)} "
          f"sina={'/'.join(sina_of.get(c,['NONE']))} cninfo_records={log1565.get(c,{}).get('records')}", flush=True)
for name, keyf in [("prefix", lambda r: r[1][:3]), ("year", lambda r: r[0][:4]),
                   ("half", lambda r: r[0][:4] + ("H1" if r[0][5:7] <= "06" else "H2")),
                   ("month", lambda r: r[0][:7])]:
    for s_, lab in [(1, "A"), (2, "B"), (None, "noPIT")]:
        cc = Counter(keyf(r) for r in recs if (r[3] > 0 if s_ is None else r[3] == s_))
        print(f"COMP_{name} {lab} {dict(sorted(cc.items()))}", flush=True)
cc = Counter("/".join(sina_of.get(r[1], ["NONE"])) for r in recs if r[3] == 1)
cs = Counter("/".join(sina_of.get(c, ["NONE"])) for c in no_row_codes)
print(f"COMP_sina A_sd_by_sector {dict(cc.most_common())}", flush=True)
print(f"COMP_sina A_stocks_by_sector {dict(cs.most_common())} sectors={len(cs)}", flush=True)
all_counts = Counter(r[1] for r in recs if r[3] > 0)
sv = sorted(all_counts.values(), reverse=True)
print(f"CONC noPIT top1={sv[0]}({sv[0]/(nA+nB):.4f}) top3={sum(sv[:3])}({sum(sv[:3])/(nA+nB):.4f}) "
      f"top5={sum(sv[:5])}({sum(sv[:5])/(nA+nB):.4f}) top10={sum(sv[:10])}({sum(sv[:10])/(nA+nB):.4f}) "
      f"HHI={sum((v/(nA+nB))**2 for v in sv):.4f} sd_per_stock_median={np.median(sv):.1f} max={sv[0]}", flush=True)
print("CONC top10 " + ";".join(f"{c}:{k}" for c, k in all_counts.most_common(10)), flush=True)
# entry-eligibility of noPIT signal days (T+1 gate/elig/traded/not sealed LU)
for s_, lab in [(1, "A"), (2, "B"), (0, "PIT")]:
    tot = gate = ent = 0
    for (tt, j), v in pit_name.items():
        if strat[S-1+tt, j] != s_:
            continue
        tot += 1; t = S + tt
        if above[t]: gate += 1
        if above[t] and elig[t, j] and traded[t, j] and not luS[t, j]: ent += 1
    print(f"ENTRY {lab} sd={tot} gate_open_next={gate}({gate/max(tot,1):.4f}) entry_eligible={ent}({ent/max(tot,1):.4f})", flush=True)
# signal-day features median by stratum
for s_, lab in [(1, "A"), (2, "B"), (0, "PIT")]:
    idx = [(S-1+tt, j) for (tt, j) in pit_name if strat[S-1+tt, j] == s_]
    def med(arr): return float(np.median([arr[t, j] for t, j in idx])) if idx else float("nan")
    print(f"FEAT {lab} n={len(idx)} close_med={med(Cf):.4f} amt20_med={med(amt20):.4g} "
          f"turn20_med={med(turn20):.4f} r20_med={med(r20):.4f} off60_med={med(off60):.4f}", flush=True)
# A stocks: still traded at panel end / ST days in panel (composition only)
for lab, codes_ in [("A", no_row_codes), ("B", b_codes)]:
    js = [j for j in range(N) if codes[j] in set(codes_)]
    print(f"PANEL {lab} stocks={len(js)} traded_last5d={sum(bool(traded[-5:,j].any()) for j in js)} "
          f"any_isST_panel={sum(bool((ISST[:,j]==1).any()) for j in js)} "
          f"isST_last_day={sum(bool(ISST[-1,j]==1) for j in js)}", flush=True)



# --- 1575 AUDIT: A-layer cause composition (listing/delist/ST in panel) + 600421 ---
# Panel-only facts: first/last TRADED day in panel is NOT listing/delisting date
# unless it differs from panel bounds, and even then suspension vs listing/
# delisting is UNVERIFIED (no listing-date source in local data; do not fabricate).
code2j = {codes[j]: j for j in range(N)}
present = np.isfinite(C)  # row exists in panel file
def segments(mask_col):
    idx = np.where(mask_col)[0]; segs = []
    if len(idx) == 0: return segs
    s0 = p = idx[0]
    for i in idx[1:]:
        if i == p + 1: p = i
        else: segs.append((s0, p)); s0 = p = i
    segs.append((s0, p)); return segs
def seg_str(segs, maxn=99):
    return ";".join(f"{days[a]}..{days[b]}({b-a+1}d)" for a, b in segs[:maxn]) or "NONE"
def stock_audit(c):
    j = code2j[c]
    tr = np.where(traded[:, j])[0]; pr = np.where(present[:, j])[0]
    st_segs = segments(ISST[:, j] == 1)
    cand_idx = np.where(base_mask[S-1:E-1, j])[0] + (S-1)
    elig_idx = np.where(elig[S-1:E-1, j])[0] + (S-1)
    gap_days = int((tr[-1] - tr[0] + 1) - len(tr)) if len(tr) else 0
    return dict(code=c, j=j, first_traded=days[tr[0]], last_traded=days[tr[-1]],
        first_idx=int(tr[0]), last_idx=int(tr[-1]), traded_days=int(len(tr)),
        present_days=int(len(pr)), gap_inside=gap_days,
        notraded_segs=segments(~traded[:, j] & (np.arange(T) >= tr[0]) & (np.arange(T) <= tr[-1])),
        st_days=int((ISST[:, j] == 1).sum()), st_segs=st_segs,
        st_missing=int((~np.isfinite(ISST[:, j])).sum()),
        st_last3_missing=int((~np.isfinite(ISST[-3:, j])).sum()),
        cand_sd=int(len(cand_idx)), cand_idx=cand_idx, elig_sd=int(len(elig_idx)),
        cand_segs=segments(base_mask[:, j] & (np.arange(T) >= S-1) & (np.arange(T) < E-1)),
        close_first=float(Cf[tr[0], j]), close_last=float(Cf[tr[-1], j]),
        price_lt3_days=int((traded[:, j] & (Cf[:, j] < 3)).sum()))
A_aud = [stock_audit(c) for c in no_row_codes]
# comparison groups: mapped-with-SW candidates (225), all candidates (630), PIT-stock set
mapped_sw = [c for c in targets_mapped if rows_by.get(c)]
def group_stats(lab, clist):
    auds = [stock_audit(c) for c in clist]
    n = len(auds)
    print(f"GROUP {lab} n={n} first_traded_eq_panel_start={sum(a['first_idx']==0 for a in auds)}"
          f"({sum(a['first_idx']==0 for a in auds)/n:.4f}) first_after_start={sum(a['first_idx']>0 for a in auds)}"
          f" last_eq_panel_end={sum(a['last_idx']==T-1 for a in auds)}({sum(a['last_idx']==T-1 for a in auds)/n:.4f})"
          f" last_before_end={sum(a['last_idx']<T-1 for a in auds)} traded_last5={sum(a['last_idx']>=T-5 for a in auds)}"
          f" everST={sum(a['st_days']>0 for a in auds)}({sum(a['st_days']>0 for a in auds)/n:.4f})"
          f" STdays_med={np.median([a['st_days'] for a in auds]):.0f} STdays_max={max(a['st_days'] for a in auds)}"
          f" traded_days_med={np.median([a['traded_days'] for a in auds]):.0f}"
          f" gap_inside_med={np.median([a['gap_inside'] for a in auds]):.0f} gap_max={max(a['gap_inside'] for a in auds)}"
          f" price_lt3_ever={sum(a['price_lt3_days']>0 for a in auds)}"
          f" cand_sd_med={np.median([a['cand_sd'] for a in auds]):.1f} cand_sd_max={max(a['cand_sd'] for a in auds)}"
          f" elig_sd_med={np.median([a['elig_sd'] for a in auds]):.0f}", flush=True)
    return auds
print("\n=== 1575 AUDIT A-layer cause composition (panel facts only) ===", flush=True)
group_stats("A30_no_sw_row", no_row_codes)
group_stats("mapped225_with_sw", mapped_sw)
group_stats("all630_candidates", all_cand)
group_stats("unmapped375_with_sw_all", [c for c in targets_unm if rows_by.get(c)])
# A split by cninfo records
for lab, clist in [("A_records0", [c for c in no_row_codes if log1565.get(c,{}).get('records')=='0']),
                   ("A_records_gt0", [c for c in no_row_codes if log1565.get(c,{}).get('records') not in ('0',None,'')])]:
    if clist: group_stats(lab, clist)
    print(f"GROUP {lab} codes={','.join(clist)} cand_sd_sum={sum(a_counts[c] for c in clist)}", flush=True)
for a in sorted(A_aud, key=lambda x: (-x['cand_sd'], x['code'])):
    print(f"A_AUDIT {a['code']} cand_sd={a['cand_sd']} elig_sd={a['elig_sd']} "
          f"cand_rate={a['cand_sd']/max(a['elig_sd'],1):.4f} first_traded={a['first_traded']} last_traded={a['last_traded']} "
          f"traded_days={a['traded_days']}/{T} present={a['present_days']} gap_inside={a['gap_inside']} "
          f"notraded_segs={seg_str(a['notraded_segs'])} ST_days={a['st_days']} ST_segs={seg_str(a['st_segs'])} "
          f"ST_missing={a['st_missing']} price_lt3_days={a['price_lt3_days']} "
          f"cand_segs_n={len(a['cand_segs'])} cand_segs={seg_str(a['cand_segs'])} "
          f"records={log1565.get(a['code'],{}).get('records')}", flush=True)
# ST timing vs candidate days for A (candidate requires isST==0 by construction)
st_before = st_after = st_overlap_window = 0
for a in A_aud:
    if a['st_days'] == 0: continue
    if any(b < a['cand_idx'].min() for _, b in a['st_segs']): st_before += 1
    if any(s > a['cand_idx'].max() for s, _ in a['st_segs']): st_after += 1
    if any(b >= S-1 and s < E-1 for s, b in a['st_segs']): st_overlap_window += 1
print(f"A_ST_TIMING everST={sum(a['st_days']>0 for a in A_aud)}/30 ST_seg_before_first_cand={st_before} "
      f"ST_seg_after_last_cand={st_after} ST_seg_overlaps_signal_window={st_overlap_window} "
      f"cand_day_isST1={sum(int((ISST[a['cand_idx'],a['j']]==1).sum()) for a in A_aud)}(0 by elig construction)", flush=True)
print(f"A_BOUNDS first_after_panel_start={[a['code']+':'+a['first_traded'] for a in A_aud if a['first_idx']>0]} "
      f"last_before_panel_end={[a['code']+':'+a['last_traded'] for a in A_aud if a['last_idx']<T-1]} "
      f"note=listing/delisting dates UNVERIFIED, panel bounds only", flush=True)
# --- 600421 deep attribution ---
c0 = "600421"; a0 = [a for a in A_aud if a['code'] == c0][0]; j0 = a0['j']
print(f"\n=== 600421 attribution cand_sd={a0['cand_sd']} share_A={a0['cand_sd']/nA:.4f} share_noPIT={a0['cand_sd']/(nA+nB):.4f} "
      f"share_cand={a0['cand_sd']/tot_sd:.4f} elig_sd={a0['elig_sd']} cand_rate={a0['cand_sd']/a0['elig_sd']:.4f} ===", flush=True)
print(f"C600421 panel first_traded={a0['first_traded']} last_traded={a0['last_traded']} traded_days={a0['traded_days']} "
      f"gap_inside={a0['gap_inside']} ST_days={a0['st_days']} ST_segs={seg_str(a0['st_segs'])} "
      f"price_lt3_days={a0['price_lt3_days']} records={log1565.get(c0,{}).get('records')} sina={'/'.join(sina_of.get(c0,['NONE']))}", flush=True)
print(f"C600421 cand_segs_n={len(a0['cand_segs'])} segs={seg_str(a0['cand_segs'])}", flush=True)
print(f"C600421 cand_by_month={dict(sorted(Counter(days[t][:7] for t in a0['cand_idx']).items()))}", flush=True)
print(f"C600421 cand_by_year={dict(sorted(Counter(days[t][:4] for t in a0['cand_idx']).items()))}", flush=True)
for gap in (5, 10, 20):
    cl = 1 + sum(1 for x, y in zip(a0['cand_idx'][:-1], a0['cand_idx'][1:]) if y - x > gap) if a0['cand_sd'] else 0
    print(f"C600421 clusters_gap_gt{gap}tradingdays={cl}", flush=True)
# leg pass rates among eligible signal-window days: 600421 vs A-other29 pooled vs all630 pooled
def leg_stats(lab, js):
    tot = r = am = of = joint = 0
    for j in js:
        m = elig[S-1:E-1, j]; idx = np.where(m)[0] + (S-1); tot += len(idx)
        r += int((r20p[idx, j] > 0.6).sum()); am += int((amtp[idx, j] <= 0.2).sum())
        of += int((offp[idx, j] <= 0.2).sum()); joint += int(base_mask[idx, j].sum())
    print(f"LEGS {lab} elig_sd={tot} r20_top40={r}({r/max(tot,1):.4f}) amt_bot20={am}({am/max(tot,1):.4f}) "
          f"off_bot20={of}({of/max(tot,1):.4f}) joint_cand={joint}({joint/max(tot,1):.4f})", flush=True)
    return tot, joint
leg_stats("600421", [j0])
leg_stats("A_other29", [code2j[c] for c in no_row_codes if c != c0])
leg_stats("A30", [code2j[c] for c in no_row_codes])
leg_stats("mapped225_with_sw", [code2j[c] for c in mapped_sw])
leg_stats("all630", [code2j[c] for c in all_cand])
# per-stock cand_rate distribution comparison
def rate_dist(lab, clist):
    rates = []
    for c in clist:
        j = code2j[c]; e = int(elig[S-1:E-1, j].sum()); k = int(base_mask[S-1:E-1, j].sum())
        if e > 0: rates.append((k/e, c, k, e))
    rates.sort(reverse=True)
    v = np.array([r[0] for r in rates])
    rank421 = [i+1 for i, r in enumerate(rates) if r[1] == c0]
    print(f"RATE_DIST {lab} n={len(rates)} med={np.median(v):.4f} p90={np.percentile(v,90):.4f} max={v.max():.4f} "
          f"top5={[(r[1],round(r[0],4),r[2],r[3]) for r in rates[:5]]} rank600421={rank421}", flush=True)
rate_dist("A30", no_row_codes); rate_dist("all630", all_cand); rate_dist("mapped255", targets_mapped)
# 600421 feature medians on cand days vs A-other cand days vs PIT cand days
def feat(lab, pairs):
    def med(arr): return float(np.median([arr[t, j] for t, j in pairs]))
    print(f"FEAT2 {lab} n={len(pairs)} close_med={med(Cf):.4f} amt20_med={med(amt20):.4g} turn20_med={med(turn20):.4f} "
          f"r20_med={med(r20):.4f} off60_med={med(off60):.4f} r20p_med={med(r20p):.4f} amtp_med={med(amtp):.4f} offp_med={med(offp):.4f}", flush=True)
feat("600421_cand", [(int(t), j0) for t in a0['cand_idx']])
feat("A_other29_cand", [(S-1+tt, j) for (tt, j) in pit_name if strat[S-1+tt, j] == 1 and codes[j] != c0])
feat("PIT_cand", [(S-1+tt, j) for (tt, j) in pit_name if strat[S-1+tt, j] == 0])
feat("600421_elig_noncand", [(int(t), j0) for t in np.where(elig[S-1:E-1, j0])[0] + (S-1) if not base_mask[t, j0]])
# entry reachability for 600421 cand days
ent = sum(1 for t in a0['cand_idx'] if above[t+1] and elig[t+1, j0] and traded[t+1, j0] and not luS[t+1, j0])
print(f"C600421 entry_eligible_next={ent}/{a0['cand_sd']}({ent/a0['cand_sd']:.4f}) gate_open_next={sum(1 for t in a0['cand_idx'] if above[t+1])}", flush=True)
# descriptive concentration without 600421 (NOT a filter/backtest)
rest = sorted([v for c, v in a_counts.items() if c != c0], reverse=True)
print(f"CONC_ex600421_descriptive A_rest_sd={sum(rest)} top1={rest[0]}({rest[0]/sum(rest):.4f}) "
      f"top5={sum(rest[:5])}({sum(rest[:5])/sum(rest):.4f}) HHI_A={sum((v/nA)**2 for v in a_counts.values()):.4f} "
      f"HHI_A_ex421={sum((v/sum(rest))**2 for v in rest):.4f}", flush=True)
# arithmetic attribution: elig exposure x hit rate vs A-other pooled
e_other = sum(int(elig[S-1:E-1, code2j[c]].sum()) for c in no_row_codes if c != c0)
k_other = nA - a0['cand_sd']
print(f"ATTRIB 600421 elig={a0['elig_sd']} vs A_other29_pooled_elig={e_other} per_stock_med_elig_Aother="
      f"{np.median([int(elig[S-1:E-1,code2j[c]].sum()) for c in no_row_codes if c!=c0]):.0f} "
      f"rate421={a0['cand_sd']/a0['elig_sd']:.4f} rate_other_pooled={k_other/e_other:.4f} "
      f"expected_at_other_rate={a0['elig_sd']*k_other/e_other:.2f} excess={a0['cand_sd']-a0['elig_sd']*k_other/e_other:.2f}", flush=True)
print("AUDIT_NOTE listing_date/delisting_date/ST_reason/no_sw_row_reason all UNVERIFIED; "
      "no filling, no filter, descriptive only", flush=True)

COSTS = np.array([0.0025, 0.005, 0.01]); Hd = 10
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}",
      flush=True)
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}", flush=True)
cand_days = sub.sum(1)
print(f"FUNNEL baseline cand_stockdays={tot_sd} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}",
      flush=True)

def run(mask_, nsim=30, seed0=0):
    cands = [None] * T
    for t in range(S, E):
        if not above[t]:
            continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx):
            cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim, E-S+1, nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0 + k)
        cap = np.full((8, nc), 1.0/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - COSTS); hold[j] = -1; ntl += 1
            if t < E and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j] >= 0:
                    eq += cap[j] * (P[t, hold[j]] / P[ent[j], hold[j]] - 1)
            curves[k, t-S] = eq
        ntr[k] = ntl
    return curves, ntr

def summ(curves):
    fin = curves[:, -1, :]; out = {}
    for ci, c in enumerate(COSTS):
        v = fin[:, ci]
        out[str(c)] = dict(med=round(float(np.median(v)), 4),
                           p10=round(float(np.percentile(v, 10)), 4),
                           p90=round(float(np.percentile(v, 90)), 4))
    med_curve = np.median(curves[:, :, 1], axis=0)
    mdds = [(curves[k, :, 1] / np.maximum.accumulate(curves[k, :, 1]) - 1).min()
            for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)), 4)
    def ratio(d0, d1):
        i0 = max(i for i, d in enumerate(days) if d <= d0) - S
        i1 = max(i for i, d in enumerate(days) if d <= d1) - S
        base = np.ones(curves.shape[0]) if i0 < 0 else curves[:, i0, 1]
        return round(float(np.median(curves[:, i1, 1] / base)), 4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2025-12-31") - S, 1])), 4)
    out["seg_2026_05"] = ratio("2025-12-31", days[E])
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2024-12-31") - S, 1])), 4)
    out["year_05"] = {str(y): ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025, 2026)}
    wk = pd.Series(med_curve, index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1], index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change() - ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))), 3) \
        if len(d) > 2 and d.std(ddof=1) > 0 else None
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()), 5)
    return out

ew_fin = float(lvl[E] / lvl[S-1]); ew_curve = lvl[S:E+1] / lvl[S-1]
ew_mdd = float((ew_curve / np.maximum.accumulate(ew_curve) - 1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross)",
      flush=True)

curves_b, ntr_b = run(base_mask); sb = summ(curves_b); fin_b = curves_b[:, -1, 1]
print(f"\nBASELINE ntr_med={np.median(ntr_b):.0f} ({int(ntr_b.min())}-{int(ntr_b.max())}) "
      f"fin_med 0.25/0.5/1% = {sb['0.0025']['med']}/{sb['0.005']['med']}/{sb['0.01']['med']} "
      f"p10_05={sb['0.005']['p10']} p90_05={sb['0.005']['p90']} "
      f"p10_025={sb['0.0025']['p10']} p90_025={sb['0.0025']['p90']} "
      f"p10_1={sb['0.01']['p10']} p90_1={sb['0.01']['p90']} mdd05={sb['mdd_seedmed_05']} "
      f"seg24-25={sb['seg_2024_2025_05']} seg26={sb['seg_2026_05']} "
      f"y2024p={sb['year_2024_partial_05']} y2025={sb['year_05']['2025']} y2026={sb['year_05']['2026']} "
      f"wk_t={sb['weekly_t_vs_ew']} weeks={sb['weeks']} wk_excess={sb['wk_excess_mean']} "
      f"(1535 baseline replication: 2.4993/2.2559/1.837)", flush=True)


print(f"\nSUMMARY1575 A={nA}sd/{dst(1)}stocks B={nB}sd baseline05={sb['0.005']['med']} EW={ew_fin:.4f} "
      f"600421_sd={a0['cand_sd']} share_noPIT={a0['cand_sd']/(nA+nB):.4f}", flush=True)
print("\nJSON " + json.dumps({"no_row_codes": no_row_codes, "A_sd": nA, "B_sd": nB,
    "PIT_sd": nP, "tot_sd": tot_sd, "ew_fin": round(ew_fin,4), "ew_mdd": round(ew_mdd,4),
    "baseline": sb, "baseline_ntr_med": float(np.median(ntr_b))}, ensure_ascii=False), flush=True)
print("TRIALS configs=1 baseline-replication x 3 costs x 30 seeds; audit descriptive only, "
      "no filling/filter/exclusion; VARYDATE+listing/delist/ST-reason UNVERIFIED; "
      "base rule from ~15,000 prior sets", flush=True)
