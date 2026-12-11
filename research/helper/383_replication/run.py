#!/usr/bin/env python3
"""383 全库独立复核: 3个已✅且终值中位>=1.8倍项目换种子重跑.
421_w4_stop A臂 0.5% med=3.6525 (seed 399000, NSIM=5000)
423_w4_pool_overlap 合并50/50 rebal 0.5% med=2.8976 (seeds 0..29)
425_cold_fin B臂 0.5% med=2.082 (seeds 0..29)
方法: 原run.py经gh_pat.py get-file从angle1597/ashare-data拉取(orig/*_run.py,
与本地stage版逐字节一致); 仅两处机械补丁: (1) allow_pickle=True->False
(npz内为数值/unicode数组, 无需unpickle); (2) 种子整体偏移offset.
offset=0为原种子先验复现(应与原output逐数一致), offset=100000/200000/300000
为3组新种子. 其余代码/数据/口径不动. Paper only, 不推仓.
"""
import json, os, re, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OFFSETS = [0, 100000, 200000, 300000]
ITEMS = ["421_w4_stop", "423_w4_pool_overlap", "425_cold_fin"]

def patch(item, src, off):
    n_pickle = src.count("allow_pickle=True")
    src = src.replace("allow_pickle=True", "allow_pickle=False")
    if item == "421_w4_stop":
        assert src.count("default_rng(399000)") == 1
        src = src.replace("default_rng(399000)", f"default_rng({399000+off})")
        src = src.replace("seed=399000", f"seed={399000+off}")
    elif item == "423_w4_pool_overlap":
        assert src.count("rng = np.random.default_rng(k)") == 1
        assert src.count("w4_trades(S, E, k, w4_sig)") == 1
        src = src.replace("rng = np.random.default_rng(k)",
                          f"rng = np.random.default_rng(k+{off})")
        src = src.replace("w4_trades(S, E, k, w4_sig)",
                          f"w4_trades(S, E, k+{off}, w4_sig)")
    elif item == "425_cold_fin":
        assert src.count("rngc=np.random.default_rng(k)") == 1
        src = src.replace("rngc=np.random.default_rng(k)",
                          f"rngc=np.random.default_rng(k+{off})")
    assert "allow_pickle=True" not in src
    return src, n_pickle

def grab(pat, text, cast=float):
    m = re.search(pat, text)
    return cast(m.group(1)) if m else None

def parse(item, out):
    r = {}
    if item == "421_w4_stop":
        for arm in ("A_close", "B_open", "C_stop3"):
            line = next((l for l in out.splitlines()
                         if l.startswith(f"FULL {arm} ")), "")
            r[arm] = dict(
                med05=grab(r"fin0\.5% med=([\d.]+)", line),
                p10=grab(r"fin0\.5% med=[\d.]+ p10=([\d.]+)", line),
                p90=grab(r"fin0\.5% med=[\d.]+ p10=[\d.]+ p90=([\d.]+)", line),
                mdd=grab(r"MDDmed05=(-?[\d.]+)", line),
                wt=grab(r"weekly_t_vs_EW_med=(-?[\d.]+)", line))
        r["paired_C_vs_A_wt"] = grab(
            r"PAIRED C_stop3_vs_A_close .*weekly_t=(-?[\d.]+)", out)
        r["paired_B_vs_A_wt"] = grab(
            r"PAIRED B_open_vs_A_close .*weekly_t=(-?[\d.]+)", out)
    elif item == "423_w4_pool_overlap":
        for tag, pat in [("merged_rebal", r"MERGED50 cost=0\.005 rebal med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-?[\d.]+)"),
                         ("merged_bh", r"MERGED50 cost=0\.005 bh med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-?[\d.]+)"),
                         ("leg_cold", r"LEG cost=0\.005 cold_clean med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-?[\d.]+)"),
                         ("leg_W4", r"LEG cost=0\.005 W4 med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-?[\d.]+)")]:
            m = re.search(pat, out)
            r[tag] = dict(zip(("med05", "p10", "p90", "mdd"),
                              map(float, m.groups()))) if m else None
        r["corr_pearson_med"] = grab(r"CORR daily005 pearson_med=(-?[\d.]+)", out)
        r["seg_2123"] = grab(r"SEG merged_rebal005 2021-23 factor_med=([\d.]+)", out)
        r["seg_2426"] = grab(r"SEG merged_rebal005 2024-26 factor_med=([\d.]+)", out)
        r["weekly_t"] = None  # 423原脚本无周t输出(报告引413), 本项不另算
    elif item == "425_cold_fin":
        for arm in ("clean_A_none", "clean_B_latest_nonloss",
                    "clean_C_two_profit", "clean_RAND_ELIG"):
            line = next((l for l in out.splitlines()
                         if l.startswith(f"FULL {arm} ") and "cost=0.5%" in l), "")
            r[arm] = dict(med05=grab(r"med=([\d.]+)", line),
                          p10=grab(r"p10=([\d.]+)", line),
                          p90=grab(r"p90=([\d.]+)", line),
                          mdd=grab(r"mdd_med=(-?[\d.]+)", line))
        r["wt_B_vs_EQW"] = grab(
            r"WEEKLY clean_B_latest_nonloss vs EQW: n=\d+ mean_diff=[-\d.]+ t=(-?[\d.]+)", out)
        r["wt_B_vs_A"] = grab(
            r"PAIRED_WEEKLY clean_B_latest_nonloss minus clean_A_none: n=\d+ mean_diff=[-\d.]+ t=(-?[\d.]+)", out)
        r["wt_C_vs_B"] = grab(
            r"PAIRED_WEEKLY clean_C_two_profit minus clean_B_latest_nonloss: n=\d+ mean_diff=[-\d.]+ t=(-?[\d.]+)", out)
    return r

KEY = {"421_w4_stop": ("A_close", 3.6525, -0.3312, 1.25),
       "423_w4_pool_overlap": ("merged_rebal", 2.8976, -0.1908, None),
       "425_cold_fin": ("clean_B_latest_nonloss", 2.082, -0.215, 0.72)}

def main():
    t0 = time.time()
    os.makedirs(os.path.join(HERE, "patched"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    results = {}
    for item in ITEMS:
        meta = json.load(open(os.path.join(HERE, "orig", f"{item}.json")))
        src = open(os.path.join(HERE, "orig", f"{item}_run.py")).read()
        print(f"ITEM {item} repo_blob_sha={meta['sha']} status={meta['status']} "
              f"orig_allow_pickle_true_count={src.count('allow_pickle=True')}", flush=True)
        results[item] = {}
        for off in OFFSETS:
            patched, n_pickle = patch(item, src, off)
            pf = os.path.join(HERE, "patched", f"{item}_off{off}.py")
            open(pf, "w").write(patched)
            ts = time.time()
            p = subprocess.run([sys.executable, pf], capture_output=True,
                               text=True, timeout=1200)
            el = time.time() - ts
            open(os.path.join(HERE, "logs", f"{item}_off{off}.log"), "w").write(
                p.stdout + "\n[STDERR]\n" + p.stderr)
            assert p.returncode == 0, (item, off, p.stderr[-2000:])
            r = parse(item, p.stdout)
            results[item][off] = r
            key, orig_med, orig_mdd, orig_wt = KEY[item]
            print(f"RUN {item} offset={off} elapsed={el:.1f}s parsed={json.dumps(r)}",
                  flush=True)
    print("\n=== SUMMARY (0.5% cost; offset0=原种子, 其余3组新种子) ===")
    for item in ITEMS:
        key, orig_med, orig_mdd, orig_wt = KEY[item]
        meds = [results[item][o][key]["med05"] for o in OFFSETS]
        mdds = [results[item][o][key]["mdd"] for o in OFFSETS]
        new = np.array(meds[1:], float); newm = np.array(mdds[1:], float)
        print(f"SUMMARY {item} key={key} orig_med={orig_med} "
              f"med_by_offset={meds} new_mean={new.mean():.4f} new_sd={new.std(ddof=1):.4f} "
              f"new_min={new.min():.4f} new_max={new.max():.4f} "
              f"new_range_rel={(new.max()-new.min())/new.mean():.4f} "
              f"max_abs_rel_dev_vs_orig={np.max(np.abs(new-orig_med))/orig_med:.4f} "
              f"orig_mdd={orig_mdd} mdd_by_offset={mdds} "
              f"new_mdd_mean={newm.mean():.4f} new_mdd_sd={newm.std(ddof=1):.4f}")
        # 排序复现
        if item == "421_w4_stop":
            for o in OFFSETS:
                a, b, c = (results[item][o][x]["med05"]
                           for x in ("A_close", "B_open", "C_stop3"))
                print(f"ORDER {item} offset={o} A={a} C={c} B={b} A>C>B={a>c>b} "
                      f"wtA={results[item][o]['A_close']['wt']} "
                      f"pairedC_wt={results[item][o]['paired_C_vs_A_wt']} "
                      f"pairedB_wt={results[item][o]['paired_B_vs_A_wt']}")
        elif item == "423_w4_pool_overlap":
            for o in OFFSETS:
                r = results[item][o]
                print(f"ORDER {item} offset={o} W4leg={r['leg_W4']['med05']} "
                      f"merged={r['merged_rebal']['med05']} bh={r['merged_bh']['med05']} "
                      f"coldleg={r['leg_cold']['med05']} "
                      f"W4>merged>cold={r['leg_W4']['med05']>r['merged_rebal']['med05']>r['leg_cold']['med05']} "
                      f"corr={r['corr_pearson_med']} seg2123={r['seg_2123']} seg2426={r['seg_2426']} "
                      f"weekly_t=NA(423原脚本未输出)")
        elif item == "425_cold_fin":
            for o in OFFSETS:
                r = results[item][o]
                a, b, c = (r[x]["med05"] for x in
                           ("clean_A_none", "clean_B_latest_nonloss", "clean_C_two_profit"))
                print(f"ORDER {item} offset={o} B={b} C={c} A={a} B>C>A={b>c>a} "
                      f"wt_B_vs_EQW={r['wt_B_vs_EQW']} wt_B_vs_A={r['wt_B_vs_A']} "
                      f"wt_C_vs_B={r['wt_C_vs_B']}")
    print(f"TRIALS 3 items x (1 orig-seed + 3 new-seed offsets) = 12 runs; "
          f"0 parameter search; offsets={OFFSETS}; allow_pickle=False all runs")
    print(f"TOTAL_ELAPSED_SEC {time.time()-t0:.1f}")

if __name__ == "__main__":
    main()
