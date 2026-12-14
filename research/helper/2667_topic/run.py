#!/usr/bin/env python3
"""2667 W4上游枯竭替代源盘点: 本地文件/字段覆盖盘点, 不跑回测, 不联网.
W4定义(2635/2640): 前日涨停首板(~LU[t-1]) + rp60<=0.5 + 价>=3 + 次日开盘/前收 in [0.96,0.97], 主板3446, point-in-time isST.
替代源=换/放宽上游池, 入场带与T+1口径不变时, 按相同标准回测前所需字段是否本地可得.
"""
import gzip, json, os, zipfile
import numpy as np
H=os.path.expanduser("~")
ASSETS=[
 ("panel_v2",f"{H}/workspace/18w-work/data/cache_full5_v2.npz"),
 ("bs_v2",f"{H}/workspace/18w-work/bs_aligned_v2.npz"),
 ("turn_v2",f"{H}/workspace/18w-work/turn_aligned_v2.npz"),
 ("panel_9y",f"{H}/workspace/18w-work/data/cache_full5_9y.npz"),
 ("bs_9y",f"{H}/workspace/18w-work/bs_aligned_9y.npz"),
 ("daily_bs_parquet",f"{H}/workspace/18w-work/data/daily_bs.parquet"),
 ("fin_bs_csv",f"{H}/workspace/18w-work/data/fin_bs.csv.gz"),
 ("meta_csv",f"{H}/workspace/18w-work/data/meta.csv"),
 ("data3y_csv",f"{H}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"),
 ("data3y_manifest",f"{H}/workspace/data-3y/manifest.md"),
 ("helper2635_report",f"{H}/workspace/helper2635/report.md"),
 ("helper2640_report",f"{H}/workspace/helper2640/report.md"),
]
lines=[]; avail=set()
for name,path in ASSETS:
    if not os.path.exists(path):
        lines.append(f"ASSET {name} MISSING {path}"); continue
    sz=os.path.getsize(path); extra=""
    if path.endswith(".npz"):
        keys=[k[:-4] for k in zipfile.ZipFile(path).namelist()]
        z=np.load(path); days=z["days"]; syms=z["syms"]
        extra=f"keys={keys} days={days[0]}..{days[-1]} T={len(days)} N={len(syms)}"
        avail.update(keys)
    elif path.endswith(".csv.gz"):
        with gzip.open(path,"rt") as f: hdr=f.readline().strip()
        extra=f"header={hdr}"; avail.update(hdr.split(","))
    elif path.endswith(".csv"):
        with open(path) as f: hdr=f.readline().strip()
        extra=f"header={hdr}"
    lines.append(f"ASSET {name} bytes={sz} {extra}")
# 字段有限覆盖(单遍, 非回测): panel_v2 + bs/turn
z=np.load(ASSETS[0][1]); T,N=z["C"].shape
for k in ["O","H","L","C","V"]:
    a=z[k]; lines.append(f"COVER panel_v2.{k} shape={a.shape} finite={int(np.isfinite(a).sum())}/{a.size} frac={np.isfinite(a).mean():.4f}")
for name,path,key in [("bs_v2",ASSETS[1][1],"amt"),("turn_v2",ASSETS[2][1],"turn")]:
    a=np.load(path)[key]; lines.append(f"COVER {name}.{key} shape={a.shape} finite={int(np.isfinite(a).sum())}/{a.size} frac={np.isfinite(a).mean():.4f}")
isST=np.load(ASSETS[1][1])["isST"]; lines.append(f"COVER bs_v2.isST shape={isST.shape} true={int(isST.sum())}")
# crawl-tmp: 只有日志/探针, 无历史面板文件
ct=f"{H}/workspace/.crawl-tmp"; files=[]
for root,_,fs in os.walk(ct):
    for f in fs: files.append(os.path.relpath(os.path.join(root,f),ct))
data_files=[f for f in files if f.endswith((".csv",".parquet",".npz",".json",".gz"))]
lines.append(f"CRAWLTMP files={len(files)} data_files={len(data_files)}")
for f in sorted(data_files): lines.append(f"CRAWLFILE {f} bytes={os.path.getsize(os.path.join(ct,f))}")
lines.append(f"AVAIL_FIELDS {sorted(avail)}")
# 候选替代源: (编号,名称,所需字段,本地判定,备注) 判定由字段集核对, 外部源无本地面板标未核实
CANDS=[
 ("A","lu_band涨停池(去首板+去rp60,2635参照)",["O","C","isST"],"可得","2023Q1奇偶各21带内信号(2635), 带不空; 只是交集枯竭"),
 ("B","首板无rp60",["O","C","isST"],"可得","放宽rp一刀(2023Q1 S4奇675/偶635 vs S5 59/55, 2635); 属新规则需预注册, 非阈值扫描结论"),
 ("C","涨停+rp60<=0.5含连板(去首板)",["O","C","isST"],"可得","与W4只差~LU[t-1]一级"),
 ("D","触板未封/炸板近似(H达涨停价且C未封)+rp60",["O","H","C","isST"],"近似可得","OHLC可近似; 封单/开板次数/封板时长无字段, 精确口径未核实; 官方preclose缺失(data-3y manifest)"),
 ("E","大涨未涨停(收益带)+rp60",["O","C","isST"],"可得","收益由C推导; 收益带边界须事前预注册, 本项不扫"),
 ("F","大跌/跌停次日低开带(反包上游)",["O","C","isST"],"可得","与W4方向相反的新上游, 须独立预注册"),
 ("G","放量大涨(V/amt/turn异动)+rp60",["O","C","V","amt","turn","isST"],"可得","turn单位未核实(data-3y manifest); amt/turn覆盖见COVER行"),
 ("H","财务过滤叠加(fin_bs盈利/ROE, pubDate时点)",["O","C","isST","pubDate","roeAvg","netProfit"],"可得","fin_bs.csv.gz含pubDate/statDate, 须按pubDate point-in-time对齐, 对齐实现未核实"),
 ("I","9y面板扩样本(2018起panel_9y+bs_9y)",["O","C","isST"],"可得","扩历史不解决2023Q1枯竭本身; 9y的isST/退市口径与v2一致性未核实"),
 ("J","data-3y延至2026-12-11(新浪补3日)",["open","close","isST"],"部分可得","2026-12-09~11 isST/amount/turnover留空(manifest), 该3日不能按相同标准跑; 此前段与v2同源"),
 ("K","涨停池封单/连板梯队(zt)",["封单","连板数"],"未核实","本地仅zt_2026.parquet(34737B)单年测试件, 无2021-2025历史面板; 不联网爬(403/429停原则)"),
 ("L","龙虎榜/资金流(lhb/fflow)",["龙虎榜","资金流"],"未核实","lhb仅2026单年小件; fflow_sina仅s0单分片逐年2010-2026(各约32-44KB)非全市场面板, 覆盖未核实"),
 ("M","公告/热点/融资融券(ann/hot/margin)",["公告","热点","两融"],"未核实","ann仅202612、hot/margin仅2026单年件, 无多年历史面板"),
 ("N","竞价/分笔/封板队列(auction/bigorder)",["竞价","分笔"],"未核实","hf_backfill仅s00单分片(auc/m5), 无全市场历史竞价面板, 不可同标准回测"),
]
n_ok=n_approx=n_un=0
for cid,name,req,verdict,note in CANDS:
    missing=[r for r in req if r not in avail]
    lines.append(f"CAND {cid} {name} req={req} missing_local={missing} verdict={verdict} note={note}")
    if verdict=="可得": n_ok+=1
    elif verdict in ("近似可得","部分可得"): n_approx+=1
    else: n_un+=1
lines.append(f"SUMMARY cands={len(CANDS)} 可得={n_ok} 近似/部分={n_approx} 未核实={n_un} formal_pass=0")
out="\n".join(lines)+"\n"
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"output.txt"),"w").write(out)
print(out)
