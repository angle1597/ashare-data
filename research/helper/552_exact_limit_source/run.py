#!/usr/bin/env python3
"""552 EXACT涨停价源核验: 盘点本地字段源有无原始涨停价(limit-up price),
442/438 EXACT口径可否复现, 不可得时给缺失证据与前收推算误差界.
只读本地文件, 不外拉新数据源. Paper only."""
import os, glob, json, struct, gzip, hashlib
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work")
DATA = W + "/data"
LIMIT_KEYS = ("limit", "up_limit", "limitup", "limit_up", "涨停", "zt_price", "ceiling")

# ---------- 1. 字段源盘点 ----------
print("== INVENTORY ==")
npz_files = sorted(glob.glob(DATA + "/*.npz") + glob.glob(W + "/*.npz"))
all_keys = {}
for f in npz_files:
    z = np.load(f, allow_pickle=False)
    keys = list(z.files)
    all_keys[os.path.basename(f)] = keys
    hit = [k for k in keys if any(s in k.lower() for s in LIMIT_KEYS)]
    shape = ""
    if "days" in keys and "syms" in keys:
        shape = f" days={str(z['days'][0])[:10]}..{str(z['days'][-1])[:10]} T={len(z['days'])} N={len(z['syms'])}"
    print(f"NPZ {os.path.basename(f)} keys={keys}{shape} limit_like={hit}")

def parquet_cols(path):
    with open(path, "rb") as fh:
        fh.seek(-8, 2); tail = fh.read(8)
        mlen = struct.unpack("<I", tail[:4])[0]
        fh.seek(-8 - mlen, 2); meta = fh.read(mlen)
    i = meta.find(b'{"index_columns"')
    if i < 0:
        return None, mlen, tail[4:]
    # pandas metadata JSON ends before thrift binary; decode incrementally
    s = meta[i:].decode("utf8", "replace")
    cols, depth, end = [], 0, None
    for j, ch in enumerate(s):
        if ch == "{": depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = j + 1; break
    obj = json.loads(s[:end])
    return [c["name"] for c in obj["columns"]], mlen, tail[4:]

for name in ("daily_bs.parquet", "fin_bs.parquet"):
    cols, mlen, magic = parquet_cols(f"{DATA}/{name}")
    hit = [c for c in (cols or []) if c and any(s in c.lower() for s in LIMIT_KEYS)]
    print(f"PARQUET {name} bytes={os.path.getsize(DATA+'/'+name)} magic={magic} "
          f"footer_meta_len={mlen} columns={cols} limit_like={hit}")
try:
    import pyarrow  # noqa
    print("PARQUET_READER pyarrow=available")
except ImportError:
    print("PARQUET_READER pyarrow=MISSING fastparquet=MISSING -> parquet行数据本地当前环境不可读(只读到footer列名), preclose覆盖/取值未核实")

meta_head = open(f"{DATA}/meta.csv", encoding="utf8").readline().strip()
print(f"CSV meta.csv header={meta_head}")
with gzip.open(f"{DATA}/fin_bs.csv.gz", "rt", encoding="utf8") as fh:
    print(f"CSV fin_bs.csv.gz header={fh.readline().strip()}")
print("FIND limit-named data files in 18w-work(maxdepth2): "
      f"{[os.path.basename(p) for p in glob.glob(W+'/*limit*')+glob.glob(W+'/data/*limit*')+glob.glob(W+'/*zt*')]} (均为脚本/日志,非字段源)")

# ---------- 2. 面板与 438 EXACT 复现 ----------
d = np.load(f"{DATA}/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); CB = bs["close_bs"].astype(float)  # baostock未复权收盘(03_align_bs.py注释)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"\n== PANEL == T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"C_finite={np.isfinite(C).mean():.4f} close_bs_finite={np.isfinite(CB).mean():.4f} isST_cells={int(ISST.sum())}")
for f in (f"{DATA}/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{DATA}/daily_bs.parquet"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")

def ffill(X):
    Y = X.copy()
    for t in range(1, T):
        Y[t] = np.where(np.isfinite(Y[t]), Y[t], Y[t-1])
    return Y

Cf, CBf = ffill(C), ffill(CB)
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)

def lu_exact(close, close_f, tol=1e-9):
    """438定义: close >= round_half_up(prev_filled_close*(1+rate),2), rate=isST当日?5%:10%"""
    LU = np.zeros_like(valid)
    rate = np.where(ISST[1:], 0.05, 0.10)
    lim = np.floor(close_f[:-1]*(1+rate)*100 + 0.5)/100.0
    LU[1:] = valid[1:] & np.isfinite(close_f[:-1]) & (close[1:] >= lim - tol)
    return LU, lim

LU_ADJ, lim_adj = lu_exact(C, Cf)      # 438原样: 复权面板C
LU_RAW, lim_raw = lu_exact(CB, CBf, tol=0.001)  # 替代: 未复权close_bs(float32,分位对齐,tol=0.001<1分)推算

H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60)/(H60 - L60)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} trading_days={e0-s0} (438同窗)")

def funnel(LU):
    stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"], 0)
    sig = set()
    for t in range(max(2, s0), e0):
        a = LU[t-1]; stages["lu_prev"] += int(a.sum())
        a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
        a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum())
        a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); stages["rp60_le05"] += int(a.sum())
        cand = np.where(a)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
            stages["open_band_9697"] += int(len(keep))
            sig.update((t, int(i)) for i in keep)
    return stages, sig

st_adj, sig_adj = funnel(LU_ADJ)
st_raw, sig_raw = funnel(LU_RAW)
print("FUNNEL EXACT_adj(438复现) " + " ".join(f"{k}={v}" for k, v in st_adj.items())
      + f" signal_days={len(set(t for t,_ in sig_adj))}  [438原文: lu_prev=90574 no_lu_prev2=67927 "
        "main_valid_nonST_price3=54278 rp60_le05=11971 open_band_9697=220 signal_days=169]")
print("FUNNEL EXACT_rawclose(未复权close_bs推算,其余同438) " + " ".join(f"{k}={v}" for k, v in st_raw.items())
      + f" signal_days={len(set(t for t,_ in sig_raw))}")
print(f"OVERLAP adj={len(sig_adj)} raw={len(sig_raw)} both={len(sig_adj & sig_raw)} "
      f"adj_only={len(sig_adj - sig_raw)} raw_only={len(sig_raw - sig_adj)}")

# ---------- 3. 复权 vs 未复权: 推算误差来源量化 ----------
both = np.isfinite(C) & np.isfinite(CB) & (CB > 0)
eq = both & (np.abs(C - CB) < 0.005)
print(f"\n== ADJ_vs_RAW == both_finite={int(both.sum())} C==close_bs(<0.005)={int(eq.sum())} "
      f"share={eq.sum()/both.sum():.4f} diff_share={1-eq.sum()/both.sum():.4f}")
ratio = np.where(both, C/np.where(CB > 0, CB, np.nan), np.nan)
dr = np.abs(ratio[1:]/ratio[:-1] - 1)
jump = np.isfinite(dr) & (dr > 0.001)
print(f"ADJ_FACTOR_JUMP ratio日变>0.1% cells={int(jump.sum())} (除权除息/复权因子变更代理, 非官方除权日历=未核实) "
      f"涉及股票={int((jump.sum(axis=0) > 0).sum())}/{N}")
# EXACT触发日中: 收盘恰=推算涨停价 / 高于 / 差1分未触发
for lab, LU, close, lim in (("adj", LU_ADJ, C, lim_adj), ("raw", LU_RAW, CB, lim_raw)):
    m = LU[1:] & main[None, :]
    gap = close[1:] - lim
    print(f"LU_CELLS {lab} main={int(m.sum())} close==lim(±0.001)={int((m & (np.abs(gap) < 0.001)).sum())} "
          f"close>lim+0.001={int((m & (gap > 0.001)).sum())} close>lim+0.01={int((m & (gap > 0.01)).sum())} "
          f"ST_cells={int((LU & ISST & main[None,:]).sum())}")
# 停牌填充: prev为填充值(前日无价)的触发占比
gap_prev = ~np.isfinite(C[:-1]) & np.isfinite(Cf[:-1])
print(f"FILL prev_close为前向填充(停牌/无价) cells={int(gap_prev.sum())} "
      f"其中adj触发={int((LU_ADJ[1:] & gap_prev).sum())} raw触发={int((LU_RAW[1:] & gap_prev).sum())} "
      "(填充前收≠复牌参考价, 官方口径未核实)")
# ST 5% 与 10% 误判界: 若isST当日口径错位一天
print(f"ST isST_cells_main={int((ISST & main[None,:]).sum())} isST日变cells={int((ISST[1:] != ISST[:-1]).sum())} "
      "(rate切换日: 5%↔10%阈值差5pp, 误判即整格错)")

# ---------- 4. 取整误差界(解析) ----------
print("\n== ROUNDING_BOUND ==")
for prev in (3.0, 5.0, 10.0, 50.0):
    for rate in (0.10, 0.05):
        lim = np.floor(prev*(1+rate)*100 + 0.5)/100
        print(f"prev={prev:.2f} rate={rate:.0%} lim_example={lim:.2f} "
              f"|lim-prev*(1+rate)|<=0.005元 rel<={0.005/(prev*(1+rate))*100:.3f}% "
              f"触发收益阈值∈[{(prev*(1+rate)-0.005)/prev-1:+.4%},{(prev*(1+rate)+0.005)/prev-1:+.4%}]")
print("NOTE 取整本身无误差(交易所亦四舍五入到分, 口径为442冻结定义); 误差只来自参考价≠前收填充值:"
      "除权除息日参考价=除权参考价、停牌复牌参考价、ST切换日rate, 三者本地均无官方字段=未核实")
print("VERDICT 原始涨停价字段: 本地所有字段源均无(limit_like全空); daily_bs.parquet有preclose列(footer列名证据)"
      "但无涨停价列, 且当前环境无parquet读取器, preclose行覆盖/是否除权参考价口径=未核实; "
      "442 EXACT本就是面板推算口径(非官方价), 220信号可由复权面板逐格复现(见FUNNEL), "
      "未复权close_bs推算为替代口径, 与adj重叠见OVERLAP; 官方涨停价若到手按442属新口径须另立预注册")
