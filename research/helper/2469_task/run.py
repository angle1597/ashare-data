#!/usr/bin/env python3
"""2469: 2466 run.py backfill-push audit record.

Network actions were performed once by the operator on 2026-12-14 (see
report.md): GET research/helper/2466_task/run.py -> 404; one push-file
attempt -> 403 policy_denied, then stop, no retry. This script performs
NO network access and NO retry; it only re-verifies the local 2466 file
hash and re-emits the recorded payloads + classification deterministically.
"""
import hashlib, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_2466 = os.path.expanduser("~/workspace/helper2466/run.py")

GET_2466 = {"status": 404, "payload": {"message": "Not Found",
    "documentation_url": "https://docs.github.com/rest/repos/contents#get-repository-content",
    "status": "404"}}
PUT_2466 = {"status": 403, "payload": {"detail": "destination_unavailable",
    "error": "policy_denied", "policy": "hitl_domain_allow_github_com_5795964f",
    "rule": "PUT /repos/angle1597/ashare-data/contents/research/helper/2466_task/run.py"}}

def main():
    data = open(LOCAL_2466, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    text = data.decode("utf-8", "replace")
    sens = re.findall(r"(?i)token|password|secret|api[_-]?key|cookie|authorization|bearer",
                      text)
    p = PUT_2466["payload"]
    is_github_ratelimit = ("message" in p and "documentation_url" in p)
    lines = [
        "TASK 2469 backfill-push audit for 2466 run.py; network_retry=0 param_search=0",
        f"LOCAL2466 path=~/workspace/helper2466/run.py bytes={len(data)} sha256={sha}",
        f"LOCAL2466 sensitive_keyword_hits={len(sens)}",
        "GET2466 " + json.dumps(GET_2466, ensure_ascii=False, sort_keys=True),
        "PUT2466_ATTEMPTS=1 " + json.dumps(PUT_2466, ensure_ascii=False, sort_keys=True),
        f"CLASSIFY github_api_error_shape={is_github_ratelimit} "
        "error=policy_denied detail=destination_unavailable "
        "policy=hitl_domain_allow_github_com_5795964f rule_names_exact_put_path=1",
        "CLASSIFY verdict=not_github_rate_limit; local_policy_hitl_layer_block; "
        "whether_file_content_triggered_policy=未核实",
        "ACTION stop_on_403=1 retry=0 bypass=0 remote_2466_run_py=absent_404_before_attempt",
        "DONE",
    ]
    out = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write(out)
    results = {
        "task": "2469 2466 run.py backfill-push audit",
        "local_2466_run_py": {"bytes": len(data), "sha256": sha,
                              "sensitive_keyword_hits": len(sens)},
        "get_2466": GET_2466, "put_2466_attempts": 1, "put_2466": PUT_2466,
        "classification": "not_github_rate_limit; local policy/HITL layer block "
                          "(policy_denied/destination_unavailable, rule names exact PUT path); "
                          "whether file content triggered policy: 未核实",
        "retry": 0, "bypass": 0, "param_search": 0,
    }
    open(os.path.join(HERE, "results.json"), "w", encoding="utf-8").write(
        json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    print(out, end="")

if __name__ == "__main__":
    main()
