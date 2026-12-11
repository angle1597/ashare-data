#!/usr/bin/env python3
"""176 工作流最新运行状态盘点：PAT list-runs 最新5条，判断 crawl-auction 失败(run 48721798911)后有无新运行。
复跑（本地，需 PAT helper）：python3 check.py
不重跑、不改工作流、不跑回测。403/429 停并记录。"""
import json, subprocess, sys

HELPER = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
TARGET_ID = 48721798911

def main():
    p = subprocess.run([sys.executable, HELPER, "list-runs", "angle1597", "ashare-data"],
                       capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except Exception:
        print(f"status=unparsed returncode={p.returncode}")
        print("conclusion=未核实（list-runs 输出无法解析）")
        return
    status = data.get("status")
    print(f"status={status}")
    if status in (403, 429):
        print("conclusion=未核实（403/429，停并记录，不重试）")
        return
    payload = data.get("payload") or {}
    runs = payload.get("workflow_runs") or []
    print(f"total_count={payload.get('total_count')}")
    print(f"returned={len(runs)}")
    for i, r in enumerate(runs[:5], 1):
        print(f"run{i} id={r.get('id')} name={r.get('name')} event={r.get('event')} "
              f"status={r.get('status')} conclusion={r.get('conclusion')} "
              f"created_at={r.get('created_at')} updated_at={r.get('updated_at')}")
    ids = [r.get("id") for r in runs]
    newer = [r for r in runs if isinstance(r.get("id"), int) and r["id"] > TARGET_ID]
    print(f"target_run={TARGET_ID} in_latest5={TARGET_ID in ids}")
    print(f"runs_newer_than_target={len(newer)}")
    if runs and runs[0].get("id") == TARGET_ID:
        print("judgment=crawl-auction失败(run 48721798911)仍是最新一条，其后无新运行")
    elif newer:
        print("judgment=crawl-auction失败(run 48721798911)后已有新运行")
    else:
        print("judgment=未核实（最新5条未含目标run且无更大id）")

if __name__ == "__main__":
    main()
