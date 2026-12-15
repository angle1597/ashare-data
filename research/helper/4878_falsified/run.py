#!/usr/bin/env python3
"""4878 证伪清单汇总: 只解析仓库报告原文结论行, 不重跑回测, 不编数字.
用 PAT helper get-file 拉 DAILY 与相关报告, 抽标题/一句话结论/含证伪等关键词行.
"""
import subprocess, sys, tempfile, os, re, hashlib
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
OWNER, REPO = "angle1597", "ashare-data"
# (类别, 仓库路径)
SOURCES = [
 ("DAILY汇总", "research/helper/DAILY_2026-12-16.md"),
 ("R2公告窄口", "research/helper/4684_item/report.md"),
 ("R2公告窄口", "research/helper/4735_item/report.md"),
 ("R2公告窄口", "research/helper/4736_item/report.md"),
 ("财报预增", "research/helper/4797_item/report.md"),
 ("R1追涨停接力", "research/helper/4732_item/report.md"),
 ("R1追涨停接力", "research/helper/4733_item/report.md"),
 ("R1追涨停接力", "research/helper/4734_item/report.md"),
 ("W4/117滚动样本外", "research/helper/4671_item/report.md"),
 ("W4随机对照", "research/helper/4681_item/report.md"),
 ("W4信号延迟", "research/helper/4682_item/report.md"),
 ("冷门池反富集", "research/helper/4864_enrich/report.md"),
 ("冷门池状态分段", "research/helper/4873_regime/report.md"),
 ("冷门池月份季节性", "research/helper/4874_seasonality/report.md"),
 ("右尾事前特征", "research/helper/4860_tail_stab/report.md"),
 ("滑点", "research/helper/4743_item/report.md"),
 ("滑点", "research/helper/4871_slip_extra/report.md"),
 ("容量/成交额门", "research/helper/4872_capacity/report.md"),
 ("容量/成交额门", "research/helper/4742_item/report.md"),
 ("财报过滤口径", "research/helper/4744_item/report.md"),
 ("追强事件", "research/helper/4749_item/report.md"),
 ("追强事件", "research/helper/4750_item/report.md"),
 ("追强事件", "research/helper/4796_item/report.md"),
 ("低换手反转", "research/helper/4795_item/report.md"),
 ("止损", "research/helper/4738_item/report.md"),
 ("止损", "research/helper/4809_item/report.md"),
 ("大盘择时叠加", "research/helper/4741_item/report.md"),
]
KEYS = ["证伪","降级","反富集","不作买信号","负期望","衰减","formal_pass=0","不保留","救不回","无显著","不选","只记录","HOLD","未核实"]
def fetch(path, tmp):
    out = os.path.join(tmp, path.replace("/","_"))
    r = subprocess.run([sys.executable, GH, "get-file", OWNER, REPO, path, "--out", out],
                       capture_output=True, text=True)
    ok = r.returncode == 0 and os.path.exists(out)
    print(f"FETCH {path} ok={int(ok)}")
    if not ok:
        print(r.stdout[-500:], r.stderr[-500:]); return None
    return open(out, encoding="utf-8", errors="replace").read()

def main():
    with tempfile.TemporaryDirectory() as tmp:
        for cat, path in SOURCES:
            txt = fetch(path, tmp)
            if txt is None:
                print(f"SOURCE_MISSING cat={cat} path={path}"); continue
            sha = hashlib.sha256(txt.encode()).hexdigest()[:12]
            lines = [l.strip() for l in txt.splitlines()]
            title = next((l for l in lines if l.startswith("#")), "(无标题)")
            print(f"\n=== [{cat}] {path} bytes={len(txt.encode())} sha256_12={sha}")
            print(f"TITLE {title}")
            # 一句话结论/结论一句 (可能跨行, 取含该词起的连续非空行至空行, 限6行)
            for i,l in enumerate(lines):
                if "一句话结论" in l or "结论一句" in l:
                    seg=[]
                    for j in range(i, min(i+6, len(lines))):
                        if j>i and lines[j]=="": break
                        seg.append(lines[j])
                    print("CONCLUSION " + " ".join(seg)[:1200]); break
            # 关键词行: 去重, 限每源12行, 每行截900字; 跳过纯表头分隔
            seen=set(); n=0
            for l in lines:
                if n>=12: break
                if len(l)<12 or l.startswith("|---") or l in seen: continue
                if any(k in l for k in KEYS) and re.search(r"\d", l):
                    seen.add(l); n+=1
                    print(f"KEYLINE {l[:900]}")
            print(f"KEYLINES_SHOWN {n}")
    print("\nNOTE numbers above are verbatim excerpts from repo reports; no new backtest; local memory not used as source")
    print("FORMAL_PASS=0")
if __name__ == "__main__":
    main()
