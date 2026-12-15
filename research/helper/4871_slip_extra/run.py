#!/usr/bin/env python3
"""4871 滑点敏感性复核: +0.3%开盘滑点解析式折算(无逐笔序列,不编逐笔).

候选终值中位取自既有报告(见SOURCES),本脚本只做解析+滑点叠加折算:
- 开盘滑点(主口径,仅买入腿): 每往返因子 f_buy = 1/(1+0.003)
- 双边上界(买+卖各0.3%):      每往返因子 f_both = (1-0.003)/(1+0.003)
- 终值折算: T' = T * f**N, N=篮子复利往返笔数
- 成本档折算: T(c) ~= T(0.5%) * ((1-c)/(1-0.005))**N (解析估计,未核实;
  以548/632已报1%诊断值校验残差)
62爆发日版往返笔数N未核实 -> 只给每腿因子、临界N与示意表,不给单点终值.
"""
import math, re, pathlib

SLIP = 0.003
F_BUY = 1.0 / (1.0 + SLIP)
F_BOTH = (1.0 - SLIP) / (1.0 + SLIP)

# name, T@0.5%, N往返(或None), 事件n, 已报1%诊断(或None), 来源
CANDS = [
    ("62爆发日不进槽", 2.7307, None, None, None,
     "ashare-18w-notes.md:551(据helper3071 report);奇2.0166/偶2.3861;2026段0.8494"),
    ("548季报epsTTM负转正x低位冷票A持5日", 1.9259, 29, 153, 1.6865,
     "topic-qturn-lowcold.md:19,24,27(29笔复利)"),
    ("632中标后增持x低位冷票A持5日", 1.5274, 26, 35, 1.3511,
     "topic-bidincseq-lowcold.md:13,18,21(约26笔)"),
]

def parse_check():
    """解析本地548/632报告,断言硬编码终值与原文一致."""
    home = pathlib.Path.home()
    checks = [("workspace/topic-qturn-lowcold.md", "1.9259", "1.6865"),
              ("workspace/topic-bidincseq-lowcold.md", "1.5274", "1.3511")]
    for rel, t, t1 in checks:
        txt = (home / rel).read_text(encoding="utf-8")
        assert t in txt and t1 in txt, (rel, t, t1)
        print(f"parse_ok {rel} contains {t} and {t1}")

def cost_tier(T, N, c):
    return T * ((1 - c) / (1 - 0.005)) ** N

def breakeven_slip(T, N, target):
    """每往返单边(仅买)滑点s使 T/(1+s)**N=target."""
    return (T / target) ** (1.0 / N) - 1.0

def main():
    parse_check()
    print(f"slip={SLIP:.4%} f_buy={F_BUY:.6f} f_both={F_BOTH:.6f}")
    print(f"per100legs_factor buy={F_BUY**100:.4f} both={F_BOTH**100:.4f}")
    for name, T, N, ev, t1, src in CANDS:
        print(f"\n== {name} T@0.5%={T:.4f} events={ev} N={N} src={src}")
        assert T >= 1.5
        if N is None:
            print("N=未核实/HOLD: 不给单点折算终值;示意表(非候选结果):")
            for n in (50, 100, 200, 300, 400, 623):
                print(f"  N={n}: buy_only={T*F_BUY**n:.4f} both={T*F_BOTH**n:.4f}")
            for target in (1.5, 1.0):
                n_buy = math.log(target / T) / math.log(F_BUY)
                n_both = math.log(target / T) / math.log(F_BOTH)
                print(f"  临界N(跌至{target}): buy_only={n_buy:.1f} both={n_both:.1f}")
            print("  注: 0.2%单边滑点两半已不过(3073/3078,据既有记录),+0.3%只会更差;")
            print("      成本0.25/1%档终值未核实(无N不可折算)。")
            continue
        for c in (0.0025, 0.005, 0.01):
            est = cost_tier(T, N, c)
            tag = "已报" if c == 0.005 else "解析估计未核实"
            extra = ""
            if c == 0.01 and t1:
                extra = f" 已报诊断={t1:.4f} 残差={(est/t1-1)*100:+.2f}%"
            print(f"  cost={c:.2%} T~{est:.4f} ({tag}){extra}")
        tb, tt = T * F_BUY ** N, T * F_BOTH ** N
        print(f"  +0.3%开盘滑点(仅买): T'={tb:.4f} 相对{(tb/T-1)*100:+.2f}%")
        print(f"  +0.3%双边上界:       T'={tt:.4f} 相对{(tt/T-1)*100:+.2f}%")
        for target in (1.5, 1.0):
            s = breakeven_slip(T, N, target)
            print(f"  临界单边滑点(跌至{target}): {s*100:.3f}%/往返")
    print("\nformal_pass=0 未做分半五线 不报过线 纸面only")
    print("ALL_ASSERTIONS=PASS")

if __name__ == "__main__":
    main()
