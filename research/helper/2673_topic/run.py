#!/usr/bin/env python3
"""2673 冷门选池ST漏检追溯 (paper only, trials=1, 零调参).
问题: 2665对账名单3只 sh603378/sz002743/sz002816 在2026-12-08 PIT isST=1仍入选
(signal 2026-12-10与12-11, helper947对账csv), 判时点差还是过滤缺失.
追溯链: 947 pool=mask[D-1]&traded[D]&~luS[D]&elig[D]; elig含(~ISST), mask是elig子集;
ISST来自helper942 bs_aligned_v3_ext.npz, 其12-09..11延段由data-3y面板(Sina补段,
isST空白)延后, 942代码 IS2=vstack([ISST, zeros((3,N),bool)]) 即缺失填False占位.
本脚本: (1)3只isST历史(首现/连续段/12-08值)排除时点差; (2)逐日mask/elig/pool复现947;
(3)反事实: isST缺失fail-closed(未知=排除)或沿用12-08最后已知值, 池还剩几只;
(4)全市场延段误纳规模(elig跳升中12-08 isST=1占多少). 只读本地文件, 不下单.
"""
import csv, gzip, json, os
import numpy as np
HOME = os.path.expanduser("~"); OUT = os.path.dirname(os.path.abspath(__file__))
SYMS3 = ["sh603378", "sz002743", "sz002816"]
PANEL = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
RECON = f"{HOME}/workspace/helper947/paper_log_recon_20261201_1211.csv"
CACHE = f"{HOME}/workspace/helper942/cache_full5_v3_ext.npz"
BS = f"{HOME}/workspace/helper942/bs_aligned_v3_ext.npz"
SRC942 = f"{HOME}/workspace/helper942/run.py"
SRC947 = f"{HOME}/workspace/helper947/run.py"

# --- 1) 面板isST: 3只逐日(2026-11起) + 全市场覆盖率逐日(12月) ---
hist = {s: [] for s in SYMS3}; cover = {}
with gzip.open(PANEL, 'rt') as f:
    for r in csv.DictReader(f):
        if r['date'] >= '2026-12-01':
            c = cover.setdefault(r['date'], [0, 0]); c[0] += 1
            if r['isST'] in ('0', '1'): c[1] += 1
        if r['symbol'] in SYMS3 and r['date'] >= '2025-01-01':
            hist[r['symbol']].append((r['date'], r['isST'], r['close']))
st_hist = {}
for s, rows in hist.items():
    known = [(d, v) for d, v, _ in rows if v in ('0', '1')]
    first1 = next((d for d, v in known if v == '1'), None)
    # 截至最后已知日(2026-12-08)的连续isST=1段长(交易日)
    run = 0
    for d, v in reversed(known):
        if v == '1': run += 1
        else: break
    st_hist[s] = dict(first_isST1_since_2025=first1, last_known=known[-1],
                      consec_isST1_trading_days_to_last_known=run,
                      dec_rows=[(d, v) for d, v, _ in rows if d >= '2026-12-01'])
coverage = {d: dict(rows=v[0], isST_nonnull=v[1]) for d, v in sorted(cover.items())}

# --- 2) 947引擎复现(公式逐字同947: elig/mask/pool) + 反事实isST ---
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
ISST = np.load(BS)['isST'].astype(bool)
di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
def build(isst):
    elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~isst) & (bad60 == 0) \
           & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
        return P_
    mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
    return elig, mask
elig, mask = build(ISST)                       # 现状: 延段isST=False占位
t08 = di['2026-12-08']
ISST_CF = ISST.copy()                          # 反事实A: 沿用12-08最后已知isST
for ds in ('2026-12-09','2026-12-10','2026-12-11'): ISST_CF[di[ds]] = ISST[t08]
elig_cf, mask_cf = build(ISST_CF)
ISST_FC = ISST.copy()                          # 反事实B: fail-closed 未知=ST排除(全市场)
for ds in ('2026-12-09','2026-12-10','2026-12-11'): ISST_FC[di[ds]] = True
elig_fc, mask_fc = build(ISST_FC)

def pool(el, mk, ds):
    t = di[ds]
    idx = np.where(mk[t-1] & traded[t] & ~luS[t] & el[t])[0]
    return sorted(syms[i] for i in idx)
dec = [x for x in days if '2026-12-08' <= x <= '2026-12-11']
funnel = {}
for ds in dec:
    t = di[ds]
    funnel[ds] = dict(
        isST_src='panel' if ds <= '2026-12-08' else 'placeholder_False(942 zeros)',
        isST_true_n=int(ISST[t].sum()), elig_n=int(elig[t].sum()),
        elig_n_carryfwd=int(elig_cf[t].sum()), elig_n_failclosed=int(elig_fc[t].sum()),
        mask_prev_syms=sorted(syms[i] for i in np.where(mask[t-1])[0]) if ds > '2026-12-08' else None,
        pool=pool(elig, mask, ds), pool_carryfwd=pool(elig_cf, mask_cf, ds),
        pool_failclosed=pool(elig_fc, mask_fc, ds))
# 延段误纳规模: 12-09..11 elig中12-08 isST=1的只数(占位放行)
leak = {ds: int((elig[di[ds]] & ISST[t08]).sum()) for ds in ('2026-12-09','2026-12-10','2026-12-11')}
per_sym = {}
for s in SYMS3:
    i = si[s]
    per_sym[s] = {ds: dict(isST_engine=bool(ISST[di[ds], i]),
                           elig=bool(elig[di[ds], i]), mask=bool(mask[di[ds], i]),
                           elig_carryfwd=bool(elig_cf[di[ds], i]),
                           mask_carryfwd=bool(mask_cf[di[ds], i]))
                  for ds in dec}
# --- 3) 源码证据行(过滤代码存在性) ---
def grep(path, needle):
    return [ln.strip() for ln in open(path) if needle in ln][:3]
code_evidence = dict(
    helper942_placeholder=grep(SRC942, 'zeros((k,N),bool)'),
    helper947_elig_filter=grep(SRC947, '(~ISST)'),
    helper947_pool=grep(SRC947, 'mask[t-1] & traded[t]'))
# --- 4) 对账名单核对: 3只信号日 ---
sig_rows = [r for r in csv.DictReader(open(RECON))
            if r['row_type'] == 'SIGNAL' and r['sym'] in SYMS3]
signals = [(r['signal_date'], r['sym'], r['data_through']) for r in sig_rows]

res = dict(topic=2673, syms3=SYMS3, signals_947=signals,
           panel_isST_coverage_dec=coverage, st_history=st_hist,
           funnel=funnel, elig_leak_st1208_in_ext=leak, per_sym=per_sym,
           code_evidence=code_evidence, trials=1, formal_passing_candidates=0,
           verdict=('过滤代码在(~ISST in elig, mask⊂elig, pool再加elig[D]), 非时点差: '
                    '3只isST=1连续段见st_history且12-08仍=1; 漏检=数据源版本问题: '
                    '12-09..11 Sina补段isST空白, 942延段填False占位使过滤在延段失效, '
                    'mask[12-09/12-10]与elig[12-10/12-11]全在占位日; 反事实沿用12-08或'
                    'fail-closed后池见funnel.pool_carryfwd/pool_failclosed'))
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
json.dump(res, open(f'{OUT}/results.json', 'w'), ensure_ascii=False, indent=1, default=str)
