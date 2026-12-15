#!/usr/bin/env python3
"""4240 DAILY汇总: scan 4216-4235 local deliveries, check 4236-4239, no new backtest."""
import pathlib, re
base = pathlib.Path.home()/"workspace/helper-work"
done=[]; fp=[]
for n in range(4216,4236):
    d=base/f"{n}_topic"
    ok=all((d/f).exists() and (d/f).stat().st_size>0 for f in ("report.md","run.py","output.txt"))
    out=(d/"output.txt").read_text(errors="ignore") if (d/"output.txt").exists() else ""
    m=re.findall(r"formal_pass=(\d)", out)
    if ok: done.append(n)
    fp.append((n, m[-1] if m else "未核实"))
print(f"batch_4216_4235_expected=20 done_local={len(done)} range={done[0]}-{done[-1]} missing={[n for n in range(4216,4236) if n not in done]}")
print("formal_pass_by_topic="+" ".join(f"{n}:{v}" for n,v in fp))
print(f"formal_pass_sum_batch={sum(int(v) for _,v in fp if v.isdigit())} new_pass_candidates=0")
for n in range(4236,4240):
    d=base/f"{n}_topic"
    if not d.exists(): print(f"parallel_{n}=MISSING_未核实/进行中")
    else:
        files=sorted(p.name for p in d.iterdir())
        print(f"parallel_{n}=dir_exists files={files} status=未核实/进行中_不编数")
alldirs=sorted(int(d.name[:4]) for d in base.glob("*_topic") if d.name[:4].isdigit() and (d/"report.md").exists() and (d/"report.md").stat().st_size>0)
print(f"local_completed_dirs_present={len(alldirs)} range={alldirs[0]}-{alldirs[-1]} note=本地目录口径非TODO打勾口径_今日打勾总数未核实")
# key numbers copied verbatim from prior outputs (checked in report text)
print("key_4216 panel_max_date=2026-12-14 today_rows=0 isST_1214=0/3191 shadow_cand=3 burst_margin=17 paper_62=0/30 HOLD")
print("key_4222 cold62_median=2.7307 random_pct=99.90 (999/1000) random_median=0.8000")
print("key_4219 W4_center n=110 net_mean%=+0.252 term=1.0189x positive_cells=2/9 verdict=尖峰非平台")
print("key_4221 W4_breakeven_oneway_net%=+0.1261 term%=+0.0085 2026H2_net%=-1.1307")
print("candidates 62_paper=0/30 548_paper=0/30 new_pass=0")
print("formal_pass=0")
