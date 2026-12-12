#!/usr/bin/env python3
"""891: K1/K2 pre-ratification disposal checklist. Proposal only; no rule change.
Sources (PAT pulled 2026-12-12): 887/883/877/866 report.md, 866 run.py/output.txt,
877 authoritative_params_draft.json. Excerpts below are verbatim key strings."""
# K1 three hashes (887 K1)
H_877_DRAFT_RAW = "babc38470058b0ab3805de1ef889bf7a4d555f0c1363b7eab202fa619a126982"  # 877/883
H_877_DRAFT_CANON = "38520bdcd85d8d09622a80aff01fec73f4efbd966ede9e3f90bd11bd5eb97e91"  # 877
H_866_RULE99 = "4eb78da8d510b60d7a66b8b90bdf93fa79fdf63ad8b22067bc0a562bc2858a01"  # 866 G4
H_62_PARAM = "未核实"  # 866 G4: 须2026-12-14首记前由62冻结件填入,不得事后补
RULE99_PLACEHOLDER = "未核实(须2026-12-14首记前由62冻结件填入,不得事后补)"  # 866 run.py RULE99.rule62_param_hash
# K2 definition (866 G2) and eps filter (877 D2 / 883 C2)
G2_DEF = "门前正式候选数 formal_candidates_n==0"
EPS_DEF = "latest epsTTM with pubDate<=signal day; epsTTM<0 excluded, no record kept"
FIRST_BATCH = (3, 2, -0.0393, "2026-10-31")  # 877/883: candidates 3->2, excluded epsTTM, pubDate

def exhaustion(pre_eps_n, post_eps_n, mode):
    """Illustrative only: which count feeds formal_candidates_n."""
    n = {"A_post_eps": post_eps_n, "B_pre_eps": pre_eps_n}[mode]
    return n == 0

def main():
    print("item=891_K1K2_disposal_checklist date=2026-12-12 proposal_only=1 rule_change=none ratification=none formal_paper_rows=0")
    print("src=887(sha34603c54) 883(sha129932b6) 877(shabd9ce044) 866(sha7bcb4948) PAT_pulled=2026-12-12")
    print(f"K1 H1_877_draft_raw={H_877_DRAFT_RAW} canon={H_877_DRAFT_CANON} status=DRAFT_NOT_RATIFIED")
    print(f"K1 H2_866_RULE99_descriptor={H_866_RULE99} contains_placeholder={RULE99_PLACEHOLDER!r}")
    print(f"K1 H3_62_param_hash={H_62_PARAM} (866 G4: fill before 2026-12-14, no retroactive fill)")
    print("K1_expiry_chain: ratify C1-C5 -> status/version/freeze-date change -> H1 expires, recompute; "
          "filling H3 into RULE99 text -> H2 expires, recompute; any later param/filter/counting change = new version (866 G4)")
    print("K1_options=A_single_authoritative_recompute_all B_dual_hash_roles C_descriptor_archive_only (see report)")
    print(f"K2 G2_def={G2_DEF!r} eps={EPS_DEF!r} order_defined_in_883_or_866=0 (887 K2)")
    pre, post, eps, pub = FIRST_BATCH
    print(f"K2_first_batch pre={pre} post={post} excluded_epsTTM={eps} pubDate={pub} "
          f"exhaustion_A={exhaustion(pre,post,'A_post_eps')} exhaustion_B={exhaustion(pre,post,'B_pre_eps')} flip=0")
    # flip case is arithmetic illustration, not observed data
    print(f"K2_flip_illustration pre=1 post=0 exhaustion_A={exhaustion(1,0,'A_post_eps')} "
          f"exhaustion_B={exhaustion(1,0,'B_pre_eps')} flip=1 frequency=未核实(no eps-inclusive backtest in sources)")
    print("K2_options=A_count_post_eps B_count_pre_eps_plus_post_memo C_dual_count_preregister_primary (see report)")
    print("K2_moot_if=C2_option_B_no_eps_filter; interacts_with=C3_stale_missing_disposal(887 K3)")
    print("deadline=before_first_record_2026-12-14; after_first_record_change=aborted+clock_restart+never_pool (866 G4/883)")
    print("verdict=PROPOSAL_ONLY_K1须定版时一次重算全链并声明逐行前缀用哪个哈希,K2须在首记前写死计数顺序;本项未改规则无过线候选")
if __name__ == "__main__":
    main()
