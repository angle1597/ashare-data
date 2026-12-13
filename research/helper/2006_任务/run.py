#!/usr/bin/env python3
"""2006 ST判定审计: 点时isST vs 当前/终名含ST.
数据: cache_full5_v2.npz (OHLCV) + bs_aligned_v2.npz (isST) + data/meta.csv (名称快照, 日期未核实).
口径: 股票-日只计C有效的日子(isST在停牌/退市后/上市前为False, 不能当非ST交易日).
等权终值: 日频等权再平衡, 选股信息用t-1日, 无成本(审计偏差量级, 非策略). 价格复权方式未核实.
"""
import csv
import numpy as np
from collections import Counter

BASE = "/home/hatch/workspace/18w-work"
z = np.load(f"{BASE}/data/cache_full5_v2.npz", allow_pickle=True)
b = np.load(f"{BASE}/bs_aligned_v2.npz", allow_pickle=True)
days, syms, C, isST = z["days"], z["syms"], z["C"], b["isST"]
assert np.array_equal(days, b["days"]) and np.array_equal(syms, b["syms"])
years = np.array([int(d[:4]) for d in days])
valid = np.isfinite(C) & (C > 0)
rows = list(csv.DictReader(open(f"{BASE}/data/meta.csv", encoding="utf-8")))
mp = {r["code"].replace(".", ""): r for r in rows}
names = np.array([mp.get(s, {}).get("name", "") for s in syms])
status = np.array([mp.get(s, {}).get("status", "?") for s in syms])
nameST = np.array(["ST" in n for n in names])
starST = np.array([n.startswith("*ST") for n in names])
plainST = np.array([n.startswith("ST") for n in names])
everST = isST.any(axis=0)
lastST = isST[-1]

print("== 0 漏斗/对齐 ==")
print(f"days {days[0]}..{days[-1]} n={len(days)} syms={len(syms)} meta_rows={len(rows)} matched={sum(s in mp for s in syms)}")
print(f"无meta {int((status=='?').sum())}只, 其中有有效C {int(valid[:, status=='?'].any(axis=0).sum())}只; 全程无有效C {int((~valid.any(axis=0)).sum())}只")
print(f"有效股票-日 {int(valid.sum())}; isST且有效 {int((isST & valid).sum())}; isST但C无效 {int((isST & ~valid).sum())}")
print(f"status: " + ", ".join(f"{k}={v}" for k, v in Counter(status).items()))

print("\n== 1 股票级交叉: 名称含ST(快照/退市终名) vs isST ==")
for label, m in [("*ST", starST), ("ST(无星)", plainST), ("名含ST合计", nameST), ("名不含ST", ~nameST)]:
    print(f"{label}: n={int(m.sum())} 末日isST={int((m & lastST).sum())} 曾经isST={int((m & everST).sum())} 从未isST={int((m & ~everST).sum())} "
          f"在市(status1)={int((m & (status=='1')).sum())} 退市(status0)={int((m & (status=='0')).sum())}")
print(f"曾经isST {int(everST.sum())}只; 其中名不含ST(摘帽/终名干净, 按名删会漏剔其ST期) {int((everST & ~nameST).sum())}只")
print(f"名含ST但从未isST {int((nameST & ~everST).sum())}只: " +
      ", ".join(f"{syms[i]} {names[i]} status={status[i]} 有效日={int(valid[:,i].sum())}" for i in np.where(nameST & ~everST)[0]))
print(f"名含ST但末日非ST {int((nameST & ~lastST).sum())}只, 其中退市(status0) {int((nameST & ~lastST & (status=='0')).sum())}只(终名冻结), "
      f"在市 {int((nameST & ~lastST & (status=='1')).sum())}只: " +
      ", ".join(f"{syms[i]} {names[i]}" for i in np.where(nameST & ~lastST & (status=='1'))[0]))
print(f"末日isST {int(lastST.sum())}只, 全部名含ST? {bool((lastST <= nameST).all())}; 在市名含ST {int((nameST & (status=='1')).sum())}只")

print("\n== 2 股票-日级误剔/漏剔 (只计C有效日; 按名整只删历史 vs 点时删ST日) ==")
for label, m in [("名含ST股", nameST), ("名不含ST股", ~nameST)]:
    v = valid[:, m]; s = isST[:, m]
    print(f"{label}: 有效股票-日={int(v.sum())} 其中isST日={int((v & s).sum())} 非ST日={int((v & ~s).sum())}")
mis = int((valid[:, nameST] & ~isST[:, nameST]).sum())   # 误剔: 非ST日被整只删掉
leak = int((valid[:, ~nameST] & isST[:, ~nameST]).sum())  # 漏剔: ST日被保留
st_days = int((valid & isST).sum()); nonst_days = int((valid & ~isST).sum())
print(f"误剔(名ST股的非ST有效日被删)={mis} = 非ST有效日的 {mis/nonst_days:.2%}")
print(f"漏剔(名干净股的ST有效日被留)={leak} = 全部ST有效日的 {leak/st_days:.2%}")
print(f"按名删实际删掉 {int(valid[:, nameST].sum())} 股票-日, 其中真ST {int((valid[:,nameST]&isST[:,nameST]).sum())} ({int((valid[:,nameST]&isST[:,nameST]).sum())/int(valid[:,nameST].sum()):.1%}), 误伤非ST {mis/int(valid[:,nameST].sum()):.1%}")

print("\n== 3 逐年: ST股数/误剔/漏剔/进出 ==")
print("年 交易日 日均有效 日均ST(有效) 年末ST  年内曾ST 入ST 出ST 误剔日 漏剔日")
entry = np.zeros_like(isST); entry[1:] = isST[1:] & ~isST[:-1]
exit_ = np.zeros_like(isST); exit_[1:] = ~isST[1:] & isST[:-1]
for y in sorted(set(years)):
    t = years == y; last_t = np.where(t)[0][-1]
    print(f"{y} {int(t.sum()):4d} {valid[t].sum(axis=1).mean():8.1f} {(isST[t]&valid[t]).sum(axis=1).mean():8.1f} "
          f"{int((isST[last_t]&valid[last_t]).sum()):6d} {int(isST[t].any(axis=0).sum()):7d} {int(entry[t].sum()):4d} {int(exit_[t].sum()):4d} "
          f"{int((valid[t][:,nameST]&~isST[t][:,nameST]).sum()):7d} {int((valid[t][:,~nameST]&isST[t][:,~nameST]).sum()):7d}")

print("\n== 4 切换次数与ST spell ==")
switches = (isST[1:] != isST[:-1]).sum(axis=0)
print("每股切换次数分布(仅曾经ST):", dict(sorted(Counter(switches[everST].tolist()).items())))
print(f"总入ST {int(entry.sum())} 次, 总出ST {int(exit_.sum())} 次; 首日已ST {int(isST[0].sum())}只, 末日仍ST {int(lastST.sum())}只")
# 出ST分类: 出ST后20个交易日内仍有有效C = 继续交易(摘帽型); 否则消失型(退市/长停)
# 出ST三分类: 摘帽型(在市且继续交易) / 退市整理型(出ST后40日内最后交易, 含改名退市XX后isST转False) / 消失型
cat = Counter()
for t, i in zip(*np.where(exit_)):
    lv = np.where(valid[:, i])[0]
    last_v = lv[-1] if len(lv) else -1
    if not valid[t:t+20, i].any(): cat["消失型(出ST后20日内无交易)"] += 1
    elif last_v - t <= 40: cat["退市整理型(出ST后40日内终止交易)"] += 1
    else: cat["摘帽型(继续交易>40日)"] += 1
print("出ST分类:", dict(cat))
spells = []  # (len, stock, start, end_inclusive)
for i in range(len(syms)):
    s = isST[:, i]; d = np.diff(np.concatenate([[0], s.view(np.int8), [0]]))
    for a, bb in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
        spells.append((bb - a, i, a, bb - 1))
lens = np.array([s[0] for s in spells])
print(f"spell数 {len(spells)}; 长度(交易日索引) 中位 {np.median(lens):.0f} 均值 {lens.mean():.1f} p90 {np.percentile(lens,90):.0f} max {lens.max()}; "
      f"<=60日 {int((lens<=60).sum())}个, >250日 {int((lens>250).sum())}个")
# spell累计收益: spell前最后一个有效C -> spell内最后一个有效C
sret = []
for ln, i, a, bb in spells:
    pre = np.where(valid[:a, i])[0]; inside = np.where(valid[a:bb+1, i])[0]
    if len(pre) and len(inside):
        sret.append(C[a+inside[-1], i] / C[pre[-1], i] - 1)
sret = np.array(sret)
print(f"spell累计收益 n={len(sret)} 中位 {np.median(sret):.2%} 均值 {sret.mean():.2%} p10 {np.percentile(sret,10):.2%} p90 {np.percentile(sret,90):.2%} "
      f"跌超50% {np.mean(sret<-0.5):.1%} 涨超50% {np.mean(sret>0.5):.1%}")

print("\n== 5 日收益分布: 按t-1日isST ==")
R = np.full(C.shape, np.nan); R[1:] = C[1:] / C[:-1] - 1
rv = np.isfinite(R[1:]); prevST = isST[:-1]
for label, m in [("ST期(t-1 isST)", prevST), ("非ST期", ~prevST)]:
    r = R[1:][rv & m]
    print(f"{label}: n={len(r)} 均值 {r.mean():.4%} 中位 {np.median(r):.4%} sd {r.std():.3%} "
          f"p5 {np.percentile(r,5):.2%} p95 {np.percentile(r,95):.2%} <=-9% {np.mean(r<=-0.09):.2%} >=+9% {np.mean(r>=0.09):.2%} "
          f"<=-4.9% {np.mean(r<=-0.049):.2%} >=+4.9% {np.mean(r>=0.049):.2%}")
ent_r = R[1:][rv & entry[1:]]
ets, eis = np.where(entry)
print(f"入ST当日收益 n={len(ent_r)} 均值 {ent_r.mean():.3%} 中位 {np.median(ent_r):.3%} p10 {np.percentile(ent_r,10):.2%}")
print(f"入ST共{len(ets)}次: 当日有交易 {int(valid[ets,eis].sum())}, 前一日有交易(收益可测) {int(valid[ets-1,eis].sum())} "
      f"-> {int((valid[ets,eis]&~valid[ets-1,eis]).sum())}次为停牌后复牌同日戴帽, 停牌期跳空不在日收益内")
print(f"|日收益|>30% 共 {int((np.abs(R)>0.3).sum())} 个(疑IPO/复牌), 等权敏感性见下clip版")

print("\n== 6 等权终值偏差: 点时剔除 vs 按名/当前删历史 (日频等权, 无成本) ==")
variants = {
    "A 全部有效股": np.ones(len(syms), bool),
    "B 点时非ST(t-1 isST=False)": None,  # 逐日
    "C 按终名删(名含ST整只删)": ~nameST,
    "D 按末日isST删整只": ~lastST,
    "E 当前在市且名干净(status1&名非ST)": (status == "1") & ~nameST,
    "F 曾经ST整只删(极端前视)": ~everST,
    "G 双重过滤(名非ST 且 点时非ST)": "G",
}
def ew_series(mask_stock=None, pit=False, clip=None):
    r = R[1:].copy()
    if clip: r = np.clip(r, -clip, clip)
    m = np.isfinite(r)
    if pit: m &= ~prevST
    if mask_stock is not None: m &= mask_stock[None, :]
    cnt = m.sum(axis=1)
    daily = np.where(m, r, 0).sum(axis=1) / np.maximum(cnt, 1)
    return daily, cnt
res = {}
for label, mask in variants.items():
    daily, cnt = ew_series(mask_stock=(~nameST if isinstance(mask, str) else mask), pit=(mask is None or isinstance(mask, str)))
    res[label] = daily
    term = np.prod(1 + daily)
    nav = np.cumprod(1 + daily); dd = (nav / np.maximum.accumulate(nav) - 1).min()
    seg = {}
    for nm, (y0, y1) in {"2021-23": (2021, 2023), "2024-26": (2024, 2026)}.items():
        t = (years[1:] >= y0) & (years[1:] <= y1)
        seg[nm] = np.prod(1 + daily[t])
    print(f"{label}: 终值 {term:.4f}x 回撤 {dd:.1%} 2021-23 {seg['2021-23']:.4f}x 2024-26 {seg['2024-26']:.4f}x 日均持仓 {cnt.mean():.0f}")
b_term = np.prod(1 + res["B 点时非ST(t-1 isST=False)"])
for label in variants:
    if not label.startswith("B"):
        print(f"偏差 {label} / B点时 = {np.prod(1+res[label])/b_term:.4f} ({np.prod(1+res[label])/b_term-1:+.2%})")
for clip in [0.11, 0.30]:
    tb = np.prod(1 + ew_series(pit=True, clip=clip)[0])
    tc = np.prod(1 + ew_series(mask_stock=~nameST, clip=clip)[0])
    te = np.prod(1 + ew_series(mask_stock=(status=='1') & ~nameST, clip=clip)[0])
    print(f"clip±{clip:.0%}敏感性: B={tb:.4f}x C={tc:.4f}x C/B={tc/tb:.4f} E={te:.4f}x E/B={te/tb:.4f}")
print("\n注: meta.csv名称快照日期未核实(文件mtime 2026-12-10, 数据止2026-12-08); ST国晟名ST但全程isST=0, 或为数据止日后戴帽/快照时点差, 未核实.")
print("注: 价格复权方式未核实; 终值只作口径偏差量级, 非策略收益, 未计成本/T+1/涨跌停不可成交.")
