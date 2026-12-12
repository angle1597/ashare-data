#!/usr/bin/env python3
"""1347 北向季度快照版信号可行性: 只核算样本量与时滞, 不回测/不选参.

冷门池D口径逐字沿用51项(r20前40% & amt20最低20% & off60最深20%,
v2主板含退市 PIT剔真实ST 价>=3 上市>=120日), 面板换最新ext版(至2026-12-11).
北向本地0行(1337/51项), 故交叉样本只能算分母上界: 冷门候选数本身,
实际交叉 = 分母 x 北向覆盖率 x 增持占比, 后两项未核实.
披露时滞规则: 季末后第5个北向交易日披露上季末持股(HKEX/SSE/SZSE
2024-04-12公告; 上交所2024-07-26通知, 2024-08-19起执行).
本脚本以A股交易日面板近似北向交易日(港股假期差异未核实), 披露日为近似.
"""
import glob, json, os
from datetime import date
import numpy as np

W = os.path.expanduser("~/workspace/helper942")

def cold_panel():
    d = np.load(f"{W}/cache_full5_v3_ext.npz", allow_pickle=True)
    O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    T, N = C.shape
    bs = np.load(f"{W}/bs_aligned_v3_ext.npz", allow_pickle=True)
    ISST = bs["isST"].astype(bool)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0); Cf = C.copy()
    for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
    bad = np.abs(R) > 0.25
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
    bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
    from numpy.lib.stride_tricks import sliding_window_view as sw
    Hf = np.where(np.isfinite(H), H, Cf)
    hi60 = np.full_like(C, np.nan)
    with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
    elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, el):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(el[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
        return P_
    cold = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
    return days, syms, cold, elig

def main():
    local = sorted(glob.glob(os.path.expanduser("~/workspace/**/north*.parquet"), recursive=True)
                   + glob.glob(os.path.expanduser("~/workspace/**/north*.csv"), recursive=True))
    print(f"LOCAL_NORTH_FILES n={len(local)} {local}")
    for p in ["~/.crawl-tmp/run/north/data", "~/.crawl-tmp/fixes/run/north_q/data"]:
        q = os.path.expanduser(p.replace("~/.crawl", "~/workspace/.crawl"))
        print(f"NORTH_DIR {q} files={len(os.listdir(q)) if os.path.isdir(q) else 'missing'}")
    days, syms, cold, elig = cold_panel()
    T = len(days)
    print(f"DATA ext T={T} N={len(syms)} {days[0]}..{days[-1]}")
    cut = max(i for i, x in enumerate(days) if x <= "2024-08-16")  # 日频披露末日(51项)
    e = T - 1
    cc = cold[cut+1:e+1]
    print(f"QUARTER_ERA {days[cut+1]}..{days[e]} days={e-cut} cold_cand_days={int(cc.sum())} "
          f"distinct_codes={len(np.unique(np.where(cc)[1]))} per_day_med={np.median(cc.sum(1)):.0f} "
          f"per_day_mean={cc.sum(1).mean():.2f} elig_per_day_med={np.median(elig[cut+1:e+1].sum(1)):.0f}")
    # 季末(季内最后交易日)快照: 完整季 2024Q3..2026Q3; 2026Q4未完单列
    q = {}
    for t in range(T):
        key = f"{days[t][:4]}Q{(int(days[t][5:7])-1)//3+1}"
        q[key] = t
    rows = []
    for k in sorted(q):
        t = q[k]
        if days[t] <= "2024-08-16": continue
        disc = t + 5  # 季末后第5个交易日披露(A股日历近似)
        complete = k != "2026Q4"
        overlap = int((cold[t] & cold[disc]).sum()) if disc <= e else None
        rows.append(dict(q=k, qe=days[t], complete=complete,
                         cold_qe=int(cold[t].sum()), elig_qe=int(elig[t].sum()),
                         disc=days[disc] if disc <= e else None,
                         cold_disc=int(cold[disc].sum()) if disc <= e else None,
                         overlap_qe_disc=overlap,
                         lag_cal_days=(date.fromisoformat(days[disc]) - date.fromisoformat(days[t])).days if disc <= e else None))
    for r in rows: print("SNAP", json.dumps(r, ensure_ascii=False))
    comp = [r for r in rows if r["complete"]]
    for name, key in [("cold_qe", "cold_qe"), ("cold_disc", "cold_disc"), ("overlap", "overlap_qe_disc")]:
        v = [r[key] for r in comp]
        print(f"SNAP_SUM {name}: n_quarters={len(v)} total={sum(v)} med={np.median(v):.0f} "
              f"min={min(v)} max={max(v)} mean={np.mean(v):.2f} values={v}")
    codes_qe = set(); codes_disc = set()
    for r in comp:
        t = q[r["q"]]
        codes_qe |= set(np.where(cold[t])[0].tolist())
        codes_disc |= set(np.where(cold[t+5])[0].tolist())
    print(f"SNAP_DISTINCT cold_qe_codes={len(codes_qe)} cold_disc_codes={len(codes_disc)}")
    # 增持信号需相邻两季快照: 首季2024Q3无上一季末快照(上一披露为2024-08-16日频, 口径不齐)
    chg = comp[1:]
    v = [r["cold_disc"] for r in chg]; vo = [r["overlap_qe_disc"] for r in chg]
    print(f"CHANGE_SIGNALS quarters={len(chg)} ({chg[0]['q']}..{chg[-1]['q']}) "
          f"cold_disc_total_upper={sum(v)} med={np.median(v):.0f} overlap_total_upper={sum(vo)} med={np.median(vo):.0f}")
    # 时滞: 季度长度(交易日)与披露后到下季末的间隔
    qlens = [q[comp[i+1]["q"]] - q[comp[i]["q"]] for i in range(len(comp)-1)]
    gaps = [q[comp[i+1]["q"]] - (q[comp[i]["q"]] + 5) for i in range(len(comp)-1)]
    lags = [r["lag_cal_days"] for r in comp]
    print(f"LAG quarter_len_trading_days={qlens} med={np.median(qlens):.0f}")
    print(f"LAG disclosure_lag_trading_days=5(rule) cal_days={lags} med={np.median(lags):.0f}")
    print(f"LAG disc_to_next_qe_trading_days={gaps} med={np.median(gaps):.0f}")
    # 信息年龄: 增持发生在季内任意时点, 披露时距发生 5..(季长+5) 交易日, 中点近似
    ages_lo = [5]*len(qlens); ages_hi = [x+5 for x in qlens]; ages_mid = [(x/2+5) for x in qlens]
    print(f"LAG info_age_at_disclosure_trading_days lo={ages_lo} hi={ages_hi} mid={[round(x,1) for x in ages_mid]} med_mid={np.median(ages_mid):.1f}")
    # 独立样本与功效算术(纯算术, 非数据): 独立单位=季; 8槽填充需每季>=8只
    print(f"FEAS independent_quarters_change={len(chg)} slots8_fill_quarters_cold_disc="
          f"{sum(1 for x in v if x>=8)}/{len(v)} overlap={sum(1 for x in vo if x>=8)}/{len(vo)}")
    for target in (12, 20, 40):
        print(f"FEAS quarters_to_{target}: need_more={target-len(chg)} years_more={(target-len(chg))/4:.1f}")
    # 情景算术(标注假设, 非实测): 覆盖率x增持占比乘子
    for mult in (1.0, 0.5, 0.25):
        print(f"SCENARIO_ASSUMED mult={mult} cross_per_quarter_med={np.median(v)*mult:.1f} total={sum(v)*mult:.0f} (假设乘子, 未核实)")
    # 变体口径: 披露后整季沿用上季北向增减标记, 配每日冷门候选(标记年龄5..~65交易日)
    # 样本须按 代码x季 去重, 同一代码同季多次入冷门只算1个独立标记观测
    tot_days = tot_cq = 0; per_q = []
    for i, r in enumerate(chg):
        a = q[r["q"]] + 5
        b = (q[chg[i+1]["q"]] + 5 - 1) if i+1 < len(chg) else e
        seg = cold[a:b+1]
        cq = len(np.unique(np.where(seg)[1]))
        per_q.append((r["q"], days[a], days[b], b-a+1, int(seg.sum()), cq))
        tot_days += int(seg.sum()); tot_cq += cq
    for x in per_q: print("CARRY_WINDOW", json.dumps(x, ensure_ascii=False))
    print(f"CARRY_SUM quarters={len(per_q)} cold_cand_days={tot_days} code_quarters={tot_cq} "
          f"code_quarters_per_quarter_med={np.median([x[5] for x in per_q]):.0f} values={[x[5] for x in per_q]}")
    print("NO_NORTH_DATA: 北向0行, 覆盖率/增持占比/实际交叉样本未核实; 以上均为冷门分母上界, 未回测未选参")

if __name__ == "__main__":
    main()
