"""1258: 1253草案 _is_not_found 措辞校准只读核对 (离线可复跑).
草案 (1253 PATCHED, fetch_asset 内, _is_rate 先判):
  _is_not_found: re.search(r"\\b404\\b|not found|no assets? (match|found)|could not find", (stderr+stdout).lower())
样本来源: 本机 gh 2.102.0 二进制字符串 / 本机实跑 stderr / PAT API 404 原文 / gh help exit-codes.
构造边界样本单独标注, 不冒充真实措辞.
"""
import re
NF = re.compile(r"\b404\b|not found|no assets? (match|found)|could not find")
RATE = re.compile(r"\b(403|429)\b")
def classify(text):
    e = text.lower()
    if RATE.search(e) or "rate limit" in e: return "RATE_LIMIT_STOP"
    if NF.search(e): return "NOT_FOUND(None/基底)"
    return "LOUD_FAIL_FETCH"

# (名称, 样本原文, 来源, 语义期望)
S = [
 ("release_missing", "release not found", "gh2.102.0二进制字符串(唯一1处)", "NOT_FOUND(None/基底)"),
 ("asset_pattern_no_match", "no assets match the file pattern", "gh2.102.0二进制字符串(唯一1处)", "NOT_FOUND(None/基底)"),
 ("release_no_assets", "no assets to download", "gh2.102.0二进制字符串(唯一1处)", "NOT_FOUND(None/基底)"),
 ("asset_not_found_fmt", "asset %s not found in release %s", "gh2.102.0二进制字符串(verify-asset语境,download是否用未核实)", "NOT_FOUND(None/基底)"),
 ("api_404", 'HTTP 404: Not Found (https://api.github.com/repos/angle1597/ashare-data/releases/tags/helper1258-nonexistent-tag-xyz)', "PAT get-release实测status=404 message=Not Found; gh格式串'HTTP %d: %s (%s)'二进制字符串", "NOT_FOUND(None/基底)"),
 ("auth_required_rc4", "To get started with GitHub CLI, please run:  gh auth login\nAlternatively, populate the GH_TOKEN environment variable with a GitHub API authentication token.", "本机实跑 gh release view 不存在tag --repo angle1597/ashare-data, exit=4, stderr原文", "LOUD_FAIL_FETCH"),
 ("rate_403_with_notfound", "HTTP 403: API rate limit exceeded; release not found", "构造边界样本(验_is_rate优先于_is_not_found)", "RATE_LIMIT_STOP"),
 ("err_4040_boundary", "error 4040 weird", "构造边界样本(1253同款词界)", "LOUD_FAIL_FETCH"),
 ("http500", "HTTP 500: Internal Server Error", "构造边界样本(gh格式串HTTP %d: %s)", "LOUD_FAIL_FETCH"),
 ("failed_download_asset", "failed to download asset %s: %w", "gh2.102.0二进制字符串(%w为底层错误,内容未核实)", "LOUD_FAIL_FETCH"),
]
checks = fails = 0
print("draft_regex", NF.pattern)
print("gh_local version=2.102.0 auth=not_logged_in view_nonexistent_exit=4 (gh help exit-codes: 0成功/1失败/2取消/4需认证)")
print("api_get_release_nonexistent status=404 message=Not Found")
for name, text, src, want in S:
    got = classify(text); ok = got == want; checks += 1; fails += (not ok)
    verdict = "命中" if ok and want.startswith("NOT") else ("正确响亮停/限流停" if ok else ("漏判" if want.startswith("NOT") else "误判"))
    print(f"[{'OK' if ok else 'FAIL'}] {name} verdict={verdict} got={got} want={want} sample={text!r} source={src}")
# 附加断言: 退出码不可区分 not-found 与其他失败 (均为1), 草案只分0/非0 与此一致
checks += 1; print("[OK] exit_code_not_distinguishing failure=1 auth=4 cancel=2 (gh help exit-codes原文); 草案靠措辞不靠退出码, 与此一致")
print("finding漏判1: 'no assets to download' 不被 'no assets? (match|found)' 命中 -> LOUD_FAIL_FETCH(响亮停, 不静默覆盖; 但空Release首次建仓会响亮失败需人工)")
print("finding未核实: fetch_asset恒带 -p name 时, 空Release走 'no assets match the file pattern' 还是 'no assets to download' 未核实(二进制字符串不能定分支顺序; 本机gh未登录跑不了, 未用令牌未登录)")
print("finding建议(不落地): 正则加 'no assets to download'; 'could not find' 在download语境无来源样本(二进制24处均为其他语境), 保留的误判风险未核实, 删除则漏判方向为响亮停")
print(f"checks={checks} fails={fails}")
