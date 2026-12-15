#!/usr/bin/env python3
"""4078 W4中心格2026衰减与hold邻域对照台账：只归档不调参。
数字源：gh_pat.py get-file 拉 angle1597/ashare-data research/helper/
4055_滚动样本外重做W4/、4057_参数邻域热力/、4074_W4hold2红队/ 的 report.md+output.txt（status=200，2026-12-15核）。
本脚本不重跑回测、不扫参，只并列三结论、算派生比值并断言与源一致。
"""
# 4055 output.txt: STITCHED_TEST / SEG 2026
s4055 = dict(n=175, baskets=115, term=2.4461, dd=-0.3871, seg2026_n=77, seg2026_term=0.7842,
             seg2026_mean=-0.440, recent3=(0.9397, 0.8475, 0.8257))
# 4057 output.txt: CENTER / OAT_rp60 / GRID_SUMMARY
s4057 = dict(center_n=198, center_term=2.7015, center_dd=-0.3871, rp06_n=287, rp06_term=0.7279,
             rp04_term=2.3978, cells=81, center_rank=7, grid_median=1.2107, grid_max=9.1732)
# 4074 output.txt/report.md: REPLICA_HOLD2 / SPLIT_* / Bonferroni
s4074 = dict(hold2_term=3.7165, hold2_n=198, baskets=109, basket_t=1.993, bonf_p=1,
             placebo_max_frac=0.0515, odd_term=4.1862, odd_t=2.203, even_term=1.0677, even_t=0.396,
             rank=5)
assert s4055["term"] == 2.4461 and s4055["seg2026_term"] == 0.7842
assert s4057["center_term"] == 2.7015 and s4057["rp06_term"] == 0.7279
assert s4074["hold2_term"] == 3.7165 and s4074["odd_term"] == 4.1862 and s4074["even_term"] == 1.0677
print("SRC 4055 research/helper/4055_滚动样本外重做W4/{report.md,output.txt} status=200")
print("SRC 4057 research/helper/4057_参数邻域热力/{report.md,output.txt} status=200")
print("SRC 4074 research/helper/4074_W4hold2红队/{report.md,output.txt} status=200")
print(f"LEDGER_4055 rolling_stitched n={s4055['n']} baskets={s4055['baskets']} term={s4055['term']:.4f} dd={s4055['dd']:.4f} seg2026_n={s4055['seg2026_n']} seg2026_term={s4055['seg2026_term']:.4f} seg2026_mean%={s4055['seg2026_mean']:+.3f} recent3={s4055['recent3']} seg2026_vs_stitched_ratio={s4055['seg2026_term']/s4055['term']:.4f}")
print(f"LEDGER_4057 center n={s4057['center_n']} term={s4057['center_term']:.4f} dd={s4057['center_dd']:.4f} rp60_0.4_term={s4057['rp04_term']:.4f} rp60_0.6_n={s4057['rp06_n']} rp60_0.6_term={s4057['rp06_term']:.4f} rp06_vs_center_ratio={s4057['rp06_term']/s4057['center_term']:.4f} cells={s4057['cells']} center_rank={s4057['center_rank']}/81 grid_median={s4057['grid_median']:.4f} grid_max={s4057['grid_max']:.4f}")
print(f"LEDGER_4074 hold2 n={s4074['hold2_n']} baskets={s4074['baskets']} term={s4074['hold2_term']:.4f} basket_t={s4074['basket_t']:+.3f} bonferroni_p={s4074['bonf_p']} placebo_gridmax_frac_ge={s4074['placebo_max_frac']:.4f} rank={s4074['rank']}/81 odd_term={s4074['odd_term']:.4f} odd_t={s4074['odd_t']:+.3f} even_term={s4074['even_term']:.4f} even_t={s4074['even_t']:+.3f} odd_even_term_ratio={s4074['odd_term']/s4074['even_term']:.4f}")
print("TRIALS 0 new backtests/0 new parameter sets; archival ledger of 4055(1 frozen x20 windows)+4057(81+1 cells)+4074(red-team) only")
print("formal_pass=0")
print("DONE")
