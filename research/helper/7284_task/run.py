import hashlib, os, py_compile, subprocess, sys
BASE=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
V5=f"{BASE}/helper-0507-1223/7283_task/WRITER_BODY_V5.md"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"WRITER_BODY_V6.md")
LEDGER=f"{BASE}/paper-formal/formal_ledger.csv"
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
before=sha(LEDGER)
src=open(V5,encoding='utf-8').read()
checks=[]
def ck(name,cond): checks.append((name,bool(cond))); print(("PASS " if cond else "FAIL ")+name)
# evidence: gap_fill default dry-run
gf=open(os.path.expanduser("~/workspace/data-3y/daily_gap_fill.py"),encoding='utf-8').read()
ck("gap_fill default dry-run in source", 'default dry-run' in gf and '"--apply"' in gf)
ck("V5 step1 lacks --apply", "daily_gap_fill.py --apply" not in src)
ck("V5 cand path fixed /tmp/cand548.csv", src.count("/tmp/cand548.csv")==2)
t=src
t=t.replace("写者正文 V5 全文（7283 合并定版","写者正文 V6 全文（7284 定版")
t=t.replace("用途：2026-12-23 05:07 复核","用途：2026-12-23 05:17 复核（7284：V5 第1步 gap-fill 未写 --apply，脚本默认 dry-run，照抄只打印不落盘，当日 isST/amount/turnover 不补、62 入账 partial_data REFUSE；2.2/2.3 共用固定 /tmp/cand548.csv，产出器崩溃时陈旧文件可被误追加）")
t=t.replace("本文件已合并 7281 V4 全文与 7282 V5 加锁路径，调度侧整段粘贴\n只换 body（id/时刻/owner 不变），不得再手工拼 V4+V5。",
            "本文件在 7283 V5 基础上仅改三处命令（gap-fill 加 --apply、影子账写明解释器、548 候选改当日日期路径且产出前先删），规则零改；调度侧整段粘贴只换 body（id/时刻/owner 不变），7283 V5 作废勿粘。")
t=t.replace("（2026-12-23 V5：","（2026-12-23 V6：")
t=t.replace("2. 正式账入账+结算（7283 V5 唯一命令清单","2. 正式账入账+结算（7284 V6 唯一命令清单")
t=t.replace("1. 跑 ~/workspace/data-3y/daily_gap_fill.py 补当日增量",
            "1. 跑 python3 ~/workspace/data-3y/daily_gap_fill.py --apply 补当日增量（默认 dry-run，不带 --apply 只打印不落盘，禁止省略）")
t=t.replace("2.2 548 先产当日候选（恒写 CSV，零行只表头；失败则跳过 2.3 防陈旧 CSV）：\npython3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/funnel548_candidates.py --out /tmp/cand548.csv",
            "2.2 548 先产当日候选（先删当日路径防陈旧，恒写 CSV 零行只表头；失败或文件不存在则跳过 2.3）：\nrm -f /tmp/cand548-<今日上海日期>.csv\npython3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/funnel548_candidates.py --out /tmp/cand548-<今日上海日期>.csv")
t=t.replace("--candidates /tmp/cand548.csv","--candidates /tmp/cand548-<今日上海日期>.csv")
t=t.replace("3. 跑影子账脚本 ~/workspace/goals/goal-4/hidden_files/paper-shadow/shadow_ledger.py",
            "3. 跑影子账脚本 python3 ~/workspace/goals/goal-4/hidden_files/paper-shadow/shadow_ledger.py（无参即追加影子腿）")
open(OUT,'w',encoding='utf-8').write(t)
ck("V6 gap-fill --apply once", t.count("daily_gap_fill.py --apply")==1)
ck("V6 fixed cand path only in intro note", t.count("/tmp/cand548.csv")==1 and "--out /tmp/cand548.csv" not in t and "--candidates /tmp/cand548.csv" not in t)
ck("V6 dated cand path x3 (rm/out/candidates)", t.count("/tmp/cand548-<今日上海日期>.csv")==3)
ck("V6 shadow explicit python3", "python3 ~/workspace/goals/goal-4/hidden_files/paper-shadow/shadow_ledger.py" in t)
ck("V6 locked writers retained", all(s in t for s in ["formal_append_v3.py","formal_append_548_632_v4.py","settle_all_v4.py"]))
ck("V6 no unlocked writer names", all(s not in t for s in ["formal_append_v2.py","formal_append_548_632_v3.py","settle_all_v3.py"]))
for p in [os.path.expanduser("~/workspace/data-3y/daily_gap_fill.py"),
          f"{BASE}/paper-shadow/shadow_ledger.py",
          f"{BASE}/helper-0407-1223/7282_task/settle_all_v4.py"]:
    py_compile.compile(p,doraise=True)
ck("3 scripts py_compile", True)
r=subprocess.run([sys.executable,f"{BASE}/helper-0407-1223/7282_task/settle_all_v4.py"],capture_output=True,text=True)
print(r.stdout.strip())
ck("settle dry-run changed_rows=18", "changed_rows=18" in r.stdout)
ck("ledger sha unchanged", sha(LEDGER)==before)
rows=open(LEDGER,encoding='utf-8').read().strip().splitlines()
ck("ledger 33 data rows", len(rows)-1==33)
print(f"ledger_sha256_12={before[:12]} rows={len(rows)-1}")
n=sum(c for _,c in checks); print(f"{n}/{len(checks)} PASS")
sys.exit(0 if n==len(checks) else 1)
