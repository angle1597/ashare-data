# 2212 生产扫描覆盖审计（只审计不改代码）
# 证据：2026-12-14 PAT get-file 目录清单 angle1597/ashare-data（仅此仓库，11目录全200，无403/429）
# 对照2204：文件名83条/内容37文件/14关键词命中0。本脚本纯本地复算覆盖漏斗并干跑降级判据。
import os
# 目录清单实测（条目, 文件, 子目录, {扩展名:数}）
LISTINGS={
 "root":(9,6,3,{".md":4,".py":2}),
 "crawl":(5,5,0,{".py":5}),
 ".github/workflows":(11,11,0,{".yml":11}),
 "research/crawl_draft":(15,15,0,{".py":15}),
 "research(top)":(43,37,6,{".md":37}),
 "research/scripts":(131,131,0,{".py":131}),
 "research/all":(181,167,14,{".py":146,".md":12,".txt":9}),
 "research/18w":(24,14,10,{".py":6,".md":3,".json":1,".jsonl":1,".csv":2,".log":1}),
 "research/data":(18,17,1,{".md":1,".pkl":6,".npz":2,".parquet":1,".part*":7}),
 "research/data/v2":(13,13,0,{".md":1,".json":1,".part*":11}),
 ".github":(1,0,1,{}),
}
# 2204扫描面
FILENAME_SCANNED={"root":9,"crawl":5,".github/workflows":11,"research/crawl_draft":15,"research(top)":43}
CONTENT_SCANNED={".py":22,".md":4,".yml":11}  # root2py+1md,research3md,crawl5py,workflows11yml,crawl_draft15py
known_files=sum(v[1] for v in LISTINGS.values())-0  # v2为data子目录,单独计;root/research含子目录条目不重复计文件
# 注:known_files=416为已列目录文件数,非全仓(helper与all/18w递归子目录未列,未核实)
filename_scanned_files=6+5+11+15+37
content_scanned=sum(CONTENT_SCANNED.values())
ext_total={}
for v in LISTINGS.values():
    for k,n in v[3].items(): ext_total[k]=ext_total.get(k,0)+n
# 漏扫面
filename_only_md=3+34  # root3md(helper_assessment/plan_1209/plan_18w)+research顶层34md,只扫名未扫内容
unscanned_known=known_files-filename_scanned_files
gate_named_unscanned=["research/scripts/backtest_gate.py","research/all/backtest_gate.py",
                      "research/scripts/screener.py","research/all/screener.py","research/all/screen_err.txt"]
recursive_unlisted_dirs=14+10  # all14+18w10子目录未递归列清单;research/helper未列(演练区,边界未核实)
# 降级判据干跑:A可执行.py漏扫且含门禁命名/生产属性未核实->结论降级为已扫子集命中0
tierA=len(gate_named_unscanned)>0 and LISTINGS["research/scripts"][1]>0
verdict="DOWNGRADE_TO_SCANNED_SUBSET_ONLY_FAIL_CLOSED" if tierA else "FULL_COVERAGE"
lines=[]
lines.append("repo=angle1597/ashare-data audit_of=2204 filename83/content37/keywords14/hits0")
for k,v in LISTINGS.items(): lines.append(f"dir={k} entries={v[0]} files={v[1]} subdirs={v[2]} ext={v[3]}")
lines.append(f"known_listed_files={known_files} ext_total={ext_total}")
lines.append(f"filename_scanned_entries={sum(FILENAME_SCANNED.values())} filename_scanned_files={filename_scanned_files} unscanned_known_files={unscanned_known}")
lines.append(f"content_scanned_files={content_scanned} ext={CONTENT_SCANNED} coverage_of_known={content_scanned}/{known_files}={content_scanned/known_files:.1%}")
lines.append(f"filename_only_md_content_unscanned={filename_only_md} (root3+research_top34)")
lines.append(f"gate_named_unscanned={';'.join(gate_named_unscanned)}")
lines.append(f"recursive_unlisted_subdirs={recursive_unlisted_dirs} (all14+18w10) research/helper=未列未核实 binary_ext=.pkl/.npz/.parquet/.part*={ext_total.get('.pkl',0)+ext_total.get('.npz',0)+ext_total.get('.parquet',0)+ext_total.get('.part*',0)}")
lines.append("keyword_gap=对帐/核对/校验/门禁/放行/拦截/denom/verify/valid/gate/check未在2204的14词内;大小写敏感性未核实;仅main分支")
lines.append(f"tierA_executable_gate_leak={int(tierA)} verdict={verdict} production_path=未核实 formal_pass=0")
checks=[sum(FILENAME_SCANNED.values())==83,content_scanned==37,known_files==416,
        sum(ext_total.values())==416,unscanned_known==342,filename_only_md==37,
        len(gate_named_unscanned)==5,recursive_unlisted_dirs==24,tierA,
        verdict=="DOWNGRADE_TO_SCANNED_SUBSET_ONLY_FAIL_CLOSED"]
lines.append(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
out="\n".join(lines)+"\n"
here=os.path.dirname(os.path.abspath(__file__))
open(os.path.join(here,"output.txt"),"w",encoding="utf-8").write(out)
print(out,end=""); assert all(checks)
