rate=87/225
print(f"rate_per_day={rate:.4f} (6512: 87 trades / 225 entry days, isST-complete 2026)")
for n in (10,20,30,40,50):
    print(f"checkpoint_n={n} expected_trading_days={n/rate:.1f}")
print("monthly_expected_trades_21d=%.2f"%(21*rate))
print("rule=count-only checkpoint at every 10 counted trades OR calendar month-end, whichever first")
print("checkpoint_fields=n_counted,date_range,isST_complete_days,funnel_counts_only")
print("sealed_until_50=per-trade returns,mean,win_rate,weekly_t,any parameter change")
print("at_50=single judgement per 92: net_mean<0.005 retire, >=0.01 and weekly_t>2 keep observing, else inconclusive_no_retune")
print("formal_pass=0")
