#!/usr/bin/env python3
"""HELPER 4928: Dec announcement narrow-gate events, post-event 1/3/5d returns
by category (cont. 4906/4911). Descriptive small-sample event study, NOT a
strategy validation. formal_pass=0.

Frozen manifest:
- Events: ann_202612.parquet -> classify.match (4906 recipe) -> dedup
  [art_code,code]=372 -> audit dedup [code,norm_title,notice_date]=189.
  Six categories; earn_up may be 0. Unit = announcement event (duplicates
  same code/date counted, unique codes also printed).
- Prices: data-3y main-board daily (incl. delisted), through 2026-12-15,
  unadjusted. isST point-in-time; missing 2026-12-09..15.
- Entry/exit (T+1 executable): event day t = notice_date (after-close
  disclosure assumption UNVERIFIED); entry = next trading day open;
  hold h in {1,3,5}: exit = close h trading days AFTER entry day
  (hold1 = next-day close, earliest T+1-legal sale).
- Filters (sequential funnel, counted): entry trading day exists ->
  entry price row exists -> entry isST known (missing=fail-closed exclude)
  -> isST==0 -> entry open gain vs prev_close < 9.8% (one-word limit-up
  approx; prev_close missing = exclude) -> exit price row exists
  (else censored). Censoring (exit date beyond data / no exit row) also
  counted independently of the isST exclusion.
- Return gross = exit_close/entry_open - 1; net = gross - cost,
  cost in {0.25%,0.5%,1%} round-trip.
- Control: same entry/exit dates, main-board equal weight, same
  executability rules (isST known & 0, open gain <9.8%, both prices).
  Excess = event gross - control gross.
- Two segments: notice_date median of the 189 events, A <= median < B.
- Weekly t: HOLD if <8 distinct entry weeks. Trials = 6 category档
  (5 with events) x 3 holds descriptive cells; no threshold scan.
- n<10 cells: descriptive only, no conclusion.
"""
import os, sys, re, hashlib, importlib.util
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np
import pandas as pd

RAW = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
CLS = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py")
PRICE = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
for p in (RAW, CLS, PRICE):
    if not os.path.exists(p):
        print(f"HOLD missing_source={p} formal_pass=0"); sys.exit(1)
for p in (RAW, CLS, PRICE):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    print(f"input={p} sha256={h.hexdigest()} size={os.path.getsize(p)}")

spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
CATS = list(mod.CATS)
print(f"CATS={mod.CATS}")
print("entry=next_trading_day_open exit=close(entry+h) h=1,3,5 after_close_disclosure_assumption=UNVERIFIED")
print("costs=0.0025,0.005,0.01 net=gross-cost limit_approx=open_gain>=0.098 isST_missing=fail_closed_exclude")

# ---- events: replicate 4906 ----
df = pd.read_parquet(RAW)
recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    recs.append(dict(code=str(r["code"]).zfill(6), category=cat,
                     stage=mod.stage_of(str(r.get("title") or "")),
                     notice_date=str(r.get("notice_date") or "")[:10],
                     art_code=str(r.get("art_code")), source=r.get("source"),
                     title=str(r.get("title") or "")))
c = pd.DataFrame(recs)
d = c.drop_duplicates(["art_code", "code"], keep="first").copy()
print(f"\nfunnel: raw={len(df)} -> classify_hits={len(c)} -> dedup[art_code,code]={len(d)} (given 372)")
assert len(d) == 372, f"HOLD replicated {len(d)}!=372"
def norm(s):
    s = re.sub(r"^[^:：]{1,12}[:：]", "", str(s))
    return re.sub(r"[\s:：,，.。()（）\[\]\-—_/]", "", s)
a = d.assign(nt=d.title.map(norm)).drop_duplicates(["code", "nt", "notice_date"], keep="first").copy()
print(f"funnel: audit_dedup[code,norm_title,notice_date]={len(a)} (given 189) uniq_codes={a.code.nunique()}")
assert len(a) == 189, f"HOLD dedup {len(a)}!=189"
print("notice_date_counts=" + ",".join(f"{k}:{v}" for k, v in a.notice_date.value_counts().sort_index().items()))
for cat in CATS:
    s = a[a.category == cat]
    print(f"events {cat:12s} {mod.CATS[cat]} n={len(s)} uniq_codes={s.code.nunique()} "
          f"code_date_pairs={s.drop_duplicates(['code','notice_date']).shape[0]}")
median_date = sorted(a.notice_date)[len(a) // 2]
a["segment"] = np.where(a.notice_date <= median_date, "A_early", "B_late")
print(f"segment_median_notice_date={median_date} A(n<={median_date})={int((a.segment=='A_early').sum())} "
      f"B={int((a.segment=='B_late').sum())}")

# ---- prices ----
px = pd.read_csv(PRICE, usecols=["date", "code", "open", "close", "prev_close", "isST"],
                 dtype={"code": str})
px["code"] = px.code.str.zfill(6)
cal = sorted(px.date.unique())
cal_idx = {dt: i for i, dt in enumerate(cal)}
print(f"\nprice_rows={len(px)} calendar {cal[0]}..{cal[-1]} trading_days={len(cal)}")
dec = px[px.date >= "2026-12-01"]
for dt, g in dec.groupby("date"):
    print(f"price_day {dt} rows={len(g)} isST_known={int(g.isST.notna().sum())} isST1={int((g.isST==1).sum())}")
pxd = px[px.date >= "2026-12-01"].set_index(["date", "code"])

def prow(date, code):
    try:
        r = pxd.loc[(date, code)]
    except KeyError:
        return None
    if isinstance(r, pd.DataFrame):
        r = r.iloc[0]
    return r

# ---- control cache: (entry_date, exit_date) -> (mean_gross, universe_n) ----
ctrl_cache = {}
def control(entry_date, exit_date):
    key = (entry_date, exit_date)
    if key in ctrl_cache:
        return ctrl_cache[key]
    e = px[(px.date == entry_date)].set_index("code")
    x = px[(px.date == exit_date)].set_index("code")
    j = e.join(x[["close"]], rsuffix="_exit", how="inner")
    ok = (j.isST.notna() & (j.isST == 0) & j.prev_close.notna() & (j.prev_close > 0)
          & (j.open / j.prev_close - 1 < 0.098) & (j.open > 0) & (j.close_exit > 0))
    jj = j[ok]
    ret = jj.close_exit / jj.open - 1
    out = (float(ret.mean()) if len(ret) else np.nan, int(len(ret)),
           float(ret.median()) if len(ret) else np.nan)
    ctrl_cache[key] = out
    return out

# ---- per-event outcomes ----
HOLDS = (1, 3, 5)
rows = []
for _, ev in a.iterrows():
    t = ev.notice_date
    nxt = [dt for dt in cal if dt > t]
    entry_date = nxt[0] if nxt else None
    for h in HOLDS:
        rec = dict(code=ev.code, category=ev.category, notice_date=t,
                   segment=ev.segment, hold=h, entry_date=entry_date,
                   exit_date=None, status=None, gross=np.nan,
                   ctrl=np.nan, ctrl_n=0, censored=0)
        # independent censoring flag: exit beyond data or no exit row
        if entry_date is not None:
            ei = cal_idx[entry_date] + h
            if ei < len(cal):
                rec["exit_date"] = cal[ei]
                if prow(cal[ei], ev.code) is None:
                    rec["censored"] = 1
            else:
                rec["censored"] = 1
        else:
            rec["censored"] = 1
        # sequential funnel
        if entry_date is None:
            rec["status"] = "censored_no_entry_day"
        else:
            er = prow(entry_date, ev.code)
            if er is None:
                rec["status"] = "no_entry_price_row"
            elif pd.isna(er.isST):
                rec["status"] = "excluded_isST_missing_failclosed"
            elif er.isST == 1:
                rec["status"] = "excluded_isST1"
            elif pd.isna(er.prev_close) or er.prev_close <= 0:
                rec["status"] = "excluded_prev_close_missing"
            elif er.open / er.prev_close - 1 >= 0.098:
                rec["status"] = "excluded_entry_limitup_approx"
            elif rec["exit_date"] is None:
                rec["status"] = "censored_exit_beyond_data"
            else:
                xr = prow(rec["exit_date"], ev.code)
                if xr is None:
                    rec["status"] = "censored_no_exit_price_row"
                else:
                    rec["status"] = "computable"
                    rec["gross"] = float(xr.close / er.open - 1)
                    cm, cn, _ = control(entry_date, rec["exit_date"])
                    rec["ctrl"] = cm; rec["ctrl_n"] = cn
        rows.append(rec)
R = pd.DataFrame(rows)
assert len(R) == 189 * 3

def stats(g):
    """g: computable rows. Returns formatted stats or n=0 marker."""
    n = len(g)
    if n == 0:
        return "n=0"
    gr = g.gross.values
    exc = (g.gross - g.ctrl).values
    q = np.percentile(gr, [10, 50, 90])
    flag = " DESCRIPTIVE_ONLY_n<10" if n < 10 else ""
    return (f"n={n} uniq_codes={g.code.nunique()} gross_mean={gr.mean():+.4f} "
            f"gross_median={q[1]:+.4f} p10={q[0]:+.4f} p90={q[2]:+.4f} "
            f"min={gr.min():+.4f} max={gr.max():+.4f} win_gross={np.mean(gr>0):.3f} "
            f"net_median@0.25%={q[1]-0.0025:+.4f} @0.5%={q[1]-0.005:+.4f} @1%={q[1]-0.01:+.4f} "
            f"net_mean@0.5%={gr.mean()-0.005:+.4f} "
            f"ctrl_mean={g.ctrl.mean():+.4f} excess_mean={exc.mean():+.4f} "
            f"excess_median={np.median(exc):+.4f}{flag}")

print("\n== funnel by hold (all 189 events) ==")
ALL_STATUS = ["computable", "censored_no_entry_day", "no_entry_price_row",
              "excluded_isST_missing_failclosed", "excluded_isST1",
              "excluded_prev_close_missing", "excluded_entry_limitup_approx",
              "censored_exit_beyond_data", "censored_no_exit_price_row"]
for h in HOLDS:
    s = R[R.hold == h]
    vc = s.status.value_counts()
    print(f"hold{h}: " + " ".join(f"{k}={int(vc.get(k, 0))}" for k in ALL_STATUS)
          + f" | censored_independent={int(s.censored.sum())}/189 computable={int((s.status=='computable').sum())}")

print("\n== category x hold ==")
for cat in CATS + ["ALL"]:
    for h in HOLDS:
        s = R[(R.hold == h)] if cat == "ALL" else R[(R.hold == h) & (R.category == cat)]
        comp = s[s.status == "computable"]
        excl = {k: int(v) for k, v in s.status.value_counts().items() if k != "computable"}
        label = "ALL_pooled" if cat == "ALL" else f"{cat} {mod.CATS[cat]}"
        print(f"{label:22s} hold{h} events={len(s)} censored={int(s.censored.sum())} "
              f"excluded={excl} | {stats(comp)}")

print("\n== control universes used ==")
for (ed, xd), (cm, cn, cmed) in sorted(ctrl_cache.items()):
    print(f"control entry={ed} exit={xd} universe_n={cn} equal_weight_mean={cm:+.4f} median_stock={cmed:+.4f}")

print("\n== computable event detail ==")
comp = R[R.status == "computable"].sort_values(["notice_date", "category", "code", "hold"])
for _, r in comp.iterrows():
    print(f"{r.code} {r.category:12s} notice={r.notice_date} entry={r.entry_date} "
          f"exit={r.exit_date} hold{int(r.hold)} gross={r.gross:+.4f} ctrl={r.ctrl:+.4f} "
          f"excess={r.gross-r.ctrl:+.4f}")

print("\n== two segments (median notice_date split) ==")
for seg in ("A_early", "B_late"):
    for h in HOLDS:
        s = R[(R.segment == seg) & (R.hold == h)]
        print(f"{seg} hold{h} events={len(s)} censored={int(s.censored.sum())} | "
              f"{stats(s[s.status=='computable'])}")
for cat in CATS:
    for seg in ("A_early", "B_late"):
        for h in HOLDS:
            s = R[(R.category == cat) & (R.segment == seg) & (R.hold == h)]
            if len(s):
                print(f"seg {cat:12s} {seg} hold{h} events={len(s)} | "
                      f"{stats(s[s.status=='computable'])}")

# weekly t
comp_all = R[R.status == "computable"]
weeks = sorted(pd.to_datetime(comp_all.entry_date).dt.strftime("%G-W%V").unique()) if len(comp_all) else []
print(f"\nweekly_t: distinct_entry_weeks={len(weeks)} {weeks} -> "
      f"{'HOLD_too_few_weeks' if len(weeks) < 8 else 'computable'}")
print("yearly=HOLD_single_month rolling_OOS=HOLD max_drawdown=HOLD_no_portfolio_series")
print(f"trials: category_档={len(CATS)} (with_events={int((a.category.value_counts()>0).sum())}) "
      f"category_x_hold_cells={len(CATS)*3} threshold_scan=0")
print("note: Dec small sample description only, not strategy validation; "
      "after-close disclosure assumption unverified; unadjusted prices; "
      "prev_close is prior close not official preclose (ex-div diff unverified).")
print("formal_pass=0 all_asserts_pass exit=0")
