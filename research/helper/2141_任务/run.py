#!/usr/bin/env python3
"""2141 W4分子口径裁定材料：全band vs 顺序单票并列对照。
只做已核常量的算术与一致性自检，不跑回测、不扫阈值、不改判别线。
常量出处（PAT拉取核对，2026-12-14）：
  2130: band信号247/顺序成交150/1431日；满50 band289.7/顺序477.0交易日，
        1.197/1.971年，日历437.2/719.9日，差1.6467倍；每242日续积41.77/25.37笔；
        延长+50同价、+100为579.4/954.0日；CI半宽50笔0.01721/100笔0.01217（sigma=0.062085）；
        执行n=97 band562.0/顺序925.4日、n=385 band2230.5/顺序3672.9日。
  2125: 92满50净均值<0.005退役、>=0.01且周t>2维持、中间区未规定；
        滑点有效腿>=30约173.8/286.2日；分子口径须首笔入账前定死。
  2136: 延长草案（不生效）只延长一次+50、总量100累计同线重判。
  2117: 执行里程碑n=30/43/97/385（30/43只判停）；W4分层=全band信号记录、顺序单票另标；
        频率band0.172607/日、顺序0.104822/日；同日多只相关、有效样本<名义n、天数为下界。
"""
import math

DAYS_HIST = 1431          # 2130/2117
N_BAND, N_SEQ = 247, 150  # 2130/2117
F_BAND, F_SEQ = N_BAND / DAYS_HIST, N_SEQ / DAYS_HIST
YEAR = 242                # 2130 A2
CAL = 365.25 / 242        # 2130 A3
SIGMA = 0.062085          # 2130 A4（2113分配资本口径）

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

def days(n, f): return n / f

print("=== FREQ 频率（源2130/2117）===")
print(f"FREQ band {N_BAND}/{DAYS_HIST}={F_BAND:.6f}/日 顺序 {N_SEQ}/{DAYS_HIST}={F_SEQ:.6f}/日 比={F_BAND/F_SEQ:.4f}")

print("\n=== T92 92满50时点（双口径）===")
for label, f in [("全band", F_BAND), ("顺序单票", F_SEQ)]:
    d = days(50, f)
    print(f"T92 {label} 50笔={d:.1f}交易日 {d/YEAR:.3f}年 日历{d*CAL:.1f}日 每242日续积{f*YEAR:.2f}笔")
print(f"T92 差={days(50,F_SEQ)-days(50,F_BAND):.1f}交易日 比={days(50,F_SEQ)/days(50,F_BAND):.4f}")

print("\n=== MID 中间区代价（2130三选项 x 双口径，新增自满50起）===")
for opt, add in [("维持", 0), ("退役(重启重付满50)", 50), ("延长+50(总量100,2136草案)", 50),
                 ("延长+100(总量150)", 100), ("延长+150(总量200)", 150)]:
    print(f"MID {opt} 新增{add}笔 band={days(add,F_BAND):.1f}日 顺序={days(add,F_SEQ):.1f}日 "
          f"band年={days(add,F_BAND)/YEAR:.3f} 顺序年={days(add,F_SEQ)/YEAR:.3f}")
for n in (50, 100, 150, 200, 385):
    hw = 1.96 * SIGMA / math.sqrt(n)
    print(f"CIHW n={n} 半宽={hw:.5f} 为中间区宽0.005的{hw/0.005:.2f}倍（名义n；band同日相关使有效n更小，设计效应未核实）")

print("\n=== EXEC 2117执行里程碑到达（双口径；2117原文W4=全band记录+顺序另标）===")
for n in (30, 43, 97, 385):
    print(f"EXEC n={n} band={days(n,F_BAND):.1f}日 顺序={days(n,F_SEQ):.1f}日 差={days(n,F_SEQ)-days(n,F_BAND):.1f}日")
print(f"EXEC 滑点腿>=30 band={days(30,F_BAND):.1f}日 顺序={days(30,F_SEQ):.1f}日（2125:173.8/286.2）")

print("\n=== ALIGN 92时点 vs 执行主判n=97的先后（四种口径组合）===")
for a_label, a_f in [("92=band", F_BAND), ("92=顺序", F_SEQ)]:
    for b_label, b_f in [("执行=band(2117原文)", F_BAND), ("执行=顺序(假设)", F_SEQ)]:
        gap = days(97, b_f) - days(50, a_f)
        print(f"ALIGN {a_label}满50={days(50,a_f):.1f}日 {b_label}n97={days(97,b_f):.1f}日 执行主判晚{gap:.1f}日")

print("\n=== CONSISTENCY 与前置报告已核数字对账 ===")
chk("freq_band", abs(F_BAND - 0.172607) < 5e-7, f"{F_BAND:.6f} vs 2117 0.172607")
chk("freq_seq", abs(F_SEQ - 0.104822) < 5e-7, f"{F_SEQ:.6f} vs 2117 0.104822")
chk("t50_band", abs(days(50, F_BAND) - 289.7) < 0.05, f"{days(50,F_BAND):.1f} vs 2130 289.7")
chk("t50_seq", abs(days(50, F_SEQ) - 477.0) < 0.05, f"{days(50,F_SEQ):.1f} vs 2130 477.0")
chk("ratio", abs(days(50, F_SEQ) / days(50, F_BAND) - 1.6467) < 5e-5, f"{days(50,F_SEQ)/days(50,F_BAND):.4f} vs 2130 1.6467")
chk("years", abs(days(50, F_BAND)/YEAR - 1.197) < 5e-4 and abs(days(50, F_SEQ)/YEAR - 1.971) < 5e-4,
    f"{days(50,F_BAND)/YEAR:.3f}/{days(50,F_SEQ)/YEAR:.3f} vs 2130 1.197/1.971")
chk("calendar", abs(days(50, F_BAND)*CAL - 437.2) < 0.05 and abs(days(50, F_SEQ)*CAL - 719.9) < 0.05,
    f"{days(50,F_BAND)*CAL:.1f}/{days(50,F_SEQ)*CAL:.1f} vs 2130 437.2/719.9")
chk("accum242", abs(F_BAND*YEAR - 41.77) < 0.01 and abs(F_SEQ*YEAR - 25.37) < 0.01,
    f"{F_BAND*YEAR:.2f}/{F_SEQ*YEAR:.2f} vs 2130 41.77/25.37")
chk("extend100", abs(days(100, F_BAND) - 579.4) < 0.05 and abs(days(100, F_SEQ) - 954.0) < 0.05,
    f"{days(100,F_BAND):.1f}/{days(100,F_SEQ):.1f} vs 2130 579.4/954.0")
chk("exec97", abs(days(97, F_BAND) - 562.0) < 0.05 and abs(days(97, F_SEQ) - 925.4) < 0.05,
    f"{days(97,F_BAND):.1f}/{days(97,F_SEQ):.1f} vs 2130/2117 562.0/925.4")
chk("exec385", abs(days(385, F_BAND) - 2230.5) < 0.05 and abs(days(385, F_SEQ) - 3672.9) < 0.05,
    f"{days(385,F_BAND):.1f}/{days(385,F_SEQ):.1f} vs 2130/2117 2230.5/3672.9")
chk("slip30", abs(days(30, F_BAND) - 173.8) < 0.05 and abs(days(30, F_SEQ) - 286.2) < 0.05,
    f"{days(30,F_BAND):.1f}/{days(30,F_SEQ):.1f} vs 2125 173.8/286.2")
chk("cihw50_100", abs(1.96*SIGMA/math.sqrt(50) - 0.01721) < 5e-6 and abs(1.96*SIGMA/math.sqrt(100) - 0.01217) < 5e-6,
    f"{1.96*SIGMA/math.sqrt(50):.5f}/{1.96*SIGMA/math.sqrt(100):.5f} vs 2130 0.01721/0.01217")
chk("exec43_band", abs(days(43, F_BAND) - 249.1) < 0.05, f"{days(43,F_BAND):.1f} vs 2117 249.1")
chk("gap_t50", abs((days(50, F_SEQ) - days(50, F_BAND)) - 187.3) < 0.05,
    f"差{days(50,F_SEQ)-days(50,F_BAND):.1f}交易日（本项导出）")

n_pass = sum(1 for _, ok, _ in checks if ok)
print(f"\nCHECKS {n_pass}/{len(checks)} PASS")
assert n_pass == len(checks), "checks未全过"
print("结论: 材料only，双口径并列不预设、不改线、不报过线；W4观察封顶（2125）。")
