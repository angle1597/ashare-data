#!/usr/bin/env python3
"""885 数据落地复查五十二: 12-10/11完整则真复跑判定, 未完整抽查876-880前提.
只读本地3y日线 + 876-880 report原文(同级 ../NNN_item/report.md 或本目录 NNN_report.md),
做确定性计数与算术/原文子串核对, 不重跑策略, 不编数."""
import csv, gzip, hashlib, os, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_3Y", str(Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")))
DATES = ["2026-12-08","2026-12-09","2026-12-10","2026-12-11"]

checks = []
def check(item, name, ok, detail=""):
    checks.append((item, name, bool(ok)))
    print(f"CHECK {item} {name}={'MATCH' if ok else 'MISMATCH'} {detail}".rstrip())

def close(a,b,tol=5e-5): return abs(a-b) <= tol

# --- 1. 数据落地 ---
print(f"data_file={DATA}")
print(f"data_exists={DATA.exists()}")
stats = {d: Counter() for d in DATES}
sources = {d: Counter() for d in DATES}
total = 0
if DATA.exists():
    h = hashlib.sha256()
    with open(DATA,"rb") as f:
        for chunk in iter(lambda: f.read(1<<20), b""): h.update(chunk)
    print(f"data_sha256={h.hexdigest()}")
    print(f"data_size={DATA.stat().st_size}")
    with gzip.open(DATA,"rt",newline="") as f:
        r = csv.DictReader(f)
        print("columns=" + ",".join(r.fieldnames or []))
        for row in r:
            total += 1
            d = row.get("date","")
            if d in stats:
                stats[d]["rows"] += 1
                for col in ("close","amount","isST","turnover"):
                    if (row.get(col) or "").strip() != "": stats[d][col+"_nonempty"] += 1
                sources[d][row.get("source","")] += 1
    print(f"total_rows={total}")
    for d in DATES:
        s = stats[d]
        print(f"DAY {d} rows={s['rows']} close_nonempty={s['close_nonempty']} amount_nonempty={s['amount_nonempty']} isST_nonempty={s['isST_nonempty']} turnover_nonempty={s['turnover_nonempty']} source={dict(sources[d])}")
    complete = all(stats[d]["rows"]>0 and all(stats[d][c+"_nonempty"] >= 0.99*stats[d]["rows"] for c in ("amount","isST","turnover")) for d in ("2026-12-10","2026-12-11"))
else:
    complete = False
    print("total_rows=NA(文件缺失,未核实)")
print(f"complete_1210_1211={1 if complete else 0} (口径:两日各自amount/isST/turnover非空>=当日行数99%)")
print("action=" + ("真复跑(完整落地)" if complete else "不真复跑不空跑,抽查876-880前提"))

# --- 2. 876-880 前提抽查: 原文子串 + 算术复算 ---
def load(item):
    for p in (HERE/f"{item}_report.md", HERE.parent/f"{item}_item"/"report.md", HERE.parent/f"{item}"/f"{item}_report.md"):
        if p.exists(): return p.read_text(encoding="utf-8", errors="replace"), str(p)
    return "", "MISSING"

texts = {}
for i in (876,877,878,879,880):
    texts[i], src = load(i)
    print(f"source_{i}={src} chars={len(texts[i])}")

def has(item, name, *subs):
    check(item, name, bool(texts[item]) and all(s in texts[item] for s in subs), "subs="+"|".join(subs))

# 876 窗口对账算术
check(876,"density_863_1792/153=11.7124", close(1792/153,11.7124))
check(876,"density_871_2299/163=14.1043", close(2299/163,14.1043))
check(876,"density_seg_1450/65=22.3077", close(1450/65,22.3077))
check(876,"diff_507只次/10日=50.7000", 2299-1792==507 and 163-153==10 and close(507/10,50.7000))
check(876,"1130单日321/507=0.6331", close(321/507,0.6331))
check(876,"ratio_863=1.904619", close((1450/65)/(1792/153),1.904619,1e-6))
check(876,"ratio_871=1.581624", close((1450/65)/(2299/163),1.581624,1e-6))
check(876,"修正密度2299/161=14.2795", close(2299/161,14.2795))
has(876,"原文含两密度与定死口径","11.7124","14.1043","同窗口同截止日同分母")
has(876,"原文含isST缺失9575与假零日","9575","2026-12-10/11")
# 与本地数据交叉: isST缺失三日行数和
if DATA.exists():
    ssum = sum(stats[d]["rows"] for d in ("2026-12-09","2026-12-10","2026-12-11"))
    check(876,"本地12-09..11行数和=9575", ssum==9575, f"sum={ssum}")
    check(876,"本地总行=2313238", total==2313238, f"total={total}")

# 877 草案
has(877,"草案哈希原文","babc38470058b0ab3805de1ef889bf7a4d555f0c1363b7eab202fa619a126982")
has(877,"status草案未定版","DRAFT_NOT_RATIFIED")
has(877,"C1-C5齐全","C1","C2","C3","C4","C5")
has(877,"两不一致门时点+eps","信号日","入场日","epsTTM<0")
check(877,"翻转156/1430=10.91%", close(156/1430*100,10.91,0.005) and 78+78==156)
has(877,"787引用2.5349/1.9272/1.3104","2.5349","1.9272","1.3104")

# 878 补齐3段
check(878,"3段长22+1+12=35", 22+1+12==35)
check(878,"贡献占比21.82%(原文)", "21.82%" in texts[878])
has(878,"3/3为负三值","-0.0201","-0.0244","-0.0882","10/10")
has(878,"涨停1.4475与872的0.8191反向","1.4475","0.8191")
has(878,"成交额估算0.9467/低估1.42%","0.9467","1.42%")
check(878,"池化484=449+35", 449+35==484)
has(878,"未核实标注成交额真实值","真实amount未核实")

# 879 分类
check(879,"20=14+2+4", 14+2+4==20)
check(879,"处置5+15+0=20", 5+15+0==20)
check(879,"成本3+11+0=14", 3+11+0==14)
has(879,"可补跑名单116/K1/K2/363/438","116","K1","K2","363","438")
has(879,"估计55-135分钟未核实","55-135","未核实")
has(879,"未实际重跑","未实际重跑")

# 880 上轮复查
has(880,"880结论37MATCH","37","MATCH")
has(880,"880 complete判定原文","complete_1210_1211=0")
if DATA.exists():
    check(880,"本地12-10行3192/12-11行3191与880一致", stats["2026-12-10"]["rows"]==3192 and stats["2026-12-11"]["rows"]==3191)
    check(880,"本地12-10/11三列非空全0与880一致", all(stats[d][c+"_nonempty"]==0 for d in ("2026-12-10","2026-12-11") for c in ("amount","isST","turnover")))
    check(880,"本地12-08基线3192/3191/3192/3191", stats["2026-12-08"]["rows"]==3192 and stats["2026-12-08"]["amount_nonempty"]==3191 and stats["2026-12-08"]["isST_nonempty"]==3192 and stats["2026-12-08"]["turnover_nonempty"]==3191)

for i in (876,877,878,879,880):
    sub=[c for c in checks if c[0]==i]
    print(f"ITEM {i} checks={len(sub)} match={sum(c[2] for c in sub)} mismatch={sum(not c[2] for c in sub)}")
print(f"TOTAL checks={len(checks)} match={sum(c[2] for c in checks)} mismatch={sum(not c[2] for c in checks)}")
print("over_line_candidate=NONE(复查项,无过线候选)")
print("unverified=12-10/11真实amount/isST/turnover(源缺失);876单日321成因;877 C3数据源;878真实amount;879估计口径;定版是否已执行")
