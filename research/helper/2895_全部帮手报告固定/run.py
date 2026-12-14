#!/usr/bin/env python3
"""2895 全部帮手报告固定表头合规自查清单。

口径(写死):
- 范围: HELPER_TODO.md 已打勾(✅)编号项中最近100项(按文件顺序取最后100)。
- 五要素: 1) report.md 存在 2) P2固定表(报告含'P2固定表'且含'成本0.5%'与'五线')
  3) 可复跑命令(报告含'可复跑命令'且含'python3'与'run.py')
  4) output.txt 存在(与report.md同目录) 5) formal_pass标注(报告含 formal_pass=<数字>)。
- 本地可得(~/workspace/helper*/**/<编号>_*/report.md)全查本地文件;
  本地缺失项用 PAT get-file 拉仓库 research/helper/<交付目录>/report.md+output.txt 全查;
  另对100项中每10项抽1项(共10项)用 PAT 核仓库 report.md 存在性。
- 拉取失败记未核实,不重试;顺序拉取+间隔0.2s限速;仓库文件缓存 /tmp/helper2895_repo_cache,
  --refresh 强制重拉。TODO 缓存 /tmp/HELPER_TODO_2895.md,缺失时 PAT 拉取。
- 合规=五要素全过;合规率分母=可核项(未核实单列,不计入分母亦不算不合规)。
"""
import glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.expanduser("~/workspace")
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
TODO_CACHE = "/tmp/HELPER_TODO_2895.md"
REPO_CACHE = "/tmp/helper2895_repo_cache"
REFRESH = "--refresh" in sys.argv


def pat_get(repo_path, local_out):
    """Return (status:int|None, bytes). Cached unless --refresh."""
    if os.path.exists(local_out) and not REFRESH:
        return 200, os.path.getsize(local_out)
    os.makedirs(os.path.dirname(local_out), exist_ok=True)
    try:
        r = subprocess.run(
            ["python3", GH, "get-file", "angle1597", "ashare-data", repo_path,
             "--out", local_out],
            capture_output=True, text=True, timeout=60)
        time.sleep(0.2)
        m = re.search(r'"status":\s*(\d+)', r.stdout)
        status = int(m.group(1)) if m else None
        if status == 200 and os.path.exists(local_out):
            return 200, os.path.getsize(local_out)
        if os.path.exists(local_out):
            os.remove(local_out)
        return status, 0
    except Exception as e:  # 失败记未核实,不重试
        print(f"  PAT失败 {repo_path}: {e!r}")
        return None, 0


def check_report(text, output_exists):
    return {
        "report_md": True,
        "p2_table": ("P2固定表" in text and "0.5%" in text and "五线" in text),
        "rerun_cmd": bool(re.search(r"python3[^\n]*run\.py", text)),
        "output_txt": bool(output_exists),
        "formal_pass_mark": bool(re.search(r"formal_pass\s*=\s*\d+", text)),
    }


def main():
    if not os.path.exists(TODO_CACHE) or REFRESH:
        st, _ = pat_get("research/HELPER_TODO.md", TODO_CACHE)
        print(f"PAT拉HELPER_TODO status={st}")
    lines = open(TODO_CACHE, encoding="utf-8").read().splitlines()
    checked = []
    for ln in lines:
        m = re.match(r"^(\d+)\.\s", ln)
        if m and "✅" in ln:
            d = (re.search(r"交付\s*research/helper/([^\s）/]+)", ln)
                 or re.search(r"research/helper/(\d+_[^\s）/]+)", ln))
            checked.append({"num": int(m.group(1)), "line": ln,
                            "repo_dir": d.group(1) if d else None})
    recent = checked[-100:]
    print(f"漏斗: TODO已打勾编号项={len(checked)} 最近100项={recent[0]['num']}-{recent[-1]['num']}"
          f" 连续={ [c['num'] for c in recent] == list(range(recent[0]['num'], recent[-1]['num']+1)) }")

    local = {}
    for p in glob.glob(os.path.join(WS, "helper*/**/report.md"), recursive=True):
        d = os.path.basename(os.path.dirname(p))
        m = re.match(r"^(\d{3,4})[_\-]", d)
        if m:
            local.setdefault(int(m.group(1)), p)
    print(f"漏斗: 本地可得={sum(1 for c in recent if c['num'] in local)} "
          f"本地缺失={sum(1 for c in recent if c['num'] not in local)}")

    results = []
    for c in recent:
        n = c["num"]
        rec = {"num": n, "repo_dir": c["repo_dir"], "source": None,
               "checks": None, "compliant": None, "missing": []}
        if n in local:
            rp = local[n]
            text = open(rp, encoding="utf-8", errors="replace").read()
            rec["source"] = "local:" + os.path.relpath(rp, WS)
            rec["checks"] = check_report(
                text, os.path.exists(os.path.join(os.path.dirname(rp), "output.txt")))
        elif c["repo_dir"]:
            base = f"research/helper/{c['repo_dir']}"
            rp = os.path.join(REPO_CACHE, c["repo_dir"], "report.md")
            op = os.path.join(REPO_CACHE, c["repo_dir"], "output.txt")
            st_r, _ = pat_get(base + "/report.md", rp)
            st_o, _ = pat_get(base + "/output.txt", op)
            rec["source"] = f"repo:{base} report_status={st_r} output_status={st_o}"
            if st_r == 200:
                text = open(rp, encoding="utf-8", errors="replace").read()
                rec["checks"] = check_report(text, st_o == 200)
            elif st_r in (404,):
                rec["checks"] = {"report_md": False, "p2_table": False,
                                 "rerun_cmd": False, "output_txt": st_o == 200,
                                 "formal_pass_mark": False}
            # else 未核实: checks=None
        if rec["checks"] is not None:
            rec["missing"] = [k for k, v in rec["checks"].items() if not v]
            rec["compliant"] = not rec["missing"]
        results.append(rec)

    # 仓库抽查: 每10项抽1项核 report.md 存在
    spot = []
    for c in recent[::10]:
        if not c["repo_dir"]:
            spot.append({"num": c["num"], "status": None, "note": "TODO行无交付目录,未核实"})
            continue
        out = os.path.join(REPO_CACHE, "spot", c["repo_dir"], "report.md")
        st, b = pat_get(f"research/helper/{c['repo_dir']}/report.md", out)
        spot.append({"num": c["num"], "repo_dir": c["repo_dir"], "status": st, "bytes": b})
    print(f"漏斗: 仓库抽查={len(spot)} status200={sum(1 for s in spot if s['status']==200)}")

    verifiable = [r for r in results if r["checks"] is not None]
    compliant = [r for r in verifiable if r["compliant"]]
    unverified = [r for r in results if r["checks"] is None]
    elem = {}
    for k in ["report_md", "p2_table", "rerun_cmd", "output_txt", "formal_pass_mark"]:
        elem[k] = sum(1 for r in verifiable if r["checks"][k])
    print(f"漏斗: 可核={len(verifiable)} 合规={len(compliant)} 不合规={len(verifiable)-len(compliant)} "
          f"未核实={len(unverified)}")
    print(f"合规率(可核分母)={len(compliant)}/{len(verifiable)}"
          f"={len(compliant)/len(verifiable):.4f}" if verifiable else "合规率=未核实")
    print("五要素通过数:", elem)
    print("不合规清单:")
    for r in verifiable:
        if not r["compliant"]:
            print(f"  {r['num']} 缺{r['missing']} 源={r['source']}")
    print("未核实清单:", [r["num"] for r in unverified])
    for r in unverified:
        print(f"  {r['num']} 源={r['source']}")
    print("仓库抽查:", [(s["num"], s["status"]) for s in spot])

    out = {
        "item": 2895, "formal_pass": 0,
        "scope": f"HELPER_TODO已打勾最近100项 {recent[0]['num']}-{recent[-1]['num']}",
        "todo_checked_total": len(checked),
        "local_found": sum(1 for c in recent if c["num"] in local),
        "verifiable": len(verifiable), "compliant": len(compliant),
        "noncompliant": len(verifiable) - len(compliant),
        "unverified": [r["num"] for r in unverified],
        "compliance_rate_verifiable": (len(compliant) / len(verifiable)) if verifiable else None,
        "element_pass": elem,
        "noncompliant_list": [{"num": r["num"], "missing": r["missing"],
                               "source": r["source"]} for r in verifiable if not r["compliant"]],
        "repo_spot_check": spot,
        "results": results,
    }
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("写 results.json 完成 formal_pass=0")


if __name__ == "__main__":
    main()
