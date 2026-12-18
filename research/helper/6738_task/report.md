# 6738_task fetch-daily 18:30前终预查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 见output.txt | 2026-12-17~12-18 | 主板3190;isST非PIT未核实 | 观察/实查不下单 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 见output | 未跑 | list-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到) |

可复跑命令: `python3 run.py`

## 输出
```
list-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)
  "status": 200,
  "payload": list-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)
    "total_count": 47,
    "workflow_runs": [
      list-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)
        "id": 50243565866,
        "name": "auction-0930",
        "node_id": "WFR_kwLOWMSPws8AAAALsr_5Kg",
        "head_branch": "main",
        "head_sha": "2afdb33236c5beebf5fca929a78dc09958925827",
        "path": ".github/workflows/auction-0930.yml",
        "display_title": "auction-0930",
        "run_number": 5,
        "event": "schedule",
        "status": "completed",
        "conclusion": "success",
        "workflow_id": 449380777,
        "check_suite_id": 135787273220,
        "check_suite_node_id": "CS_kwDOWMSPws8AAAAfnY1cBA",
        "url": "https://api.github.com/repos/angle1597/ashare-data/actions/runs/50243565866",
        "html_url": "https://github.com/angle1597/ashare-data/actions/runs/50243565866",
        "pull_requests": [],
        "created_at": "2026-12-18T06:53:06Z",
        "updated_at": "2026-12-18T06:54:36Z",
        "actor": list-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)
          "login": "angle1597",
          "id": 194825961,
          "node_id": "U_kgDOC5zO6Q",
          "avatar_url": "https://avatars.githubusercontent.com/u/194825961?v=4",
          "gravatar_id": "",
          "url": "https://api.github.com/users/angle1597",
          "html_url": "https://github.com/angle1597",
          "followers_url": "https://api.github.com/users/angle1597/followers",
          "following_url": "https://api.github.com/users/angle1597/followinglist-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)/other_user}",
          "gists_url": "https://api.github.com/users/angle1597/gistslist-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)/gist_id}",
          "starred_url": "https://api.github.com/users/angle1597/starredlist-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)/owner}list-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)/repo}",
          "subscriptions_url": "https://api.github.com/users/angle1597/subscriptions",
          "organizations_url": "https://api.github.com/users/angle1597/orgs",
          "repos_url": "https://api.github.com/users/angle1597/repos",
          "events_url": "https://api.github.com/users/angle1597/eventslist-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)/privacy}",
          "received_events_url": "https://api.github.com/users/angle1597/received_events",
          "type": "User",
          "user_view_type": "public",
          "site_admin": false
        },
        "run_attempt": 1,
        "referenced_workflows": [],
        "run_started_at": "2026-12-18T06:53:06Z",
        "triggering_actor": list-runs最新auction-0930 success,fetch-daily今日未出现(18:30未到)
          "login": "angle1597",
          "id": 194825961,
          "node_id": "U_kgDOC5zO6Q",
          "avatar_url": "https://avatars.githubusercontent.com/u/194825961?v=4",
          "gravatar_id": "",
          "url"
```
formal_pass=0；无新过线候选；62/548/632纸面HOLD 0/30；不下单。
