#!/usr/bin/env python3
"""550 W4判别台账就绪核验 dry-run（只记录不调参，不下单）。
判据出处: 同目录上层 HELPER_TODO_push.md 第92项(A95/W4)与第442项(EXACT)原文，
两套判据不得混用（见 report.md）。面板最新日做候选漏斗+示例行，示例不计入判别。
合成50笔仅验判别公式可计算，非真信号、非收益证据。"""
import csv, hashlib, io, math, os
import numpy as np
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TODO = os.path.join(os.path.dirname(HERE), "HELPER_TODO_push.md")
W = os.path.expanduser("~/workspace/18w-work")
PANEL, BS = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
START = "2026-12-14"          # 只记录此日起新信号
COST = 0.005                  # 往返打包成本，逐笔 net = gross - COST
BAND = (0.96, 0.97)           # 开盘/信号日收盘，闭区间，09:25竞价判定，错过不追
RP60_MAX, PRICE_MIN = 0.5, 3.0

FIELDS = ["signal_id","ledger_version","strategy_variant","is_example","count_for_judge",
 "signal_date","entry_date","symbol","is_st_pit","prev_close_adj","signal_close_adj",
 "signal_ret","limit_rule","limit_threshold","limit_price_raw","limit_hit",
 "prev2_limit_hit","rp60","open_ratio","band_low","band_high","band_hit","entry_open",
 "exit_date_planned","exit_date_actual","exit_close","gross_ret","cost_rate","net_ret",
 "exit_deferred","status","week_id","recorded_at","note"]
# status枚举: CANDIDATE(盘前候选)/NO_BAND(开盘不在带,不计数)/OPEN(入带待离场)/
# CLOSED(已离场,可计数)/DEFERRED(跌停/停牌顺延)/EXAMPLE_DRYRUN(示例,永不计数)

def weekly_t(rows):
    """周t冻结口径: 按exit_date的ISO周分组, 周值=该周已平仓计数笔net_ret均值,
    t=mean(周值)/(sd(周值,ddof=1)/sqrt(周数)); 周数<2或sd=0时不可判(nan, sd=0且均值>0记+inf)。"""
    by = defaultdict(list)
    for r in rows: by[r["week_id"]].append(r["net_ret"])
    wk = np.array([np.mean(v) for _, v in sorted(by.items())], float)
    if len(wk) < 2: return float("nan"), len(wk)
    sd = wk.std(ddof=1)
    if sd == 0: return (math.inf if wk.mean() > 0 else float("nan")), len(wk)
    return float(wk.mean() / (sd / math.sqrt(len(wk)))), len(wk)

def judge(variant, rows):
    """只取前50笔已平仓且count_for_judge=1者判别; 满50即判, 不等更多笔稀释。"""
    rows = [r for r in rows if r["count_for_judge"] == 1 and r["status"] == "CLOSED"][:50]
    n = len(rows)
    if n < 50: return dict(n=n, verdict="PENDING", mean=None, weekly_t=None, n_weeks=None)
    mean = float(np.mean([r["net_ret"] for r in rows])); t, nw = weekly_t(rows)
    if variant == "A95_W4":      # 第92项
        v = "RETIRE" if mean < 0.005 else ("MAINTAIN" if mean >= 0.01 and t > 2 else "GAP_UNDEFINED")
    elif variant == "EXACT":     # 第442项
        v = "RETIRE" if mean <= 0 else ("MAINTAIN" if mean >= 0.004 and t >= 1.0 else "GAP_UNDEFINED")
    else: raise ValueError(variant)
    return dict(n=n, verdict=v, mean=mean, weekly_t=t, n_weeks=nw)

def synth(weekly_means, per_week=5):
    """合成行: 每周per_week笔, 周内±0.001交替(周均值不变)。仅验公式。"""
    rows = []
    for wi, m in enumerate(weekly_means):
        for j in range(per_week):
            rows.append(dict(count_for_judge=1, status="CLOSED",
                             week_id=f"2099-W{wi+1:02d}", net_ret=m + (j - (per_week - 1) / 2) * 0.001))
    return rows

def main():
    out = []
    def p(s=""): out.append(s); print(s)
    todo = open(TODO, encoding="utf-8").read().splitlines()
    l92 = next(x for x in todo if x.startswith("92. "))
    l442 = next(x for x in todo if x.startswith("442. "))
    assert "满50笔净均值<0.005退役、≥0.01且周t>2维持观察" in l92
    assert "满50笔维持线净均值≥+0.40%且周t≥1.00、≤0退役" in l442
    p("CRITERIA_92_A95 " + l92); p("CRITERIA_442_EXACT " + l442)
    p("CRITERIA_NOTE 两套判据不同: 92=A95(W4中心格)退役<0.005/维持>=0.01且周t>2; "
      "442=EXACT维持>=0.004且周t>=1.0/退役<=0; 中间区原判据未规定=GAP_UNDEFINED不升级不自创动作")
    for f in (PANEL, BS):
        p(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
    d = np.load(PANEL, allow_pickle=False)
    O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    bs = np.load(BS, allow_pickle=False); ISST = bs["isST"].astype(bool)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    T, N = C.shape
    Cf = C.copy()
    for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    LU95 = valid & (R >= 0.095)   # A95涨停代理(历史W4口径)
    main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
    H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
    for t in range(60, T):
        H60[t] = np.nanmax(H[t-59:t+1], 0); L60[t] = np.nanmin(L[t-59:t+1], 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        rp60 = (Cf - L60) / (H60 - L60)
    en = T - 1; sg = en - 1       # 面板最新日作入场日dry-run, 信号日=前一交易日
    cand = np.where(LU95[sg] & ~LU95[sg-1] & main & valid[sg] & ~ISST[sg]
                    & (Cf[sg] >= PRICE_MIN) & np.isfinite(rp60[sg]) & (rp60[sg] <= RP60_MAX))[0]
    ratios = O[en, cand] / Cf[sg, cand] if len(cand) else np.array([])
    band = cand[(ratios >= BAND[0]) & (ratios <= BAND[1])] if len(cand) else cand
    p(f"PANEL {days[0]}..{days[-1]} T={T} N={N} latest_entry_dryrun={days[en]} signal_day={days[sg]}")
    p(f"FUNNEL main={int(main.sum())} cand_A95={len(cand)} band_hit={len(band)} "
      f"(open_ratio in [{BAND[0]},{BAND[1]}]); 12-10/11及以后日线不在面板, 未核实不编")
    p("EXACT_NOTE 面板为复权价, EXACT需未复权昨收/涨停价(limit_price_raw)原始价源; "
      "本地面板无此字段=未核实, 12-14前未接入则EXACT账只记候选不判别, 禁用复权价冒充精确涨停")
    # 示例行: 最新日首个候选(按代码序), 明确示例/不计数; 无候选则报错而非编造
    assert len(cand), "latest day no candidate"
    i = int(cand[0]); ratio = float(O[en, i] / Cf[sg, i]); hit = int(BAND[0] <= ratio <= BAND[1])
    import datetime as dt
    wk = dt.date.fromisoformat(days[en]).strftime("%G-W%V")
    ex = dict(signal_id=f"EXAMPLE-{days[en]}-{syms[i]}-A95", ledger_version="550-v1",
      strategy_variant="A95_W4", is_example=1, count_for_judge=0, signal_date=days[sg],
      entry_date=days[en], symbol=syms[i], is_st_pit=int(ISST[sg, i]),
      prev_close_adj=round(float(Cf[sg-1, i]), 4), signal_close_adj=round(float(Cf[sg, i]), 4),
      signal_ret=round(float(R[sg, i]), 6), limit_rule="A95_R>=0.095", limit_threshold=0.095,
      limit_price_raw="", limit_hit=1, prev2_limit_hit=int(LU95[sg-1, i]),
      rp60=round(float(rp60[sg, i]), 6), open_ratio=round(ratio, 6),
      band_low=BAND[0], band_high=BAND[1], band_hit=hit, entry_open=round(float(O[en, i]), 4),
      exit_date_planned="next_trading_day_close(en+1,defer_if_limitdown_or_suspended)",
      exit_date_actual="", exit_close="", gross_ret="", cost_rate=COST, net_ret="",
      exit_deferred="", status="EXAMPLE_DRYRUN", week_id=wk,
      recorded_at="dry-run", note="示例非真信号:面板最新日dry-run,入场日在12-14判别起点前,count_for_judge=0永不入满50判别")
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=FIELDS)
    w.writeheader(); w.writerow(ex)
    p(f"LEDGER_TEMPLATE_HEADER fields={len(FIELDS)}"); p(buf.getvalue().strip())
    with open(os.path.join(HERE, "ledger_template.csv"), "w", newline="", encoding="utf-8") as f:
        f.write(",".join(FIELDS) + "\n")
    req = [k for k in FIELDS if k not in ("limit_price_raw","exit_date_actual","exit_close",
           "gross_ret","net_ret","exit_deferred")]
    missing = [k for k in req if ex[k] == ""]
    assert not missing, missing
    p(f"EXAMPLE_ROW_CHECK required_filled={len(req)}/{len(req)} missing={missing} band_hit={hit} "
      f"status={ex['status']} count_for_judge=0")
    # 判别公式合成自测(50笔=10周x5笔)
    tests = [
      ("A95_W4", synth([0.012]*9+[0.013]), "MAINTAIN"),
      ("A95_W4", synth([0.004]*10), "RETIRE"),
      ("A95_W4", synth([0.007]*10), "GAP_UNDEFINED"),
      ("A95_W4", synth([0.04, -0.015]*5), "GAP_UNDEFINED"),   # 均值>=0.01但周t<=2
      ("A95_W4", synth([0.012]*9), "PENDING"),                  # 45笔未满
      ("EXACT", synth([0.005]*9+[0.006]), "MAINTAIN"),
      ("EXACT", synth([0.0]*10), "RETIRE"),
      ("EXACT", synth([-0.002]*10), "RETIRE"),
      ("EXACT", synth([0.002]*10), "GAP_UNDEFINED"),
      ("EXACT", synth([0.03, -0.02]*5), "GAP_UNDEFINED"),       # 均值>=0.004但周t<1
    ]
    for var, rows, exp in tests:
        r = judge(var, rows)
        p(f"SELFTEST {var} n={r['n']} mean={r['mean']} weekly_t={r['weekly_t']} "
          f"n_weeks={r['n_weeks']} verdict={r['verdict']} expect={exp}")
        assert r["verdict"] == exp, (var, r, exp)
    # 示例行混入不得改变计数
    assert judge("A95_W4", [dict(ex, status="CLOSED")])["n"] == 0
    p("SELFTEST example_excluded_from_judge=OK")
    p(f"READY A95记录器就绪(字段{len(FIELDS)}/判别公式/退役线写死,自测{len(tests)}/{len(tests)}); "
      f"EXACT字段就绪但limit_price_raw原始价源未核实; {START}起只记录不调参,满50笔按各自判据判,中间区不升级")
    open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
