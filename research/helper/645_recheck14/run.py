"""645 数据落地复查十四(与549合并判定, 与620逐项diff): 复用620探针同口径复查 + data-3y三年日线核查.
全落地判定(549口径): 2026-12-10或12-11全市场日线进入面板/daily_bs(含amount/isST),
或12月公告原始分片/announce_date行存在. signal_date=2026-12-01不算12月公告.
data-3y(~/workspace/data-3y/, Sina填充12-09~11): 只查不预判——流式统计12-09/10/11行数
与amount/isST/turnover空白数; 冷门池定义=成交额最低20%(25项), amount空白则新信号日
无法构造冷门池, isST空白则点时ST过滤无法做, 故价格行存在 != 549口径全落地.
未全落地则不重跑冷门+R2、不重复空跑, 改做638附录W4删极端值独立抽查(640已抽查冷门主体, 本项不重复; W4构造同638附录); 不凑数、不外爬新源. 仓内只读PAT探针; 本脚本不推仓库(交付三文件由外部push-file推送).
"""
import os, sys, glob, json, subprocess, datetime, gzip, csv
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np
from zoneinfo import ZoneInfo
W = os.path.expanduser("~/workspace/18w-work")
print("CHECK_TIME_CST", datetime.datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S"))
landed = False
panel_sizes = {}
for name in ["cache_full5_v2.npz", "cache_full5.npz", "cache_full5_9y.npz", "cache_full5_stfiltered.npz"]:
    p = f"{W}/data/{name}"; d = np.load(p, allow_pickle=False)
    days = [str(x)[:10] for x in d["days"]]
    hit = [x for x in ("2026-12-09", "2026-12-10", "2026-12-11") if x in days]
    panel_sizes[name] = os.path.getsize(p)
    print(f"PANEL {name} {days[0]}..{days[-1]} ndays={len(days)} size={os.path.getsize(p)} dec09_11_present={hit}")
    if "2026-12-10" in days or "2026-12-11" in days:
        landed = True
import pyarrow.parquet as pq
p = f"{W}/data/daily_bs.parquet"; pf = pq.ParquetFile(p)
col = [c for c in pf.schema_arrow.names if "date" in c.lower()][0]
s = pf.read(columns=[col]).column(col).to_pandas()
print(f"DAILY_BS col={col} min={s.min()} max={s.max()} rows={len(s)} size={os.path.getsize(p)}")
if str(s.max())[:10] >= "2026-12-10":
    landed = True
ann = sorted(glob.glob(os.path.expanduser("~/workspace/**/ann_raw_2026*.parquet"), recursive=True))
months = sorted({os.path.basename(x)[8:14] for x in ann})
dec = [os.path.basename(x) for x in ann if os.path.basename(x) == "ann_raw_202612.parquet"]
print("ANN_RAW_2026_MONTHS", months, "dec_file", dec)
if dec:
    landed = True
for p in sorted(glob.glob(os.path.expanduser("~/workspace/**/ann_classified_2026.parquet"), recursive=True)):
    pf = pq.ParquetFile(p); names = pf.schema_arrow.names
    out = {}
    for c in names:
        if "date" in c.lower() or "ts" in c.lower():
            s = pf.read(columns=[c]).column(c).to_pandas(); out[c] = f"{s.min()}..{s.max()}"
            if c == "announce_date" and str(s.max())[:7] == "2026-12":
                landed = True
    print("ANN_CLASSIFIED_2026", p, "rows", pf.metadata.num_rows, out)
clone = sorted(glob.glob(os.path.expanduser("~/workspace/ashare-data/research/data/*2026121*")))
print("LOCAL_CLONE_DEC_FILES_NOT_PANEL", [os.path.basename(x) for x in clone])
# data-3y 三年日线 (600同口径): 流式统计, 不全量载入
d3 = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
price_landed = False
if os.path.exists(d3):
    from collections import Counter
    rows_by_day, blank, src = Counter(), Counter(), Counter()
    total = 0; dmin = dmax = None
    with gzip.open(d3, "rt", newline="") as f:
        for r in csv.DictReader(f):
            total += 1; dt = r["date"]
            dmin = dt if dmin is None or dt < dmin else dmin
            dmax = dt if dmax is None or dt > dmax else dmax
            if dt >= "2026-12-09":
                rows_by_day[dt] += 1; src[(dt, r.get("source", ""))] += 1
                for c in ("amount", "isST", "turnover", "close", "volume"):
                    if r.get(c, "") in ("", None):
                        blank[(dt, c)] += 1
    print(f"DATA3Y file={os.path.basename(d3)} size={os.path.getsize(d3)} total_rows={total} range={dmin}..{dmax}")
    for dt in sorted(rows_by_day):
        print(f"DATA3Y {dt} rows={rows_by_day[dt]} blank_amount={blank[(dt,'amount')]} blank_isST={blank[(dt,'isST')]} "
              f"blank_turnover={blank[(dt,'turnover')]} blank_close={blank[(dt,'close')]} blank_volume={blank[(dt,'volume')]} "
              f"sources={ {k[1]: v for k, v in src.items() if k[0] == dt} }")
    price_landed = rows_by_day.get("2026-12-10", 0) > 0 and rows_by_day.get("2026-12-11", 0) > 0
    full_fields = all(blank[(dt, c)] == 0 for dt in ("2026-12-10", "2026-12-11") for c in ("amount", "isST", "turnover"))
    print(f"DATA3Y price_rows_1210_1211_present={price_landed} amount_isST_turnover_complete={full_fields}")
    print("DATA3Y_VERDICT", "FULL_FIELDS 可按549口径评估真复跑" if (price_landed and full_fields)
          else "PARTIAL_PRICE_ONLY 价格行在但amount/isST/turnover空白, 冷门(成交额最低20%)新信号与点时ST过滤不可构造, 不算549全落地")
else:
    print("DATA3Y missing 未核实")
# 仓内分片核查 (PAT helper, 只读)
helper = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
repo_sizes = {}
for path in ["research/data", "research/data/v2"]:
    try:
        r = subprocess.run([sys.executable, helper, "get-file", "angle1597", "ashare-data", path],
                           capture_output=True, text=True, timeout=60)
        payload = json.loads(r.stdout)
        entries = payload.get("payload", [])
        names = [e["name"] for e in entries] if isinstance(entries, list) else []
        dec_names = [n for n in names if "202612" in n or n == "ann_raw_202612.parquet"]
        print(f"REPO {path} status={payload.get('status')} entries={len(names)} names={names}")
        print(f"REPO {path} dec_shard_present={bool(dec_names)} dec_names={dec_names}")
        if dec_names:
            landed = True
        if isinstance(entries, list):
            for e in entries:
                repo_sizes[e["name"]] = e.get("size", 0)
    except Exception as ex:
        print(f"REPO {path} probe_failed={type(ex).__name__}: {ex} 未核实")
for base in ["cache_full5_v2.npz", "cache_full5_9y.npz"]:
    total = sum(v for k, v in repo_sizes.items() if k.startswith(base + ".part"))
    local = panel_sizes.get(base)
    print(f"REPO {base} parts total={total} local={local} equal={total == local}")
    if total != local:
        print(f"REPO {base} size_differs_from_local=True 需人工核查是否新版面板 未核实")
print("VERDICT", "LANDED_FULL rerun required" if landed else
      f"NOT_LANDED_FULL 549口径未全落地(面板/daily_bs/公告/仓内无12-10/11全字段日线与12月公告); data3y_price_only={price_landed}, 不重跑冷门+R2不凑数")
print("PROBE_DONE")

# ---- 645 appended: if not landed, independent spot-check = 638 W4 appendix ----
# 640 already spot-checked 638 cold-pool trim; this checks the W4 appendix 640 did
# not cover, plus W4 best-k share of net sum and W4 two-segment trim (not in 638).
# W4 signal verbatim from 638 appendix (44_w4_executability): prior-day limit-up,
# day before not, rp60<=0.5, non-ST/price>=3 prior day, next open 0.96-0.97 of prior
# close, buy open, sell next close deferred past suspension/sealed limit-down.
if landed:
    print("W4CHECK645 skipped: data landed, true rerun required instead"); raise SystemExit
print("W4CHECK645 data not landed -> independent spot-check of 638 W4 appendix (delete best 1/3/5)")
import hashlib, time, datetime as _dt
import pandas as pd
t0=time.time()
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(all="ignore"):
    rp60=(Cf-L60)/(H60-L60)
w_t=[];w_j=[];w_g=[];w_x=[];w_drop=0
for t in range(61,T-1):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if not len(cand): continue
    op=O[t,cand]/Cf[t-1,cand]
    keep=cand[(op>=0.96)&(op<=0.97)]
    for i in keep:
        x=t+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]) or x<=t: w_drop+=1; continue
        w_t.append(t);w_j.append(int(i));w_x.append(x);w_g.append(C[x,i]/O[t,i]-1.0)
w_t=np.array(w_t);w_j=np.array(w_j);w_g=np.array(w_g);w_x=np.array(w_x)
w_years=np.array([int(days[t][:4]) for t in w_t])
w_weeks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in w_t])
print(f"W4APP645 signals_filled={len(w_g)} dropped_no_exit={w_drop} period={days[w_t.min()]}..{days[w_t.max()]} (638 ref 344, 2018-04-13..2026-12-04)")
assert len(w_g)==344
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float("nan")
def cluster_t(vals,keys):
    df=pd.DataFrame({"v":vals,"k":keys}); m=df.groupby("k").v.mean().values
    return tstat(m),len(m)
def trim_idx(g,k):
    return np.arange(len(g)) if k==0 else np.argsort(g)[:len(g)-k]
wo=np.argsort(w_g)[::-1]
print("W4TOP645 "+" | ".join(f"#{i+1} {days[w_t[o]]} {syms[w_j[o]]} exit={days[w_x[o]]} gross={w_g[o]*100:+.2f}%" for i,o in enumerate(wo[:5])))
print("W4WORST645 "+" | ".join(f"#{i+1} {days[w_t[o]]} {syms[w_j[o]]} exit={days[w_x[o]]} gross={w_g[o]*100:+.2f}%" for i,o in enumerate(wo[-5:][::-1])))
net05=w_g-0.005
for k in [1,3,5,10,20]:
    print(f"W4SHARE645 top{k} sum_net@0.5%={net05[wo[:k]].sum():+.3f} share_of_total_net_sum={net05[wo[:k]].sum()/net05.sum()*100:.1f}% total_net_sum={net05.sum():+.3f}")
# distinct symbols / overlap among best5
print(f"W4BEST5645 distinct_syms={len(set(syms[w_j[o]] for o in wo[:5]))} syms={[syms[w_j[o]] for o in wo[:5]]}")
for cost in [0.0025,0.005,0.01]:
    for k in [0,1,3,5]:
        sel=trim_idx(w_g,k); net=w_g[sel]-cost
        wt,nw=cluster_t(net,w_weeks[sel])
        print(f"TRIM645 W4 cost={cost*100:.2f}% del_best={k} n={len(sel)} net_mean={net.mean()*100:+.3f}% net_median={np.median(net)*100:+.3f}% "
              f"net_p10={np.quantile(net,.1)*100:+.2f}% net_p90={np.quantile(net,.9)*100:+.2f}% win={(net>0).mean()*100:.1f}% "
              f"t_event={tstat(net):+.3f} t_weekly={wt:+.3f}(weeks={nw}) worst={net.min()*100:+.2f}%")
for lab,ym in [("2018-20",w_years<=2020),("2021-23",(w_years>=2021)&(w_years<=2023)),("2024-26",(w_years>=2024)&(w_years<=2026))]:
    gi=np.where(ym)[0]
    for k in [0,1,3,5]:
        sel=gi[trim_idx(w_g[gi],k)]; net=w_g[sel]-0.005
        print(f"W4SEG645 {lab} del_best_in_seg={k} n={len(sel)} net_mean@0.5%={net.mean()*100:+.3f}% t_event={tstat(net):+.3f}")
for y in sorted(set(w_years.tolist())):
    gi=np.where(w_years==y)[0]; parts=[]
    for k in [0,1,3,5]:
        sel=gi[trim_idx(w_g[gi],k)]; net=w_g[sel]-0.005
        parts.append(f"del{k} n={len(sel)} mean={net.mean()*100:+.3f}% t={tstat(net):+.2f}")
    print(f"W4YEAR645 {y} net@0.5% "+" | ".join(parts))
print("\nTRIALS 1 landing probe (620/640 caliber, 0 rerun if not landed) + 1 W4-appendix trim spot-check x 3 costs x del_best {0,1,3,5} + share/segment; 0 new filters, 0 parameter scan")
print("NOTE event t naive (clustering), weekly cluster t also reported, no HAC/multiple-testing correction; W4 appendix on 9y panel differs from canonical v2-window portfolio (event layer only); survivorship/delisted and extra slippage/impact unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
