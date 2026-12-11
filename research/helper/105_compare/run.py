"""105: 103/104 vs cold (10,25-28,62) same-caliber side-by-side.
No new backtest. Numbers copied from cited reports/outputs; this script only
recomputes ratios/differences for alignment. Sources in SOURCES dict.
"""
import json, math
# --- copied numbers (0.5% cost unless noted) ---
cold = dict(name="cold D+gate lag1 (62; 10 D lag1=2.381)", trades=675, weeks=303,
  cost={0.25:3.119,0.5:2.535,1.0:1.676}, p10=2.185,p90=2.947,dd=-0.216,
  seg=(1.175,2.247), yearly=[-0.009,0.092,0.078,0.220,0.618,0.095],
  weekly_t_vs_ew=1.11, ew=1.346, random=0.885, weekly_t_vs_random=2.69,
  rolling_fixed_24_26=2.008, breakeven=0.0165)
a103 = dict(name="103 announce first-buyable-open hold5 merged", trades=5227, weeks=303,
  cost_basket={0.25:0.0185,0.5:0.0103,1.0:0.0032},
  cost_event_mean={0.25:-0.0091,0.5:-0.0116,1.0:-0.0166},
  p10=0.0041,p90=0.0743,dd=-0.9921, seg_event_mean=(-0.0071,-0.0178),
  yearly_event_mean=[-0.0081,-0.0051,-0.0085,-0.0230,0.0010,-0.0321],
  weekly_t=-5.42, ew=1.3427, random_basket=0.3113, weekly_t_vs_random=-5.514,
  rolling_nextyr=[-0.0049,0.0256,-0.0231], breakeven=-0.0066, basket_trades=230)
a104 = dict(name="104/09 pool-split S9A t+2 open hold5", trades=647, weeks=198,
  cost_basket={0.25:0.0049,0.5:0.0037,1.0:0.0022},
  event_anchor_mean=-0.0130, event_entry_mean=-0.0283,
  p10=0.0016,p90=0.0141,dd=-0.9968, seg_basket=(0.0396,0.0954),
  yearly_basket=[0.8558,0.1497,0.3645,0.2430,0.7897,0.5021],
  weekly_t_entry=-2.944, weekly_t_anchor=-1.299, ew=1.3244,
  random_basket=0.1394, weekly_t_vs_random=1.701,
  rolling3y=[0.0452,0.0127,0.0598,0.0836], basket_trades=112)
out={}
out['terminal_ratio_cold_over_103_basket']=cold['cost'][0.5]/a103['cost_basket'][0.5]
out['terminal_ratio_cold_over_104_basket']=cold['cost'][0.5]/a104['cost_basket'][0.5]
out['basket_over_random']={'cold':cold['cost'][0.5]/cold['random'],
  '103':a103['cost_basket'][0.5]/a103['random_basket'],
  '104':a104['cost_basket'][0.5]/a104['random_basket']}
out['ew_benchmark_spread_pct']=(max(cold['ew'],a103['ew'],a104['ew'])/min(cold['ew'],a103['ew'],a104['ew'])-1)*100
out['cold_seg_product']=cold['seg'][0]*cold['seg'][1]
out['cold_seg_product_vs_terminal_pct']=(out['cold_seg_product']/cold['cost'][0.5]-1)*100
out['104_seg_product']=a104['seg_basket'][0]*a104['seg_basket'][1]
out['104_seg_product_vs_terminal_ratio']=out['104_seg_product']/a104['cost_basket'][0.5]
# per-basket-trade geometric mean (single-ticket baskets only; cold is 8-slot, not comparable this way)
out['geom_per_basket_trade']={'103':a103['cost_basket'][0.5]**(1/a103['basket_trades'])-1,
  '104':a104['cost_basket'][0.5]**(1/a104['basket_trades'])-1,
  '103_random':a103['random_basket']**(1/a103['basket_trades'])-1,
  '104_random':a104['random_basket']**(1/a104['basket_trades'])-1}
out['104_breakeven_derived_anchor']=a104['event_anchor_mean']+0.005  # gross anchor mean, derived
out['cold_25_28']={'25_A015':2.102,'25_turnover_max':1.065,'25_cross_max':1.322,
  '26_rep_off250_35':1.874,'26_peak_not_adopted':2.611,'27_trail10':2.762,'27_trail_vs_fixed_t':0.65,
  '28_K1':1.837,'28_K1_dd':-0.436,'28_K8':2.535}
for k,v in out.items(): print(k, json.dumps(v,ensure_ascii=False))
print("SOURCES cold=62_cold_final/report.md P2 + 25/26-deep/27-deep/28-deep report.md P2")
print("SOURCES 103=103_announce_buy/report.md P2; 104=09_pool_split_tradable/report.md P2 (=104)")
print("NOTE basket structures differ: 103/104 single-ticket non-overlapping basket (230/112 trades) vs cold 8-slot (675 trades); terminal ratio is magnitude illustration, per-trade/weekly-t/vs-random are the comparable layers")
json.dump({'cold':cold,'103':a103,'104':a104,'derived':out},open('results.json','w'),ensure_ascii=False,indent=1,default=str)
