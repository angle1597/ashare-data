#!/usr/bin/env python3
"""4747 数据质量审计: 复权因子跳变(代理)/停牌补价/退市股最后交易日处理, 抽100只异常清单.
面板 cache_full5_v2.npz (O C H L V days syms) + bs_aligned_v2.npz (isST amt close_bs).
抽样: 抽样框=面板全部3446列, seed=20261216, default_rng.choice(N,100,replace=False), 按列号排序列示.
收益两口径: (a)相邻行两日C均有限的原始收益; (b)Cf前填收益(4745口径, 含复牌日对末次价跳变).
真退市名单/复权类型/封板状态面板未标注, 未核实; 异常计数 != 已证实错误(新股/复牌/除权等可合法超限).
formal_pass=0 审计项非策略."""
import os
import numpy as np

SEED = 20261216
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); CB = bs["close_bs"].astype(float); AMT = bs["amt"].astype(float)
rng = np.random.default_rng(SEED)
sample = np.sort(rng.choice(N, 100, replace=False))
print(f"DATA T={T} N={N} cells={T*N} {days[0]}..{days[-1]} isST_share={ISST.mean():.4f}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"MAIN all={main.all()} n={main.sum()} prefixes={sorted(set(s[-6:][:3] for s in syms))}")
print(f"SAMPLE seed={SEED} frame=all_{N}_columns n=100 idx={sample.tolist()}")
print("SAMPLE_SYMS " + " ".join(syms[i] for i in sample))

finC, finV = np.isfinite(C), np.isfinite(V)
traded = finC & finV & (V > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])

def q(a, ps=(10, 50, 90)):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) == 0: return "n=0"
    return f"n={len(a)} " + " ".join(f"p{p}={np.percentile(a,p):.4f}" for p in ps) + f" min={a.min():.4f} max={a.max():.4f} mean={a.mean():.4f}"

# ---------- (1) 跳变 ----------
# (a) 相邻行原始收益
valid_adj = np.zeros_like(finC); valid_adj[1:] = finC[1:] & finC[:-1] & (C[:-1] > 0)
Radj = np.full_like(C, np.nan); Radj[1:] = np.where(valid_adj[1:], C[1:]/np.where(C[:-1]==0, np.nan, C[:-1]) - 1, np.nan)
# (b) 前填收益 (4745口径)
Rff = np.zeros_like(C); Rff[1:] = Cf[1:]/Cf[:-1] - 1; Rff[~np.isfinite(Rff)] = 0; Rff[0] = 0
# 上一有限C距今的行数 (gap>1 表示复牌/间隔)
last_fin_idx = np.full((T, N), -1)
cur = np.full(N, -1)
for t in range(T):
    last_fin_idx[t] = cur
    cur = np.where(finC[t], t, cur)
gap = np.arange(T)[:, None] - last_fin_idx  # 当前行与上一有限C的行距, finC且非首行时有意义

def jump_stats(name, R, valid):
    print(f"JUMP {name} valid_cells={int(valid.sum())}")
    for thr in (0.105, 0.25):
        m = valid & (np.abs(R) > thr)
        print(f"  |R|>{thr:.3f} cells={int(m.sum())} stocks={int((m.sum(0)>0).sum())} share_valid={m.sum()/max(valid.sum(),1):.6f}"
              f" up={int((m&(R>0)).sum())} down={int((m&(R<0)).sum())}")
    m = valid & (np.abs(R) > 0.105)
    print(f"  |R|>10.5% split isST[t]: ST_cells={int((m&ISST).sum())} nonST_cells={int((m&~ISST).sum())}"
          f" ST_stocks={int(((m&ISST).sum(0)>0).sum())} nonST_stocks={int(((m&~ISST).sum(0)>0).sum())}")
    mst = valid & ISST & (np.abs(R) > 0.055)
    print(f"  ST格|R|>5.5%(ST限5%+0.5容差) cells={int(mst.sum())} stocks={int((mst.sum(0)>0).sum())} valid_ST_cells={int((valid&ISST).sum())}")
    m25 = valid & (np.abs(R) > 0.25)
    print(f"  |R|>25% split isST[t]: ST={int((m25&ISST).sum())} nonST={int((m25&~ISST).sum())}")

jump_stats("adjacent_raw", Radj, valid_adj)
valid_ff = np.zeros_like(finC); valid_ff[1:] = np.isfinite(Cf[1:]) & np.isfinite(Cf[:-1]) & (Cf[:-1] > 0) & finC[1:]
jump_stats("ffill_resumption_incl", Rff, valid_ff)
# bad格的gap构成 (ffill口径): gap==1 相邻日, gap>1 复牌间隔
bad = valid_ff & (np.abs(Rff) > 0.25)
print(f"BAD25_ffill gap1_cells={int((bad&(gap==1)).sum())} gap>1_cells={int((bad&(gap>1)).sum())}")
m105 = valid_ff & (np.abs(Rff) > 0.105)
print(f"GT105_ffill gap1_cells={int((m105&(gap==1)).sum())} gap>1_cells={int((m105&(gap>1)).sum())}"
      f" gap1_nonST={int((m105&(gap==1)&~ISST).sum())} gap1_ST={int((m105&(gap==1)&ISST).sum())}")
# bad明细 (全面板, 全部列出)
bi, bj = np.where(bad)
print(f"BAD25_DETAIL n={len(bi)}")
for t, j in zip(bi, bj):
    print(f"  {days[t]} {syms[j]} Rff={Rff[t,j]:+.4f} C={C[t,j]:.4f} prevCf={Cf[t-1,j]:.4f} gap={gap[t,j]} isST={bool(ISST[t,j])} V={V[t,j]:.0f}")
# 相邻日非ST |R|>10.5% 的幅度分布
sel = valid_adj & ~ISST & (np.abs(Radj) > 0.105)
print(f"ADJ_nonST_gt105 |R| dist: {q(np.abs(Radj[sel]))}")
sel = valid_adj & ISST & (np.abs(Radj) > 0.055)
print(f"ADJ_ST_gt55 |R| dist: {q(np.abs(Radj[sel]))}")
# 开盘跳空代理 (复权因子跳变线索): O[t]/C[t-1]-1 相邻有限
valid_o = np.zeros_like(finC); valid_o[1:] = np.isfinite(O[1:]) & finC[:-1] & (C[:-1] > 0)
Ro = np.full_like(C, np.nan); Ro[1:] = np.where(valid_o[1:], O[1:]/np.where(C[:-1]==0, np.nan, C[:-1]) - 1, np.nan)
for thr in (0.105, 0.25):
    m = valid_o & (np.abs(Ro) > thr)
    print(f"OPEN_GAP |O/prevC-1|>{thr:.3f} cells={int(m.sum())} stocks={int((m.sum(0)>0).sum())} nonST={int((m&~ISST).sum())} ST={int((m&ISST).sum())}")


# 超限格归因诊断: 上市初期(first_fin后天数)/前日ST状态/逐年
first_fin_tmp = np.where(finC.any(0), np.argmax(finC, 0), -1)
tenure = np.arange(T)[:, None] - first_fin_tmp[None, :]
prev_st = np.zeros_like(ISST); prev_st[1:] = ISST[:-1]
for nm, m in (("nonST_gt105_adj", valid_adj & ~ISST & (np.abs(Radj) > 0.105)),
              ("ST_gt55_adj", valid_adj & ISST & (np.abs(Radj) > 0.055))):
    by = {}
    for t in range(T): by[days[t][:4]] = by.get(days[t][:4], 0) + int(m[t].sum())
    print(f"EXCEED_DIAG {nm} cells={int(m.sum())} tenure<=1:{int((m&(tenure<=1)).sum())} <=5:{int((m&(tenure<=5)).sum())} <=20:{int((m&(tenure<=20)).sum())}"
          f" prevST={int((m&prev_st).sum())} prevNonST={int((m&~prev_st).sum())} by_year={dict(sorted(by.items()))}")

# ---------- (2) 停牌/缺失 ----------
tot = T * N
print(f"MISS total_cells={tot}")
for nm, A in (("O",O),("C",C),("H",H),("L",L),("V",V),("close_bs",CB),("amt",AMT)):
    nf = ~np.isfinite(A)
    print(f"  {nm} nonfinite={int(nf.sum())} share={nf.mean():.4f} stocks_any={int((nf.sum(0)>0).sum())}")
print(f"  V==0 cells={int((finV&(V==0)).sum())} V<0 cells={int((finV&(V<0)).sum())}")
print(f"  C_finite_V0={int((finC&finV&(V==0)).sum())} stocks={int(((finC&finV&(V==0)).sum(0)>0).sum())}")
print(f"  C_finite_V_nonfinite={int((finC&~finV).sum())} C_nonfinite_Vpos={int((~finC&finV&(V>0)).sum())} C_nonfinite_V0={int((~finC&finV&(V==0)).sum())}")
print(f"  traded(C_fin&V>0)={int(traded.sum())} share={traded.mean():.4f}")
ohlc_fin = np.isfinite(O) & finC & np.isfinite(H) & np.isfinite(L)
partial = (np.isfinite(O)|finC|np.isfinite(H)|np.isfinite(L)) & ~ohlc_fin
print(f"  OHLC_all_finite={int(ohlc_fin.sum())} OHLC_partial_missing={int(partial.sum())} OHLC_all_missing={int((~np.isfinite(O)&~finC&~np.isfinite(H)&~np.isfinite(L)).sum())}")
never = ~finC.any(0)
print(f"  never_finite_C stocks={int(never.sum())} never_traded stocks={int((~traded.any(0)).sum())}")
first_fin = np.where(finC.any(0), np.argmax(finC, 0), -1)
last_fin = np.where(finC.any(0), T-1-np.argmax(finC[::-1], 0), -1)
leading = np.where(first_fin >= 0, first_fin, T)          # 首个有限C之前的格数 (上市前/未入池, 前填救不了)
trailing = np.where(last_fin >= 0, T-1-last_fin, 0)       # 末个有限C之后的格数 (前填一直 carried)
interior_miss = (~finC).sum(0) - leading - trailing
print(f"  C_missing_decomp leading_cells={int(leading.sum())} interior_cells={int(interior_miss.sum())} trailing_cells={int(trailing.sum())}"
      f" sum={int(leading.sum()+interior_miss.sum()+trailing.sum())} check_nonfiniteC={int((~finC).sum())}")
print(f"  ffill_masked_cells(interior+trailing)={int(interior_miss.sum()+trailing.sum())} share_of_cells={(interior_miss.sum()+trailing.sum())/tot:.4f}")
print(f"  stocks_with_interior_miss={int((interior_miss>0).sum())} stocks_with_trailing>0={int((trailing>0).sum())} stocks_leading>0={int((leading>0).sum())}")
lead_ever = leading[(leading>0)&(first_fin>=0)]
print(f"  leading_len_per_stock(>0,曾有价): {q(lead_ever)}")
print(f"  never_finite_C_syms_first20={[syms[j] for j in np.where(never)[0][:20]]} close_bs_finite_cells_in_never={int(np.isfinite(CB[:,never]).sum())} isST_any_in_never={int(ISST[:,never].any(0).sum())}")
print(f"  trailing_len_per_stock(>0): {q(trailing[trailing>0])}")
# 内部缺失段长分布 (首末有限C之间连续非有限C段)
seg_lens = []
for j in range(N):
    if first_fin[j] < 0: continue
    col = finC[first_fin[j]:last_fin[j]+1, j]
    run = 0
    for x in col:
        if not x: run += 1
        elif run: seg_lens.append(run); run = 0
    if run: seg_lens.append(run)
seg = np.array(seg_lens)
print(f"  interior_segments n={len(seg)} total_cells={int(seg.sum())} len: {q(seg)}")
for lo, hi, lab in ((1,1,"1"),(2,2,"2"),(3,5,"3-5"),(6,10,"6-10"),(11,20,"11-20"),(21,60,"21-60"),(61,10**9,">60")):
    m = (seg >= lo) & (seg <= hi)
    print(f"    seglen {lab}: segs={int(m.sum())} cells={int(seg[m].sum())}")
# 最长内部段 Top10
long_segs = []
for j in range(N):
    if first_fin[j] < 0: continue
    col = finC[first_fin[j]:last_fin[j]+1, j]; run = 0; start = 0
    for i, x in enumerate(col):
        if not x:
            if run == 0: start = i
            run += 1
        elif run:
            long_segs.append((run, syms[j], days[first_fin[j]+start], days[first_fin[j]+i-1])); run = 0
    if run: long_segs.append((run, syms[j], days[first_fin[j]+start], days[last_fin[j]]))
for r, s, a, b in sorted(long_segs, reverse=True)[:10]:
    print(f"    LONGSEG {s} len={r} {a}..{b} (其后复牌)")

# ---------- (3) OHLC逻辑 ----------
def logic(name, mask, denom):
    print(f"LOGIC {name} cells={int(mask.sum())} stocks={int((mask.sum(0)>0).sum())} share_denom={mask.sum()/max(denom,1):.6f}")
both_hl = np.isfinite(H) & np.isfinite(L)
logic("H<L_strict", both_hl & (H < L - 1e-9), both_hl.sum())
logic("H<L_by>0.011", both_hl & (H < L - 0.011), both_hl.sum())
logic("O_outside_[L,H]_strict", ohlc_fin & ((O < L - 1e-9) | (O > H + 1e-9)), ohlc_fin.sum())
logic("O_outside_by>0.011", ohlc_fin & ((O < L - 0.011) | (O > H + 0.011)), ohlc_fin.sum())
logic("C_outside_[L,H]_strict", ohlc_fin & ((C < L - 1e-9) | (C > H + 1e-9)), ohlc_fin.sum())
logic("C_outside_by>0.011", ohlc_fin & ((C < L - 0.011) | (C > H + 0.011)), ohlc_fin.sum())
for nm, A in (("O",O),("C",C),("H",H),("L",L)):
    logic(f"{nm}<=0_finite", np.isfinite(A) & (A <= 0), np.isfinite(A).sum())
logic("H==L_finite", both_hl & (H == L), both_hl.sum())
logic("O==H==L==C_finite", ohlc_fin & (O==H) & (H==L) & (L==C), ohlc_fin.sum())
# 逻辑异常明细 (若有, 至多列20)
lm = ohlc_fin & ((H < L - 1e-9) | (O < L - 1e-9) | (O > H + 1e-9) | (C < L - 1e-9) | (C > H + 1e-9))
li, lj = np.where(lm)
print(f"LOGIC_DETAIL n={len(li)} (列前20)")
for t, j in list(zip(li, lj))[:20]:
    print(f"  {days[t]} {syms[j]} O={O[t,j]} H={H[t,j]} L={L[t,j]} C={C[t,j]}")

one_price = ohlc_fin & (O==H) & (H==L) & (L==C)
print(f"LOGIC one_price_Vpos={int((one_price&finV&(V>0)).sum())} one_price_V0_or_nan={int((one_price&~(finV&(V>0))).sum())} (封板/停牌补价未核实)")
# ---------- (4) 退市代理 ----------
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
for cut in (20, 60, 120, 250):
    print(f"DELIST_PROXY last_traded < panel_end-{cut}d: n={int((last_tr < (T-1)-cut).sum())} (含长期停牌,真退市未核实)")
proxy_all = last_tr < (T-1) - 60
proxy = proxy_all & (last_tr >= 0)   # 主口径: 曾成交且末次成交早于面板末60交易日
never_traded = last_tr < 0
print(f"DELIST60 ever_traded_proxy n={int(proxy.sum())} share_universe={proxy.mean():.4f} plus_never_traded={int(never_traded.sum())} proxy_all_incl_never={int(proxy_all.sum())}")
yrs_last = {}
for j in np.where(proxy & (last_tr >= 0))[0]:
    yrs_last[days[last_tr[j]][:4]] = yrs_last.get(days[last_tr[j]][:4], 0) + 1
print(f"DELIST60 last_traded_year {dict(sorted(yrs_last.items()))}")
since = (T-1) - last_tr[proxy & (last_tr >= 0)]
print(f"DELIST60 trading_days_since_last: {q(since)}")
trail_proxy = trailing[proxy].sum()  # 曾成交代理的尾部前填格
print(f"DELIST60 trailing_ffill_cells={int(trail_proxy)} share_all_cells={trail_proxy/tot:.4f} trailing_all_stocks={int(trailing.sum())}")
# 末次成交价与最后5个成交日收益 (5个收益=末价/第6末价-1; 另报末1日)
last_px, ret5, ret1, ret20 = [], [], [], []
for j in np.where(proxy & (last_tr >= 0))[0]:
    idx = np.where(traded[:, j])[0]
    px = C[idx, j]
    last_px.append(px[-1])
    if len(px) >= 2: ret1.append(px[-1]/px[-2]-1)
    if len(px) >= 6: ret5.append(px[-1]/px[-6]-1)
    if len(px) >= 21: ret20.append(px[-1]/px[-21]-1)
last_px, ret5, ret1, ret20 = map(np.array, (last_px, ret5, ret1, ret20))
print(f"DELIST60 last_price: {q(last_px)} lt3={int((last_px<3).sum())} lt1={int((last_px<1).sum())}")
print(f"DELIST60 ret_last1_traded: {q(ret1)} lt-9%={int((ret1<-0.09).sum())}")
print(f"DELIST60 ret_last5_traded(5rets): {q(ret5)} lt-20%={int((ret5<-0.20).sum())} lt-50%={int((ret5<-0.50).sum())} gt+20%={int((ret5>0.20).sum())}")
print(f"DELIST60 ret_last20_traded(20rets): {q(ret20)} lt-50%={int((ret20<-0.50).sum())}")
order = np.argsort(ret5)[:10]; pj = np.where(proxy & (last_tr >= 0))[0]
# ret5 与 pj 不完全对齐(需>=6个成交日), 重算对齐版列最差10
rows = []
for j in pj:
    idx = np.where(traded[:, j])[0]; px = C[idx, j]
    if len(px) >= 6: rows.append((px[-1]/px[-6]-1, syms[j], days[idx[-1]], px[-1], bool(ISST[idx[-1], j])))
for r, s, dt_, px, st in sorted(rows)[:10]:
    print(f"  DELIST60_WORST5 {s} last={dt_} last_px={px:.4f} ret5={r:+.4f} isST_at_last={st}")
print(f"DELIST60 isST_at_last_traded={int(sum(1 for j in pj if ISST[last_tr[j],j]))} of {len(pj)}")
# 前填0收益影响的情景量化 (非估计): 若等权全宇宙持有至末价且真实回收为0
print(f"FFILL_SCENARIO equal_weight_all_universe_weight_of_ever_traded_proxy={proxy.sum()/N:.4f} (若真实回收0且按末价估值,净值高估上限=该权重; 真实回收未核实)")

# ---------- (5) close_bs vs C ----------
both = finC & np.isfinite(CB)
print(f"BS both_finite={int(both.sum())} C_only={int((finC&~np.isfinite(CB)).sum())} bs_only={int((~finC&np.isfinite(CB)).sum())} neither={int((~finC&~np.isfinite(CB)).sum())}")
diff = np.where(both, CB - C, np.nan); rel = np.where(both & (C > 0), CB/np.where(C==0, np.nan, C) - 1, np.nan)
for thr in (0.0, 0.005, 0.011, 0.05):
    m = both & (np.abs(diff) > thr)
    print(f"  |close_bs-C|>{thr} cells={int(m.sum())} stocks={int((m.sum(0)>0).sum())} share_both={m.sum()/max(both.sum(),1):.6f}")
for thr in (0.001, 0.01, 0.10):
    m = both & (np.abs(rel) > thr)
    print(f"  |close_bs/C-1|>{thr} cells={int(m.sum())} stocks={int((m.sum(0)>0).sum())} share_both={m.sum()/max(both.sum(),1):.6f}")
print(f"  rel_diff dist(both,C>0): {q(rel[both&(C>0)], ps=(1,50,99))}")
# 比率 C/close_bs 的日间阶跃 (复权因子变化线索): 相邻两日both有限
ratio = np.where(both & (CB > 0), C/np.where(CB==0, np.nan, CB), np.nan)
valid_r = np.zeros_like(both); valid_r[1:] = np.isfinite(ratio[1:]) & np.isfinite(ratio[:-1]) & (ratio[:-1] > 0)
dr = np.full_like(C, np.nan); dr[1:] = np.where(valid_r[1:], ratio[1:]/np.where(ratio[:-1]==0, np.nan, ratio[:-1]) - 1, np.nan)
for thr in (0.001, 0.01, 0.05):
    m = valid_r & (np.abs(dr) > thr)
    print(f"  RATIO_STEP |d(C/close_bs)|>{thr} cells={int(m.sum())} stocks={int((m.sum(0)>0).sum())} share_valid={m.sum()/max(valid_r.sum(),1):.6f}")
# 不一致格按年
m = both & (np.abs(diff) > 0.011)
by_year = {}
for t in range(T):
    by_year[days[t][:4]] = by_year.get(days[t][:4], 0) + int(m[t].sum())
print(f"  BS_MISMATCH_gt0.011_by_year {dict(sorted(by_year.items()))}")
print(f"  C_gt_close_bs_by>0.011 cells={int((both&((C-CB)>0.011)).sum())} close_bs_gt_C_by>0.011 cells={int((both&((CB-C)>0.011)).sum())}")
for y in sorted(set(x[:4] for x in days)):
    rows = [t for t in range(T) if days[t][:4] == y]
    r = ratio[rows]; r = r[np.isfinite(r)]
    print(f"  RATIO_C_over_close_bs {y} p10={np.percentile(r,10):.4f} p50={np.percentile(r,50):.4f} p90={np.percentile(r,90):.4f}")
print(f"  last_day {days[-1]} both={int(both[-1].sum())} mismatch_gt0.011={int((both[-1]&(np.abs(diff[-1])>0.011)).sum())}")
bso = ~finC & np.isfinite(CB)
by2 = {}
for t in range(T): by2[days[t][:4]] = by2.get(days[t][:4], 0) + int(bso[t].sum())
print(f"  BS_ONLY(C缺失close_bs有限) cells={int(bso.sum())} stocks={int((bso.sum(0)>0).sum())} by_year={dict(sorted(by2.items()))}")

# ---------- (6) 抽样100只逐只 ----------
print("SAMPLE100_TABLE sym first_fin last_traded bad25_ff gt105_adj_nonST gt55_adj_ST Cmiss_interior Cmiss_trail CfinV0 OHLCviol bs_mismatch_gt0.011 delist60 never_traded")
hard = []
for j in sample:
    b25 = int(bad[:, j].sum())
    g105 = int((valid_adj[:, j] & ~ISST[:, j] & (np.abs(Radj[:, j]) > 0.105)).sum())
    g55 = int((valid_adj[:, j] & ISST[:, j] & (np.abs(Radj[:, j]) > 0.055)).sum())
    v0 = int((finC[:, j] & finV[:, j] & (V[:, j] == 0)).sum())
    oh = int(lm[:, j].sum())
    bsm = int((both[:, j] & (np.abs(diff[:, j]) > 0.011)).sum())
    dl = int(proxy[j]); nv = int(never_traded[j])
    print(f"  {syms[j]} {days[first_fin[j]] if first_fin[j]>=0 else 'NA'} {days[last_tr[j]] if last_tr[j]>=0 else 'NA'}"
          f" {b25} {g105} {g55} {int(interior_miss[j])} {int(trailing[j])} {v0} {oh} {bsm} {dl} {nv}")
    if b25 or g105 or g55 or v0 or oh or bsm or dl or nv:
        hard.append((syms[j], b25, g105, g55, int(interior_miss[j]), int(trailing[j]), v0, oh, bsm, dl,
                     days[last_tr[j]] if last_tr[j] >= 0 else "NA", nv))
print(f"SAMPLE100 hard_anomaly_stocks={len(hard)} of 100 (定义: bad25/gt105非ST/gt55_ST/C有限V0/OHLC违反/bs不一致>0.011/退市代理/从未成交 任一>0; 内部停牌缺失不单独算硬异常)")
for h in hard:
    print(f"  HARD {h[0]} bad25={h[1]} gt105nonST={h[2]} gt55ST={h[3]} miss_interior={h[4]} miss_trail={h[5]} CfinV0={h[6]} OHLC={h[7]} bs_mismatch={h[8]} delist60={h[9]} last_traded={h[10]} never_traded={h[11]}")
# 抽样 vs 全面板率对照
def rate(mask_cols):
    return mask_cols.mean()
print(f"SAMPLE_VS_FULL bad25_stock_rate sample={rate(bad[:,sample].sum(0)>0):.4f} full={rate(bad.sum(0)>0):.4f}"
      f" delist60_ever sample={proxy[sample].mean():.4f} full={proxy.mean():.4f} never_traded sample={never_traded[sample].mean():.4f} full={never_traded.mean():.4f}"
      f" interior_miss_cells_per_stock sample={interior_miss[sample].mean():.2f} full={interior_miss.mean():.2f}"
      f" bs_mismatch_cells_per_stock sample={(both[:,sample]&(np.abs(diff[:,sample])>0.011)).sum()/100:.2f} full={m.sum()/N:.2f}")
print("SUMMARY formal_pass=0 audit_not_strategy split_half=not_applicable rolling_oos=not_applicable")
