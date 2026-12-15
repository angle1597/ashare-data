#!/usr/bin/env python3
"""4712 62 off60复权价缺口清单(续4707): 只读清点, formal_pass=0 trial=0.
4001引擎所需: cache_full5_v2.npz(days,syms,O,C,H,L,V)+bs_aligned_v2.npz(days,syms,isST);
 off60=Cf/max60(Hf)-1, r20=Cf/Cf[-20]-1, amt20=mean20(Cf*V), elig含ISST<0.5.
3076精确复权收益另需 daily_bs.parquet(date,code,close,preclose,tradestatus,pctChg).
本项只清点本地文件/字段/覆盖并对照缺口, 不造数; 缺则HOLD影子候选, 纸面0/30."""
import os, gzip, zipfile, datetime, pathlib
import numpy as np
W=pathlib.Path.home()/"workspace"
def stat(p):
    p=pathlib.Path(p)
    if not p.exists(): print(f"[file] MISSING {p}"); return False
    s=p.stat(); mt=datetime.datetime.fromtimestamp(s.st_mtime).strftime("%Y-%m-%d %H:%M")
    print(f"[file] {p} size={s.st_size} mtime={mt}"); return True
print("[scope] read-only inventory; no writes except stdout; formal_pass=0 trial=0")
# 1) adj命名文件清点(maxdepth4, 同find口径)
hits=[]
for root,dirs,files in os.walk(W):
    depth=len(pathlib.Path(root).relative_to(W).parts) if root!=str(W) else 0
    if depth>=4: dirs[:]=[]
    for n in files+dirs:
        ln=n.lower()
        if any(k in ln for k in ("adj","复权","qfq","hfq","factor")):
            hits.append(str(pathlib.Path(root)/n))
print(f"[adj_named] count_maxdepth4={len(hits)}")
for h in sorted(hits): stat(h)
print("[adj_named_note] 上列多为脚本/报告名; 是否含全市场复权价序列未核实(未逐个打开大文件), 不得当作复权价数据源")
# 2) 4001引擎两输入 + 精确复权源 + data-3y
cache=W/"18w-work/data/cache_full5_v2.npz"; bs=W/"18w-work/bs_aligned_v2.npz"
daily_bs=W/"18w-work/data/daily_bs.parquet"
d3y=W/"data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
for p in [cache,bs,daily_bs,d3y,W/"data-3y/manifest.md",
          W/"goals/goal-4/hidden_files/helper-0517-1215/4001_当日候选名单/run.py"]:
    stat(p)
for p in [cache,bs]:
    with zipfile.ZipFile(p) as z: keys=[n[:-4] for n in z.namelist()]
    d=np.load(p,allow_pickle=True); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
    print(f"[npz] {p.name} keys={keys} T={len(days)} N={len(syms)} days={days[0]}..{days[-1]}")
    del d
with gzip.open(d3y,"rt") as f: hdr=f.readline().strip()
print(f"[data3y_header] {hdr}")
man=(W/"data-3y/manifest.md").read_text(encoding="utf-8",errors="ignore")
for kw in ["价格为不复权价","官方 preclose 字段缺失","不是官方 preclose","2023-12-12 至 2026-12-15"]:
    print(f"[manifest_grep] {kw!r} found={kw in man}")
# 3076对daily_bs字段/口径的引用(字段需求证据, 非本脚本读parquet: 本机无pyarrow未核实表头)
r3076=(W/"helper3076_3080/3076_爆发日精确复权/run.py").read_text(encoding="utf-8",errors="ignore")
for kw in ["daily_bs.parquet","'date', 'code', 'close', 'preclose', 'tradestatus', 'pctChg'","信号/资格/封板判定仍用cache粗复权不变"]:
    print(f"[3076_grep] {kw!r} found={kw in r3076}")
# 3) off60口径核对: cache内 max(H) vs max(C), 2026-12-08三码(4707差异来源)
d=np.load(cache,allow_pickle=True); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
C=d["C"].astype(float); H=d["H"].astype(float); t=days.index("2026-12-08")
print(f"[off60_check] day={days[t]} window={days[t-59]}..{days[t]} (60日含当日)")
for code in ["sh603900","sz001234","sz002999"]:
    i=syms.index(code); cf=C[t,i]
    print(f"[off60_check {code}] C={cf:.2f} off60_maxH={cf/np.nanmax(H[t-59:t+1,i])-1:.4f} off60_maxC={cf/np.nanmax(C[t-59:t+1,i])-1:.4f}")
print("[off60_ref4001] sh603900=-0.3841 sz001234=-0.4362 sz002999=-0.3531 (4001 report); 4707 local maxC: 603900=-0.3221 001234=-0.4362 002999=-0.2957")
# 4) 字段差对照
rows=[
 ("days/syms轴","cache+bs均有,2020-09-28..2026-12-08","data-3y date/code/symbol至2026-12-15(manifest)","cache轴止2026-12-08, 其后无4001同轴输入"),
 ("O/C/H/L/V(信号off60/r20/amt20)","cache OCHLV齐","data-3y open/high/low/close/volume齐但不复权(manifest)","字段名可映射; 价格口径: manifest称cache亦不复权, 与3076'粗复权'表述冲突未核实"),
 ("isST(PIT)","bs isST齐至2026-12-08","data-3y isST 12-09后缺(4707:其后5日各缺15957行)","2026-12-08后fail-closed, 影子候选不可入账"),
 ("amt","bs amt(4001未用, amt20=Cf*V自算)","data-3y amount 12-09后缺","非4001必需, 不构成缺口"),
 ("preclose官方(精确复权收益)","daily_bs.parquet存在(字段据3076引用, 表头/覆盖未核实)","data-3y prev_close=上日close非官方preclose, 官方字段缺失(manifest)","2026-12-08后精确复权收益缺口未核实/HOLD"),
 ("复权因子/qfq/hfq序列","adj命名清点无已核实全市场序列","data-3y无adj字段(表头核实)","缺; 不造数"),
 ("财报不亏","4001无财报字段","-","未核实(沿用4001)"),
]
for a,b,c,e in rows: print(f"[field_gap] need={a} | engine_src={b} | local_alt={c} | gap={e}")
print("[verdict] HOLD影子候选不造数, 纸面0/30: 4001同轴输入止2026-12-08, 其后isST缺(fail-closed)+官方preclose/复权序列缺; off60本身在cache内可复刻(maxH口径, 见off60_check), 4707差异源于maxC口径而非已证复权缺失(价格口径表述冲突未核实). formal_pass=0 trial=0")
