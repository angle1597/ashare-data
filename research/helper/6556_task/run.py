# -*- coding: utf-8 -*-
"""6556: 62账本单写者提案(6551)合成验收。只用临时合成账本,不写真账本,不改定时任务。"""
import csv, hashlib, io, os, tempfile

HEADER = "date,signal_date,code,name,entry_price,limit_up_unbuyable,status,counted,note\n"
def hold_row(d):
    return f'{d},,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"\n'
EXPECTED_1218 = hold_row("2026-12-18")

def sha(b): return hashlib.sha256(b).hexdigest()[:16]
def dates(text):
    return [l.split(",")[0] for l in text.strip().splitlines()[1:] if l.strip()]

class Writer:
    """6551提案的单写者:16:40守卫+append-if-absent+不回填+失败留痕+单写者锁。"""
    def __init__(self, path, log):
        self.path, self.log, self.locked = path, log, False
    def attempt(self, date, now, fail_reason=None, who="writer"):
        before = open(self.path,'rb').read(); h0 = sha(before)
        def reject(why):
            after = open(self.path,'rb').read()
            print(f"attempt date={date} now={now} who={who} -> REJECT {why} hash_unchanged={sha(after)==h0}")
            return ("REJECT", why)
        if who != "writer" or self.locked:
            return reject("not_single_writer_lock_held")
        if now < f"{date} 16:40":
            return reject("before_1640")
        ds = dates(before.decode())
        if date in ds:
            return reject("duplicate_date")
        if ds and date <= max(ds):
            return reject("backfill")
        if fail_reason:
            line = f"{now} FAIL date={date} reason={fail_reason} ledger_sha16={h0} hash_unchanged=True counted_delta=0\n"
            with open(self.log,'a') as f: f.write(line)
            print(f"attempt date={date} now={now} -> FAIL_TRACE {line.strip()}")
            assert sha(open(self.path,'rb').read()) == h0
            return ("FAIL_TRACE", fail_reason)
        self.locked = True
        try:
            with open(self.path,'a') as f: f.write(hold_row(date))
        finally:
            self.locked = False
        after = open(self.path,'rb').read()
        print(f"attempt date={date} now={now} -> APPEND HOLD counted=0 sha16 {h0}->{sha(after)} prefix_ok={after.startswith(before)}")
        return ("APPEND", date)

def main():
    with tempfile.TemporaryDirectory() as td:
        path, log = os.path.join(td,"synthetic_ledger.csv"), os.path.join(td,"failure.log")
        seed = HEADER + "".join(hold_row(d) for d in
            ["2026-12-08","2026-12-09","2026-12-10","2026-12-11","2026-12-14","2026-12-15","2026-12-16"])
        open(path,'w').write(seed)  # 合成副本:7行,末行12-16,12-17缺行(同6537基线形态)
        w = Writer(path, log)
        print(f"synthetic_seed rows=7 last=2026-12-16 sha16={sha(seed.encode())} real_ledger_touched=False cron_changed=False")
        base = open(path,'rb').read()

        r_early  = w.attempt("2026-12-18","2026-12-18 16:39")          # 16:40前拒绝
        r_other  = w.attempt("2026-12-18","2026-12-18 16:40",who="helper_loop")  # 非单写者拒绝
        r_append = w.attempt("2026-12-18","2026-12-18 16:40")          # HOLD落行
        after = open(path,'rb').read(); text = after.decode()
        r_replay = w.attempt("2026-12-18","2026-12-18 16:41")          # 重放拒绝
        r_back   = w.attempt("2026-12-17","2026-12-18 16:42")          # 回填旧日拒绝

        rows = [l for l in text.strip().splitlines()[1:] if l.strip()]
        row1218 = [l for l in rows if l.startswith("2026-12-18,")]
        counted = sum(int(r["counted"]) for r in csv.DictReader(io.StringIO(text)))
        C = {
         "C1_时点>=16:40": r_early[0]=="REJECT" and r_append[0]=="APPEND",
         "C2_12-18恰一行": len(row1218)==1,
         "C3_行逐字一致": row1218==[EXPECTED_1218.strip()],
         "C4_counted=0合计0": counted==0,
         "C5_旧字节精确前缀且行数+1": after.startswith(base) and len(rows)==8,
         "C6_重放与回填拒绝": r_replay==("REJECT","duplicate_date") and r_back==("REJECT","backfill"),
         "C7_12-17仍不在账": "2026-12-17" not in dates(text),
        }
        for k,v in C.items(): print(f"{k}={'PASS' if v else 'FAIL'}")
        print(f"C8_判定={'PASS' if all(C.values()) else 'FAIL'} (C1-C7全过才PASS)")

        # 失败留痕:下一交易日注入失败->不落行+日志留痕+哈希不变;再下一日正常落行且失败日不回填
        r_fail = w.attempt("2026-12-21","2026-12-21 16:40",fail_reason="synthetic_source_error")
        r_next = w.attempt("2026-12-22","2026-12-22 16:40")
        r_back2 = w.attempt("2026-12-21","2026-12-22 16:41")
        final = open(path).read()
        print(f"failure_log={open(log).read().strip()}")
        print(f"failure_day_absent={'2026-12-21' not in dates(final)} next_day_appended={r_next[0]=='APPEND'} backfill_after_failure_rejected={r_back2==('REJECT','backfill')}")
        ok = all(C.values()) and r_other[0]=="REJECT" and r_fail[0]=="FAIL_TRACE" and r_next[0]=="APPEND"
        print(f"single_writer_enforced={r_other[0]=='REJECT'} synthetic_acceptance={'PASS' if ok else 'FAIL'}")
        print("scope=synthetic_temp_ledger_only; real_ledger_not_written; cron_not_changed; proposal_not_yet_live(新建16:40任务仍须另行授权)")
        print("formal_pass=0")
        assert ok
if __name__ == "__main__":
    main()
