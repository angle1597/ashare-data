"""HELPER 6750: fetch-daily 18:37 中间复查（只读，可复现）。

复现方式: 重新只读调用 PAT helper 的 list-runs 与 get-release（不推送、不触发）。
判定: 今日 18:30(北京)=2026-12-18T10:30Z 之后出现的 fetch-daily 运行才算今日运行;
      2026-12-17T16:49Z 那条是北京 12-18 00:49 的上一轮延迟运行,不算今日。
403/429: 停记不重试。
"""
import json
import os
import subprocess
import sys

HELPER = os.path.expanduser(
    "~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
)
TODAY_WINDOW_START = "2026-12-18T10:30:00Z"  # 北京 2026-12-18 18:30
BASELINE_DAILY_BS_SIZE = 195219878  # 18:31 已知结论(6740)


def call(*args):
    r = subprocess.run(["python3", HELPER, *args], capture_output=True, text=True)
    data = json.loads(r.stdout)
    status = data.get("status")
    print(f"{args[0]} status {status}")
    if status in (403, 429):
        print("403/429 停记,不重试")
        print("formal_pass=0")
        sys.exit(0)
    return data


def main():
    runs = call("list-runs", "angle1597", "ashare-data")
    payload = runs["payload"]
    workflow_runs = payload["workflow_runs"]
    print(f"total_count {payload.get('total_count')} returned {len(workflow_runs)}")
    for x in workflow_runs:
        print(x["name"], x["created_at"], x["status"], x["conclusion"], x["id"], x["event"])

    fetch = [x for x in workflow_runs if x["name"] == "fetch-daily"]
    today = [x for x in fetch if x["created_at"] >= TODAY_WINDOW_START]
    today_done = [x for x in today if x["status"] == "completed" and x["conclusion"] == "success"]
    print(f"漏斗: returned={len(workflow_runs)} fetch-daily={len(fetch)} "
          f"今日窗口(>={TODAY_WINDOW_START})={len(today)} 今日完成success={len(today_done)}")
    if fetch:
        latest = fetch[0]
        print(f"最新fetch-daily {latest['created_at']} {latest['status']} "
              f"{latest['conclusion']} id={latest['id']}")

    rel = call("get-release", "angle1597", "ashare-data", "data-latest")
    p = rel.get("payload") or rel
    print(f"release {p.get('tag_name')} updated {p.get('updated_at')} assets {len(p.get('assets', []))}")
    daily_bs = None
    for a in p.get("assets", []):
        print(a["name"], a["size"], a["updated_at"], a.get("digest"))
        if a["name"] == "daily_bs.parquet":
            daily_bs = a
    if daily_bs is None:
        print("daily_bs.parquet 未核实(资产列表无此项)")
        thickened = None
    else:
        delta = daily_bs["size"] - BASELINE_DAILY_BS_SIZE
        thickened = delta > 0
        print(f"daily_bs size={daily_bs['size']} baseline18:31={BASELINE_DAILY_BS_SIZE} "
              f"delta={delta} 变厚={thickened}")

    if today_done and thickened:
        print("判定: 今日fetch-daily已出现并完成且资产变厚,可提前打勾6712/6725")
    elif today:
        print("判定: 今日fetch-daily已出现但未完成/资产未变厚,6712/6725暂不打勾,6745不变")
    else:
        print("判定: 今日fetch-daily未出现,6712/6725不提前打勾,21:00的6745不变,延迟不判失败,不手动触发")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
