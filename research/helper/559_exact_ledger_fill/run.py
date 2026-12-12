#!/usr/bin/env python3
"""559 EXACT台账 limit_price_raw 推算值填充 dry-run（552口径填550台账）。

填充规则（12-14起记录器直接用，442判别期内禁改）:
  仅 strategy_variant=EXACT 行:
    rate = 0.05 if is_st_pit(信号日) else 0.10
    limit_price_raw = floor(prev_close_filled*(1+rate)*100+0.5)/100
                      # = round_half_up(前收填充值*(1+rate),2)，552/438/442冻结口径
                      # prev_close_filled = 面板复权收盘前向填充 Cf[信号日-1]，用未舍入原值算，
                      # 台账 prev_close_adj 存4位小数（220信号验算: 用4位小数重算差0格）
    limit_price_source = "derived"          # 面板推算，非官方涨停价
    limit_price_official_raw = ""           # 官方价本地不可得(552)，恒留空；到手属新口径须另立预注册(442)，禁混入
    limit_rule = "EXACT_CLOSE>=RHU(prev_close_filled*(1+rate),2)"，limit_threshold = rate
    limit_hit = 1 if signal_close_adj >= limit_price_raw - 1e-9 else 0
  A95_W4 行: limit_price_raw/limit_price_source/limit_price_official_raw 三者恒空（防两账混用）。
  prev_close 缺失/非有限/<=0: 不填、source留空，该行校验不过、不得 count_for_judge=1。
  前收为停牌前向填充(C[信号日-1]无价): 照442原口径仍推算，但在 note 标 prev_filled_suspension_unverified。

台账 schema: 550的34字段原序保留，limit_price_raw 后插入2字段
  (limit_price_source, limit_price_official_raw) 共36字段，ledger_version="559-v2-derived"。
  判别公式只读 count_for_judge/status/net_ret/week_id，与新增字段无关（本脚本对照验算）。
Paper only，不下单；历史220信号与最新日14候选均为 dry-run 示例，count_for_judge=0，永不入满50判别。
"""
import csv, datetime as dt, hashlib, io, math, os
from collections import defaultdict
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
PANEL, BS = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
START, COST, BAND = "2026-12-14", 0.005, (0.96, 0.97)

FIELDS34 = ["signal_id","ledger_version","strategy_variant","is_example","count_for_judge",
 "signal_date","entry_date","symbol","is_st_pit","prev_close_adj","signal_close_adj",
 "signal_ret","limit_rule","limit_threshold","limit_price_raw","limit_hit",
 "prev2_limit_hit","rp60","open_ratio","band_low","band_high","band_hit","entry_open",
 "exit_date_planned","exit_date_actual","exit_close","gross_ret","cost_rate","net_ret",
 "exit_deferred","status","week_id","recorded_at","note"]
_i = FIELDS34.index("limit_price_raw") + 1
FIELDS = FIELDS34[:_i] + ["limit_price_source", "limit_price_official_raw"] + FIELDS34[_i:]
STATUS = {"CANDIDATE","NO_BAND","OPEN","CLOSED","DEFERRED","EXAMPLE_DRYRUN"}

def derived_limit(prev_close_filled, is_st_pit):
    """552推算口径。prev缺失返回None（不填不编）。"""
    if prev_close_filled is None or not np.isfinite(prev_close_filled) or prev_close_filled <= 0:
        return None
    rate = 0.05 if is_st_pit else 0.10
    return math.floor(float(prev_close_filled) * (1 + rate) * 100 + 0.5) / 100.0

def fill_exact(row, prev_close_filled_unrounded, prev_was_filled=False):
    """记录器填充入口: 就地填EXACT行三字段+limit_rule/threshold/hit，返回row。"""
    assert row["strategy_variant"] == "EXACT"
    rate = 0.05 if row["is_st_pit"] else 0.10
    lim = derived_limit(prev_close_filled_unrounded, row["is_st_pit"])
    row["limit_rule"] = "EXACT_CLOSE>=RHU(prev_close_filled*(1+rate),2)"
    row["limit_threshold"] = rate
    row["limit_price_official_raw"] = ""            # 官方价恒空，不混入
    if lim is None:
        row["limit_price_raw"] = ""; row["limit_price_source"] = ""; row["limit_hit"] = ""
        row["note"] = (row.get("note") or "") + ";prev_close缺失未核实,limit_price_raw不填,不得计数"
    else:
        row["limit_price_raw"] = lim
        row["limit_price_source"] = "derived"
        row["limit_hit"] = int(row["signal_close_adj"] >= lim - 1e-9)
        row["note"] = (row.get("note") or "") + ";limit_price_raw=面板推算derived非官方涨停价,official留空"
        if prev_was_filled:
            row["note"] += ";prev_filled_suspension_unverified"
    return row

def validate_row(row):
    """字段校验: 返回错误列表，空=通过。550原校验(必填/status/计数) + 559来源隔离校验。"""
    e = []
    if list(row.keys()) and set(row) != set(FIELDS): e.append("field_set!=36")
    if row.get("status") not in STATUS: e.append("status枚举外")
    if row.get("count_for_judge") == 1 and (row.get("is_example") == 1
            or str(row.get("entry_date","")) < START): e.append("计数行须非示例且入场>=2026-12-14")
    var = row.get("strategy_variant")
    if var == "EXACT":
        if row.get("limit_price_source") != "derived": e.append("EXACT source须=derived")
        if row.get("limit_price_official_raw") not in ("", None): e.append("官方价字段须留空(混入)")
        lim = derived_limit(row.get("prev_close_adj"), row.get("is_st_pit"))
        if lim is None or row.get("limit_price_raw") in ("", None): e.append("EXACT limit_price_raw未填")
        elif abs(float(row["limit_price_raw"]) - lim) > 1e-9: e.append("limit_price_raw!=推算值")
        elif row.get("limit_hit") != int(row["signal_close_adj"] >= lim - 1e-9): e.append("limit_hit与推算价不一致")
        if row.get("limit_threshold") != (0.05 if row.get("is_st_pit") else 0.10): e.append("limit_threshold!=rate")
    elif var == "A95_W4":
        for k in ("limit_price_raw", "limit_price_source", "limit_price_official_raw"):
            if row.get(k) not in ("", None): e.append(f"A95行{k}须空(防混账)")
    else:
        e.append("strategy_variant枚举外")
    return e

def weekly_t(rows):  # 550冻结口径原样
    by = defaultdict(list)
    for r in rows: by[r["week_id"]].append(r["net_ret"])
    wk = np.array([np.mean(v) for _, v in sorted(by.items())], float)
    if len(wk) < 2: return float("nan"), len(wk)
    sd = wk.std(ddof=1)
    if sd == 0: return (math.inf if wk.mean() > 0 else float("nan")), len(wk)
    return float(wk.mean() / (sd / math.sqrt(len(wk)))), len(wk)

def judge(variant, rows):  # 92/442两套线原样，559不改
    rows = [r for r in rows if r["count_for_judge"] == 1 and r["status"] == "CLOSED"][:50]
    n = len(rows)
    if n < 50: return dict(n=n, verdict="PENDING", mean=None, weekly_t=None, n_weeks=None)
    mean = float(np.mean([r["net_ret"] for r in rows])); t, nw = weekly_t(rows)
    if variant == "A95_W4":
        v = "RETIRE" if mean < 0.005 else ("MAINTAIN" if mean >= 0.01 and t > 2 else "GAP_UNDEFINED")
    elif variant == "EXACT":
        v = "RETIRE" if mean <= 0 else ("MAINTAIN" if mean >= 0.004 and t >= 1.0 else "GAP_UNDEFINED")
    else: raise ValueError(variant)
    return dict(n=n, verdict=v, mean=mean, weekly_t=t, n_weeks=nw)

def synth(weekly_means, per_week=5, with_derived=False):
    rows = []
    for wi, m in enumerate(weekly_means):
        for j in range(per_week):
            r = dict(count_for_judge=1, status="CLOSED", week_id=f"2099-W{wi+1:02d}",
                     net_ret=m + (j - (per_week - 1) / 2) * 0.001)
            if with_derived:
                r.update(limit_price_raw=8.64, limit_price_source="derived", limit_price_official_raw="")
            rows.append(r)
    return rows

def main():
    out = []
    def p(s=""): out.append(s); print(s)
    assert [f for f in FIELDS if f in FIELDS34] == FIELDS34 and len(FIELDS) == 36
    p(f"SCHEMA fields34原序保留=OK fields36={len(FIELDS)} 新增=limit_price_source,limit_price_official_raw(插在limit_price_raw后) ledger_version=559-v2-derived")
    for f in (PANEL, BS):
        p(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
    d = np.load(PANEL, allow_pickle=False)
    O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    bs = np.load(BS, allow_pickle=False); ISST = bs["isST"].astype(bool)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    T, N = C.shape; di = {x: i for i, x in enumerate(days)}
    Cf = C.copy()
    for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
    rate_m = np.where(ISST[1:], 0.05, 0.10)
    lim_m = np.floor(Cf[:-1] * (1 + rate_m) * 100 + 0.5) / 100.0   # lim_m[s-1]=信号日s的推算涨停价
    LU = np.zeros_like(valid)
    LU[1:] = valid[1:] & np.isfinite(Cf[:-1]) & (C[1:] >= lim_m - 1e-9)   # 438 EXACT
    H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
    L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
    H60[:60] = np.nan; L60[:60] = np.nan
    with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf - L60) / (H60 - L60)
    p(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())}")

    def make_row(sg, i, variant, tag):
        en = sg + 1
        ratio = float(O[en, i] / Cf[sg, i]); hit = int(BAND[0] <= ratio <= BAND[1])
        row = {k: "" for k in FIELDS}
        row.update(signal_id=f"{tag}-{days[en]}-{syms[i]}-{variant}", ledger_version="559-v2-derived",
          strategy_variant=variant, is_example=1, count_for_judge=0, signal_date=days[sg],
          entry_date=days[en], symbol=syms[i], is_st_pit=int(ISST[sg, i]),
          prev_close_adj=round(float(Cf[sg-1, i]), 4), signal_close_adj=round(float(Cf[sg, i]), 4),
          signal_ret=round(float(R[sg, i]), 6), prev2_limit_hit=int(LU[sg-1, i]),
          rp60=round(float(rp60[sg, i]), 6), open_ratio=round(ratio, 6),
          band_low=BAND[0], band_high=BAND[1], band_hit=hit, entry_open=round(float(O[en, i]), 4),
          exit_date_planned="next_trading_day_close(en+1,defer_if_limitdown_or_suspended)",
          cost_rate=COST, status="EXAMPLE_DRYRUN",
          week_id=dt.date.fromisoformat(days[en]).strftime("%G-W%V"), recorded_at="dry-run",
          note="dry-run示例非真信号,count_for_judge=0永不入满50判别")
        if variant == "EXACT":
            fill_exact(row, float(Cf[sg-1, i]), prev_was_filled=not np.isfinite(C[sg-1, i]))
        else:
            row.update(limit_rule="A95_R>=0.095", limit_threshold=0.095, limit_hit=1)
        return row

    # 1) 历史220信号(438窗)逐行填充+校验: 证明填充规则在全信号集上可执行且与矩阵推算价逐格一致
    s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    sigs = []
    for t in range(max(2, s0), e0):
        a = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        cand = np.where(a)[0]
        if len(cand):
            op = O[t, cand] / Cf[t-1, cand]
            sigs += [(t - 1, int(i)) for i in cand[(op >= BAND[0]) & (op <= BAND[1])]]
    rows220 = [make_row(sg, i, "EXACT", "DRYRUN559") for sg, i in sigs]
    errs = [validate_row(r) for r in rows220]
    n_pass = sum(1 for e in errs if not e)
    n_src = sum(1 for r in rows220 if r["limit_price_source"] == "derived")
    n_off_blank = sum(1 for r in rows220 if r["limit_price_official_raw"] == "")
    n_matrix_eq = sum(1 for (sg, i), r in zip(sigs, rows220) if abs(r["limit_price_raw"] - lim_m[sg-1, i]) < 1e-9)
    n_close_eq = sum(1 for r in rows220 if abs(r["signal_close_adj"] - r["limit_price_raw"]) < 0.001)
    n_prev_filled = sum(1 for r in rows220 if "prev_filled" in r["note"])
    p(f"FILL220 signals={len(rows220)} signal_days={len(set(sg for sg,_ in sigs))} "
      f"validate_pass={n_pass}/{len(rows220)} source_derived={n_src} official_blank={n_off_blank} "
      f"limit_eq_matrix={n_matrix_eq} close_eq_limit(<0.001)={n_close_eq} prev_filled_flagged={n_prev_filled}")
    assert len(rows220) == 220 and n_pass == 220 and n_src == 220 and n_off_blank == 220 and n_matrix_eq == 220

    # 2) 最新日dry-run(同550信号日): EXACT候选逐行填充 + A95对照行三字段恒空
    en, sg = T - 1, T - 2
    cand = np.where(LU[sg] & ~LU[sg-1] & main & valid[sg] & ~ISST[sg] & (Cf[sg] >= 3)
                    & np.isfinite(rp60[sg]) & (rp60[sg] <= 0.5))[0]
    rows_latest = [make_row(sg, int(i), "EXACT", "EXAMPLE") for i in cand]
    a95 = make_row(sg, int(cand[0]), "A95_W4", "EXAMPLE")
    p(f"LATEST signal={days[sg]} entry={days[en]} exact_cand={len(rows_latest)} "
      f"band_hit={sum(r['band_hit'] for r in rows_latest)} validate_pass={sum(1 for r in rows_latest if not validate_row(r))}/{len(rows_latest)} "
      f"A95对照行三字段空={a95['limit_price_raw']==a95['limit_price_source']==a95['limit_price_official_raw']==''} validate={validate_row(a95)}")
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=FIELDS); w.writeheader()
    w.writerow(rows_latest[0]); w.writerow(a95)
    p("EXAMPLE_ROWS_CSV"); p(buf.getvalue().strip())

    # 3) 取整/边界自测
    unit = [(7.85, 0, 8.64), (10.10, 1, 10.61), (3.00, 0, 3.30), (3.00, 1, 3.15), (6.1932, 0, 6.81)]
    for prev, st, exp in unit:
        got = derived_limit(prev, st); assert got == exp, (prev, st, got, exp)
    assert derived_limit(None, 0) is None and derived_limit(float("nan"), 0) is None and derived_limit(0, 0) is None
    p(f"UNIT rounding_half_up {len(unit)}/{len(unit)} (7.85→8.64, ST 10.10→10.61, 3.00→3.30/3.15, 6.1932→6.81); prev缺失/NaN/0→None不填")

    # 4) 负例: 混入/冒充/篡改必须被校验拒绝
    base = dict(rows_latest[0])
    negs = []
    r = dict(base); r["limit_price_official_raw"] = 8.64; negs.append(("官方价混入", r))
    r = dict(base); r["limit_price_source"] = "official"; negs.append(("source冒充official", r))
    r = dict(base); r["limit_price_source"] = ""; negs.append(("source缺标注", r))
    r = dict(base); r["limit_price_raw"] = round(base["limit_price_raw"] + 0.01, 2); negs.append(("推算价篡改+0.01", r))
    r = dict(a95); r["limit_price_raw"] = 8.64; r["limit_price_source"] = "derived"; negs.append(("A95行填derived混账", r))
    r = dict(base); r["limit_price_raw"] = ""; r["limit_price_source"] = ""; negs.append(("EXACT未填", r))
    for name, r in negs:
        e = validate_row(r); assert e, name
        p(f"NEGATIVE {name} rejected={e}")
    p(f"NEGATIVE_TESTS {len(negs)}/{len(negs)} 全部拒绝")

    # 5) 判别公式不变: 550十组自测, 带derived字段 vs 不带, verdict逐组一致; dry-run行混入计数仍0
    tests = [("A95_W4", [0.012]*9+[0.013], "MAINTAIN"), ("A95_W4", [0.004]*10, "RETIRE"),
             ("A95_W4", [0.007]*10, "GAP_UNDEFINED"), ("A95_W4", [0.04, -0.015]*5, "GAP_UNDEFINED"),
             ("A95_W4", [0.012]*9, "PENDING"), ("EXACT", [0.005]*9+[0.006], "MAINTAIN"),
             ("EXACT", [0.0]*10, "RETIRE"), ("EXACT", [-0.002]*10, "RETIRE"),
             ("EXACT", [0.002]*10, "GAP_UNDEFINED"), ("EXACT", [0.03, -0.02]*5, "GAP_UNDEFINED")]
    for var, wm, exp in tests:
        a, b = judge(var, synth(wm)), judge(var, synth(wm, with_derived=True))
        assert a["verdict"] == b["verdict"] == exp and a["mean"] == b["mean"]
        p(f"JUDGE {var} verdict={a['verdict']} expect={exp} with_derived_fields_same=OK")
    leak = judge("EXACT", rows220 + rows_latest)
    assert leak["n"] == 0 and leak["verdict"] == "PENDING"
    p(f"JUDGE dry-run行({len(rows220)}+{len(rows_latest)})混入计数 n={leak['n']} verdict={leak['verdict']} (442满50线: 净均值>=0.004且周t>=1维持/<=0退役, 未改)")
    p("VERDICT 填充规则就绪: EXACT行limit_price_raw=round_half_up(前收填充*(1+rate),2)+source=derived+official恒空; "
      "220/220历史信号与最新日候选校验全过, 负例全拒, 判别公式不变; 官方涨停价仍本地不可得=未核实, 到手须另立预注册不得替换; 无过线候选")
    open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
