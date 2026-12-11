#!/usr/bin/env python3
"""Item 308: data audit - point-in-time isST switch dates vs decisive
risk-warning (ST cap on/off) announcement dates, 30 sampled cases.

FROZEN DESIGN (declared before running, no search):
- Source 1: ~/workspace/18w-work/data/daily_bs.parquet (BaoStock daily,
  main-board prefixes only in this file). Switch = first row of a code whose
  isST differs from that code's previous row (previous row may be a
  suspended tradestatus=0 row; that is reported, not hidden).
- Sample frame: switches with switch date in 2021-01-01..2026-11-30, the
  coverage of the local announcement shards (04-ann). Stratified sample:
  15 cap-on (isST 0->1) + 15 cap-off (1->0), pandas sample random_state=308
  within each stratum, displayed sorted by switch date.
- Source 2: local announcement shards only (ANN_DIR/data_raw/*.parquet,
  Eastmoney titles + notice_date). No new crawling.
- Decisive announcement classifier (title regex, frozen):
  cap-on : (实施|实行) within title before (退市风险警示|其他风险警示),
           excluding titles with 可能/申请/提示/进展/争取/期间/撤销
           (risk hints, applications, progress notes are not decisive).
  cap-off: 撤销 before (退市风险警示|其他风险警示), excluding
           可能/申请/提示/进展/争取 and excluding 撤销退市+实施其他
           (still ST, isST stays 1, so it must not match a 1->0 switch).
- Match window: notice_date in [switch-45d, switch+10d]; nearest to switch
  date wins (ties: earlier). Lag = switch_date - notice_date (calendar d).
  Verdict: aligned if 0<=lag<=10; matched-but-early if lag>10;
  matched-after if lag<0; unmatched = 未核实 (announcement not found in
  local shards under the frozen classifier - not proof of data error).
- Price/limit corroboration per case (main board: ST limit +-5%, non-ST
  +-10%; reported as observed, incl. rounding/ex-div slight overshoot):
  switch-row tradestatus/close/pctChg, previous row pctChg, first traded
  row with new status, max|pctChg| and count |pctChg|>5.5 over the 5 traded
  rows before the switch and the first 5 traded rows with the new status.
Trials: 1 frozen sample x 1 frozen classifier, no parameter search.
"""
import glob, hashlib, os, re
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
SEED = 308

for f in (f"{W}/data/daily_bs.parquet",):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")
ann_files = sorted(glob.glob(f"{ANN}/data_raw/*.parquet"))
print(f"ANN shards={len(ann_files)} {os.path.basename(ann_files[0])}.."
      f"{os.path.basename(ann_files[-1])}")

df = pd.read_parquet(f"{W}/data/daily_bs.parquet")
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values(["code", "date"]).reset_index(drop=True)
print(f"DAILY_BS rows={len(df)} codes={df.code.nunique()} "
      f"dates {df.date.min().date()}..{df.date.max().date()} "
      f"isST1={int((df.isST==1).sum())} suspended={int((df.tradestatus==0).sum())}")

g = df.groupby("code", sort=False)
df["prevST"] = g.isST.shift()
df["prevdate"] = g.date.shift()
sw = df[df.prevST.notna() & (df.isST != df.prevST)].copy()
print(f"SWITCHES all={len(sw)} cap_on={int(((sw.prevST==0)).sum())} "
      f"cap_off={int(((sw.prevST==1)).sum())}")
frame = sw[(sw.date >= "2021-01-01") & (sw.date <= "2026-11-30")].copy()
print(f"FRAME 2021-01-01..2026-11-30 n={len(frame)} "
      f"cap_on={int((frame.prevST==0).sum())} cap_off={int((frame.prevST==1).sum())} "
      f"switch_row_suspended={int((frame.tradestatus==0).sum())}")

on = frame[frame.prevST == 0].sample(n=15, random_state=SEED)
off = frame[frame.prevST == 1].sample(n=15, random_state=SEED)
sample = pd.concat([on, off]).sort_values(["date", "code"]).reset_index(drop=True)
print(f"SAMPLE seed={SEED} n={len(sample)} cap_on={int((sample.prevST==0).sum())} "
      f"cap_off={int((sample.prevST==1).sum())}")

# --- announcements: decisive classifier (frozen, see docstring) ---
ann = pd.concat([pd.read_parquet(f, columns=["code", "name", "title", "notice_date"])
                 for f in ann_files], ignore_index=True)
ann["notice_date"] = pd.to_datetime(ann["notice_date"])
ann = ann[ann.title.str.contains("风险警示", na=False)].copy()
print(f"ANN rows_risk_warning_title={len(ann)} "
      f"notice {ann.notice_date.min().date()}..{ann.notice_date.max().date()}")

EXCL = "可能|申请|提示|进展|争取|期间"
def decisive(title, direction):
    if re.search(EXCL, title):
        return False
    if direction == "on":
        if "撤销" in title:
            return False
        return bool(re.search(r"(实施|实行).{0,12}(退市风险警示|其他风险警示)", title))
    else:
        if re.search(r"(及实施|并实施|实施其他|实施退市|实行其他|实行退市)", title):
            return False  # 撤销退市+实施其他: still ST
        return bool(re.search(r"撤销.{0,16}(退市风险警示|其他风险警示)", title))

ann_codes = set(pd.concat([pd.read_parquet(f, columns=["code"])
                           for f in ann_files], ignore_index=True).code.unique())
frame_codes = frame.code.str.split(".").str[1]
print(f"ANN_COVERAGE codes_in_ann={len(ann_codes)} daily_codes={df.code.nunique()} "
      f"frame_switches_code_absent_from_ann={int((~frame_codes.isin(ann_codes)).sum())}/{len(frame)}")
ann["dec_on"] = [decisive(t, "on") for t in ann.title]
ann["dec_off"] = [decisive(t, "off") for t in ann.title]
print(f"DECISIVE cap_on_titles={int(ann.dec_on.sum())} cap_off_titles={int(ann.dec_off.sum())}")
by_code = {c: sub for c, sub in ann.groupby("code")}

# --- per-case alignment + price/limit corroboration ---
by_code_daily = {c: sub.reset_index(drop=True) for c, sub in df.groupby("code", sort=False)}
rows = []
for _, s in sample.iterrows():
    code6 = s.code.split(".")[1]
    direction = "on" if s.prevST == 0 else "off"
    cand = by_code.get(code6)
    match = None
    if cand is not None:
        cand = cand[cand[f"dec_{direction}"]]
        cand = cand[(cand.notice_date >= s.date - pd.Timedelta(days=45)) &
                    (cand.notice_date <= s.date + pd.Timedelta(days=10))]
        if len(cand):
            cand = cand.assign(adiff=(cand.notice_date - s.date).dt.days.abs())
            match = cand.sort_values(["adiff", "notice_date"]).iloc[0]
    lag = int((s.date - match.notice_date).days) if match is not None else None
    if match is None:
        verdict = "未核实(本地公告未匹配)"
    elif 0 <= lag <= 10:
        verdict = "对齐"
    elif lag > 10:
        verdict = "匹配但公告偏早"
    else:
        verdict = "公告晚于切换"
    d = by_code_daily[s.code]
    idx = int(d.index[d.date == s.date][0])
    traded_before = d[(d.index < idx) & (d.tradestatus == 1)].tail(5)
    traded_after = d[(d.index >= idx) & (d.tradestatus == 1)].head(5)
    first_traded = traded_after.iloc[0] if len(traded_after) else None
    def limstats(x):
        p = x.pctChg.dropna().abs()
        return (round(float(p.max()), 2) if len(p) else None,
                int((p > 5.5).sum()))
    bmax, bgt = limstats(traded_before)
    amax, agt = limstats(traded_after)
    rows.append(dict(
        code=s.code, direction="戴帽0->1" if direction == "on" else "摘帽1->0",
        switch=str(s.date.date()), prev_row=str(s.prevdate.date()),
        switch_susp=int(s.tradestatus == 0),
        switch_close=float(s.close),
        switch_pct=(None if pd.isna(s.pctChg) else round(float(s.pctChg), 2)),
        first_traded=(str(first_traded.date.date()) if first_traded is not None else None),
        first_pct=(None if first_traded is None or pd.isna(first_traded.pctChg)
                   else round(float(first_traded.pctChg), 2)),
        before5_maxabs=bmax, before5_gt55=bgt, after5_maxabs=amax, after5_gt55=agt,
        ann_date=(str(match.notice_date.date()) if match is not None else None),
        lag=lag, verdict=verdict,
        ann_name=(match["name"] if match is not None else None),
        ann_title=(match.title if match is not None else None)))
    r = rows[-1]
    print(f"CASE {r['code']} {r['direction']} switch={r['switch']} prev={r['prev_row']} "
          f"susp={r['switch_susp']} close={r['switch_close']} pct={r['switch_pct']} "
          f"first_traded={r['first_traded']} first_pct={r['first_pct']} "
          f"before5max={bmax} before5gt55={bgt} after5max={amax} after5gt55={agt} "
          f"ann={r['ann_date']} lag={lag} verdict={verdict} "
          f"name={r['ann_name']} title={r['ann_title']}")

R = pd.DataFrame(rows)
print("\nSUMMARY")
print(f"matched={int(R.ann_date.notna().sum())}/30 "
      f"aligned_lag0_10={int((R.verdict=='对齐').sum())} "
      f"early={int((R.verdict=='匹配但公告偏早').sum())} "
      f"after={int((R.verdict=='公告晚于切换').sum())} "
      f"unmatched_未核实={int(R.ann_date.isna().sum())}")
for direc in ("戴帽0->1", "摘帽1->0"):
    sub = R[R.direction == direc]
    lags = sub.lag.dropna()
    print(f"{direc} n={len(sub)} matched={int(sub.ann_date.notna().sum())} "
          f"aligned={int((sub.verdict=='对齐').sum())} "
          f"lag_min={int(lags.min()) if len(lags) else None} "
          f"lag_median={float(lags.median()) if len(lags) else None} "
          f"lag_max={int(lags.max()) if len(lags) else None} "
          f"switch_row_suspended={int(sub.switch_susp.sum())}")
print("LAG_DIST " + str(R.lag.value_counts().sort_index().to_dict()))
# limit corroboration: capped side should show no |pct|>5.5 in its 5d window
cap = R[R.direction == "戴帽0->1"]; unc = R[R.direction == "摘帽1->0"]
print(f"LIMIT cap_on after5_gt55_total={int(cap.after5_gt55.sum())} "
      f"cases_with_after_gt55={int((cap.after5_gt55>0).sum())}/15 "
      f"before5_cases_gt55={int((cap.before5_gt55>0).sum())}/15")
print(f"LIMIT cap_off before5_gt55_total={int(unc.before5_gt55.sum())} "
      f"cases_with_before_gt55={int((unc.before5_gt55>0).sum())}/15 "
      f"after5_cases_gt55={int((unc.after5_gt55>0).sum())}/15")
print(f"FIRST_PCT cap_on_abs_median={float(cap.first_pct.abs().median()):.2f} "
      f"cap_off_abs_median={float(unc.first_pct.abs().median()):.2f}")
print(f"SWITCH_ROW_SUSPENDED total={int(R.switch_susp.sum())}/30")
unm = R[R.ann_date.isna()]
print("UNMATCHED " + (", ".join(f"{r.code}@{r.switch}({r.direction})"
                               for r in unm.itertuples()) if len(unm) else "none"))
# unmatched diagnostics: code absent from ann shards entirely vs decisive-
# substance title excluded only by the frozen 提示 exclusion
for r in unm.itertuples():
    code6 = r.code.split(".")[1]
    if code6 not in ann_codes:
        print(f"UNMATCHED_REASON {r.code}@{r.switch} code_absent_from_ann_shards")
    else:
        sub = ann[(ann.code == code6) &
                  (ann.notice_date >= pd.Timestamp(r.switch) - pd.Timedelta(days=45)) &
                  (ann.notice_date <= pd.Timestamp(r.switch) + pd.Timedelta(days=10))]
        near = sub[sub.title.str.contains(r"(实施|实行|撤销).{0,16}风险警示", na=False)]
        for t in near.itertuples():
            print(f"UNMATCHED_REASON {r.code}@{r.switch} excluded_title "
                  f"ann={t.notice_date.date()} lag={(pd.Timestamp(r.switch)-t.notice_date).days} "
                  f"title={t.title}")
# delisting-like cap-off: no traded row after switch, or first pct beyond +-11%
dl = R[(R.direction == "摘帽1->0") &
       (R.first_traded.isna() | (R.first_pct.abs() > 11))]
print(f"DELISTING_LIKE cap_off_no_trade_or_abs_first_pct_gt11={len(dl)}/15 "
      + ", ".join(f"{r.code}@{r.switch} first_pct={r.first_pct}" for r in dl.itertuples()))
bad = R[R.verdict.isin(["匹配但公告偏早", "公告晚于切换"])]
print("NONALIGNED_MATCHED " + (", ".join(
    f"{r.code}@{r.switch} lag={r.lag}" for r in bad.itertuples()) if len(bad) else "none"))
