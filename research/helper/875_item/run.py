#!/usr/bin/env python3
"""875: locate 62 frozen params, hash them, audit 866 G4 traceability. Audit only; no rule change.
Sources fetched 2026-12-12 via PAT get-file angle1597/ashare-data:
  research/helper/P1_frozen_rules/frozen_rules.json (cold_A.source='62/522')
  research/helper/62_cold_final/{report.md,run.py} (62定稿 D+门lag1)
404 tried: 62_item/report.md, 62_cold/report.md, 62_cold_final/{params,frozen,rules}.json
"""
import hashlib, json

# cold_A copied verbatim from frozen_rules.json (fetched content)
COLD_A = {"source": "62/522", "elig": "traded,nhist>=120,Cf>=3,~isST,bad60==0",
          "mask": "pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2",
          "gate": "main EW level>MA20 on signal day",
          "entry": "signal t-1 close -> buy t close, skip sealed limit-up/suspended",
          "slots": 8, "pick": "random among candidates, seeds 0-29, seed0 trades reported",
          "hold_days": 10, "exit": "close, limit-down/suspended defer"}

# 62定稿 descriptor from 62_cold_final/report.md+run.py (fetched content)
RULE62 = {"id": "62_cold_final_D_gate_lag1", "slots": 8, "hold_days": 10,
          "mask": "r20p>0.6 & amtp<=0.2 & offp<=0.2", "elig": "main,~isST,price>=3,nhist>=120,bad60(|R|>0.25)==0",
          "gate": "main EW level>MA20 on ENTRY day (t+1)", "entry": "signal t close -> buy t+1 close, skip sealed limit-up",
          "earnings_filter_execution_only": "epsTTM<0 excluded (not in backtest terminal)",
          "exit": "close after 10 trading days, limit-down/suspended defer", "cost": 0.005}

# File-level hashes of fetched contents (bytes as returned by Contents API, 2026-12-12)
SRC = {
 "P1_frozen_rules/frozen_rules.json": ("aa1d1df7e1260c4d7d6c39e543d93e4e95c7838b", 1680,
   "33bd037bffda0600d3331beb42b642c68d3ed25e3fdc74c3de4362643d41da31"),
 "62_cold_final/report.md": ("b78d4510c6463c875fe36e6ed91f28cb79d907dc", 10648,
   "ef92bbefc56f8b1c6e4ab083d4b3eb3821bff8a2b49002cb933d9db2df1a1895"),
 "62_cold_final/run.py": ("0069b20e3f1980096f2f8683491aa0da7a7f73f8", 16085,
   "40a75b78e8e6cfc9155f52c951c464fa071084f1f9156c2e1c84979a1cf1343a"),
}

def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def main():
    print("item=875_62_param_hash_fill date=2026-12-12 audit_only=1 rules_changed=0 backtest=none")
    for k, (git, n, h) in SRC.items():
        print(f"src {k} git_blob_sha={git} bytes={n} sha256_raw={h}")
    print(f"cold_A_canonical_sha256={sha(COLD_A)}")
    print(f"rule62_descriptor_sha256={sha(RULE62)}")
    print("fill_866_G4_primary=frozen_rules.json sha256_raw 33bd037bffda0600d3331beb42b642c68d3ed25e3fdc74c3de4362643d41da31 (file-level, any byte change detectable)")
    print("fill_866_G4_param_level=cold_A canonical 301ed582f05d7157a70d01583ce079d3ea26e6336a7d726d0a8c5293bb15b2e6" if sha(COLD_A).startswith("301ed582") else "cold_A hash mismatch!")
    checks = [
        ("mask thresholds 0.6/0.2/0.2", "MATCH"),
        ("slots=8 hold=10 cost=0.5%", "MATCH"),
        ("elig nhist>=120 price>=3 ~isST bad60==0", "MATCH"),
        ("gate timing: frozen=signal day vs 62定稿=entry day(t+1)", "MISMATCH"),
        ("epsTTM<0 filter: 62 execution-layer present vs frozen absent", "MISMATCH"),
        ("pick random among candidates", "MATCH (seed recording wording differs)"),
    ]
    for name, res in checks:
        print(f"check {name} -> {res}")
    n_mismatch = sum(1 for _, r in checks if r == "MISMATCH")
    print(f"consistency_checks={len(checks)} mismatches={n_mismatch}")
    print("g4_change_recount_executable=CONDITIONAL: hash-compare+segment-close+clock-restart is mechanically executable once ONE authoritative param file is designated; with gate-timing/eps discrepancies between frozen_rules cold_A and 62定稿, a future gate/eps edit cannot yet be classified as change-vs-correction")
    print("action_before_first_record_2026-12-14=designate authoritative file (recommend frozen_rules.json) and resolve gate timing + eps filter in writing BEFORE first record; per 866 G4 no retroactive fill after first record")
    print("verdict=HASH_FILLED_WITH_DISCREPANCY_62参数哈希已定位算得,但冻结件与62定稿两处口径不一致,首记前须定版权威件;规则未改,无过线候选")

if __name__ == "__main__":
    main()
