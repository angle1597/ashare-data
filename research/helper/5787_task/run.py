#!/usr/bin/env python3
"""5787 632 top1事件机制核查: sz002168 2024-02-06 (5782 top1, log占57.85%@0.5%).
逐项核: ①632规则链两公告(中标->31-365日内增持计划)在本地ann分类数据中日期/类型/标题/disclose_ts;
②低位冷票 pos60/20日涨幅; ③联合门(市值>20分位线/amt20>=5000万)与容量frac; ④入场前后量价(面板);
⑤同期市场对照(同窗主板横截面/等权)排除普涨解释; ⑥行业(本地meta/fin_bs字段); ⑦收益贡献(log占比/删top).
信号/池/篮子逐字复用5776口径(经5770/4950),锚assert复现才继续。只报告,formal_pass=0,不立过滤不扫阈值。
公告内容(金额/比例/对象)本地分类数据无正文,一律未核实,不编。
"""
import csv, datetime as dt, glob, gzip, hashlib, math, pathlib, time
from collections import defaultdict
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

t0 = time.time()
W = pathlib.Path.home() / "workspace"; WORK = W / "18w-work"; DATA = WORK / "data"
ANN = str(W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
CAP = 10000.0
CODE = "002168"; ENTRY = "2024-02-06"

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

assert sha(DATA / 'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK / 'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA / 'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK / 'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
print(f'v2 T={T} N={N} window 2021-01-04..2026-11-30', flush=True)
day_idx = {x: i for i, x in enumerate(days)}; code_idx = {}
for i, sym in enumerate(syms):
    code_idx.setdefault(sym[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days]); jdx = np.arange(N)
s = days.index('2021-01-04'); e = days.index('2026-11-30')

# ---- elig_base / amt20 / MCAP: 5776 verbatim ----
main = np.array([x[2:5] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sliding_window_view(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
fin = defaultdict(list)
with gzip.open(DATA / 'fin_bs.csv.gz', 'rt') as f:
    fin_cols = next(csv.reader(f))
with gzip.open(DATA / 'fin_bs.csv.gz', 'rt') as f:
    for row in csv.DictReader(f):
        code = row['code'].replace('.', '')
        try:
            ts = float(row['totalShare'])
        except Exception:
            continue
        if ts > 0 and row['pubDate']:
            fin[code].append((row['pubDate'], ts))
for k in fin:
    fin[k].sort()
TS = np.full((T, N), np.nan)
for i, x in enumerate(syms):
    rec = fin.get(x)
    if not rec:
        continue
    pubs = [r[0] for r in rec]; vals = [r[1] for r in rec]
    idx = np.searchsorted(np.array(pubs), np.array(days), side='right') - 1
    ok = idx >= 0; TS[ok, i] = np.array(vals)[idx[ok]]
MCAP = Cf * TS
_thr = {}
def thr_q20(t):
    if t not in _thr:
        v = MCAP[t][elig_base[t]]; v = v[np.isfinite(v)]
        _thr[t] = float(np.percentile(v, 20)) if len(v) else np.nan
    return _thr[t]

# ---- shared event build (5776 verbatim, hold=5) ----
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T - 1, dtype=np.int32); _nxt = np.full(N, T - 1, dtype=np.int32)
for _t in range(T - 1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T - 1), jdx], np.minimum(ex + 60, T - 1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
def build(sig, hold=5):
    by = {}; sk = dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
    for t in range(s, e + 1):
        if not sig[t].any():
            continue
        en = t; ex_tgt = en + hold - 1
        if ex_tgt >= T:
            continue
        sel = np.where(sig[t])[0]
        ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); lst = []
        for i in sel:
            o = O[en, i]
            if not np.isfinite(o) or o <= 0:
                sk['no_open'] += 1; continue
            if isST[en, i]:
                sk['st_en'] += 1; continue
            if Cf[t - 1, i] < 3:
                sk['lowprice'] += 1; continue
            if o >= 1.095 * Cf[t - 1, i]:
                sk['sealed'] += 1; continue
            sh = int(CAP // (o * 100)) * 100
            if sh <= 0:
                sk['lot0'] += 1; continue
            if not ok[i]:
                sk['exit_void'] += 1; continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), sym=syms[i],
                            f=float(sh * o / CAP), r=float(C[ex_all[i], i] / o - 1), yr=int(yrs[t]), date=days[t]))
        if lst:
            by[t] = lst
    return by, sk

def pos60_mat():
    pos60 = np.full((T, N), np.nan)
    for j0 in range(0, N, 512):
        w = sliding_window_view(Cf[:, j0:j0 + 512], 60, axis=0)
        mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
        pos60[59:, j0:j0 + 512] = np.where(mx > mn, (Cf[59:, j0:j0 + 512] - mn) / np.where(mx > mn, mx - mn, np.nan), np.nan)
    return pos60
POS60 = pos60_mat()
def pos60_lowcold(sig):
    out = np.zeros((T, N), bool)
    tt, ii = np.where(sig)
    for t, i in zip(tt, ii):
        if t >= 61 and np.isfinite(POS60[t - 1, i]) and POS60[t - 1, i] <= 0.40 and Cf[t - 1, i] / Cf[t - 21, i] - 1 <= 0:
            out[t, i] = True
    return out

# ---- 632 signal (5776 verbatim) + keep full ann frame for event audit ----
rows = []
for fpath in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
    rows.append(pd.read_csv(fpath, dtype={'code': str}))
allann = pd.concat(rows, ignore_index=True)
allann['code'] = allann.code.astype(str).str.zfill(6); allann['signal_date'] = allann.signal_date.astype(str).str[:10]
prior = allann[(allann.category == 'contract') & (allann.title.str.contains('中标', na=False)) &
               (~allann.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
pmap = {}
for c, sd in zip(prior.code, prior.signal_date):
    pmap.setdefault(c, []).append(dt.date.fromisoformat(sd))
trig = allann[(allann.category == 'increase') & (allann.stage == 'plan') &
              (~allann.title.str.contains('终止|取消', na=False))].sort_values(['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
seq = []
for _, row in trig.iterrows():
    dd = dt.date.fromisoformat(row.signal_date)
    if any(31 <= (dd - d0).days <= 365 for d0 in pmap.get(row.code, [])):
        seq.append((row.code, row.signal_date))
keep632 = []; last = {}
for c, sd in seq:
    dd = dt.date.fromisoformat(sd)
    if c not in last or (dd - last[c]).days > 180:
        keep632.append((c, sd)); last[c] = dd
inc632 = np.zeros((T, N), bool)
for code, sd in keep632:
    if sd in day_idx and code in code_idx:
        inc632[day_idx[sd], code_idx[code]] = True
sig632raw = inc632.copy(); sig632raw[:s] = False; sig632raw[e + 1:] = False
sig632 = pos60_lowcold(sig632raw)
print(f'632 FUNNEL inc_plan_raw={len(trig)} sequence={len(seq)} dedup={len(keep632)} signal_before_lowcold={int(sig632raw.sum())} signal={int(sig632.sum())} signal_days={int((sig632.sum(1) > 0).sum())}', flush=True)
by632, sk632 = build(sig632)
print(f'632 buyable={sum(len(v) for v in by632.values())} days={len(by632)} skips={sk632}', flush=True)

def keep_mcap(ev):
    return bool(np.isfinite(MCAP[ev['en'], ev['i']]) and MCAP[ev['en'], ev['i']] > thr_q20(ev['en']))
def keep_amt(ev, thr=5e7):
    return bool(100.0 * amt20[ev['en'] - 1, ev['i']] >= thr)
def filt(by, pred):
    out = {}
    for t, lst in by.items():
        k = [ev for ev in lst if pred(ev)]
        if k:
            out[t] = k
    return out
def pool_n(by):
    return sum(len(v) for v in by.values())

def basket(by, seed, cost=0.005, A_wan=None, r=None):
    rng = np.random.default_rng(seed); taken = []; free = -1; cap = 1.0
    for t in sorted(by):
        if t <= free:
            continue
        lst = by[t]; tr = dict(lst[int(rng.integers(len(lst)))])
        frac = 1.0
        if r is not None and A_wan:
            intended = A_wan * 1e4 * cap * tr['f']
            frac = min(1.0, r * 100.0 * AMT[tr['en'], tr['i']] / intended) if intended > 0 else 0.0
        tr['frac'] = frac; tr['fac'] = 1 + tr['f'] * frac * (tr['r'] - cost)
        taken.append(tr); free = tr['ex']; cap *= tr['fac']
    return cap, taken

by_j = filt(by632, lambda ev: keep_mcap(ev) and keep_amt(ev))
assert pool_n(by632) == 35 and pool_n(by_j) == 26 and len(by_j) == 24
print(f'JOINT pool_n=26 entry_days=24 keep_vs_base={26/35:.4f}', flush=True)
JOINT_ANCHOR = {0.0025: 1.4586, 0.005: 1.3852, 0.01: 1.2482}
scheds = {}; terms = {}
for cost in (0.0025, 0.005, 0.01):
    caps = []; ntr = []
    for sd in range(30):
        cap, tr = basket(by_j, sd, cost, 100.0, 0.02)
        caps.append(cap); ntr.append(len(tr))
        if cost == 0.005:
            scheds[sd] = tr
    terms[cost] = np.array(caps)
    med = float(np.median(caps))
    assert abs(med - JOINT_ANCHOR[cost]) < 5e-5, (cost, med)
    print(f'JOINT cost={cost:.4f} term_med={med:.4f} p10={np.percentile(caps,10):.4f} p90={np.percentile(caps,90):.4f} trades_med={np.median(ntr):.0f}', flush=True)
print('ASSERT joint anchors 1.4586/1.3852/1.2482 reproduced OK', flush=True)
ms = int(np.argsort(terms[0.005])[15])
tr_ms = scheds[ms]
print(f'MEDIAN_SEED seed={ms} trades={len(tr_ms)} first={tr_ms[0]["date"]} last={tr_ms[-1]["date"]}', flush=True)

def seq_term(trades, cost):
    cap = 1.0; facs = []; fracs = []
    for x in trades:
        intended = 100.0 * 1e4 * cap * x['f']
        frac = min(1.0, 0.02 * 100.0 * AMT[x['en'], x['i']] / intended) if intended > 0 else 0.0
        fac = 1 + x['f'] * frac * (x['r'] - cost); facs.append(fac); fracs.append(frac); cap *= fac
    return cap, facs, fracs

# ================= EVENT AUDIT: sz002168 2024-02-06 =================
i = code_idx[CODE]; t0e = day_idx[ENTRY]
evs = [ev for v in by_j.values() for ev in v if ev['sym'] == 'sz' + CODE and ev['date'] == ENTRY]
assert len(evs) == 1, evs
ev = evs[0]; en, ex = ev['en'], ev['ex']
in_ms = [x for x in tr_ms if x['sym'] == 'sz' + CODE and x['date'] == ENTRY]
print(f'EVENT sym=sz{CODE} entry={ENTRY} en_idx={en} exit={days[ex]} ex_idx={ex} hold_trading_days={ex-en+1} '
      f'in_joint_pool=1 in_median_sched={len(in_ms)} r={ev["r"]:.4f} f={ev["f"]:.4f}', flush=True)

# 1) announcement chain in local classified data
sub = allann[allann.code == CODE].sort_values('signal_date')
print(f'ANN code={CODE} total_rows={len(sub)} names={sorted(sub.name.dropna().unique())}', flush=True)
for _, r in sub.iterrows():
    print(f'ANN_ROW signal_date={r.signal_date} announce_date={r.announce_date} disclose_ts={r.disclose_ts} bucket={r.bucket} '
          f'category={r.category} stage={r.stage} type_name={r.type_name} art_code={r.art_code} title={r.title}', flush=True)
bid_qual = prior[prior.code == CODE].sort_values('signal_date')
inc_plan = trig[trig.code == CODE].sort_values('signal_date')
print(f'CHAIN bid_qualifying_dates={[str(x) for x in bid_qual.signal_date]} inc_plan_dates={[str(x) for x in inc_plan.signal_date]}', flush=True)
for _, r in inc_plan.iterrows():
    dd = dt.date.fromisoformat(r.signal_date)
    gaps = [(str(d0), (dd - d0).days) for d0 in sorted(pmap.get(CODE, []))]
    print(f'CHAIN inc_plan={r.signal_date} gaps_to_prior_bids={gaps} in_31_365={[g for g in gaps if 31 <= g[1] <= 365]} '
          f'dedup_kept={(CODE, r.signal_date) in keep632}', flush=True)
trig_row = sub[(sub.signal_date == ENTRY) & (sub.category == 'increase') & (sub.stage == 'plan')]
assert len(trig_row) == 1
r = trig_row.iloc[0]
print(f'TRIGGER signal_date={r.signal_date} announce_date={r.announce_date} disclose_ts={r.disclose_ts} bucket={r.bucket} '
      f'time_quality={r.time_quality} category={r.category} stage={r.stage} title={r.title} art_code={r.art_code}', flush=True)
# nearest qualifying bid before trigger
dd = dt.date.fromisoformat(ENTRY)
cands = [(d0, (dd - d0).days) for d0 in sorted(pmap.get(CODE, [])) if d0 < dd]
print(f'CHAIN nearest_prior_bid={cands[-1][0]} gap_days={cands[-1][1]} all_prior_bids={[(str(a), b) for a, b in cands]}', flush=True)
# any other ann for code within +-30 calendar days of entry / during hold
near = sub[(sub.signal_date >= '2024-01-07') & (sub.signal_date <= '2024-03-07')]
print(f'ANN_NEAR_ENTRY window=2024-01-07..2024-03-07 rows={len(near)} dates={[str(x) for x in near.signal_date]}', flush=True)
hold_ann = sub[(sub.signal_date > ENTRY) & (sub.signal_date <= days[ex])]
print(f'ANN_DURING_HOLD rows={len(hold_ann)}', flush=True)

# 2) lowcold + joint gates + ST/name
print(f'LOWCOLD pos60_tminus1={POS60[en-1,i]:.4f} thr=0.40 pass={bool(POS60[en-1,i] <= 0.40)} '
      f'cf_ret_tminus21_to_tminus1={Cf[en-1,i]/Cf[en-21,i]-1:.4f} pass={bool(Cf[en-1,i]/Cf[en-21,i]-1 <= 0)} '
      f'pos60_window={days[en-60]}..{days[en-1]} cf_tminus21={Cf[en-21,i]:.4f} cf_tminus1={Cf[en-1,i]:.4f}', flush=True)
print(f'JOINT_GATE mcap_yi={MCAP[en,i]/1e8:.4f} thr_q20_yi={thr_q20(en)/1e8:.4f} ratio={MCAP[en,i]/thr_q20(en):.4f} pass_mcap={keep_mcap(ev)} '
      f'amt20_wan={100*amt20[en-1,i]/1e4:.1f} thr_wan=5000 pass_amt={keep_amt(ev)} entry_amt_yi={100*AMT[en,i]/1e8:.4f}', flush=True)
meta = pd.read_csv(DATA / 'meta.csv', dtype=str)
mrow = meta[meta.code == 'sz.' + CODE]
print(f'META cols={list(meta.columns)} row={mrow.to_dict("records")}', flush=True)
print(f'FIN_BS cols={fin_cols}', flush=True)
trans = [(days[t], bool(isST[t, i])) for t in range(1, T) if bool(isST[t, i]) != bool(isST[t - 1, i])]
print(f'ST pit_isST_entry={bool(isST[en,i])} pit_isST_exit={bool(isST[ex,i])} transitions={trans} '
      f'isST_share_2023={isST[day_idx["2023-01-03"]:day_idx["2023-12-29"]+1,i].mean():.4f} '
      f'isST_share_2024={isST[day_idx["2024-01-02"]:day_idx["2024-12-31"]+1,i].mean():.4f}', flush=True)
print(f'ENTRY_CHECK prev_close={Cf[en-1,i]:.4f} open={O[en,i]:.4f} gap={O[en,i]/Cf[en-1,i]-1:.4f} '
      f'sealed_thr={1.095*Cf[en-1,i]:.4f} sealed={bool(O[en,i] >= 1.095*Cf[en-1,i])} prev_close_ge3={bool(Cf[en-1,i] >= 3)}', flush=True)

# 3) price/volume window
vpre20 = np.nanmean(V[en - 20:en, i]); apre20 = np.mean(100 * AMT[en - 20:en, i])
for t in range(en - 10, ex + 11):
    tag = 'ENTRY' if t == en else ('EXIT' if t == ex else '')
    print(f'PV {days[t]} rel={t-en:+d} O={O[t,i]:.4f} H={H[t,i]:.4f} L={L[t,i]:.4f} C={C[t,i]:.4f} '
          f'ret={R[t,i]:+.4f} V={V[t,i]:.0f} amt_yi={100*AMT[t,i]/1e8:.4f} vol_vs_pre20={V[t,i]/vpre20:.2f} {tag}', flush=True)
for lab, a, b in [('pre20', en - 20, en - 1), ('pre10', en - 10, en - 1), ('pre5', en - 5, en - 1),
                  ('entry_day', en, en), ('hold_en_to_ex', en, ex), ('post5', ex + 1, ex + 5),
                  ('post10', ex + 1, ex + 10), ('post20', ex + 1, ex + 20)]:
    if lab == 'hold_en_to_ex':
        rr = C[ex, i] / O[en, i] - 1
    elif lab == 'entry_day':
        rr = C[en, i] / Cf[en - 1, i] - 1
    else:
        rr = Cf[b, i] / Cf[a - 1, i] - 1
    print(f'RET {lab} {days[a]}..{days[b]} ret={rr:+.4f} mean_amt_yi={np.mean(100*AMT[a:b+1,i])/1e8:.4f} '
          f'mean_vol_vs_pre20={np.nanmean(V[a:b+1,i])/vpre20:.2f} limitup_days_ret_ge_095={int((R[a:b+1,i] >= 0.095).sum())} '
          f'down_days={int((R[a:b+1,i] < 0).sum())}/{b-a+1}', flush=True)
print(f'VOL pre20_mean_V={vpre20:.0f} pre20_mean_amt_yi={apre20/1e8:.4f} entry_vol_ratio={V[en,i]/vpre20:.2f} '
      f'hold_mean_vol_ratio={np.nanmean(V[en:ex+1,i])/vpre20:.2f}', flush=True)
# bid-date window reaction (nearest prior bid signal day)
bd = day_idx[str(cands[-1][0])]
for lab, a, b in [('bid_day', bd, bd), ('bid_plus5', bd, bd + 4), ('bid_to_pre_entry', bd, en - 1)]:
    rr = Cf[b, i] / Cf[a - 1, i] - 1
    print(f'BIDRET {lab} {days[a]}..{days[b]} ret={rr:+.4f} mean_amt_yi={np.mean(100*AMT[a:b+1,i])/1e8:.4f}', flush=True)

# 4) market context: same-window cross-section (broad buyable pool) + equal-weight main board
pool = main & np.isfinite(O[en]) & (O[en] > 0) & (O[en] <= 100) & ~isST[en] & (Cf[en - 1] >= 3) & \
       (O[en] < 1.095 * Cf[en - 1]) & np.isfinite(C[ex])
rw = C[ex][pool] / O[en][pool] - 1
print(f'MKT_XSEC pool_n={int(pool.sum())} window={ENTRY}..{days[ex]} ret_med={np.median(rw):+.4f} ret_mean={np.mean(rw):+.4f} '
      f'p10={np.percentile(rw,10):+.4f} p90={np.percentile(rw,90):+.4f} p99={np.percentile(rw,99):+.4f} max={np.max(rw):+.4f} '
      f'stock_r={ev["r"]:+.4f} stock_pctile={(rw < ev["r"]).mean()*100:.2f} share_ge_stock={(rw >= ev["r"]).mean():.4f}', flush=True)
for lab, a, b in [('pre20', en - 20, en - 1), ('pre5', en - 5, en - 1), ('hold', en, ex), ('post10', ex + 1, ex + 10)]:
    # equal-weight main-board daily return compounded (traded, finite), median stock cum ret
    daily = []
    for t in range(a, b + 1):
        m = main & traded[t] & np.isfinite(R[t])
        daily.append(float(np.mean(R[t][m])))
    cum_ew = float(np.prod([1 + x for x in daily]) - 1)
    cum_stock = (C[ex, i] / O[en, i] - 1) if lab == 'hold' else float(Cf[b, i] / Cf[a - 1, i] - 1)
    med_cum = float(np.nanmedian(Cf[b][main] / Cf[a - 1][main] - 1)) if lab != 'hold' else float(np.median(rw))
    print(f'MKT_EW {lab} {days[a]}..{days[b]} ew_cum={cum_ew:+.4f} median_stock_cum={med_cum:+.4f} stock={cum_stock:+.4f} excess_vs_ew={cum_stock-cum_ew:+.4f}', flush=True)
# entry-day cross-section: was entry day itself a broad rebound day?
m_en = main & traded[en]
print(f'MKT_ENTRY_DAY {ENTRY} ew_ret={np.mean(R[en][m_en]):+.4f} median_ret={np.median(R[en][m_en]):+.4f} '
      f'up_share={(R[en][m_en] > 0).mean():.4f} stock_ret={R[en,i]:+.4f} stock_pctile={(R[en][m_en] < R[en,i]).mean()*100:.2f}', flush=True)
for t in range(en, ex + 1):
    m = main & traded[t]
    print(f'MKT_DAY {days[t]} ew_ret={np.mean(R[t][m]):+.4f} median_ret={np.median(R[t][m]):+.4f} up_share={(R[t][m]>0).mean():.4f} stock_ret={R[t,i]:+.4f}', flush=True)

# 5) contribution in median schedule
for cost in (0.0025, 0.005, 0.01):
    cap, facs, fracs = seq_term(tr_ms, cost)
    j = [k for k, x in enumerate(tr_ms) if x['sym'] == 'sz' + CODE and x['date'] == ENTRY][0]
    tot = sum(math.log(f) for f in facs)
    order = np.argsort([-math.log(f) for f in facs])
    print(f'CONTRIB cost={cost:.4f} term={cap:.4f} fac={facs[j]:.4f} frac={fracs[j]:.4f} logfac={math.log(facs[j]):.4f} '
          f'logshare={math.log(facs[j])/tot:.4f} rank={int(np.where(order == j)[0][0]) + 1} '
          f'term_del_top1={seq_term([x for k, x in enumerate(tr_ms) if k != order[0]], cost)[0]:.4f} '
          f'term_del_top3={seq_term([x for k, x in enumerate(tr_ms) if k not in set(order[:3].tolist())], cost)[0]:.4f}', flush=True)
# segments / yearly / weekly t / dd of joint (median seed, cost 0.5/1.0) for P2 rows
def daily_dd(taken, cost):
    eq = np.ones(e - s + 1); cap = 1.0; ti = 0
    taken = sorted(taken, key=lambda x: x['en'])
    # facs with running-cap frac
    _, facs, fracs = seq_term(taken, cost)
    for k, x in enumerate(taken):
        x = dict(x); x['fac'] = facs[k]; x['frac'] = fracs[k]; taken[k] = x
    for t in range(s, e + 1):
        while ti < len(taken) and taken[ti]['ex'] < t:
            cap *= taken[ti]['fac']; ti += 1
        cur = cap
        if ti < len(taken) and taken[ti]['en'] <= t <= taken[ti]['ex']:
            tr = taken[ti]
            cur = cap * tr['fac'] if t == tr['ex'] else cap * (1 + tr['f'] * tr['frac'] * (Cf[t, tr['i']] / O[tr['en'], tr['i']] - 1))
        eq[t - s] = cur
    return float(np.min(eq / np.maximum.accumulate(eq) - 1))
for cost in (0.0025, 0.005, 0.01):
    _, facs, _ = seq_term(tr_ms, cost)
    wk = {}
    for x, f in zip(tr_ms, facs):
        y, w, _ = dt.date.fromisoformat(x['date']).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(f)
    xv = np.array(list(wk.values()))
    wt = float(xv.mean() / (xv.std(ddof=1) / math.sqrt(len(xv))))
    seg = lambda m: float(np.prod([f for x, f in zip(tr_ms, facs) if m(x['yr'])]))
    ys = ' '.join(f'{y}:{seg(lambda yy, y=y: yy == y):.4f}' for y in range(2021, 2027))
    print(f'JOINT_MEDSEED cost={cost:.4f} dd={daily_dd(tr_ms, cost):.4f} seg21-23={seg(lambda y: y <= 2023):.4f} '
          f'seg24-26={seg(lambda y: y >= 2024):.4f} weeks={len(xv)} weekly_t={wt:+.2f} yearly {ys}', flush=True)
print('INDUSTRY local_meta_has_industry=0 fin_bs_has_industry=0 verdict=unverified', flush=True)
print('NOTE ann classified data has title/category/stage/disclose_ts only; bid amount, increase amount/ratio/actor detail, '
      'industry, and causal attribution are NOT in local data = unverified; no content invented', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
