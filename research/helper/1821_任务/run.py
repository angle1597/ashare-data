#!/usr/bin/env python3
# 1821 gate重合年篮子负收益构成：只描述不调gate、不扫阈值、不报过线。
# 纯转录复算，无新回测。硬编码值出处（gh_pat get-file angle1597/ashare-data，2026-12-13拉取）：
#  - research/helper/1816_任务/report.md (C)逐年关门日等权前瞻/篮子毛/被挡超额均值中位/误关，
#    (B)关门信号日，(A)两口径差；1816口径=1811(B)关门信号日后10日逐信号均值，窗重叠不求和。
#  - research/helper/1811_任务/report.md (A)gate现金日现金vs等权逐年，(B)前瞻两口径，
#    (C)1806前5正月关门日现金vs等权/当日篮子/覆盖日；并明示两篮子定义不同不可混。
#  - research/helper/1806_任务/report.md (A)前5正月等权log/池中位，(B)关门日等权log，
#    (C)当日候选篮子log关门日（日频再平衡无成本、非可交易组合）。
# 月层缺口：三份报告均无2024全12月/2026全11月的「前瞻10日篮子毛收益」逐月值、
# 逐月关门信号数、逐月被挡超额——月份集中度未核实，不编、不以1806当日篮子冒充。

# 1816(C)+(B)：年 -> (关门信号日, 关门等权前瞻, 被挡超额均值, 篮子毛报值, 超额中位, 误关占比, 误关超额均值)
YEARS = {
    2021: (42,  0.0130, 0.0203,  0.0333,  0.0222, 0.5714, 0.0613),
    2022: (81,  0.0103, 0.0151,  0.0254,  0.0119, 0.6543, 0.0363),
    2023: (111, -0.0036, 0.0106, 0.0070,  0.0065, 0.6216, 0.0300),
    2024: (103, -0.0118, 0.0001, -0.0117, 0.0046, 0.5631, 0.0311),
    2025: (58,  0.0145, 0.0058,  0.0203, -0.0023, 0.4828, 0.0440),
    2026: (80,  -0.0175, 0.0008, -0.0167, -0.0009, 0.4875, 0.0471),
}
# 1811(A)：年 -> (gate现金日, 现金vs等权合计) 会计口径，与前瞻口径日集不同
CASH = {2021: (61, -0.0763), 2022: (56, 0.0210), 2023: (81, -0.0150),
        2024: (79, 0.1930), 2025: (33, -0.0614), 2026: (91, 0.1382)}
# 1806(B)(C)+1811(C)：重合年内前5正月中的月份（事后挑出的最大正月，非全年逐月）
# 月 -> (关门日, 篮子覆盖日, 当日篮子log关门日, 等权log关门日, 候选池中位)
MONTHS = {
    "2024-01": (18, 15,  0.1494, -0.1535, 1),
    "2024-02": (10,  1, -0.0500,  0.0126, 0),
    "2024-06": (19, 19, -0.1204, -0.1020, 3),
    "2026-06": (21, 16, -0.1139, -0.0820, 2),
}

def main():
    print("1821 gate重合年(2024/2026)篮子负收益构成 复算")
    print("口径: 前瞻篮子=关门信号日后10日逐信号均值(1816/1811B); 当日篮子=1806日频求和, 两者不可混")
    print()
    print("(A) 逐年关门日篮子毛收益 = 等权前瞻 + 被挡超额 (1816C复算)")
    for y, (n, eq, exc, bask, med, mis, misexc) in YEARS.items():
        calc = eq + exc
        print(f"{y}: 关门信号{n} 等权前瞻{eq:+.4f} 被挡超额{exc:+.4f} "
              f"篮子毛复算{calc:+.4f} 报值{bask:+.4f} 差{calc-bask:+.4f} "
              f"超额中位{med:+.4f} 误关占比{mis:.4f} 误关超额均值{misexc:+.4f}")
    neg = [y for y, v in YEARS.items() if v[3] < 0]
    print(f"篮子毛为负年份: {neg} (六年仅此两年)")
    print()
    print("(B) 重合年共动强度: 篮子与等权同负、跌幅近等")
    for y in (2024, 2026):
        n, eq, exc, bask, med, mis, misexc = YEARS[y]
        print(f"{y}: 篮子/等权={bask/eq:.4f} |超额|/|等权前瞻|={abs(exc)/abs(eq)*100:.2f}% "
              f"均值-中位超额差={exc-med:+.4f}")
    n24, n26 = YEARS[2024][0], YEARS[2026][0]
    w_eq = (n24 * YEARS[2024][1] + n26 * YEARS[2026][1]) / (n24 + n26)
    w_bk = (n24 * YEARS[2024][3] + n26 * YEARS[2026][3]) / (n24 + n26)
    w_ex = (n24 * YEARS[2024][2] + n26 * YEARS[2026][2]) / (n24 + n26)
    print(f"两年按关门信号加权({n24}+{n26}={n24+n26}日): 等权前瞻{w_eq:+.4f} 篮子毛{w_bk:+.4f} "
          f"被挡超额{w_ex:+.4f} 篮子-等权{w_bk-w_eq:+.4f}")
    others = [v for y, v in YEARS.items() if y not in (2024, 2026)]
    print(f"其余4年均值: 等权前瞻{sum(v[1] for v in others)/4:+.4f} "
          f"篮子毛{sum(v[3] for v in others)/4:+.4f} (篮子区间{ min(v[3] for v in others):+.4f}~{max(v[3] for v in others):+.4f})")
    print(f"重合年均值: 等权前瞻{(YEARS[2024][1]+YEARS[2026][1])/2:+.4f} "
          f"篮子毛{(YEARS[2024][3]+YEARS[2026][3])/2:+.4f}")
    print()
    print("(C) 月份层: 前瞻篮子逐月值在1816/1811/1806中无数据 -> 月份集中度未核实")
    print("    仅有1806前5正月中的4个月当日篮子(事后最大正月, 口径不同, 只作并列描述):")
    same = 0
    for m, (closed, cover, bask, eq, pool) in MONTHS.items():
        samesign = (bask > 0) == (eq > 0)
        same += samesign
        print(f"{m}: 关门{closed}日 篮子覆盖{cover}日 当日篮子关门log{bask:+.4f} "
              f"等权关门log{eq:+.4f} 差{bask-eq:+.4f} 篮子/等权{bask/eq:+.4f} "
              f"同号={samesign} 池中位{pool}只")
    print(f"4个月同号{same}/4; 剔除2024-02(篮子仅覆盖1日)后同号"
          f"{sum(1 for m,(c,cv,b,e,p) in MONTHS.items() if m!='2024-02' and (b>0)==(e>0))}/3, "
          f"反号者为2024-01(篮子+0.1494 vs 等权-0.1535)")
    for yr in ("2024", "2026"):
        ms = {m: v for m, v in MONTHS.items() if m.startswith(yr)}
        print(f"{yr}已报月份({','.join(ms)}): 当日篮子关门log和{sum(v[2] for v in ms.values()):+.4f} "
              f"等权关门log和{sum(v[3] for v in ms.values()):+.4f} 关门日和{sum(v[0] for v in ms.values())}")
    print("    注: 上为事后最大正月子集, 不是全年逐月; 不可算占全年负收益份额(分母日集/口径均不同)")
    print()
    print("(D) 等权共动的会计口径旁证 (1811A, gate现金日, 与前瞻口径日集不同)")
    for y in (2024, 2026):
        d, v = CASH[y]
        print(f"{y}: gate现金{d}日 现金vs等权{v:+.4f} 每现金日{v/d:+.6f} 隐含现金日等权log{-v:+.4f}")
    pos = sum(v for d, v in CASH.values() if v > 0)
    print(f"2024+2026现金vs等权和{CASH[2024][1]+CASH[2026][1]:+.4f}, 占六年正和{pos:+.4f}的"
          f"{(CASH[2024][1]+CASH[2026][1])/pos*100:.1f}% (1811报94%)")
    print()
    # checks
    checks = []
    checks.append(("六年篮子毛恒等式差<=0.0001",
                   all(abs(v[1] + v[2] - v[3]) <= 0.0001 for v in YEARS.values())))
    checks.append(("篮子毛负年恰为2024/2026", neg == [2024, 2026]))
    checks.append(("关门信号合计475", sum(v[0] for v in YEARS.values()) == 475))
    checks.append(("gate现金日合计401", sum(v[0] for v in CASH.values()) == 401))
    checks.append(("两年加权篮子-等权≈加权超额(差<=0.0001)", abs((w_bk - w_eq) - w_ex) <= 0.0001))
    checks.append(("2024已报月当日篮子和-0.0210",
                   abs(sum(v[2] for m, v in MONTHS.items() if m.startswith('2024')) + 0.0210) < 1e-9))
    checks.append(("4个月同号2/4", same == 2))
    for name, ok in checks:
        print(f"check {name}: {'OK' if ok else 'FAIL'}")
    print(f"CHECKS1821 {sum(ok for _, ok in checks)}/{len(checks)}")
    assert all(ok for _, ok in checks)

if __name__ == "__main__":
    main()
