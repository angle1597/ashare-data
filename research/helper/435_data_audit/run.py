#!/usr/bin/env python3
"""435 数据审计: 面板缺失/复权跳变/退市末日/ST前视, 对W4影响量化.
数据: cache_full5_v2.npz + bs_aligned_v2.npz (allow_pickle=False, 不unpickle).
W4为近似重构(rp60=H/L 60日, min_periods=20), 信号数与392/417的247不完全一致, 污染率作量级估计.
"""
import hashlib
import numpy as np
import pandas as pd

P1 = "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz"
P2 = "/home/hatch/workspace/18w-work/bs_aligned_v2.npz"
for p in (P1, P2):
    print(p, "sha256=" + hashlib.sha256(open(p, "rb").read()).hexdigest())
z = np.load(P1, allow_pickle=False)
b = np.load(P2, allow_pickle=False)
O, C, H, L, V, days, syms = z["O"], z["C"], z["H"], z["L"], z["V"], z["days"], z["syms"]
isST, amt, close_bs = b["isST"], b["amt"].astype(float), b["close_bs"].astype(float)
T, N = C.shape
print(f"panel T={T} N={N} cells={T*N} days {days[0]}..{days[-1]} syms_match={bool((syms==b['syms']).all())} days_match={bool((days==b['days']).all())}")

valid = np.isfinite(C)
ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
ogap = np.full_like(C, np.nan); ogap[1:] = O[1:] / C[:-1] - 1

# ---- 1 缺失 ----
print("\n==1 缺失率==")
first = np.where(valid.any(0), np.argmax(valid, 0), -1)
last = np.where(valid.any(0), T - 1 - np.argmax(valid[::-1], 0), -1)
rows = np.arange(T)[:, None]
pre = (first >= 0) & (rows < first[None, :])
post = (first >= 0) & (rows > last[None, :])
interior = (first >= 0) & (rows >= first[None, :]) & (rows <= last[None, :])
print(f"never_valid_stocks={int((first<0).sum())} pre_cells={int(pre.sum())} interior_cells={int(interior.sum())} post_cells={int(post.sum())}")
for name, A in [("O", O), ("C", C), ("H", H), ("L", L), ("V", V), ("amt", amt), ("close_bs", close_bs)]:
    miss = ~np.isfinite(A)
    print(f"{name}: miss={int(miss.sum())} ({miss.mean()*100:.3f}%) pre_miss={int((miss&pre).sum())} interior_miss={int((miss&interior).sum())} ({(miss&interior).sum()/max(interior.sum(),1)*100:.3f}% of interior) post_miss={int((miss&post).sum())} validC_but_miss={int((miss&valid).sum())}")
print(f"isST: bool无缺失概念 True={int(isST.sum())} ({isST.mean()*100:.3f}%) True&pre={int((isST&pre).sum())} True&post={int((isST&post).sum())} True&Cmiss_interior={int((isST&interior&~valid).sum())}")
# interior gap runs (C missing between first/last)
gap_lens = []
for j in range(N):
    if first[j] < 0: continue
    m = ~valid[first[j]:last[j]+1, j]
    d = np.diff(np.concatenate(([0], m.view(np.int8), [0])))
    gap_lens += list(np.where(d == -1)[0] - np.where(d == 1)[0])
gap_lens = np.array(gap_lens)
print(f"interior_C_gap_runs={len(gap_lens)} cells={int(gap_lens.sum())} len1={int((gap_lens==1).sum())} 2-5={int(((gap_lens>=2)&(gap_lens<=5)).sum())} 6-20={int(((gap_lens>=6)&(gap_lens<=20)).sum())} 21-60={int(((gap_lens>=21)&(gap_lens<=60)).sum())} >60={int((gap_lens>60).sum())} max={int(gap_lens.max()) if len(gap_lens) else 0}")
# 一致性
tol = 0.011
print(f"OHLC逻辑: H<max(O,C)-tol={int((valid&(H<np.maximum(O,C)-tol)).sum())} L>min(O,C)+tol={int((valid&(L>np.minimum(O,C)+tol)).sum())} H<L={int((valid&(H<L)).sum())} C<=0={int((valid&(C<=0)).sum())} V<0={int((np.isfinite(V)&(V<0)).sum())} V==0&Cvalid={int((valid&(V==0)).sum())} V>0&Cmiss_interior={int((interior&~valid&(V>0)).sum())}")
both = valid & np.isfinite(close_bs)
diff = np.abs(C - close_bs)
print(f"C_vs_close_bs both={int(both.sum())} diff>0.011={int((both&(diff>0.011)).sum())} ({(both&(diff>0.011)).sum()/both.sum()*100:.4f}%) diff>1%rel={int((both&(diff>0.01*np.abs(C))).sum())} max_rel={float(np.nanmax(np.where(both,diff/np.abs(C),np.nan)))*100:.2f}%")

# ---- 2 异常跳变 ----
print("\n==2 异常跳变 (相邻行收益)==")
age = np.cumsum(valid, 0)  # 第k个有效日
consec = valid[1:] & valid[:-1]
r = ret[1:]
for th in (0.095, 0.105, 0.11, 0.15, 0.20, 0.30):
    up = consec & (r > th); dn = consec & (r < -th)
    print(f"|ret|>{th*100:.1f}%: up={int(up.sum())} down={int(dn.sum())} total={int(up.sum()+dn.sum())} ({(up.sum()+dn.sum())/consec.sum()*100:.4f}% of consec {int(consec.sum())})")
ab = consec & (np.abs(r) > 0.105)
print(f"abnormal>10.5% 分层: isST[t-1]={int((ab&isST[:-1]).sum())} 非ST={int((ab&~isST[:-1]).sum())} age<=10={int((ab&(age[1:]<=10)).sum())} age>10&非ST={int((ab&(age[1:]>10)&~isST[:-1]).sum())} V==0={int((ab&(V[1:]==0)).sum())} V缺失={int((ab&~np.isfinite(V[1:])).sum())}")
yrs = np.array([d[:4] for d in days])
for y in sorted(set(yrs)):
    m = yrs[1:] == y
    print(f"  {y}: consec={int(consec[m].sum())} ab>10.5%={int(ab[m].sum())} ({ab[m].sum()/max(consec[m].sum(),1)*100:.4f}%) 非ST&age>10={int((ab[m]&(age[1:][m]>10)&~isST[:-1][m]).sum())}")
st_ab = consec & isST[:-1] & (np.abs(r) > 0.055)
print(f"ST股 |ret|>5.5%: {int(st_ab.sum())} / ST consec {int((consec&isST[:-1]).sum())} ({st_ab.sum()/max((consec&isST[:-1]).sum(),1)*100:.3f}%) 其中>10.5%={int((st_ab&(np.abs(r)>0.105)).sum())}")
og = ogap[1:]
print(f"开盘跳空 |O/prevC-1|>10.5%: {int((consec&(np.abs(og)>0.105)).sum())} up={int((consec&(og>0.105)).sum())} down={int((consec&(og<-0.105)).sum())} 非ST&age>10={int((consec&(np.abs(og)>0.105)&~isST[:-1]&(age[1:]>10)).sum())}")
# 跨缺口收益 (上一有效价, 缺口>=1行)
print("--跨停牌缺口复牌首日收益--")
res_ret, res_gap = [], []
for j in range(N):
    idx = np.where(valid[:, j])[0]
    if len(idx) < 2: continue
    g = np.diff(idx)
    sel = g > 1
    if sel.any():
        res_gap += list(g[sel] - 1)
        res_ret += list(C[idx[1:][sel], j] / C[idx[:-1][sel], j] - 1)
res_ret, res_gap = np.array(res_ret), np.array(res_gap)
print(f"resumptions={len(res_ret)} |ret|>10.5%={int((np.abs(res_ret)>0.105).sum())} ({(np.abs(res_ret)>0.105).mean()*100:.3f}%) >20%={int((np.abs(res_ret)>0.20).sum())} gap中位={float(np.median(res_gap)):.0f} gap>20占比={(res_gap>20).mean()*100:.2f}%")

# ---- 3 退市/末日 ----
print("\n==3 退市股末日/冻结段==")
ended = (first >= 0) & (last < T - 1)
print(f"last_valid<面板末日股票={int(ended.sum())} last<=2026-11-27前20行以上(last<T-21)={int(((first>=0)&(last<T-21)).sum())}")
for y in sorted(set(yrs)):
    print(f"  last_valid年份 {y}: {int((ended&(yrs[last]==y)).sum())}")
# 末尾同价冻结段: 从last往前连续C相同且有效
frozen_tail = np.zeros(N, int)
for j in range(N):
    if first[j] < 0: continue
    k = last[j]
    while k > first[j] and valid[k-1, j] and C[k-1, j] == C[last[j], j]:
        k -= 1
    frozen_tail[j] = last[j] - k + 1
for lab, m in [("ended", ended), ("still_valid_at_end", (first>=0)&(last==T-1))]:
    f = frozen_tail[m]
    print(f"{lab}: n={int(m.sum())} frozen_tail>=2={int((f>=2).sum())} ({(f>=2).mean()*100:.1f}%) >=5={int((f>=5).sum())} >=20={int((f>=20).sum())} max={int(f.max()) if len(f) else 0}")
# 内部冻结段 >=5 (C不变, 有效) 及其中V
runs5, runs5_v0, runs5_cells = 0, 0, 0
for j in range(N):
    c = C[:, j]; same = np.zeros(T, bool)
    same[1:] = valid[1:, j] & valid[:-1, j] & (c[1:] == c[:-1])
    d = np.diff(np.concatenate(([0], same.view(np.int8), [0])))
    for s, e in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
        ln = e - s + 1  # same段长+1=同价天数
        if ln >= 5:
            runs5 += 1; runs5_cells += ln
            if np.all(~np.isfinite(V[s-1:e, j]) | (V[s-1:e, j] == 0)): runs5_v0 += 1
print(f"interior同价冻结段>=5日: runs={runs5} cells={runs5_cells} 其中全段V缺失/0={runs5_v0}")
last_ret = np.array([ret[last[j], j] if first[j] >= 0 and last[j] > 0 else np.nan for j in range(N)])
print(f"ended股末日收益: 中位={float(np.nanmedian(last_ret[ended]))*100:.2f}% <=-9.5%={int((last_ret[ended]<=-0.095).sum())}/{int(ended.sum())} ==0={int((last_ret[ended]==0).sum())}")

# ---- 4 ST翻转/前视 ----
print("\n==4 ST翻转与停牌关系==")
flip = np.zeros_like(isST); flip[1:] = isST[1:] != isST[:-1]
on = np.zeros_like(isST); on[1:] = isST[1:] & ~isST[:-1]
off = np.zeros_like(isST); off[1:] = ~isST[1:] & isST[:-1]
for lab, m in [("flip", flip), ("戴帽on", on), ("摘帽off", off)]:
    print(f"{lab}={int(m.sum())} 翻转日C缺失={int((m&~valid).sum())} ({(m&~valid).sum()/max(m.sum(),1)*100:.1f}%) 翻转日interior缺失={int((m&interior&~valid).sum())} pre/post={int((m&(pre|post)).sum())} 翻转日|ret|>10.5%={int((m&(np.abs(ret)>0.105)).sum())}")
for y in sorted(set(yrs)):
    m = yrs == y
    print(f"  {y}: isST占比={isST[m].mean()*100:.2f}% flips={int(flip[m].sum())}")
# 翻转发生在无交易期间: 翻转日C缺失或前一有效日距翻转>1行
flip_idx = np.argwhere(flip)
no_trade_flip = 0; next_ret = []
for t, j in flip_idx:
    prev_valid = np.where(valid[:t, j])[0]
    if not valid[t, j] or len(prev_valid) == 0 or prev_valid[-1] < t - 1:
        no_trade_flip += 1
    nv = np.where(valid[t:, j])[0]
    pv = np.where(valid[:t, j])[0]
    if len(nv) and len(pv):
        next_ret.append(C[t+nv[0], j] / C[pv[-1], j] - 1)
next_ret = np.array(next_ret)
print(f"翻转时无交易/前一有效日非t-1: {no_trade_flip}/{len(flip_idx)} ({no_trade_flip/len(flip_idx)*100:.1f}%) 翻转后首个有效价vs翻转前末价 |ret|>10.5%={int((np.abs(next_ret)>0.105).sum())}/{len(next_ret)}")

# ---- 5 W4影响 (近似重构) ----
print("\n==5 W4近似重构污染估计==")
mn = pd.DataFrame(L).rolling(60, min_periods=20).min().values
mx = pd.DataFrame(H).rolling(60, min_periods=20).max().values
with np.errstate(invalid="ignore", divide="ignore"):
    rp = (C - mn) / (mx - mn)
idx = np.array([i for i, d in enumerate(days) if "2021-01-04" <= d <= "2026-11-27"])
base = np.zeros_like(C, bool)
base[idx] = (ret[idx-1] >= 0.095) & ~(ret[idx-2] >= 0.095) & ~isST[idx-1] & (C[idx-1] >= 3) & (rp[idx-1] <= 0.5)
pool_t, pool_j = np.where(base)
band = (O[pool_t, pool_j] >= 0.96 * C[pool_t-1, pool_j]) & (O[pool_t, pool_j] <= 0.97 * C[pool_t-1, pool_j])
print(f"pool(rp60<=0.5)={len(pool_t)} pool中O缺失={int((~np.isfinite(O[pool_t,pool_j])).sum())} O在带内信号={int(band.sum())} (392/417正式247, 本重构近似)")
st_, sj = pool_t[band], pool_j[band]
ev = C[st_+1, sj] / O[st_, sj] - 1  # t开盘买, t+1收盘卖毛收益
ok = np.isfinite(ev)
print(f"信号={len(st_)} exit(t+1C)缺失={int((~ok).sum())} 事件毛均值={np.nanmean(ev)*100:.3f}% 中位={np.nanmedian(ev)*100:.3f}% n={int(ok.sum())}")
flags = {
    "t-1ret>10.5%(疑假涨停/复权跳变)": ret[st_-1, sj] > 0.105,
    "t-1ret>11%": ret[st_-1, sj] > 0.11,
    "age(t-1)<=10(次新)": age[st_-1, sj] <= 10,
    "ST翻转[t-5,t+1]内": np.array([flip[max(t-5,0):t+2, j].any() for t, j in zip(st_, sj)]),
    "t日V缺失/0": ~np.isfinite(V[st_, sj]) | (V[st_, sj] == 0),
    "t+1跌停近似(ret<=-9.5%,退出受阻)": ret[st_+1, sj] <= -0.095,
    "t..t+1有C缺失": ~valid[st_, sj] | ~valid[st_+1, sj],
    "信号股最终ended(last<T-21)": last[sj] < T - 21,
}
for lab, f in flags.items():
    print(f"{lab}: {int(f.sum())}/{len(st_)} ({f.mean()*100:.2f}%) 剔除后毛均值={np.nanmean(np.where(f,np.nan,ev))*100:.3f}% (差{(np.nanmean(np.where(f,np.nan,ev))-np.nanmean(ev))*100:+.3f}pp) 该组毛均值={np.nanmean(np.where(f,ev,np.nan))*100 if f.any() else float('nan'):.3f}%")
anyflag = np.zeros(len(st_), bool)
for lab in ["t-1ret>10.5%(疑假涨停/复权跳变)", "age(t-1)<=10(次新)", "ST翻转[t-5,t+1]内", "t日V缺失/0"]:
    anyflag |= flags[lab]
print(f"任一污染标记(假涨停/次新/ST翻转/V异常): {int(anyflag.sum())}/{len(st_)} ({anyflag.mean()*100:.2f}%) 剔除后毛均值={np.nanmean(np.where(anyflag,np.nan,ev))*100:.3f}%")
print("\n==6 补充样本==")
nv = syms[first < 0]
print(f"never_valid示例={list(nv[:10])} 前缀计数 sh={int(sum(s.startswith('sh') for s in nv))} sz={int(sum(s.startswith('sz') for s in nv))} 全缺失cells={len(nv)*T}")
ab_idx = np.argwhere(ab)
order = np.argsort(-np.abs(r[ab]))[:10]
for k in order:
    t, j = ab_idx[k]; t += 1
    print(f"ab例 {days[t]} {syms[j]} ret={ret[t,j]*100:.2f}% Cprev={C[t-1,j]:.2f} C={C[t,j]:.2f} isSTprev={bool(isST[t-1,j])} age={int(age[t,j])}")
flip_gaps = []
for t, j in flip_idx:
    pv = np.where(valid[:t, j])[0]
    flip_gaps.append(t - 1 - pv[-1] if len(pv) else 999)
flip_gaps = np.array(flip_gaps)
print(f"ST翻转距前一有效日间隔(行): 0={int((flip_gaps==0).sum())} 1={int((flip_gaps==1).sum())} 2-5={int(((flip_gaps>=2)&(flip_gaps<=5)).sum())} 6-20={int(((flip_gaps>=6)&(flip_gaps<=20)).sum())} >20={int((flip_gaps>20).sum())} 无前价={int((flip_gaps==999).sum())}")
print(f"close_bs在C interior缺失处有值={int((interior&~valid&np.isfinite(close_bs)).sum())} (疑停牌填充) close_bs在pre区有值={int((pre&np.isfinite(close_bs)).sum())}")
print("DONE")
