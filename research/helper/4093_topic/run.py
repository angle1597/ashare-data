#!/usr/bin/env python3
"""4093 回购进度公告(实施/完成)与首次方案公告收益差对照(事件研究,非组合策略).
机制先行: 首次方案公告首次披露金额/价上限/用途,含管理层低估信号与未来买盘预期,
信息增量最大; 进度/实施/完成公告是既定方案的例行披露,内容多已被方案公告与
月度节奏预期,完成公告甚至意味着买盘支撑消失,故预期信息含量弱于首次、超额更低.
口径写死(主档持10日,20日仅描述性对照,不调参):
 数据: 本地04公告分类表 ann_classified_2021..2026.csv (category=buyback, stage字段)
       面板 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz(isST PIT)
 A首次方案: stage=plan, 标题剔 意见/提议/注销/限制性/补充/更正 (污染/非首次)
 B进度完成: stage in {progress,done}, 标题剔 限制性
 两组同口径: 同code同日去重; 同code事件间隔<10交易日只留首个(防同方案重复计数);
 入场=公告日后首交易日收盘(T+1可执行), 须主板/有成交/历史>=120日/价>=3/非ST(PIT)/
 入场日非封涨停; 离场=入场+10(主)/+20(次)交易日收盘, 停牌或封跌停顺延至多10日否则剔除计数;
 净收益=个股收益-0.5%往返成本(另0.25/1%描述); 超额=净收益-同期主板等权(elig宇宙日等权复利)收益.
 统计: 两段(入场2021-23/2024-26)、逐年、按入场ISO周等权t、A-B差Welch t与周均值差t.
试验数: 2组x2持有期=4个事件检验+2个差值检验(10/20日),共6; 无参数扫描.
stage可靠性: 见FUNNEL_AUDIT打印; progress覆盖明显不全(见report),结论降级观察.
复跑: cd ~/workspace/4093_task && python3 run.py > output.txt
"""
import bisect, csv, glob, math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import numpy as np

W = Path.home() / "workspace"; HERE = Path(__file__).resolve().parent
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/pkg/classified"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials=6 (2groups x 2horizons + 2 diffs; main horizon=10d fixed)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
Rc = np.where(np.abs(R) > 0.25, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5)
P = np.cumprod(1 + Rc, axis=0)
# 主板等权(elig宇宙,前日elig)日收益与净值
ewr = np.zeros(T)
for t in range(1, T):
    ii = np.where(elig[t-1])[0]
    ewr[t] = Rc[t, ii].mean() if len(ii) else 0.0
EW = np.cumprod(1 + ewr)
code2j = {s[2:]: j for j, s in enumerate(syms)}

rows = []
for f in sorted(glob.glob(str(ANN / "ann_classified_20??.csv"))):
    with open(f, encoding='utf-8') as fh:
        rows += [r for r in csv.DictReader(fh) if r['category'] == 'buyback']
print(f"FUNNEL ann_buyback={len(rows)} stage={dict(sorted(Counter(r['stage'] for r in rows).items()))}")
for st in ('plan', 'progress', 'done', 'other'):
    sub = [r for r in rows if r['stage'] == st]
    kw = {k: sum(k in r['title'] for r in sub) for k in
          ('进展','实施','完成','提议','调整','注销','意见','限制性','报告书')}
    print(f"FUNNEL_AUDIT stage={st} n={len(sub)} codes={len(set(r['code'] for r in sub))} title_kw={kw}")

EXCL_A = ('意见', '提议', '注销', '限制性', '补充', '更正')
def build(label, src, excl):
    print(f"FUNNEL {label} raw={len(src)}")
    kept = [r for r in src if not any(k in r['title'] for k in excl)]
    print(f"FUNNEL {label} after_title_excl={len(kept)} excl={len(src)-len(kept)}")
    seen, ded = set(), []
    for r in sorted(kept, key=lambda r: (r['announce_date'], r['code'], r['art_code'])):
        k = (r['announce_date'], r['code'])
        if k in seen: continue
        seen.add(k); ded.append(r)
    print(f"FUNNEL {label} dedup_same_code_day={len(ded)}")
    ev, last_ei = [], {}
    cnt = Counter()
    for r in ded:
        j = code2j.get(r['code'])
        if j is None: cnt['nocode'] += 1; continue
        ei = bisect.bisect_right(days, r['announce_date'])
        if ei >= T: cnt['no_entry_day'] += 1; continue
        if r['code'] in last_ei and ei - last_ei[r['code']] < 10:
            cnt['suppress_10td'] += 1; continue
        if not elig[ei, j]: cnt['ineligible_at_entry'] += 1; continue
        if luS[ei, j]: cnt['sealed_lu_at_entry'] += 1; continue
        last_ei[r['code']] = ei
        ev.append(dict(group=label, code=r['code'], stage=r['stage'],
                       announce_date=r['announce_date'], entry_date=days[ei], ei=ei, j=j,
                       title=r['title']))
    print(f"FUNNEL {label} entry_eligible={len(ev)} drops={dict(cnt)} codes={len(set(e['code'] for e in ev))}")
    return ev

A = build('A_plan_first', [r for r in rows if r['stage'] == 'plan'], EXCL_A)
B = build('B_progress_done', [r for r in rows if r['stage'] in ('progress', 'done')], ('限制性',))
Bp = [e for e in B if e['stage'] == 'progress']; Bd = [e for e in B if e['stage'] == 'done']
print(f"FUNNEL B split progress={len(Bp)} done={len(Bd)}")

def measure(ev, hold):
    out, drops = [], Counter()
    for e in ev:
        xi = e['ei'] + hold
        while xi < T and xi <= e['ei'] + hold + 10 and not (traded[xi, e['j']] and not dnS[xi, e['j']]):
            xi += 1
        if xi >= T or xi > e['ei'] + hold + 10:
            drops['no_exit'] += 1; continue
        r = P[xi, e['j']] / P[e['ei'], e['j']] - 1
        ew = EW[xi] / EW[e['ei']] - 1
        y, w_, _ = date.fromisoformat(e['entry_date']).isocalendar()
        out.append({**{k: e[k] for k in ('group','code','stage','announce_date','entry_date','title')},
                    'exit_date': days[xi], 'hold': hold, 'ret': r, 'ew_ret': ew,
                    'net05': r - 0.005, 'excess05': r - 0.005 - ew,
                    'excess025': r - 0.0025 - ew, 'excess10': r - 0.01 - ew,
                    'week': f"{y}-W{w_:02d}"})
    return out, drops

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0: return float('nan')
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))

def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    return float((a.mean() - b.mean()) / math.sqrt(va + vb))

def weekly_means(out):
    g = defaultdict(list)
    for o in out: g[o['week']].append(o['excess05'])
    return np.array([np.mean(v) for _, v in sorted(g.items())])

def report(label, out):
    ex = np.array([o['excess05'] for o in out]); net = np.array([o['net05'] for o in out])
    wk = weekly_means(out)
    seg1 = [o['excess05'] for o in out if o['entry_date'] <= '2023-12-31']
    seg2 = [o['excess05'] for o in out if o['entry_date'] >= '2024-01-01']
    print(f"{label} n={len(out)} weeks={len(wk)} excess05_mean={ex.mean():.4f} median={np.median(ex):.4f} "
          f"p10={np.percentile(ex,10):.4f} p90={np.percentile(ex,90):.4f} win_excess={(ex>0).mean():.4f} "
          f"net05_mean={net.mean():.4f} hit50_net={(net>=0.5).mean():.4f} "
          f"excess025_mean={np.mean([o['excess025'] for o in out]):.4f} excess10_mean={np.mean([o['excess10'] for o in out]):.4f}")
    print(f"{label} seg2021-23 n={len(seg1)} mean={np.mean(seg1) if seg1 else float('nan'):.4f} "
          f"seg2024-26 n={len(seg2)} mean={np.mean(seg2) if seg2 else float('nan'):.4f} "
          f"weekly_t={tstat(wk):.4f} weekly_mean={wk.mean():.4f} event_t={tstat(ex):.4f}")
    yrs = defaultdict(list)
    for o in out: yrs[o['entry_date'][:4]].append(o['excess05'])
    print(f"{label} yearly " + " ".join(f"{y}:n{len(v)},m{np.mean(v):.4f}" for y, v in sorted(yrs.items())))
    return ex, wk

all_out = []
for hold in (10, 20):
    print(f"== HOLD {hold}d {'MAIN' if hold==10 else 'descriptive'} ==")
    oa, da = measure(A, hold); ob, db = measure(B, hold)
    print(f"MEASURE hold={hold} A_n={len(oa)} A_drops={dict(da)} B_n={len(ob)} B_drops={dict(db)}")
    ea, wa = report(f"A_plan_hold{hold}", oa)
    eb, wb = report(f"B_progdone_hold{hold}", ob)
    if hold == 10:
        for lab, sub in (('B_progress_only', Bp), ('B_done_only', Bd)):
            o, dr = measure(sub, hold)
            if o: report(lab + f"_hold{hold}", o)
    print(f"DIFF hold={hold} A_minus_B_excess05_mean={ea.mean()-eb.mean():.4f} welch_t={welch(ea,eb):.4f} "
          f"weekly_means_diff={wa.mean()-wb.mean():.4f} weekly_welch_t={welch(wa,wb):.4f} "
          f"(weeks A={len(wa)} B={len(wb)})")
    all_out += oa + ob

with open(HERE / 'events.csv', 'w', newline='', encoding='utf-8') as fh:
    wtr = csv.DictWriter(fh, fieldnames=list(all_out[0].keys())); wtr.writeheader(); wtr.writerows(all_out)
print(f"EVENTS_CSV rows={len(all_out)}")
print("formal_pass=0 (event-study comparison, not a 5-line portfolio candidate; B stage coverage incomplete, see audit)")
