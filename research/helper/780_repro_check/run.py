#!/usr/bin/env python3
"""780 重复性检查: (A) 766-775 report 数字 vs 各自 output.txt 原样字符串抽查
(全量唯一小数 token, 每份至少列前8个); 分类 verbatim/pct换算/四舍五入/未匹配.
(B) 独立重算两锚点: W4 0.5%成本终值中位 3.7996 (761模板冻结定义) 与
冷门62入场门 0.5% 2.5349 (769引擎口径), 面板 ~/workspace/18w-work/.
只读核对, 不改原报告. 纸面研究, 不下单."""
import os, re, glob, warnings
warnings.filterwarnings('ignore')
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('HELPER_OUT_DIR') or (
    os.path.dirname(HERE) if glob.glob(os.path.join(os.path.dirname(HERE), '766_*'))
    else os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-20261212-1527/out'))
TOK = re.compile(r'(?<![\d.])[+-]?\d+\.\d+%?')
CONST = {'9.5%', '0.96', '0.97', '0.005', '0.25%', '0.35', '4.8', '4.4', '0.776'}

print(f'OUT780 dir={OUT}')
tot = dict(uniq=0, verb=0, pct=0, rnd=0, const=0, miss=0)
for n in range(766, 776):
    ds = glob.glob(os.path.join(OUT, f'{n}_*'))
    assert len(ds) == 1, (n, ds)
    d = ds[0]
    rep = open(os.path.join(d, 'report.md')).read()
    out = open(os.path.join(d, 'output.txt')).read()
    outnums = [float(x) for x in re.findall(r'(?<![\d.])[+-]?\d+\.\d+', out)]
    uniq = list(dict.fromkeys(TOK.findall(rep)))
    cats = dict(verb=[], pct=[], rnd=[], const=[], miss=[])
    for t in uniq:
        core = t.rstrip('%'); v = float(core); dp = len(core.split('.')[1])
        if core in out or t in out or core.lstrip('+') in out:
            cats['verb'].append(t)
        elif t.endswith('%') and (f"{v/100:.{dp+2}f}" in out or f"{abs(v)/100:.{dp+2}f}" in out):
            cats['pct'].append(t)
        elif any(abs(round(x, dp + 2 if t.endswith('%') else dp)
                     - (v / 100 if t.endswith('%') else v)) < 1e-12 for x in outnums):
            cats['rnd'].append(t)
        elif t in CONST:
            cats['const'].append(t)
        else:
            cats['miss'].append(t)
    print(f"CHECK780 {os.path.basename(d)} uniq={len(uniq)} verb={len(cats['verb'])} "
          f"pct={len(cats['pct'])} round={len(cats['rnd'])} const={len(cats['const'])} miss={len(cats['miss'])}")
    print(f"  sample8={uniq[:8]}")
    for t in cats['miss']:
        line = next((ln.strip()[:110] for ln in rep.splitlines() if t in ln), '')
        print(f"  MISS780 {n} {t} :: {line}")
    tot['uniq'] += len(uniq)
    for k in ('verb', 'pct', 'rnd', 'const', 'miss'):
        tot[k] += len(cats[k])
print(f"TOTAL780 uniq={tot['uniq']} verb={tot['verb']} pct={tot['pct']} round={tot['rnd']} "
      f"const={tot['const']} miss={tot['miss']} matched={tot['verb']+tot['pct']+tot['rnd']}")

# ---- (B) anchors, panel shared ----
W = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in 'OCHLV']
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
bs = np.load(f'{W}/bs_aligned_v2.npz', allow_pickle=True); ISST = bs['isST'].astype(bool)
assert list(bs['days']) == days and list(bs['syms']) == syms
main = np.array([s[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
print(f'PANEL780 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']

# W4 anchor (761 exact): LU t-1, no LU t-2, PIT non-ST t-1, Cf>=3, rp60<=0.5,
# open in [0.96,0.97]xprev close buy, sell next-day close (defer susp/limit-down),
# single stock 10k 100-lot two-pass, 30 seeds, cost 0.5% factor=1+f*(r-cost)
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
from numpy.lib.stride_tricks import sliding_window_view as sw
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2)
L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
rp60 = (Cf - L60) / (H60 - L60)

def exit_day(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

sig = {}
for t in range(S + 1, E):
    cand = np.where(LU[t - 1] & ~LU[t - 2] & main & valid[t - 1] & ~ISST[t - 1]
                    & (Cf[t - 1] >= 3) & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5))[0]
    if len(cand):
        op = O[t, cand] / Cf[t - 1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep):
            sig[t] = [int(i) for i in keep]
terms = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl = []; free = S
    for en in sorted(sig):
        if en < free:
            continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx:
            continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en:
            continue
        tl.append((en, x, i)); free = x + 1
    eq, free2 = 1.0, S
    for en, x, i in tl:
        if en < free2:
            continue
        sh = int(10000 // (O[en, i] * 100)) * 100
        if sh <= 0:
            continue
        f = sh * O[en, i] / 10000
        eq *= 1 + f * (C[x, i] / O[en, i] - 1 - 0.005); free2 = x + 1
    terms.append(eq)
terms = np.array(terms)
print(f"ANCHOR780_W4 signals={sum(len(v) for v in sig.values())} signal_days={len(sig)} "
      f"cost=0.500% med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
      f"p90={np.percentile(terms,90):.4f} recorded=3.7996 match={f'{np.median(terms):.4f}'=='3.7996'}")

# Cold anchor (769 exact): elig/mask/gate-entry/8 slots/hold10/30 seeds/cost 0.5%
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); amt20 = rsum(np.where(traded, Cf * np.nan_to_num(V), 0.), 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret)
ma = np.full(T, np.nan); ma[19:] = np.convolve(lvl, np.ones(20) / 20, mode='valid')
above = lvl > ma
cands = [None] * T
for t in range(S, E):
    if not above[t]:
        continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx):
        cands[t] = idx
fin = np.zeros(30)
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full(8, 1 / 8)
    hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8; eq = 1.0
    for t in range(S, E + 1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                cap[j] *= (P[t, i] / P[ent[j], i] - 0.005); hold[j] = -1
        if t < E and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10
        v = cap.copy()
        for j in range(8):
            if hold[j] >= 0:
                v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
        eq = v.sum()
    fin[k] = eq
print(f"ANCHOR780_COLD cost=0.500% med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
      f"p90={np.percentile(fin,90):.4f} recorded=2.5349 match={f'{np.median(fin):.4f}'=='2.5349'}")
print('NOTE780 761-765 local: only 761 report+run and 764 run present; 762/763/765 outputs not local, '
      'their anchor numbers unverified here beyond W4/cold anchors above')
print('DONE780')
