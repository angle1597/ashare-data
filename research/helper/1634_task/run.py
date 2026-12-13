#!/usr/bin/env python3
"""HELPER_TODO 第1634项：过线路径缺口清单。
只用任务给定的已有锚点数字（2026-12-13），不引入新数据、不重跑回测。
缺口 = 实际值 - 门槛；所需倍数 = 门槛 / 实际值（>1 表示还差，<=1 表示已越过该门槛）。
五线：中位>1.44、两段均>1、p10>1、随机增量>0.2、重抽p10>1。
注：1.44门槛已过时（K2注明），另报 >=2 目标线。
"""

# 已有数字表：(名称, 出处项号, 字段 dict)；None = 锚点未给，写未核实
ROWS = [
    ("62全修正", "1625", dict(median=2.1868, p10=1.7852, maxdd=-26.56,
                              seg1=1.2014, seg2=1.7967, weekly_t=1.391)),
    ("62 gate-lag版", "1620", dict(median=1.9272, p10=1.6709, maxdd=-24.55,
                                   seg1=1.0942, seg2=1.7739, weekly_t=None)),
    ("W4限价版-冻结", "1627", dict(median=1.7667, p10=None, maxdd=None,
                                   seg1=None, seg2=0.77, weekly_t=None)),
    ("W4限价版-严格", "1627", dict(median=1.4642, p10=None, maxdd=None,
                                   seg1=None, seg2=0.69, weekly_t=None)),
    ("W4带内(不可执行)", "1627", dict(median=3.7996, p10=None, maxdd=None,
                                      seg1=None, seg2=None, weekly_t=None)),
    ("修正版组合5:5", "1628", dict(median=1.9020, p10=None, maxdd=-33.55,
                                   seg1=None, seg2=None, weekly_t=None)),
]

# 判定类锚点
JUDGE = [
    ("62名义判定", "1629", "2/3", "滚动OOS修正版未核实"),
    ("W4限价判定", "1629", "0/3", ""),
    ("多重检验存活", "1614", "0/19", ""),
]

THRESH_OLD = 1.44   # 五线中位门槛（已过时，K2注明）
THRESH_TARGET = 2.0  # 另报目标线 >=2
THRESH_SEG = 1.0
THRESH_P10 = 1.0


def fmt(v, nd=4):
    return "未核实" if v is None else f"{v:.{nd}f}"


def gap(v, thr):
    """返回 (差值, 所需倍数, 所需涨幅%)；v 为 None 时返回 None。"""
    if v is None:
        return None
    return (v - thr, thr / v, (thr / v - 1.0) * 100.0)


def show(label, v, thr, src):
    g = gap(v, thr)
    if g is None:
        print(f"  {label}: 未核实（出处{src}锚点未给） 门槛={thr:.4f} 缺口=未核实")
    else:
        d, mult, pct = g
        state = "已越过" if d > 0 or (thr == THRESH_TARGET and d >= 0) else "未达"
        print(f"  {label}: 值={v:.4f} 门槛={thr:.4f} 差值={d:+.4f} "
              f"所需倍数={mult:.4f} 所需涨幅={pct:+.2f}% [{state}]（出处{src}）")


def main():
    print("=== 1634 过线路径缺口清单（只用已有数字，2026-12-13锚点）===")
    print("五线定义: 中位>1.44(已过时,K2注明) / 两段均>1 / p10>1 / 随机增量>0.2 / 重抽p10>1")
    print("另报目标线: 中位>=2")
    print()
    print("--- 已有数字表（带出处编号）---")
    for name, src, d in ROWS:
        print(f"{name}（出处{src}）: 终值中位={fmt(d['median'])} p10={fmt(d['p10'])} "
              f"最大回撤%={fmt(d['maxdd'], 2)} 两段={fmt(d['seg1'])}/{fmt(d['seg2'])} "
              f"周t={fmt(d['weekly_t'], 3)}")
    for name, src, val, note in JUDGE:
        print(f"{name}（出处{src}）: {val} {note}".rstrip())
    print("随机增量: 未核实（锚点未给） 门槛=0.2000 缺口=未核实")
    print("重抽p10: 未核实（锚点未给，与上表p10不混同） 门槛=1.0000 缺口=未核实")
    print()
    print("--- 各维度缺口（差值 / 所需倍数）---")
    for name, src, d in ROWS:
        print(f"[{name}]（出处{src}）")
        show("中位 vs 1.44(旧门槛)", d["median"], THRESH_OLD, src)
        show("中位 vs 2.00(目标线)", d["median"], THRESH_TARGET, src)
        show("p10 vs 1.00", d["p10"], THRESH_P10, src)
        show("前段 vs 1.00", d["seg1"], THRESH_SEG, src)
        show("后段 vs 1.00", d["seg2"], THRESH_SEG, src)
        if d["maxdd"] is None:
            print(f"  最大回撤: 未核实（出处{src}锚点未给；无给定回撤门槛，只报值）")
        else:
            print(f"  最大回撤: {d['maxdd']:.2f}%（出处{src}；无给定回撤门槛，只报值）")
        if d["weekly_t"] is None:
            print(f"  周t: 未核实（出处{src}锚点未给；无给定周t门槛，只报值）")
        else:
            print(f"  周t: {d['weekly_t']:.3f}（出处{src}；无给定周t门槛，只报值）")
    print()
    print("--- 版本间差（已有数字相减）---")
    full = ROWS[0][2]["median"]; lag = ROWS[1][2]["median"]
    print(f"62全修正中位 - 62 gate-lag中位 = {full:.4f} - {lag:.4f} = {full-lag:+.4f}"
          f"；gate-lag/全修正 = {lag/full:.4f}（出处1625/1620）")
    combo = ROWS[5][2]
    print(f"组合5:5中位 - 62 gate-lag中位 = {combo['median']:.4f} - {lag:.4f} = "
          f"{combo['median']-lag:+.4f}（出处1628/1620）")
    print(f"组合5:5回撤 - 62全修正回撤 = {combo['maxdd']:.2f}% - {ROWS[0][2]['maxdd']:.2f}% = "
          f"{combo['maxdd']-ROWS[0][2]['maxdd']:+.2f}个百分点（出处1628/1625）")
    print(f"组合5:5回撤 - 62 gate-lag回撤 = {combo['maxdd']:.2f}% - {ROWS[1][2]['maxdd']:.2f}% = "
          f"{combo['maxdd']-ROWS[1][2]['maxdd']:+.2f}个百分点（出处1628/1620）")
    print()
    print("--- 判定类缺口 ---")
    print("62名义判定 2/3（出处1629）: 距3/3差1项；滚动OOS修正版未核实，不能记为3/3")
    print("W4限价判定 0/3（出处1629）: 距3/3差3项")
    print(f"多重检验存活 0/19（出处1614）: 存活率={0/19*100:.2f}%；距存活1项差1项（1/19={1/19*100:.2f}%）")
    print("W4带内3.7996不可执行（出处1627）: 不计入过线路径，缺口不按可执行口径计算")
    print()
    print("结论: 无过线候选，不报过线；62全修正中位2.1868越过2目标线但滚动OOS修正版未核实、"
          "多重检验存活0/19，W4限价后段0.77/0.69未达1。")


if __name__ == "__main__":
    main()
