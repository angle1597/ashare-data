#!/usr/bin/env python3
"""890 数据落地复查五十三: 12-10/11完整则真复跑判定, 未完整抽查881-885前提.
只读本地3y日线 + 881-885 report原文(同级 ../NNN_item/report.md、本目录
NNN_report.md, 或本地PAT helper拉取), 做确定性计数与算术/原文子串核对,
不重跑策略, 不编数. 403/429停."""
import csv, gzip, hashlib, json, os, subprocess, sys
from collections import Counter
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
sha = ""
if DATA.exists():
    h = hashlib.sha256()
    with open(DATA,"rb") as f:
        for chunk in iter(lambda: f.read(1<<20), b""): h.update(chunk)
    sha = h.hexdigest()
    print(f"data_sha256={sha}")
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
print("action=" + ("真复跑(完整落地)" if complete else "不真复跑不空跑,抽查881-885前提"))

# --- 2. 881-885 前提抽查: 原文子串 + 算术复算 ---
def load(item):
    for p in (HERE/f"{item}_report.md", HERE.parent/f"{item}_item"/"report.md"):
        if p.exists(): return p.read_text(encoding="utf-8", errors="replace"), str(p)
    helper = Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
    if helper.exists():
        out = subprocess.run([sys.executable, str(helper), "get-file", "angle1597", "ashare-data",
                              f"research/helper/{item}_item/report.md"],
                             capture_output=True, text=True, timeout=120)
        if out.returncode == 0:
            try:
                d = json.loads(out.stdout)
                if d.get("status") in (403, 429):
                    print(f"STOP status={d.get('status')} item={item}"); sys.exit(2)
                return d.get("content",""), f"PAT research/helper/{item}_item/report.md blob={d.get('sha','')}"
            except Exception as e:
                return "", f"PAT_PARSE_FAIL {e}"
        return "", f"PAT_FAIL rc={out.returncode}"
    return "", "MISSING"

texts = {}
for i in (881,882,883,884,885):
    texts[i], src = load(i)
    print(f"source_{i}={src} chars={len(texts[i])}")

def has(item, name, *subs):
    check(item, name, bool(texts[item]) and all(s in texts[item] for s in subs), "subs="+"|".join(subs))

# 881 A批补0.25%档
has(881,"样本247笔/186日/K1n=687993/hit=1519","247笔/186日","n=687993","hit=1519")
check(881,"K1命中率1487/687993=0.2161%", close(1487/687993*100,0.2161,0.00005))
check(881,"K1命中率1465/1411=0.2129%/0.2051%", close(1465/687993*100,0.2129,0.00005) and close(1411/687993*100,0.2051,0.00005))
check(881,"K1两段498+1021=1519且分母和=687993", 498+1021==1519 and 308974+379019==687993)
check(881,"116随机增量5.3617-0.9643=4.3974", close(5.3617-0.9643,4.3974,1e-9))
has(881,"116三档终值5.3617/3.7996/1.9034","5.3617/3.7996/1.9034")
has(881,"K2三档1.4661/1.4140/1.3150","1.4661/1.4140/1.3150")
has(881,"结论无过线候选+1%晚段0.9317<1","0.9317<1","无过线候选")

# 882 B批补逐年格
check(882,"438逐年信号和A95=247", 27+64+12+33+26+85==247)
check(882,"438逐年信号和A99=229/EXACT=220", 25+56+11+30+27+80==229 and 23+53+10+29+25+80==220)
has(882,"363三档3.119/2.535/1.676","3.119/2.535/1.676")
has(882,"363逐年0.5%中位串","0.991/2022 1.072/2023 1.080/2024 1.239/2025 1.639/2026 0.989")
has(882,"438A95逐年串+2026信号85","1.3394/1.3060/1.3429/1.0704/1.3436/0.9238","85个")
has(882,"锚5654+两段1.175/2.247","5654","1.175/2.247")
has(882,"结论无过线新候选","无过线新候选")

# 883 定版一页纸
has(883,"C1-C5齐全","C1","C2","C3","C4","C5")
has(883,"草案哈希原文","babc38470058b0ab3805de1ef889bf7a4d555f0c1363b7eab202fa619a126982")
has(883,"787证据2.5349/1.9272/配对比1.3104","2.5349","1.9272","1.3104")
check(883,"翻转156/1430=10.91%", close(156/1430*100,10.91,0.005))
has(883,"eps被排除-0.0393+62终值2.535","-0.0393","2.535")
has(883,"未代定版+首记2026-12-14","未代定版","2026-12-14")
has(883,"C3未核实标注","未核实")

# 884 最差10关门段终表
check(884,"段长和=215", 13+17+27+51+7+48+1+12+17+22==215)
check(884,"天数180+35=215", 180+35==215)
check(884,"贡献和=-0.5444", close(sum([-0.1105,-0.0699,-0.0570,-0.0547,-0.0482,-0.0465,-0.0409,-0.0397,-0.0388,-0.0382]),-0.5444,1e-9))
check(884,"贡献-0.4256-0.1188=-0.5444", close(-0.4256-0.1188,-0.5444,1e-9))
has(884,"三项10/10为负+中位-0.0616/-0.0213/-0.0035","10/10为负","-0.0616","-0.0213","-0.0035")
has(884,"基线比中位0.8133/0.8236/1.4129","0.8133","0.8236","1.4129")
has(884,"池化反向0.8191/1.4475+估算未核实","0.8191","1.4475","真实amount未核实")
has(884,"只描述不立规则无过线","只描述不立规则","无过线候选")

# 885 上轮复查
has(885,"885结论36MATCH","36项","MATCH")
has(885,"885 complete判定原文","complete_1210_1211=0")
has(885,"885 sha原文","a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69")
if DATA.exists():
    check(885,"本地sha与885一致", sha=="a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69", f"sha={sha}")
    check(885,"本地总行=2313238", total==2313238, f"total={total}")
    check(885,"本地12-10行3192/12-11行3191与885一致", stats["2026-12-10"]["rows"]==3192 and stats["2026-12-11"]["rows"]==3191)
    check(885,"本地12-10/11三列非空全0与885一致", all(stats[d][c+"_nonempty"]==0 for d in ("2026-12-10","2026-12-11") for c in ("amount","isST","turnover")))
    check(885,"本地12-08基线3192/3191/3192/3191", stats["2026-12-08"]["rows"]==3192 and stats["2026-12-08"]["amount_nonempty"]==3191 and stats["2026-12-08"]["isST_nonempty"]==3192 and stats["2026-12-08"]["turnover_nonempty"]==3191)
    ssum = sum(stats[d]["rows"] for d in ("2026-12-09","2026-12-10","2026-12-11"))
    check(885,"本地12-09..11行数和=9575", ssum==9575, f"sum={ssum}")

for i in (881,882,883,884,885):
    sub=[c for c in checks if c[0]==i]
    print(f"ITEM {i} checks={len(sub)} match={sum(c[2] for c in sub)} mismatch={sum(not c[2] for c in sub)}")
print(f"TOTAL checks={len(checks)} match={sum(c[2] for c in checks)} mismatch={sum(not c[2] for c in checks)}")
print("over_line_candidate=NONE(复查项,无过线候选)")
print("unverified=12-10/11真实amount/isST/turnover(源缺失);881的116回撤/逐年/周t;882逐年口径与原未核实项;883 C3数据源与定版是否已执行;884三段真实amount")
