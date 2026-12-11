#!/usr/bin/env python3
"""449 EXACT+A95 parallel paper recorder: field freeze + validation/dedup/
dual-ledger/50-trade judge self-tests on synthetic data. Paper only, no orders.
Background numbers copied from 442 output.txt (source: 438 via gh_pat).
Synthetic numbers below are unit-test fixtures, NOT market results."""
import math, random, statistics as st
from dataclasses import dataclass, field

# ---- frozen background (442, verbatim values) ----
HIST = dict(signals=220, signal_days=169, ntr_med=140, weeks=303,
            fin025=(3.8403,2.9044,5.1266), fin05=(2.7787,2.1006,3.7106),
            fin1=(1.4513,1.0965,1.9423), mdd=(-0.2839,-0.3045,-0.3821),
            ev_mean=0.0135, ev_net05=0.0085, ev_med=0.0070, win=0.555, sd=0.0651,
            seg1=(86,57,2.1554,0.0197), seg2=(134,83,1.2944,0.0013),
            weekly_t_exact=0.99, weekly_t_a95=1.31, ew_fin=1.3380, ew_mdd=-0.3055)
COSTS = (0.0025, 0.005, 0.01)          # main judge cost = 0.5%
MAINTAIN_NET, MAINTAIN_T = 0.004, 1.00  # 442: net_mean05>=+0.40% and weekly_t>=1.00

TRADE_FIELDS = ["trade_id","arm","signal_id","entry_date","code","prev_close",
  "open_ratio","entry_price","rp60","is_st_tminus1","lu_def","seed","n_candidates",
  "selected","skip_reason","shared_signal","a95_only","exact_only","shares",
  "notional","exit_date","exit_price","exit_deferred_days","gross_ret",
  "net_ret_025","net_ret_05","net_ret_1","status"]
WEEKLY_FIELDS = ["week_end","arm","nav_025","nav_05","nav_1","weekly_ret_05",
  "ew_weekly_ret","weekly_excess_05","n_closed_cum","n_open"]
JUDGE_FIELDS = ["read_stage","read_date","n_exact_closed","n_a95_closed",
  "exact_net_mean_05","exact_weekly_t_vs_ew","n_weeks","exact_nav_05","a95_nav_05",
  "nav_ratio_exact_a95","net_mean_diff_exact_a95","weekly_excess_diff_t",
  "a95_only_n","a95_only_net_mean_05","verdict","disadvantage_flag"]

def net_ret(gross, cost): return gross - cost   # 442/438: net05 = mean-0.005

def validate_trade(r):
    """Return list of errors; empty = valid. r: dict with TRADE_FIELDS subset."""
    e = []
    if r.get("arm") not in ("EXACT","A95"): e.append("arm")
    if not (0.96 <= r.get("open_ratio",0) <= 0.97): e.append("open_ratio_band")
    if r.get("rp60",1) > 0.5: e.append("rp60")
    if r.get("prev_close",0) < 3: e.append("prev_close_lt3")
    if r.get("is_st_tminus1") != 0: e.append("st_tminus1")
    if r.get("seed") in (None,""): e.append("seed_unregistered")  # 442: no seed, no start
    if r.get("shares",0) % 100 or r.get("shares",0) <= 0: e.append("lot100")
    if r.get("notional",1e9) > 10000: e.append("notional_gt_1w")
    if r.get("status") == "closed":
        if not r.get("exit_date") or r["exit_date"] <= r["entry_date"]: e.append("exit_le_entry_T1")
        g = r["exit_price"]/r["entry_price"] - 1
        if abs(g - r["gross_ret"]) > 1e-9: e.append("gross_mismatch")
        for c,k in zip(COSTS,("net_ret_025","net_ret_05","net_ret_1")):
            if abs(net_ret(g,c) - r[k]) > 1e-9: e.append(f"net_mismatch_{k}")
    if r.get("a95_only") and r.get("arm") != "A95": e.append("a95_only_arm")
    if r.get("exact_only") and r.get("arm") != "EXACT": e.append("exact_only_arm")
    if r.get("shared_signal") and (r.get("a95_only") or r.get("exact_only")): e.append("shared_vs_only")
    return e

def dedup_signals(rows):
    """rows: dicts arm/entry_date/code. Drop exact (arm,date,code) dups keep-first;
    tag shared/a95_only/exact_only by (date,code) presence across arms.
    Cross-arm same (date,code) is ONE signal_id, two arm-records: each arm counts
    its own trade, but comparison stats must treat them as paired, not independent."""
    seen, out, dup = set(), [], 0
    for r in rows:
        k = (r["arm"], r["entry_date"], r["code"])
        if k in seen: dup += 1; continue
        seen.add(k); out.append(dict(r))
    by_sig = {}
    for r in out: by_sig.setdefault((r["entry_date"],r["code"]), set()).add(r["arm"])
    for r in out:
        arms = by_sig[(r["entry_date"],r["code"])]
        r["signal_id"] = f"{r['entry_date']}_{r['code']}"
        r["shared_signal"] = int(len(arms) == 2)
        r["a95_only"] = int(arms == {"A95"}); r["exact_only"] = int(arms == {"EXACT"})
    return out, dup

def select_daily(cands, arm, seed, free_from, entry_date):
    """One position per arm, sequential free=exit+1 (442). Busy -> all skipped_busy.
    Free + multi-candidate -> seeded random pick exactly 1, rest not_selected.
    Same seed sequence口径 both arms; seed must be pre-registered (non-empty)."""
    if seed in (None,""): raise ValueError("seed_unregistered_no_start")
    pool = sorted([c for c in cands if c["arm"]==arm and c["entry_date"]==entry_date],
                  key=lambda c: c["code"])
    if not pool: return None, []
    if free_from and entry_date < free_from:
        return None, [(c,"skipped_busy") for c in pool]
    pick = random.Random(f"{seed}|{entry_date}|{arm}").choice(pool) if len(pool)>1 else pool[0]
    return pick, [(c,"not_selected") for c in pool if c is not pick]

@dataclass
class ArmLedger:
    arm: str; nav: dict = field(default_factory=lambda:{c:1.0 for c in COSTS})
    closed: list = field(default_factory=list)   # net_ret_05 in exit order
    a95_only_closed: list = field(default_factory=list)
    def close_trade(self, gross, a95_only=0):
        for c in COSTS: self.nav[c] *= (1 + net_ret(gross,c))
        self.closed.append(net_ret(gross,0.005))
        if a95_only: self.a95_only_closed.append(net_ret(gross,0.005))
    @property
    def net_mean05(self): return st.mean(self.closed) if self.closed else None

def weekly_stats(arm_weekly, ew_weekly):
    """Paired weeks only. excess=arm-ew; t=mean/(sd_ddof1/sqrt(n)); n<2 or sd=0 -> None."""
    if len(arm_weekly) != len(ew_weekly): raise ValueError("week_misalign")
    ex = [a-e for a,e in zip(arm_weekly,ew_weekly)]
    if len(ex) < 2 or st.pstdev(ex) == 0: return ex, None
    return ex, st.mean(ex)/(st.stdev(ex)/math.sqrt(len(ex)))

def judge(n_exact, net_mean05, weekly_t, stage=50):
    """442判据逐项: stage in {50,100}; before stage record-only (no optional stopping)."""
    if stage not in (50,100): raise ValueError("stage")
    if n_exact < stage: return "RECORD_ONLY"
    if net_mean05 is None or weekly_t is None: return "INSUFFICIENT_DATA_NO_READ"
    if net_mean05 >= MAINTAIN_NET and weekly_t >= MAINTAIN_T:
        return "MAINTAIN_TO_100" if stage==50 else "MAINTAIN"
    if net_mean05 <= 0 or weekly_t <= 0: return "RETIRE"
    return "INCONCLUSIVE_EXTEND_100" if stage==50 else "RETIRE"  # 100未达维持线退役

def compare(exact, a95, exact_excess, a95_excess):
    diffs = [a-b for a,b in zip(exact_excess,a95_excess)]
    dt = (st.mean(diffs)/(st.stdev(diffs)/math.sqrt(len(diffs)))
          if len(diffs)>=2 and st.pstdev(diffs)>0 else None)
    nd = exact.net_mean05 - a95.net_mean05
    return dict(net_mean_diff=nd, weekly_excess_diff_t=dt,
                nav_ratio=exact.nav[0.005]/a95.nav[0.005],
                a95_only_n=len(a95.a95_only_closed),
                a95_only_net_mean=(st.mean(a95.a95_only_closed) if a95.a95_only_closed else None),
                disadvantage_flag=int(nd < 0 and dt is not None and dt < 0))  # 只记劣势,不退役

# ---------------- synthetic self-tests ----------------
def main():
    h = HIST
    print("SRC442 helper-0647/442_exact_prereg report.md+output.txt (438 via gh_pat); 本项无新回测,合成样本仅自测")
    print(f"HIST_EXACT signals={h['signals']} signal_days={h['signal_days']} ntr_med={h['ntr_med']} weeks={h['weeks']} window=2021-01-04..2026-11-27 panel=2020-09-28..2026-12-08 N=3446")
    for c,k in zip(("0.25%","0.5%","1%"),("fin025","fin05","fin1")):
        print(f"HIST_EXACT cost={c} FIN med={h[k][0]} p10={h[k][1]} p90={h[k][2]} MDDmed={h['mdd'][('fin025','fin05','fin1').index(k)]}")
    print(f"HIST_EXACT event n=220 mean=+{h['ev_mean']} net05=+{h['ev_net05']} med=+{h['ev_med']} win={h['win']} sd={h['sd']}")
    print(f"HIST_EXACT segment2021-23 signals={h['seg1'][0]} ntr_med={h['seg1'][1]} fin0.5%med={h['seg1'][2]} net05=+{h['seg1'][3]}")
    print(f"HIST_EXACT segment2024-26 signals={h['seg2'][0]} ntr_med={h['seg2'][1]} fin0.5%med={h['seg2'][2]} net05=+{h['seg2'][3]}")
    print(f"HIST weekly_t_EXACT med={h['weekly_t_exact']} A95 med={h['weekly_t_a95']} EW terminal={h['ew_fin']} mdd={h['ew_mdd']} yearly=未核实 random_control=未核实")
    print("SCHEMA trade_fields=" + ",".join(TRADE_FIELDS))
    print("SCHEMA weekly_fields=" + ",".join(WEEKLY_FIELDS))
    print("SCHEMA judge_fields=" + ",".join(JUDGE_FIELDS))
    print("RULE maintain net_mean05>=+0.40% AND weekly_t>=1.00 | retire net<=0 OR t<=0 | else extend100,100未达维持退役 | A95终值3.6591不沿用")

    # T1 dedup + shared/only tagging
    rows = [dict(arm=a,entry_date="2026-12-14",code=c)
            for a,cs in (("EXACT",["000001","000002"]),("A95",["000001","000002","000003"]))
            for c in cs] + [dict(arm="EXACT",entry_date="2026-12-14",code="000001")]
    out, dup = dedup_signals(rows)
    assert dup==1 and len(out)==5
    assert sum(r["shared_signal"] for r in out)==4
    assert [r["code"] for r in out if r["a95_only"]]==["000003"]
    assert not any(r["exact_only"] for r in out)
    print(f"TEST dedup PASS dup_dropped={dup} kept={len(out)} shared_records=4 a95_only=000003 exact_only=0")

    # T2 daily selection: seeded pick-1 + busy skip + seed gate
    pick, rest = select_daily(out,"A95",seed="PREREG_SEED_TBD",free_from="2026-12-14",entry_date="2026-12-14")
    pick2, _ = select_daily(out,"A95",seed="PREREG_SEED_TBD",free_from="2026-12-14",entry_date="2026-12-14")
    assert pick["code"]==pick2["code"] and len(rest)==2
    busy, skipped = select_daily(out,"EXACT",seed="S",free_from="2026-12-16",entry_date="2026-12-14")
    assert busy is None and all(s=="skipped_busy" for _,s in skipped)
    try: select_daily(out,"EXACT",seed="",free_from=None,entry_date="2026-12-14"); assert False
    except ValueError: pass
    print(f"TEST select PASS seeded_pick={pick['code']} reproducible=1 not_selected={len(rest)} busy_skipped={len(skipped)} seed_gate=reject_empty")

    # T3 validation accepts good, rejects band/ST/net errors
    good = dict(arm="EXACT",open_ratio=0.965,rp60=0.4,prev_close=10.0,is_st_tminus1=0,
                seed="S",shares=900,notional=8685.0,entry_date="2026-12-14",
                exit_date="2026-12-15",entry_price=9.65,exit_price=9.843,
                gross_ret=9.843/9.65-1,status="closed",a95_only=0,exact_only=0,shared_signal=1)
    for c,k in zip(COSTS,("net_ret_025","net_ret_05","net_ret_1")): good[k]=good["gross_ret"]-c
    assert validate_trade(good)==[]
    bad = dict(good,open_ratio=0.98,is_st_tminus1=1,net_ret_05=0.0)
    errs = validate_trade(bad); assert {"open_ratio_band","st_tminus1","net_mismatch_net_ret_05"} <= set(errs)
    print(f"TEST validate PASS good_errors=0 bad_errors={','.join(sorted(errs))}")

    # T4 dual ledger + weekly excess/t (synthetic grosses)
    ex, a95 = ArmLedger("EXACT"), ArmLedger("A95")
    for g in (0.02,-0.01,0.03): ex.close_trade(g)
    for g,only in ((0.02,0),(-0.01,0),(0.03,0),(-0.04,1)): a95.close_trade(g,a95_only=only)
    exp_ex = 1.015*0.985*1.025; exp_a95 = exp_ex*0.955
    assert abs(ex.nav[0.005]-exp_ex)<1e-12 and abs(a95.nav[0.005]-exp_a95)<1e-12
    arm_w, ew_w = [0.015,-0.015,0.025,0.0],[0.005,0.005,-0.005,0.0]
    excess, t = weekly_stats(arm_w,ew_w)
    assert all(abs(a-b)<1e-12 for a,b in zip(excess,[0.01,-0.02,0.03,0.0]))
    print(f"TEST dual_ledger PASS nav05_exact={ex.nav[0.005]:.6f} nav05_a95={a95.nav[0.005]:.6f} "
          f"nav025_exact={ex.nav[0.0025]:.6f} nav1_exact={ex.nav[0.01]:.6f} start=1.0000_each")
    print(f"TEST weekly PASS excess={[round(x,4) for x in excess]} weekly_t={t:.4f} n_weeks=4")
    cmp_ = compare(ex,a95,excess,[0.01,-0.02,0.03,-0.045])
    print(f"TEST compare PASS net_mean_diff={cmp_['net_mean_diff']:+.6f} excess_diff_t={cmp_['weekly_excess_diff_t']:.4f} "
          f"nav_ratio={cmp_['nav_ratio']:.6f} a95_only_n={cmp_['a95_only_n']} a95_only_net={cmp_['a95_only_net_mean']:+.4f} disadvantage={cmp_['disadvantage_flag']}")

    # T5 judge: all branches incl. boundaries + record-only + 100
    cases = [(49,0.02,3.0,50,"RECORD_ONLY"),(50,0.004,1.00,50,"MAINTAIN_TO_100"),
             (50,0.005,1.2,50,"MAINTAIN_TO_100"),(50,0.0,2.0,50,"RETIRE"),
             (50,-0.001,2.0,50,"RETIRE"),(50,0.01,0.0,50,"RETIRE"),
             (50,0.01,-0.1,50,"RETIRE"),(50,0.002,0.5,50,"INCONCLUSIVE_EXTEND_100"),
             (50,0.01,0.5,50,"INCONCLUSIVE_EXTEND_100"),(50,0.002,2.0,50,"INCONCLUSIVE_EXTEND_100"),
             (100,0.002,0.5,100,"RETIRE"),(100,0.005,1.2,100,"MAINTAIN"),
             (50,0.005,None,50,"INSUFFICIENT_DATA_NO_READ")]
    for n,nm,wt,stage,want in cases:
        got = judge(n,nm,wt,stage); assert got==want,(n,nm,wt,stage,got,want)
        print(f"TEST judge n={n} net={nm} t={wt} stage={stage} -> {got}")
    print(f"TEST judge PASS branches={len(cases)}/{len(cases)} (maintain/retire_net/retire_t/inconclusive/record_only/100/insufficient)")
    print("ALL_TESTS PASS synthetic_only=1 paper_only=1 no_orders=1")

if __name__ == "__main__":
    main()
