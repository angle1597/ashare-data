#!/usr/bin/env python3
"""549 data-landed true rerun (paper only, no orders, no push, no TODO edit).

Trigger (1337): panel extended to 2026-12-11 + Dec-2026 announcements landed
locally, vs 549 original blocker panel ending 2026-12-08.
Cold leg: frozen maskA 8 slots hold10 lag1 close, gate above[t-1], engine
helper981 Panel/run_cold verbatim, helper942 *_v3_ext.npz, 2021-01-04..
2026-12-11, 30 seeds, costs 0.25/0.5/1%; baseline check 1.9978 @0.5%
(helper981 cold leg). Also truncated rerun ending 2026-12-08 (same seeds)
to quantify +3 trading days (12-09/10/11) terminal/trade increment.
2026-12-09..11 isST placeholder False, amount/turnover NaN: unverified.
R2: 1326 frozen 103 main-cell definition; Dec raw ann_202612.parquet
(8503 rows, title layer) classified incrementally with the EXISTING title
rules copied verbatim from 04-ann/classify.py match() (priority order kept);
bucket/signal_date uses panel calendar to 2026-12-11 (classify.py calendar
ended 2026-12-08). Only event increment counts reported; no R2 returns
(hold5 exits mostly beyond panel), no self-invented categories.
Trials: 0 new parameters."""
import importlib.util, json, os, re, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "helper981", os.path.expanduser("~/workspace/helper981/run.py"))
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
Panel, run_cold, mdd, stats = H.Panel, H.run_cold, H.mdd, H.stats

EXT = os.path.expanduser("~/workspace/helper942")
p = Panel(f"{EXT}/cache_full5_v3_ext.npz", f"{EXT}/bs_aligned_v3_ext.npz")
a, b, b_old = p.di["2021-01-04"], p.di["2026-12-11"], p.di["2026-12-08"]
print(f"WINDOW full {p.days[a]}..{p.days[b]} ndays={b-a+1} truncated_end={p.days[b_old]} "
      f"new_trading_days={b-b_old} new_dates={p.days[b_old+1:b+1]}")
for d in ("2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"):
    t = p.di[d]
    print(f"FIELD {d} C_nonnan={int(np.isfinite(p.C[t]).sum())} "
          f"amt_nonnan={int(np.isfinite(p.AMT[t]).sum())} isST_true={int(p.ISST[t].sum())} "
          f"maskA={int(p.maskA[t].sum())} above_gate={bool(p.above[t])}")
# entry-day candidate funnel for new days (gate/candidates from t-1)
for d in p.days[b_old+1:b+1]:
    t = p.di[d]
    cand = p.maskA[t-1] & p.traded[t] & ~p.luS[t]
    print(f"NEWDAY {d} gate_above_t_1={bool(p.above[t-1])} maskA_t_1={int(p.maskA[t-1].sum())} "
          f"buyable_cand={int(cand.sum())}")

def weekly_t(eq, dates):
    s = pd.Series(np.diff(np.log(eq)), index=pd.to_datetime(dates[1:]))
    w = s.groupby(s.index.strftime("%G-W%V")).sum()
    return len(w), float(w.mean() / (w.std(ddof=1) / np.sqrt(len(w))))

dates = p.days[a:b+1]
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
print(f"EW term={ew[-1]:.4f} mdd={mdd(ew):.4f} weeks_t={weekly_t(ew, dates)}")
def run_cold_log(p, a, b, cost, seed):
    """run_cold verbatim + entry log (engine trades list omits positions still
    open at b); terminal asserted equal to engine below."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; entries = []
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
                    entries.append((t, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    open_end = [(ent[j], hold[j]) for j in range(K) if hold[j] >= 0]
    return eq, trades, entries, open_end

for cost in (0.0025, 0.005, 0.01):
    eqs, eqs_old, ntr, ntr_old, new_ent, new_exit, open_at_old, open_end_n = [], [], [], [], [], [], [], []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, cost, sd)
        eq2, tr2, entries, open_end = run_cold_log(p, a, b, cost, sd)
        assert abs(eq[-1] - eq2[-1]) < 1e-12 and len(tr) == len(tr2)
        eqo, tro = run_cold(p, a, b_old, cost, sd)
        eqs.append(eq); eqs_old.append(eqo); ntr.append(len(tr)); ntr_old.append(len(tro))
        new_ent.append(sum(1 for e, i in entries if e > b_old))
        new_exit.append(sum(1 for e, x, *_ in tr if x > b_old))
        open_at_old.append(sum(1 for e, i in entries if e <= b_old)
                           - sum(1 for e, x, *_ in tr if x <= b_old))
        open_end_n.append(len(open_end))
    eqs, eqs_old = np.array(eqs), np.array(eqs_old)
    tm, t10, t90 = stats(eqs[:, -1]); om, o10, o90 = stats(eqs_old[:, -1])
    print(f"COLD cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} ntr_med={int(np.median(ntr))} "
          f"ntr_range={min(ntr)}-{max(ntr)}")
    print(f"COLD_TRUNC1208 cost={cost:.3%} term_med={om:.4f} p10={o10:.4f} p90={o90:.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs_old])[0]:.4f} ntr_med={int(np.median(ntr_old))} "
          f"delta_term_med={tm-om:+.4f} delta_ratio_med={float(np.median(eqs[:,-1]/eqs_old[:,-1])):.4f} "
          f"new_entries_med={float(np.median(new_ent))} new_entries_range={min(new_ent)}-{max(new_ent)} "
          f"exits_in_new_window_med={float(np.median(new_exit))} "
          f"open_positions_at_1208_med={float(np.median(open_at_old))} "
          f"open_at_1211_med={float(np.median(open_end_n))} entries_total_check_med="
          f"{float(np.median(ntr)) + float(np.median(open_end_n))}")
    if cost == 0.005:
        print(f"BASELINE_CHECK cold@0.5% term_med={tm:.4f} vs helper981 1.9978 diff={tm-1.9978:+.4f}")
        wk = [weekly_t(e, dates) for e in eqs]
        print(f"WEEKLY cold@0.5% weeks={wk[0][0]} t_med={float(np.median([x[1] for x in wk])):.3f} "
              f"t_range={min(x[1] for x in wk):.3f}..{max(x[1] for x in wk):.3f}")
        # segment / yearly factors (median across seeds of per-seed factor)
        def factor(eqs_, d0, d1):
            i0 = p.di[d0] - a; i1 = p.di[d1] - a
            return float(np.median(eqs_[:, i1] / eqs_[:, i0]))
        yends = ["2021-12-31", "2022-12-30", "2023-12-29", "2024-12-31", "2025-12-31", "2026-12-11"]
        yends = [d if d in p.di else max(x for x in p.days if x <= d) for d in yends]
        prev = p.days[a]
        yrs = {}
        for y, ye in zip(range(2021, 2027), yends):
            yrs[y] = round(factor(eqs, prev, ye), 4); prev = ye
        print("YEARLY cold@0.5% factor_med", json.dumps(yrs))
        print(f"SEG cold@0.5% 2021-23={factor(eqs, p.days[a], yends[2]):.4f} "
              f"2024-26={factor(eqs, yends[2], yends[5]):.4f}")
        # random control: elig pool instead of maskA, same slots/cost/seeds
        reqs = np.array([run_cold(p, a, b, cost, sd, rand=True)[0] for sd in range(30)])
        rm, r10, r90 = stats(reqs[:, -1])
        print(f"RANDOM_ELIG cost=0.500% term_med={rm:.4f} p10={r10:.4f} p90={r90:.4f} "
              f"mdd_med={stats([mdd(e) for e in reqs])[0]:.4f} nseeds=30")

# ---- R2 Dec-2026 incremental classification (existing title rules verbatim) ----
def has(t, *keys): return any(k in t for k in keys)
def match(title, tname):  # verbatim from 04-ann/classify.py
    t = title or ""
    hits = []
    if (has(t, "实际控制人变更", "实控人变更", "控股股东变更", "控制权变更", "控制权转移",
           "要约收购", "表决权委托", "控制权拟发生变更", "控制权拟变更", "拟发生变更")
        or re.search(r"(控股股东|实际控制人|实控人).{0,12}拟.{0,6}变更", t)) and not has(t, "变更名称", "变更住所", "工商登记信息",
           "免于以要约收购方式", "变更承诺", "变更同业竞争承诺", "变更部分承诺"):
        hits.append(("ctrl_change", "控股权/实控人关键词"))
    if has(t, "重大资产重组", "资产重组", "发行股份购买资产", "重组预案", "重组草案", "重组报告书", "吸收合并"):
        hits.append(("restructure", "重组关键词"))
    if has(t, "业绩预告", "业绩预增", "业绩快报", "年度业绩预告", "半年度业绩预告"):
        if has(t, "预增", "扭亏", "增长", "上升", "盈利"):
            if not has(t, "预减", "预亏", "首亏", "下降", "亏损"):
                hits.append(("earn_up", "业绩预增/扭亏关键词"))
    elif has(t, "扭亏为盈"):
        hits.append(("earn_up", "扭亏为盈"))
    if has(t, "回购股份方案", "回购公司股份", "股份回购") and has(t, "方案", "预案", "报告书", "提议", "计划"):
        hits.append(("buyback", "回购方案关键词"))
    elif has(t, "回购股份预案", "回购预案", "回购报告书", "回购股份的方案", "回购公司股份的方案"):
        hits.append(("buyback", "回购方案关键词"))
    if has(t, "增持") and has(t, "计划", "预案"):
        hits.append(("increase", "增持计划关键词"))
    if has(t, "重大合同", "中标") and not has(t, "纠纷", "诉讼", "仲裁", "解除", "中标土地", "竞得土地"):
        hits.append(("contract", "重大合同/中标关键词"))
    elif (has(t, "签订合同", "合同签订") or re.search(r"签订.{0,20}合同", t)) and not has(t, "纠纷", "诉讼", "仲裁", "解除", "监管协议"):
        hits.append(("contract", "合同签订关键词"))
    if not hits:
        return None, [], ""
    order = ["ctrl_change", "restructure", "earn_up", "buyback", "increase", "contract"]
    hits.sort(key=lambda h: order.index(h[0]))
    return hits[0][0], [h[0] for h in hits], hits[0][1]

def parse_ts(row):  # verbatim from classify.py
    for col in ("ei_time", "display_time"):
        v = (row.get(col) or "").strip() if isinstance(row.get(col), str) else ""
        if v:
            v = v.replace("T", " ")
            m = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
            if m: return f"{m.group(1)} {m.group(2)}", col
            m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
            if m: return f"{m.group(1)} 15:00:00", col + "_date_only"
    nd = str(row.get("notice_date") or "")[:10]
    return (f"{nd} 15:00:00", "notice_date_only") if nd else ("", "missing")

TDAYS, TSET = p.days, set(p.days)
def bucket_sig(ts):
    if not ts: return "unknown", None
    d, tm = ts[:10], ts[11:19]
    b_ = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if d not in TSET: b_ = "post"
    sig = d if (b_ == "pre" and d in TSET) else next((x for x in TDAYS if x > d), None)
    return b_, sig

ANN = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
raw = pd.read_parquet(ANN)
print(f"ANN_DEC raw_rows={len(raw)} notice {str(raw.notice_date.min())[:10]}..{str(raw.notice_date.max())[:10]} "
      f"cols={list(raw.columns)}")
recs = []
for _, r in raw.iterrows():
    cat, allm, kw = match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None: continue
    ts, tq = parse_ts(r); bk, sig = bucket_sig(ts)
    recs.append(dict(code=str(r["code"]).zfill(6), category=cat, bucket=bk, signal_date=sig,
                     disclose_ts=ts, time_quality=tq, art_code=r["art_code"], title=r["title"]))
cl = pd.DataFrame(recs)
print(f"ANN_DEC classified_rows={len(cl)} by_cat={cl.category.value_counts().to_dict()}")
cl = cl.drop_duplicates(["art_code", "code"], keep="first")
print(f"ANN_DEC after_dedup_artcode_code={len(cl)} by_cat={cl.category.value_counts().to_dict()}")
old = pd.read_parquet(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_2026.parquet"))
overlap = cl.art_code.isin(set(old.art_code))
print(f"ANN_DEC overlap_with_classified2026={int(overlap.sum())} old_signal_max={str(old.signal_date.max())[:10]}")
cl = cl[~overlap].copy()
MAIN3 = ("600", "601", "603", "605", "000", "001", "002", "003")
cl["main"] = cl.code.str[:3].isin(MAIN3)
for cat in ("ctrl_change", "earn_up"):
    e = cl[cl.category == cat]
    ded = e.sort_values("disclose_ts").drop_duplicates(["code", "signal_date"], keep="first")
    print(f"R2_INC {cat} rows={len(e)} main_board={int(e.main.sum())} "
          f"signal_le_1211={int((e.signal_date.astype(str) <= '2026-12-11').sum())} "
          f"signal_gt_1211_or_none={int(((e.signal_date.astype(str) > '2026-12-11') & e.signal_date.notna()).sum() + e.signal_date.isna().sum())} "
          f"bucket={e.bucket.value_counts().to_dict()} "
          f"signal_range={e.signal_date.dropna().min() if e.signal_date.notna().any() else None}.."
          f"{e.signal_date.dropna().max() if e.signal_date.notna().any() else None} "
          f"dedup_code_signal={len(ded)} dedup_main_signal_le_1211="
          f"{int(((ded.signal_date.astype(str) <= '2026-12-11') & ded.main).sum())}")
    print(f"R2_INC {cat} signal_by_date={e.signal_date.astype(str).value_counts().sort_index().to_dict()}")
print("R2_NOTE returns not computed: hold5 exits for Dec signals fall beyond 2026-12-11 panel; "
      "increment counts only, per task; title-rule classification unverified vs body text")
print("TRIALS 0 new params; cold frozen maskA 8slot hold10 x3 costs x30 seeds (full+truncated), "
      "random elig 30 seeds; R2 existing title rules only")
print("DONE")
