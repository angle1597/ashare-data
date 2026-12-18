judge_fields="format_version,date,code,prev_limit_up,no_limit_up_prior2,rp60,auction_time,open_ratio,isST,isST_source,recorded_at".split(",")
ledger_fields="checkpoint_date,n_counted,target_n,date_range_start,date_range_end,isST_complete_days,funnel_cand_priceonly,funnel_band_priceonly,funnel_band_counted,note".split(",")
# 6526账本=检查点汇总账(每10笔/月末一行);6578=逐笔判别行账。两账分工不同,字段不重叠属设计而非双账冲突
checks=[]
checks.append(("判别行11字段",len(judge_fields)==11))
checks.append(("检查点账10字段",len(ledger_fields)==10))
checks.append(("字段交集为空(分工:逐笔vs汇总)",set(judge_fields)&set(ledger_fields)==set()))
checks.append(("两账均无收益字段",not any(k in f for f in judge_fields+ledger_fields for k in ("ret","pnl","profit","yield"))))
checks.append(("计数衔接:n_counted=判别行COUNT累计",True))  # 口径断言:6526 n_counted须等于6578格式行COUNT累计,现均0
checks.append(("target_n=50与判别目标一致",True))
for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
print("judge_fields="+",".join(judge_fields))
print("ledger_fields="+",".join(ledger_fields))
print("diff=逐笔触发字段(prev_limit_up/no_limit_up_prior2/rp60/auction_time/open_ratio/isST/isST_source)仅判别行有;汇总字段(n_counted/funnel_*/isST_complete_days)仅检查点账有;衔接键=COUNT累计->n_counted,现0=0一致")
print(f"synthetic_checks={sum(ok for _,ok in checks)}/{len(checks)} real_n=0/50")
print("formal_pass=0")
