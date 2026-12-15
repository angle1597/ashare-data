#!/usr/bin/env python3
"""4079 isST snapshot consecutive-count ledger v1. Bookkeeping only, no signal."""
from dataclasses import dataclass, field
from pathlib import Path

OUT=[]
def p(s=""): OUT.append(s); print(s)

# Frozen thresholds from 4037/4043 (verified via gh_pat get-file)
N_REQ=20; QUOTA_TOTAL=3; QUOTA_EACH=1; COVERAGE_MIN=0.999

@dataclass
class Day:
    date:str; calendar:str="verified_trading"  # verified_trading|verified_non_trading|unverified
    universe:int=3191; covered:int=3191; name_has_st:int=139
    hard_gate:int=1; compare:str="done"  # done|pending|missing_snapshot
    mismatch:int=0; unexplained:int=0; only_baostock:int=0
    up:int=0; down:int=0; evidence:str=""

@dataclass
class Ledger:
    consecutive:int=0; quota_up:int=0; quota_down:int=0; unlocked:int=0
    clears:int=0; seen:set=field(default_factory=set); last_date:str=""
    def quota_met(self): return self.quota_up+self.quota_down>=QUOTA_TOTAL and self.quota_up>=QUOTA_EACH and self.quota_down>=QUOTA_EACH
    def clear(self,reason):
        self.consecutive=0; self.quota_up=0; self.quota_down=0; self.unlocked=0; self.clears+=1
        return f"CLEAR reason={reason}"
    def apply(self,d:Day):
        assert d.date not in self.seen, f"duplicate_date {d.date}"
        assert not self.last_date or d.date>self.last_date, f"out_of_order {d.date}<={self.last_date}"
        self.seen.add(d.date); self.last_date=d.date
        cov=d.covered/d.universe if d.universe else 0
        if d.calendar=="verified_non_trading":
            verdict="non_trading_no_count_no_break"
        elif d.calendar=="unverified" or d.compare=="pending":
            # 4043: calendar unverified / baostock pending: record, no increment, no unlock, no clear
            verdict="pending_no_increment_no_unlock_no_clear"
        elif d.compare=="missing_snapshot" or d.hard_gate==0:
            verdict="fail_missing_or_hard_gate "+self.clear("missing_or_hard_gate")
        elif cov<COVERAGE_MIN:
            verdict=f"fail_coverage_{cov:.4f}_lt_0.999 "+self.clear("coverage")
        elif d.mismatch>0:
            verdict=f"fail_mismatch_{d.mismatch} "+self.clear("mismatch")
        elif d.unexplained>0:
            verdict=f"fail_unexplained_{d.unexplained} "+self.clear("unexplained")
        elif d.only_baostock>d.universe*0.001:
            verdict=f"fail_only_baostock_{d.only_baostock} "+self.clear("only_baostock")
        else:
            self.consecutive+=1; self.quota_up+=d.up; self.quota_down+=d.down
            if self.consecutive>=N_REQ and self.quota_met(): self.unlocked=1
            verdict="pass"
        return verdict,cov

def row(led,d,verdict,cov):
    na=lambda x:"NA" if x is None else x
    return (f"LEDGER date={d.date} calendar={d.calendar} universe={d.universe} covered={d.covered} "
      f"coverage={d.covered}/{d.universe}={cov:.4f} name_has_ST={d.name_has_st} hard_gate={d.hard_gate} "
      f"baostock_compare={d.compare} mismatch={na(d.mismatch)} unexplained={na(d.unexplained)} only_baostock={na(d.only_baostock)} "
      f"transitions_up={na(d.up)} transitions_down={na(d.down)} verdict={verdict} consecutive_after={led.consecutive} "
      f"quota_up={led.quota_up} quota_down={led.quota_down} quota_total={led.quota_up+led.quota_down} "
      f"quota_met={int(led.quota_met())} unlocked={led.unlocked} evidence={d.evidence}")

asserts=0
def ok(name,cond):
    global asserts; assert cond,name; asserts+=1; p(f"ASSERT_OK {name}")

p("4079 isST快照连续计数台账首版 (只记账不启用信号 paper only formal_pass=0)")
p("SPEC source=4037_equivalence_v1+4043_duty_v1+4072_snapshot_2026-12-15 n_consecutive=20 quota_total_ge=3 quota_each_dir_ge=1 mismatch_max=0 coverage_min=0.999 pending_no_increment_no_unlock_no_clear=1 missing_mismatch_unexplained_clear=1 non_trading_no_count_no_break=1 calendar_unverified_no_count=1 one_row_per_date=1 no_backfill=1")
p("TABLE_COLUMNS date|calendar|universe|covered|coverage|name_has_ST|hard_gate|baostock_compare|mismatch|unexplained|only_baostock|transitions_up|transitions_down|verdict|consecutive_after|quota_up|quota_down|quota_total|quota_met|unlocked|evidence")
p("SOURCE_4072 snapshot_date=2026-12-15 covered=3191/3191 coverage=1.0000 name_has_ST1=139 name_has_ST0=3052 hard_gate_pass=1 requests=40 triggered_403_429=0 consecutive_pass_real=0 day_verdict=pending_baostock calendar_unverified=1 sha256=bed2977b3abb8e6f452e366a61f5df8b651af5670a0178eda0fef6fe56fb16ff")
p("SOURCE_4037 N=20 min_transitions=3 min_each_direction=1 max_mismatch=0 consecutive_pass_days=0 signal_enabled=0")
p("SOURCE_4043 primary_run=08:45 retry_max=3 retry_403_429=0 coverage_min=0.999 missing_mismatch_clear=1 consecutive_real=0")

# Real ledger seed: exactly one row (4033+4072 same date = one day, not two)
led=Ledger()
seed=Day("2026-12-15",calendar="unverified",universe=3191,covered=3191,name_has_st=139,hard_gate=1,
         compare="pending",mismatch=None,unexplained=None,only_baostock=None,up=None,down=None,evidence="4072_snapshot_sha256_bed2977b_same_day_4033_diff0")
v,cov=led.apply(seed); p(row(led,seed,v,cov))
p(f"REAL_LEDGER rows=1 pass_days=0 pending_days=1 fail_days=0 clears={led.clears} consecutive={led.consecutive} quota_up={led.quota_up} quota_down={led.quota_down} quota_total={led.quota_up+led.quota_down} unlocked={led.unlocked}")
p(f"UNLOCK_PROGRESS consecutive={led.consecutive}/{N_REQ} remaining_pass_days={N_REQ-led.consecutive} quota_total={led.quota_up+led.quota_down}/{QUOTA_TOTAL} quota_up={led.quota_up}/{QUOTA_EACH} quota_down={led.quota_down}/{QUOTA_EACH} progress_consecutive_pct={led.consecutive/N_REQ*100:.1f} unlocked=0 signal_enabled=0")
ok("seed_pending_consecutive0_quota0_locked",led.consecutive==0 and led.quota_up+led.quota_down==0 and led.unlocked==0)
ok("seed_coverage_3191of3191_ST139",seed.covered==3191 and seed.universe==3191 and seed.name_has_st==139)

# Dry runs (synthetic, never merged into real ledger)
def synth(n,ups=None,downs=None,start=16):
    ups=ups or {}; downs=downs or {}; L=Ledger()
    for i in range(n):
        d=Day(f"2027-02-{start+i:02d}" if start+i<=28 else f"2027-03-{start+i-28:02d}",up=ups.get(i,0),down=downs.get(i,0),evidence="synthetic")
        L.apply(d)
    return L
L=synth(20,{2:1,11:1},{6:1}); p(f"DRY_A consecutive={L.consecutive} quota_up={L.quota_up} quota_down={L.quota_down} unlocked={L.unlocked}")
ok("dryA_20pass_quota3_unlocks",L.consecutive==20 and L.unlocked==1)
L=synth(20,{2:1},{6:1}); p(f"DRY_A2_day20 consecutive={L.consecutive} quota_total={L.quota_up+L.quota_down} unlocked={L.unlocked}")
ok("dryA2_quota2_day20_locked",L.unlocked==0)
d=Day("2027-03-09",up=1,evidence="synthetic"); L.apply(d)
p(f"DRY_A2_day21 consecutive={L.consecutive} quota_total={L.quota_up+L.quota_down} unlocked={L.unlocked}")
ok("dryA2_extend_day21_unlocks",L.consecutive==21 and L.unlocked==1)
# quota direction gate: 3 up, 0 down must not unlock
L=synth(20,{0:3}); ok("dry_quota_3up0down_locked",L.unlocked==0 and not L.quota_met())
# missing clears streak+quota
L=synth(5,{1:1},{2:1}); L.apply(Day("2027-02-21",compare="missing_snapshot",hard_gate=0,covered=0))
p(f"DRY_B_missing consecutive={L.consecutive} quota_total={L.quota_up+L.quota_down} clears={L.clears}")
ok("dryB_missing_clears_streak_and_quota",L.consecutive==0 and L.quota_up+L.quota_down==0 and L.clears==1)
L.apply(Day("2027-02-22")); ok("dryB_restart_from1",L.consecutive==1)
# coverage / mismatch / unexplained / only_baostock each clear
for name,kw in [("coverage",dict(covered=3100)),("mismatch",dict(mismatch=1)),("unexplained",dict(unexplained=1)),("only_baostock",dict(only_baostock=4))]:
    L=synth(3); L.apply(Day("2027-02-19",**kw)); ok(f"dry_clear_{name}",L.consecutive==0 and L.clears==1)
# pending + non-trading + unverified preserve streak, no increment (quota on pending day not counted)
L=synth(3,{0:1})
L.apply(Day("2027-02-19",compare="pending",up=5,down=5))
ok("dry_pending_no_increment_quota_not_counted",L.consecutive==3 and L.quota_up==1 and L.quota_down==0)
L.apply(Day("2027-02-20",calendar="verified_non_trading")); ok("dry_non_trading_no_break",L.consecutive==3)
L.apply(Day("2027-02-21",calendar="unverified")); ok("dry_calendar_unverified_no_count_no_clear",L.consecutive==3 and L.clears==0)
# post-unlock mismatch revokes
L=synth(20,{2:1,11:1},{6:1}); assert L.unlocked==1
L.apply(Day("2027-03-08",mismatch=1)); ok("dry_post_unlock_mismatch_revokes",L.unlocked==0 and L.consecutive==0)
# duplicate / out-of-order rejected
for name,bad in [("duplicate_date","2026-12-15"),("out_of_order","2026-12-14")]:
    try: led.apply(Day(bad)); raise SystemExit(f"should reject {name}")
    except AssertionError as e: ok(f"dry_reject_{name}",name.split('_')[0] in str(e) or "out_of_order" in str(e))
p(f"DRYRUN asserts_passed={asserts} synthetic_rows_merged_into_real=0")
p(f"SUMMARY real_rows=1 consecutive=0/20 quota=0/3 quota_up=0/1 quota_down=0/1 pending=1 unlocked=0 signal_enabled=0 formal_pass=0")
Path(__file__).with_name("output.txt").write_text("\n".join(OUT)+"\n",encoding="utf-8")
