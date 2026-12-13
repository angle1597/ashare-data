#!/usr/bin/env python3
"""1629 修正版达标线复核: 从1620/1625/1627/1613/1614/1624 output抽数字,逐项判定三线.
不跑新回测. 证据查找: 本目录父目录 ../<n>_task/output.txt, 或 ~/workspace/<n>_task/, 或环境变量HELPER_EVIDENCE_DIR.
"""
import os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
def find(n):
    cands = []
    if os.environ.get("HELPER_EVIDENCE_DIR"):
        cands.append(Path(os.environ["HELPER_EVIDENCE_DIR"]) / f"{n}_task" / "output.txt")
    cands += [HERE.parent / f"{n}_task" / "output.txt",
              Path.home() / "workspace" / f"{n}_task" / "output.txt",
              Path.home() / "workspace/goals/goal-4/hidden_files/helper-1327-1213" / f"{n}_task" / "output.txt"]
    for c in cands:
        if c.exists():
            return c, c.read_text(errors="ignore")
    return None, ""

def grab(txt, pat, label):
    m = re.search(pat, txt)
    if not m:
        print(f"MISSING {label} pat={pat}"); return None
    print(f"SRC {label}: {m.group(0).strip()}")
    return [float(x) for x in m.groups()]

def main():
    src = {}
    for n in (1620, 1625, 1627, 1613, 1614, 1624):
        p, t = find(n); src[n] = t
        print(f"EVIDENCE {n}: {p if p else 'NOT FOUND'}")
    # 62 全修正(full,1625) 与 lag单修(canon_lag,1625/1620)
    f = grab(src[1625], r"COST 0\.005: full med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-[\d.]+)", "62full终值")
    lag = grab(src[1625], r"COST 0\.005: canon_lag med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-[\d.]+)", "62lag终值")
    fseg = grab(src[1625], r"SEG full 2021-23 med=([\d.]+).*?2024-26 med=([\d.]+)", "62full两段")
    lagseg = grab(src[1625], r"SEG canon_lag 2021-23 med=([\d.]+).*?2024-26 med=([\d.]+)", "62lag两段")
    fpseudo = grab(src[1625], r"ROLL pseudoOOS full 2023-26 med=([\d.]+)", "62full伪OOS(非滚动OOS)")
    # W4 限价冻结/严格(1627)
    wf = grab(src[1627], r"RESULT limit_frozen cost=0\.005 med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-[\d.]+)", "W4限价冻结终值")
    ws = grab(src[1627], r"RESULT limit_strict cost=0\.005 med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-[\d.]+)", "W4限价严格终值")
    wfseg = grab(src[1627], r"SEG limit_frozen 2021-23 med=([\d.]+).*?2024-26 med=([\d.]+)", "W4冻结两段")
    wsseg = grab(src[1627], r"SEG limit_strict 2021-23 med=([\d.]+).*?2024-26 med=([\d.]+)", "W4严格两段")
    # 旧滚动OOS(修正前口径,1613)与多重检验门槛(1614)
    c = grab(src[1613], r"STITCH frozen cost0\.005 cold med=([\d.]+)", "1613旧拼接62")
    w = grab(src[1613], r"STITCH frozen cost0\.005 W4 med=([\d.]+)", "1613旧拼接W4")
    stitch = [c[0], w[0]] if c and w else None
    t26 = grab(src[1613], r"TEST2026 frozen cost0\.005 cold med=([\d.]+).*?W4 med=([\d.]+)", "1613旧2026折")
    bonf = grab(src[1614], r"N=15000 bonf_alpha=[\d.e-]+ required_\|z\|_two=([\d.]+)", "1614多重检验门槛")

    def grade(name, line, ok, detail):
        print(f"GRADE {name} {line}: {'过' if ok else '不过'} ({detail})")
        return bool(ok)
    print("\n=== 三线逐项判定 (0.5%成本,终值中位) ===")
    r62 = [
        grade("62全修正", "终值>=2", f and f[0] >= 2, f"{f[0]}>=2, p10={f[1]}<2厚度薄; lag单修{lag[0]}<2不过,判定对修正口径敏感"),
        grade("62全修正", "两段都赚", fseg and min(fseg) > 1, f"{fseg[0]}/{fseg[1]}均>1; lag版{lagseg[0]}/{lagseg[1]}亦均>1"),
        grade("62全修正", "滚动OOS", False, f"修正版滚动OOS未测=未核实,不能判过; 伪OOS连乘{fpseudo[0]}非真OOS; 1613旧拼接{stitch[0]}为原gate版,2026折{t26[0]}<1"),
    ]
    rw4f = [
        grade("W4限价冻结", "终值>=2", wf and wf[0] >= 2, f"{wf[0]}<2 (带内3.7996不可执行,1627)"),
        grade("W4限价冻结", "两段都赚", wfseg and min(wfseg) > 1, f"{wfseg[0]}/{wfseg[1]}, 后段<1"),
        grade("W4限价冻结", "滚动OOS", False, f"限价版滚动OOS未测=未核实; 1613旧拼接{stitch[1]}为带内版,2026折{t26[1]}<1"),
    ]
    rw4s = [
        grade("W4限价严格", "终值>=2", ws and ws[0] >= 2, f"{ws[0]}<2, p10={ws[1]}<1"),
        grade("W4限价严格", "两段都赚", wsseg and min(wsseg) > 1, f"{wsseg[0]}/{wsseg[1]}, 后段<1"),
        grade("W4限价严格", "滚动OOS", False, "限价版滚动OOS未测=未核实,同冻结版"),
    ]
    print(f"\nSCORE 62全修正 {sum(r62)}/3 (滚动OOS未核实不计过) | W4冻结 {sum(rw4f)}/3 | W4严格 {sum(rw4s)}/3")
    print(f"NOTE 多重检验门槛|z|={bonf[0]}(1614,N=15000)为三线外附加门,62周t vs等权1.391/W4限价0.183/-0.037均远低于,见1624/1625/1627")
    print("VERDICT 过线候选: 无 (62名义2/3但滚动OOS未核实+lag口径终值不过+多重检验不过; W4修正版0/3)")
    assert f and abs(f[0]-2.1868)<1e-9 and abs(lag[0]-1.9272)<1e-9
    assert wf and abs(wf[0]-1.7667)<1e-9 and abs(ws[0]-1.4642)<1e-9
    print("ANCHOR OK 62full=2.1868 lag=1.9272 W4limit=1.7667/1.4642")
    return 0

if __name__ == "__main__":
    sys.exit(main())
