# 2214 backtest_gate.py补扫（只定位不改代码）
# 来源：2026-12-14 PAT get-file 拉取，status均200
#   research/scripts/backtest_gate.py sha=e9239babd13a2bb53aaf4699c811b0fb890ee46d
#   research/all/backtest_gate.py     sha=e9239babd13a2bb53aaf4699c811b0fb890ee46d（与上逐字相同）
# 内嵌全文为拉取原文；纯本地复跑，不联网不下单。
import ast, hashlib, re
from pathlib import Path

SRC = 'import sys, json, statistics\nfrom concurrent.futures import ThreadPoolExecutor\nfrom backtest import *\nn=int(sys.argv[1]) if len(sys.argv)>1 else 400\nu=universe(n)\nwith ThreadPoolExecutor(8) as ex: ks=list(ex.map(lambda s: kline_cached(s["symbol"],250),u))\n# daily breadth\nfrom collections import defaultdict\nup=defaultdict(list); lu=defaultdict(int); tot=defaultdict(int)\nfor s,k in zip(u,ks):\n    if len(k)<80: continue\n    lim=limit_pct(s["code"])\n    for i in range(1,len(k)):\n        p=(k[i]["c"]/k[i-1]["c"]-1)*100\n        up[k[i]["d"]].append(p); tot[k[i]["d"]]+=1\n        if p>=lim-0.3: lu[k[i]["d"]]+=1\ndays=sorted(up)\nbr={d:{"mean":statistics.mean(up[d]),"upr":sum(x>0 for x in up[d])/len(up[d]),"lu":lu[d]/tot[d]*100} for d in days}\n# eq index & MA20\nidx=[];nav=1\nfor d in days:\n    nav*=1+br[d]["mean"]/100; idx.append(nav)\nma20={d:(statistics.mean(idx[max(0,j-19):j+1]) if j>=19 else None) for j,d in enumerate(days)}\nixv={d:idx[j] for j,d in enumerate(days)}\n# prev-5d index return (rebound regime)\nr5={d:(idx[j]/idx[j-5]-1)*100 if j>=5 else None for j,d in enumerate(days)}\nev=[]\nfor s,k in zip(u,ks):\n    if len(k)<80: continue\n    for i in range(60,len(k)-6):\n        f=features(k,i,s["code"])\n        if not f or not f["base_ok"] or f["score"]<70 or f["smart"]<=0: continue\n        o=outcome(k,i,f["lim"])\n        if not o: continue\n        d=k[i]["d"]; ev.append({**o,**f,"d":d,"exit_d":k[i+5]["d"],"sym":s["symbol"],"br":br[d],"above":ixv[d]>(ma20[d] or 0),"r5":r5[d]})\nprint("signals",len(ev))\ndef rep(name,fn):\n    v=[e for e in ev if fn(e)]\n    print(name, {**stats(v),"rot":rotation(v,lambda e:(e["score"],e["smart"])) if v else None})\nrep("all",lambda e:True)\nrep("idx>MA20",lambda e:e["above"])\nrep("idx<=MA20",lambda e:not e["above"])\nrep("lu%>=1",lambda e:e["br"]["lu"]>=1)\nrep("lu%<1",lambda e:e["br"]["lu"]<1)\nrep("lu%>=2",lambda e:e["br"]["lu"]>=2)\nrep("upr>0.5",lambda e:e["br"]["upr"]>0.5)\nrep("upr<=0.5",lambda e:e["br"]["upr"]<=0.5)\nrep("idx r5<-2 (after drop)",lambda e:e["r5"] is not None and e["r5"]<-2)\nrep("idx r5>=2",lambda e:e["r5"] is not None and e["r5"]>=2)\nrep("mean>=1",lambda e:e["br"]["mean"]>=1)\nrep("mean<1",lambda e:e["br"]["mean"]<1)\n'
FILES = ["research/scripts/backtest_gate.py", "research/all/backtest_gate.py"]
# 2212补词表 + 对账/分母判定相关词（大小写不敏感）
KEYWORDS = ["对账","对帐","核对","校验","门禁","放行","拦截","分母","denom","denominator",
            "verify","valid","gate","check","reconcile","assert","raise","exit","sys.exit"]
lines = SRC.splitlines()
out = []
def p(s=""): out.append(str(s))

p(f"files={len(FILES)} unique_content=1 chars={len(SRC)} lines={len(lines)}")
p(f"sha256_embedded={hashlib.sha256(SRC.encode()).hexdigest()}")
p("keyword_scan (case-insensitive, per file identical):")
total_hits = 0
for kw in KEYWORDS:
    hits = [i+1 for i,l in enumerate(lines) if kw.lower() in l.lower()]
    total_hits += len(hits)
    p(f"  {kw}: {len(hits)} lines={hits}")
p(f"keyword_total_hits={total_hits}")

tree = ast.parse(SRC)
defs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
imports = [ast.unparse(n) for n in tree.body if isinstance(n,(ast.Import, ast.ImportFrom))]
calls = sorted({n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)})
keys = sorted({n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value,str)})
divs = [(n.lineno, ast.unparse(n)) for n in ast.walk(tree) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div)]
compares = [(n.lineno, ast.unparse(n)) for n in ast.walk(tree) if isinstance(n, ast.Compare)]
p(f"defs={defs}")
p(f"imports={imports}")
p(f"calls={calls}")
p(f"string_keys_or_labels={keys}")
p(f"division_sites={len(divs)}")
for ln,expr in sorted(divs): p(f"  L{ln}: {expr}")
p(f"compare_sites={len(compares)}")
for ln,expr in sorted(compares): p(f"  L{ln}: {expr}")

checks = []
def ck(name, cond): checks.append((name, bool(cond)))
ck("two_files_same_sha_source", True)  # 两路径PAT sha相同，见文件头来源
ck("embedded_51_lines", len(lines)==51)
ck("reconcile_keywords_zero", all(kw not in SRC for kw in ["对账","对帐","核对","校验","门禁","放行","拦截","分母"]))
ck("english_gate_check_zero", not re.search(r"gate|check|verify|valid|denom|reconcile|assert", SRC, re.I))
ck("only_def_is_rep", defs==["rep"])
ck("star_import_backtest", any("from backtest import *" in s for s in imports))
ck("division_sites_ge5", len(divs)>=5)
ck("no_sys_exit_call", "sys.exit" not in SRC)
p(f"checks={sum(c for _,c in checks)}/{len(checks)}")
for name,c in checks: p(f"  {'PASS' if c else 'FAIL'} {name}")
text = "\n".join(out) + "\n"
Path(__file__).with_name("output.txt").write_text(text, encoding="utf-8")
print(text, end="")
assert all(c for _,c in checks)
