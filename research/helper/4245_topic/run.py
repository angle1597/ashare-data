#!/usr/bin/env python3
"""4245 DAILY_2026-12-15 summary update: audit local deliveries 4216-4240, parallel 4241-4244 status. No new backtest, no pure description."""
import pathlib, re
base = pathlib.Path.home()/"workspace/helper-work"
done=[]; missing=[]; fp={}
for n in range(4216,4241):
    d=base/f"{n}_topic"
    files=[f for f in ("report.md","run.py","output.txt") if (d/f).exists() and (d/f).stat().st_size>0]
    if len(files)==3: done.append(n)
    else: missing.append((n,files))
    out=(d/"output.txt").read_text(errors="ignore") if (d/"output.txt").exists() else ""
    m=re.findall(r"formal_pass=(\d)", out)
    fp[n]=int(m[-1]) if m else None
print(f"batch_4216_4240_expected=25 done_local={len(done)} range=4216-4240 missing={missing}")
print("formal_pass_by_topic="+" ".join(f"{n}:{fp[n]}" for n in range(4216,4241)))
print(f"formal_pass_sum_batch={sum(v for v in fp.values() if v is not None)} new_pass_candidates=0")
for n in range(4241,4245):
    d=base/f"{n}_topic"
    if d.exists():
        files=sorted(p.name for p in d.iterdir())
        complete=all((d/f).exists() for f in ("report.md","run.py","output.txt"))
        print(f"parallel_{n}=dir_exists files={files} complete={complete} status={'已交付待父级打勾' if complete else '进行中/未核实_不编数'}")
    else:
        print(f"parallel_{n}=dir_absent status=进行中/未核实_不编数")
# key numbers copied by extraction from prior outputs (not recomputed)
def grab(n, pat):
    t=(base/f"{n}_topic/output.txt").read_text(errors="ignore")
    m=re.search(pat,t); return m.group(0) if m else "未核实"
print("key_4216", grab(4216,r"PANEL_STALE[^\n]*"))
print("key_4216_paper", grab(4216,r"PAPER 0/30[^\n]*"))
print("key_4240_candidates", grab(4240,r"(?m)^candidates[^\n]*"))
print("key_4240_4222", grab(4240,r"key_4222[^\n]*"))
print("key_4240_4219", grab(4240,r"key_4219[^\n]*"))
print("key_4238", grab(4238,r"SUMMARY[^\n]*"))
print("key_4239", grab(4239,r"SUMMARY entries[^\n]*"))
print("key_4236_note_formal", grab(4236,r"formal_pass=0"))
print("candidates 62_paper=0/30 548_paper=0/30 new_pass=0 source=4240_output")
print("first_priority=解除62纸面HOLD(12-15收盘日线+isST_PIT回填2026-12-09起+引擎延伸至信号日+影子对齐复核后正式入账至30腿);只做检验类不新增纯描述")
print("formal_pass=0")
