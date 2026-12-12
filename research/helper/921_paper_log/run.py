#!/usr/bin/env python3
"""921 冷门池v2 纸面跟踪日志:模板+最近信号日示例行(trials=0,只建日志不立规则不选股).

口径=913引擎(902冷门引擎):mask[t-1]候选、门above[t]=等权指数lvl>ma20(同日收盘)、
pool=mask[t-1]&traded[t]&~luS[t]&elig[t]、8槽持10日;锚终值2.5349/675笔(913已复现,本项不复算).
未定版问题(875):frozen_rules.json与62定稿在门时点/eps过滤2处不一致,877草案待定版;
故模板双记gate_above_prev(09:32已知)与gate_above_engine(信号日收盘后回填,913口径),
eps_ttm占位未核实,rules_version标DRAFT未定版,定版后任一口径可回溯.
纸面成交假设(任务给定,非引擎口径):信号日D 09:32记录,次日D+1开盘价假设成交;
引擎回测为D收盘入场,两者差未核实,日志ret字段按纸面假设价算并标注.
面板止2026-12-08;2026-12-09起(任务称12-10/11)未核实,不编数.
示例行:面板内最近一个门开且pool>0的信号日,假设8槽全空(实际空槽未核实),
pool>8时rng seed0随机抽8(913式,仅示例非实盘选股),全行标EXAMPLE.
生成:paper_log_template.csv(仅表头)+paper_log_example.csv(表头+示例行),写脚本同目录.
"""
import os, warnings, hashlib, csv
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
HERE = os.path.dirname(os.path.abspath(__file__))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST921 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL921 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} (面板止{days[-1]},其后交易日未核实)')

# ---- 公共特征(913/902逐字) ----
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
Rc = np.where(bad, 0., R)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

def pool_at(t):
    """913口径候选池:门开日mask[t-1]&traded[t]&~luS[t]&elig[t],门关返回None."""
    if not above[t]:
        return None
    return np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]

# ---- 最近10个面板交易日漏斗(打印,不静默) ----
print('FUNNEL921 last10_panel_days: date gate_above pool_n mask_prev_n')
for t in range(T-10, T):
    p = pool_at(t)
    print(f'FUNNEL921 {days[t]} above={bool(above[t])} pool_n={len(p) if p is not None else "gate_closed"} mask_prev_n={int(mask[t-1].sum())}')

# ---- 最近信号日:门开且pool>0的最后一个面板日 ----
sig_t = None
for t in range(T-1, 0, -1):
    p = pool_at(t)
    if p is not None and len(p) > 0:
        sig_t = t; break
assert sig_t is not None
pool = pool_at(sig_t)
print(f'SIGNAL921 latest_signal_date={days[sig_t]} pool_n={len(pool)} pool_syms={sorted(syms[i] for i in pool)} '
      f'gate_above_prev={bool(above[sig_t-1])} gate_above_engine={bool(above[sig_t])} '
      f'panel_last={days[-1]} days_after_signal_in_panel={T-1-sig_t}')

HEADER = ['record_id', 'row_type', 'signal_date', 'record_time', 'data_through',
          'gate_above_prev', 'gate_above_engine', 'pool_n_provisional_0932', 'pool_n_engine',
          'free_slots_before', 'slot_id', 'sym', 'pick_method', 'eps_ttm',
          'signal_close_prev', 'assumed_exec_date', 'assumed_exec_open', 'exec_status',
          'planned_exit_date', 'exit_price', 'ret_gross', 'cost_assumed', 'ret_net',
          'status', 'rules_version', 'notes']
# 字段说明见report.md;provisional=09:32仅用D-1数据(mask[D-1]&elig[D-1])的暂定池数,
# engine=D收盘后按913口径回填;exec=D+1开盘假设;planned_exit=exec后第10个交易日(面板外写未核实日期占位).
prov_n = int((mask[sig_t-1] & elig[sig_t-1]).sum())
free_slots = 8  # 示例假设8槽全空,实际空槽取决于在持仓位,未核实
rng = np.random.default_rng(0)
picks = list(rng.choice(pool, free_slots, replace=False)) if len(pool) > free_slots else list(pool)
exec_t = sig_t + 1
rows = []
for j, i in enumerate(picks):
    i = int(i)
    exec_date = days[exec_t] if exec_t < T else '未核实(面板外下一交易日)'
    exec_open = f'{O[exec_t, i]:.4f}' if exec_t < T and np.isfinite(O[exec_t, i]) else '未核实'
    exit_t = exec_t + 10
    exit_date = days[exit_t] if exit_t < T else '未核实(面板外)'
    rows.append({
        'record_id': f'EXAMPLE-{days[sig_t]}-{syms[i]}', 'row_type': 'EXAMPLE_非实盘',
        'signal_date': days[sig_t], 'record_time': '09:32', 'data_through': days[sig_t-1],
        'gate_above_prev': bool(above[sig_t-1]), 'gate_above_engine': bool(above[sig_t]),
        'pool_n_provisional_0932': prov_n, 'pool_n_engine': len(pool),
        'free_slots_before': f'{free_slots}(示例假设全空,实际未核实)', 'slot_id': j + 1,
        'sym': syms[i],
        'pick_method': 'EXAMPLE_rng_seed0随机抽8(913式)' if len(pool) > free_slots else 'EXAMPLE_pool全取',
        'eps_ttm': '未核实(875未定版:913引擎无eps过滤,frozen含eps过滤)',
        'signal_close_prev': f'{Cf[sig_t-1, i]:.4f}',
        'assumed_exec_date': exec_date, 'assumed_exec_open': exec_open,
        'exec_status': '假设成交价(面板开盘价)' if exec_open != '未核实' else '未核实',
        'planned_exit_date': exit_date, 'exit_price': '', 'ret_gross': '',
        'cost_assumed': '0.005', 'ret_net': '', 'status': 'EXAMPLE_open',
        'rules_version': '913引擎口径_DRAFT未定版(875门时点/eps待定版)',
        'notes': '示例行非实盘;次日开盘成交为纸面假设,引擎回测为信号日收盘入场,差未核实',
    })

for name, data in (('paper_log_template.csv', []), ('paper_log_example.csv', rows)):
    with open(f'{HERE}/{name}', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=HEADER); w.writeheader(); w.writerows(data)
    print(f'WROTE921 {name} rows={len(data)} cols={len(HEADER)}')
print('HEADER921 ' + ','.join(HEADER))
for r in rows:
    print('EXAMPLEROW921 ' + ','.join(str(r[k]) for k in HEADER))
print(f'EXAMPLE921 signal={days[sig_t]} picks={len(rows)} pool_n={len(pool)} provisional_n={prov_n} '
      f'exec_date={rows[0]["assumed_exec_date"]} exec_open_filled={sum(1 for r in rows if r["assumed_exec_open"] != "未核实")}/{len(rows)}')
print('TRIALS921 trials=0 零新参零搜索;只建日志模板+示例行,不选股不立规则;锚2.5349/675笔引913未复算')
print('NOTE921 paper only不下单;面板止2026-12-08,其后(12-09起,含任务称12-10/11)未核实;'
      '875未定版:门时点/eps过滤2处不一致,模板双记门+eps占位,定版前rules_version=DRAFT;'
      '纸面次日开盘假设≠引擎信号日收盘入场,差未核实;示例假设8槽全空,实际空槽/在持未核实;滑点未核实')
print('DONE921')
