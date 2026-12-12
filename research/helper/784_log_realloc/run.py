#!/usr/bin/env python3
"""784 对数压缩再分配去向构成（只描述，纸面研究）
前置: 759_denom_share_caliber/report.md (PAT get-file, sha c206c56c)
      754 线性份额经 759 转引. 效应为 3 位小数 (沿759).
问题: 759 再分配 93.5% 落步2/6/7 (+7.88/+6.10/+4.44pp),
      三步效应值与承接份额对照, 判再分配是否由效应次大步主导.
试次: 0 新参. 只描述, 不立规则.
"""
import math

# 759 逐步表效应 (x), 步1..7
effects = [17.063, 1.516, 1.029, 1.010, 0.976, 0.749, 0.809]
steps = list(range(1, 8))

dev = [abs(e - 1) for e in effects]          # 线性偏离 |效应-1|
lg = [abs(math.log(e)) for e in effects]     # 对数偏离 |log效应|
lin_share = [d / sum(dev) * 100 for d in dev]
log_share = [d / sum(lg) * 100 for d in lg]
diff_pp = [b - a for a, b in zip(lin_share, log_share)]  # 对数-线性

realloc_total = -diff_pp[0]                   # 首步让出 = 余步承接合计
pos_sum = sum(d for d in diff_pp[1:] if d > 0)
recv_share = [d / realloc_total * 100 if i > 0 else 0.0
              for i, d in enumerate(diff_pp)]  # 占再分配总量 %

print("STEP784 步 效应x |效应-1| |log效应| 线性份额% 对数份额% 差pp 承接占再分配%")
for i, s in enumerate(steps):
    print(f"STEP784 {s} {effects[i]:.3f} {dev[i]:.3f} {lg[i]:.3f} "
          f"{lin_share[i]:.2f} {log_share[i]:.2f} {diff_pp[i]:+.2f} {recv_share[i]:.1f}")

print(f"ANCHOR784 首步差={diff_pp[0]:+.2f}pp 再分配总量={realloc_total:.2f}pp "
      f"余步正差合计={pos_sum:.2f}pp 步2/6/7差={diff_pp[1]:+.2f}/{diff_pp[5]:+.2f}/{diff_pp[6]:+.2f}pp "
      f"(759:+7.88/+6.10/+4.44, 合计93.5%)")
top3 = [1, 5, 6]  # 步2/6/7 下标
top3_pp = sum(diff_pp[i] for i in top3)
print(f"TOP3_784 步2/6/7合计={top3_pp:.2f}pp 占再分配={top3_pp/realloc_total*100:.1f}% "
      f"余3步(3/4/5)合计={pos_sum-top3_pp:.2f}pp 占={100-top3_pp/realloc_total*100:.1f}%")

# 三步对照: 效应值 / 偏离 / 承接, 及在余6步中的份额
rest = list(range(1, 7))
rest_dev, rest_lg = sum(dev[i] for i in rest), sum(lg[i] for i in rest)
print("TRIO784 步 效应x 效应原值排名(全7) |效应-1| 占余步|偏离|% |log| 占余步|log|% "
      "承接pp 占再分配% 占三步承接%")
raw_rank = {i: r + 1 for r, i in enumerate(sorted(range(7), key=lambda i: -effects[i]))}
for i in top3:
    print(f"TRIO784 {steps[i]} {effects[i]:.3f} {raw_rank[i]} {dev[i]:.3f} "
          f"{dev[i]/rest_dev*100:.1f} {lg[i]:.3f} {lg[i]/rest_lg*100:.1f} "
          f"{diff_pp[i]:+.2f} {recv_share[i]:.1f} {diff_pp[i]/top3_pp*100:.1f}")

# 余6步三套排序对照: 承接pp / |偏离| / |log| / 效应原值
def order(key):
    return ">".join(str(steps[i]) for i in sorted(rest, key=lambda i: -key(i)))
print(f"RANK784 余6步承接pp降序={order(lambda i: diff_pp[i])} "
      f"|效应-1|降序={order(lambda i: dev[i])} |log|降序={order(lambda i: lg[i])} "
      f"效应原值降序={order(lambda i: effects[i])}")

# 主导判读(描述性门槛: 单步>50% 才称单步主导)
s2 = recv_share[1]
print(f"DOM784 次大步=步2(效应1.516x,全7第2/余步|偏离|第1) 承接={diff_pp[1]:+.2f}pp "
      f"占再分配={s2:.1f}% 过半={'是' if s2 > 50 else '否'} "
      f"步2+6累计={(diff_pp[1]+diff_pp[5])/realloc_total*100:.1f}% "
      f"步2/步6承接比={diff_pp[1]/diff_pp[5]:.2f}x 步2/步7={diff_pp[1]/diff_pp[6]:.2f}x "
      f"步2承接-次名步6={s2-recv_share[5]:.1f}pp")
print(f"PROP784 承接份额 vs 余步|log|份额: " + " ".join(
    f"步{steps[i]} {recv_share[i]:.1f}%/{lg[i]/rest_lg*100:.1f}%" for i in top3) +
    f" | 承接份额 vs 余步|偏离|份额: " + " ".join(
    f"步{steps[i]} {recv_share[i]:.1f}%/{dev[i]/rest_dev*100:.1f}%" for i in top3))
print("NOTE784 效应3位小数沿759; 未舍入峰/种子/滑点/退市未核实; n=7步不做推断; 只描述无过线")
