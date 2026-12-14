#!/usr/bin/env python3
"""2683 新面板信号延伸漏斗: 2679面板(1504日,至2026-12-14)上冷门/W4信号定义
只跑2026-12-09..12-14漏斗计数. 只观察名单, 不看收益, 不调参, trials=1.

定义来源(逐字沿用, 不改):
 冷门=947引擎(921/913/942口径): elig=main&traded&(nhist>=120)&(Cf>=3)&(~isST)
   &(bad60==0)&finite(r20)&finite(off60)&(amt20>0); amt20=20日均(Cf*V)代理量
   (非amount字段); mask=elig&(pct(r20)>0.6)&(pct(off60)<=0.2)&(pct(amt20)<=0.2)
   pct为当日elig内分位; pool(D)=mask[D-1]&traded[D]&~luS[D]&elig[D];
   门above[D]=主板等权lvl>MA20(同日收盘). luS=traded&(R>=0.095)&(Cf>=Hf*0.999).
 W4=2674冻结参照格: 信号日t=en-1, LU[t]&~LU[t-1]&main&valid[t]&~isST[t]
   &Cf[t]>=3&rp60[t]<=0.5, 入场en开盘比O[en]/Cf[t] in [0.96,0.97];
   LU=valid&(R>=0.095), valid=finite(C)&~bad, bad=|R|>0.25,
   rp60=(Cf-L60)/(H60-L60), H60/L60为[t-59,t]高低. 另报B首板无rp60(2674格)对照.
isST缺口(2679/2673): bs_aligned_v2止2026-12-08(该日ST=140只), 追加段
 2026-12-09/10/11/14 isST全空. 未知!=非ST: 禁止填False(2673漏检教训).
 故每级三口径并报: (a)noST=不加isST过滤的上界观察数; (b)exclKnownST=
 剔除2026-12-08已知ST后的观察数(期间戴帽/摘帽未核实, 非正式);
 (c)formal=fail-closed正式数: isST未知日elig/信号一律0/不生成(2673修复判据),
 仅信号日t=2026-12-08的W4入场日en=12-09可正式计数.
窗口: D/en in {2026-12-09,10,11,14}共4个交易日(12-12/13周末); 附带报
 信号日t=12-14的W4/B带前数与mask[12-14]数(入场/pool日在面板外, 只计数).
不算收益/终值/t值/回撤, 不选股下单. formal_pass=0. 纸面only.
"""
import os, json, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.expanduser('~/workspace')
PANEL = f'{WS}/helper2679/cache_full5_v2_plus_20261209_20261214.npz'
BS = f'{WS}/18w-work/bs_aligned_v2.npz'
EXP = {PANEL: 'e29aadac99114d500b11385a6a8c7a3a2b30b4ea835f37dd2cc7d6a2f2612195',
       BS: '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'}
WIN = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']
FIN_EXP = {'2026-12-09': 3192, '2026-12-10': 3192, '2026-12-11': 3191, '2026-12-14': 3191}
LINES = []
def log(s=''):
    LINES.append(s); print(s, flush=True)
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); log(f'CHECK {name}={"OK" if cond else "FAIL"}')
    assert cond, f'check fail {name} STOP'

for f, exp in EXP.items():
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    log(f'INPUT {f} sha256={h} bytes={os.path.getsize(f)}')
    assert h == exp, f'SHA mismatch {f} STOP'

d = np.load(PANEL); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
b = np.load(BS)
assert [str(x)[:10] for x in b['days']] == days[:1500]
assert [str(s) for s in b['syms']] == syms
ISST_KNOWN = b['isST'].astype(bool)          # 1500 x N, 止2026-12-08
st_last = ISST_KNOWN[-1]                     # 2026-12-08已知ST
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
log(f'PANEL2683 shape=({T},{N}) {days[0]}..{days[-1]} main={int(main.sum())} '
    f'bs_days={str(b["days"][0])[:10]}..{str(b["days"][-1])[:10]} isST_lastday={days[1499]} '
    f'isST_true_last={int(st_last.sum())} window={WIN}')
chk('panel_1504x3446', (T, N) == (1504, 3446) and days[-1] == '2026-12-14')
chk('isST_last_140', int(st_last.sum()) == 140)
for ds in WIN:
    fin = int(np.isfinite(C[di[ds]]).sum())
    log(f'FINITE2683 {ds} finiteC={fin} nanC={N-fin} isST=missing_all')
    chk(f'finite_{ds}', fin == FIN_EXP[ds])

# ---- features (947/2674 verbatim formulas) ----
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
# gate above (947): equal-weight main lvl vs MA20
Rc = np.where(bad, 0., R)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); ma20[19:] = np.convolve(lvl, np.ones(20)/20, 'valid')
above = lvl > ma20

def elig_row(t, mode):
    """mode: formal(real isST, t<1500 only) / noST / exclKnownST"""
    e = main & traded[t] & (nhist[t] >= 120) & (Cf[t] >= 3) & (bad60[t] == 0) \
        & np.isfinite(r20[t]) & np.isfinite(off60[t]) & (amt20[t] > 0)
    if mode == 'formal':
        assert t < 1500; e &= ~ISST_KNOWN[t]
    elif mode == 'exclKnownST':
        e &= ~st_last
    return e

def mask_row(t, mode):
    e = elig_row(t, mode); idx = np.where(e)[0]
    if len(idx) < 300: return np.zeros(N, bool)
    def pct(x):
        o = np.argsort(np.argsort(x[idx])); p = np.full(N, np.nan); p[idx] = (o+0.5)/len(idx); return p
    return e & (pct(r20[t]) > 0.6) & (pct(off60[t]) <= 0.2) & (pct(amt20[t]) <= 0.2)

def rp60_row(t):
    h60 = np.nanmax(H[t-59:t+1], axis=0); l60 = np.nanmin(L[t-59:t+1], axis=0)
    with np.errstate(invalid='ignore', divide='ignore'):
        return (Cf[t]-l60)/(h60-l60)

def symlist(m):
    return sorted(syms[i] for i in np.where(m)[0])

res = {'task': '2683 new-panel cold/W4 funnel 2026-12-09..12-14', 'formal_pass': 0,
       'panel': {'shape': [T, N], 'days': [days[0], days[-1]], 'window': WIN,
                 'isST_known_through': days[1499], 'isST_true_last': int(st_last.sum())},
       'cold': {}, 'w4': {}}

log('NOTE2683 isST缺口: 2026-12-09/10/11/14全空; noST=上界观察 exclKnownST=剔12-08已知ST观察(戴帽/摘帽未核实) '
    'formal=fail-closed(isST未知日=0不生成, 2673判据); 只漏斗不看收益不调参')
# ---- cold funnel ----
for ds in WIN:
    t = di[ds]; p = t-1
    # mask[p]: formal iff p is 2026-12-08 (real isST); else variants
    if p < 1500:
        m_formal = mask_row(p, 'formal'); m_noST = mask_row(p, 'noST'); m_excl = m_formal
    else:
        m_formal = np.zeros(N, bool); m_noST = mask_row(p, 'noST'); m_excl = mask_row(p, 'exclKnownST')
    e_noST = elig_row(t, 'noST'); e_excl = elig_row(t, 'exclKnownST')
    pool_noST = m_noST & traded[t] & ~luS[t] & e_noST
    pool_excl = m_excl & traded[t] & ~luS[t] & e_excl
    pool_formal = np.zeros(N, bool)  # elig[D] isST未知 -> fail-closed
    g, gp = bool(above[t]), bool(above[p])
    knownST_in_pool_noST = symlist(pool_noST & st_last)
    log(f'COLD2683 D={ds} mask_day={days[p]} gate_above_D={g} gate_above_prev={gp} '
        f'traded={int(traded[t].sum())} elig_noST={int(e_noST.sum())} elig_exclKnownST={int(e_excl.sum())} '
        f'elig_formal=0_failclosed mask_prev_noST={int(m_noST.sum())} mask_prev_exclKnownST={int(m_excl.sum())} '
        f'mask_prev_formal={int(m_formal.sum()) if p < 1500 else "NA_isST_missing"} '
        f'pool_noST={int(pool_noST.sum())} pool_exclKnownST={int(pool_excl.sum())} pool_formal=0_failclosed '
        f'pool_gated_noST={int(pool_noST.sum()) if g else 0} pool_gated_exclKnownST={int(pool_excl.sum()) if g else 0} '
        f'knownST_in_pool_noST={knownST_in_pool_noST}')
    log(f'COLDLIST2683 D={ds} mask_prev_exclKnownST_syms={symlist(m_excl)} '
        f'pool_exclKnownST_syms={symlist(pool_excl)} pool_noST_syms={symlist(pool_noST)}')
    chk(f'cold_mono_{ds}', pool_excl.sum() <= pool_noST.sum() and e_excl.sum() <= e_noST.sum()
        and m_excl.sum() <= m_noST.sum() + (int(m_formal.sum()) if p < 1500 else 0))
    res['cold'][ds] = dict(mask_day=days[p], gate_above_D=g, gate_above_prev=gp,
        traded=int(traded[t].sum()), elig_noST=int(e_noST.sum()), elig_exclKnownST=int(e_excl.sum()),
        elig_formal=0, mask_prev_noST=int(m_noST.sum()), mask_prev_exclKnownST=int(m_excl.sum()),
        mask_prev_formal=(int(m_formal.sum()) if p < 1500 else None),
        pool_noST=int(pool_noST.sum()), pool_exclKnownST=int(pool_excl.sum()), pool_formal=0,
        pool_gated_exclKnownST=int(pool_excl.sum()) if g else 0,
        mask_prev_exclKnownST_syms=symlist(m_excl), pool_exclKnownST_syms=symlist(pool_excl),
        pool_noST_syms=symlist(pool_noST), knownST_in_pool_noST=knownST_in_pool_noST)
# mask[12-14] provisional for next day (pool day outside panel)
t = di['2026-12-14']
m_noST = mask_row(t, 'noST'); m_excl = mask_row(t, 'exclKnownST')
log(f'COLDNEXT2683 mask_day=2026-12-14 mask_noST={int(m_noST.sum())} mask_exclKnownST={int(m_excl.sum())} '
    f'mask_exclKnownST_syms={symlist(m_excl)} gate_above={bool(above[t])} pool_day_outside_panel=未核实')
res['cold']['mask_2026-12-14_next'] = dict(mask_noST=int(m_noST.sum()),
    mask_exclKnownST=int(m_excl.sum()), mask_exclKnownST_syms=symlist(m_excl), gate_above=bool(above[t]))

# ---- W4 / B funnel ----
for ds in WIN:
    en = di[ds]; t = en-1; rp = rp60_row(t)
    op = O[en]/Cf[t]
    inband = np.isfinite(op) & (op >= 0.96) & (op <= 0.97)
    s1 = LU[t] & main
    out = {}
    for mode in ('noST', 'exclKnownST', 'formal'):
        if mode == 'formal' and t >= 1500:
            out[mode] = None; continue
        s2 = s1 & valid[t]
        if mode == 'exclKnownST': s2 &= ~st_last
        if mode == 'formal': s2 &= ~ISST_KNOWN[t]
        s3 = s2 & ~LU[t-1]
        s4 = s3 & (Cf[t] >= 3)                       # B preband
        s4w = s4 & np.isfinite(rp) & (rp <= 0.5)     # W4 preband
        s5, s5w = s4 & inband, s4w & inband
        out[mode] = dict(S1=int(s1.sum()), S2=int(s2.sum()), S3=int(s3.sum()),
                         S4_B=int(s4.sum()), S4w_W4=int(s4w.sum()),
                         S5_B=int(s5.sum()), S5w_W4=int(s5w.sum()),
                         S5w_syms=symlist(s5w), S5_B_syms=symlist(s5))
        chk(f'w4_mono_{ds}_{mode}', s1.sum() >= s2.sum() >= s3.sum() >= s4.sum() >= s4w.sum() >= s5w.sum()
            and s4.sum() >= s5.sum() >= s5w.sum())
    f = out['formal']
    log(f'W42683 en={ds} signal_t={days[t]} S1_lu={out["noST"]["S1"]} '
        f'noST S2={out["noST"]["S2"]} S3={out["noST"]["S3"]} S4_B={out["noST"]["S4_B"]} '
        f'S4w_W4={out["noST"]["S4w_W4"]} S5_B={out["noST"]["S5_B"]} S5w_W4={out["noST"]["S5w_W4"]} | '
        f'exclKnownST S2={out["exclKnownST"]["S2"]} S3={out["exclKnownST"]["S3"]} '
        f'S4_B={out["exclKnownST"]["S4_B"]} S4w_W4={out["exclKnownST"]["S4w_W4"]} '
        f'S5_B={out["exclKnownST"]["S5_B"]} S5w_W4={out["exclKnownST"]["S5w_W4"]} | '
        + (f'formal S2={f["S2"]} S3={f["S3"]} S4_B={f["S4_B"]} S4w_W4={f["S4w_W4"]} '
           f'S5_B={f["S5_B"]} S5w_W4={f["S5w_W4"]}' if f else 'formal=NA_isST_missing_failclosed0'))
    log(f'W4LIST2683 en={ds} S5w_W4_exclKnownST_syms={out["exclKnownST"]["S5w_syms"]} '
        f'S5_B_exclKnownST_syms={out["exclKnownST"]["S5_B_syms"]} '
        f'S5w_W4_noST_syms={out["noST"]["S5w_syms"]}')
    res['w4'][ds] = dict(signal_t=days[t], **out)
# signal t=12-14 preband only (entry outside panel)
t = di['2026-12-14']; rp = rp60_row(t); s1 = LU[t] & main
s3 = s1 & valid[t] & ~LU[t-1]
s4n = s3 & (Cf[t] >= 3); s4e = s4n & ~st_last
s4wn = s4n & np.isfinite(rp) & (rp <= 0.5); s4we = s4e & np.isfinite(rp) & (rp <= 0.5)
log(f'W4NEXT2683 signal_t=2026-12-14 S1_lu={int(s1.sum())} S3_first_noST={int(s3.sum())} '
    f'S4_B_noST={int(s4n.sum())} S4_B_exclKnownST={int(s4e.sum())} '
    f'S4w_W4_noST={int(s4wn.sum())} S4w_W4_exclKnownST={int(s4we.sum())} entry_outside_panel_inband=未核实')
res['w4']['signal_2026-12-14_next'] = dict(S1=int(s1.sum()), S3_noST=int(s3.sum()),
    S4_B_noST=int(s4n.sum()), S4_B_exclKnownST=int(s4e.sum()),
    S4w_W4_noST=int(s4wn.sum()), S4w_W4_exclKnownST=int(s4we.sum()))

tot = {k: sum(res['cold'][ds][k] for ds in WIN) for k in
       ('pool_noST', 'pool_exclKnownST', 'pool_gated_exclKnownST')}
wtot = {m: {k: sum(res['w4'][ds][m][k] for ds in WIN) for k in ('S4w_W4', 'S5w_W4', 'S4_B', 'S5_B')}
        for m in ('noST', 'exclKnownST')}
log(f'SUMMARY2683 cold_pool_4d noST={tot["pool_noST"]} exclKnownST={tot["pool_exclKnownST"]} '
    f'gated_exclKnownST={tot["pool_gated_exclKnownST"]} formal=0 | '
    f'W4_4d exclKnownST preband={wtot["exclKnownST"]["S4w_W4"]} signal={wtot["exclKnownST"]["S5w_W4"]} '
    f'noST preband={wtot["noST"]["S4w_W4"]} signal={wtot["noST"]["S5w_W4"]} | '
    f'B_4d exclKnownST preband={wtot["exclKnownST"]["S4_B"]} signal={wtot["exclKnownST"]["S5_B"]} '
    f'formal_pass=0')
res['summary'] = dict(cold_pool_4d=tot, w4_4d=wtot)
chk('formal_pass_zero', res['formal_pass'] == 0)
log(f'CHECKS {sum(1 for _, c in checks if c)}/{len(checks)} OK')
log('NOTE2683 只漏斗计数+观察名单: 未算收益/终值/成本/t值/回撤, 未调参, 不报过线候选; '
    'exclKnownST名单非正式信号(isST缺口), formal冷门pool四日全0、W4仅en=12-09可正式计数')
with open(f'{HERE}/results.json', 'w') as fh:
    json.dump(res, fh, indent=2, ensure_ascii=False)
with open(f'{HERE}/output.txt', 'w') as fh:
    fh.write('\n'.join(LINES) + '\n')
print(f'WROTE output.txt lines={len(LINES)} results.json')
