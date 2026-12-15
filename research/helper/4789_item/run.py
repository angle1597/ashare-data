# 4789 评分板manifest与三方对账衔接演练(续4784/4764):合成一致与篡改两例fail-closed,评分只排除
import hashlib,json
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
ledger="code,score\n000001,55\n000002,72\n"  # 合成,非真实台账
manifest={"ledger_sha256":sha(ledger),"board_date":"2026-12-16","rows":2}
pick={"code":"000002","score_board_excluded":["000001"]}  # <60排除000001,选股不在排除集
def reconcile(manifest,ledger_text,pick):
    if sha(ledger_text)!=manifest["ledger_sha256"]: return "FAIL_CLOSED_manifest_mismatch"
    rows=[l.split(",") for l in ledger_text.strip().splitlines()[1:]]
    if len(rows)!=manifest["rows"]: return "FAIL_CLOSED_row_count"
    excluded={c for c,s in rows if int(s)<60}
    if excluded!=set(pick["score_board_excluded"]): return "FAIL_CLOSED_exclusion_mismatch"
    if pick["code"] in excluded: return "FAIL_CLOSED_pick_in_excluded"
    return "PASS_exclusion_only"
print(f"[4789_consistent] verdict={reconcile(manifest,ledger,pick)} usable_exclusion_rows=1")
tampered=ledger.replace("55","65")  # 篡改一处分数
print(f"[4789_tampered_ledger] verdict={reconcile(manifest,tampered,pick)} usable_rows=0 paper_empty=1 no_substitute=1")
bad_pick={"code":"000001","score_board_excluded":["000001"]}
print(f"[4789_pick_in_excluded] verdict={reconcile(manifest,ledger,bad_pick)} usable_rows=0")
print("[4789_real] real_ledger_rows=0 (首采待09:00) score_use=exclusion_only not_buy_signal=1")
print("[verdict] synthetic drill only, fail-closed, not a passing candidate, no split-half. formal_pass=0 trial=0")
