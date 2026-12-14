#!/usr/bin/env python3
"""2591 H00852 total-return minus price gap vs dividend-yield proxy (2564 caliber).
Diagnostic only, formal_pass=0. No network. Embedded values are copied from
2575 results (local ~/workspace/helper2585/prior/2575_results.json, asserted if present)
and 2564 results.json pulled from repo raw 2026-12-14:
https://raw.githubusercontent.com/angle1597/ashare-data/main/research/helper/2564_topic/results.json
Proxy = main-board equal-weight gross dividend uplift (2564 ex-div RAW reference-drop y),
NOT CSI1000 constituents/weights (unverified). Tax scenarios are hypothetical arithmetic only.
"""
import json, math, os, statistics

PRICE = {2021:1.2051991508274316,2022:0.7841908937470663,2023:0.9372168326005075,
         2024:1.0119716539498984,2025:1.2748635384005962,2026:0.8248556998557}
TR = {2021:1.2161072133182593,2022:0.7922876149093656,2023:0.947158329450877,
      2024:1.0279191362223086,2025:1.2901585932492268,2026:0.832315251311334}
# 2564 eqw yearly_base / yearly_adj (gross, tax-pre), odd/even halves
EW = {
 "odd":  {"base":{2021:1.2479408581183131,2022:0.9475005101092784,2023:1.0290188219152687,2024:1.0207596911248447,2025:1.3046858827859762,2026:0.8373922847559224},
          "adj": {2021:1.2616600247559027,2022:0.9586887834828498,2023:1.04028879172666,2024:1.036902297922481,2025:1.323015770772753,2026:0.8478496424752907},
          "uplift":1.0785502967077762,"ann":0.013405403336479216},
 "even": {"base":{2021:1.2596654015293338,2022:0.9410798426628445,2023:1.0263838956833191,2024:1.012306578158694,2025:1.3070000503993862,2026:0.8504636295412151},
          "adj": {2021:1.2742739666614487,2022:0.9531533318642343,2023:1.0388991537054462,2024:1.028273971614601,2025:1.3245145756676313,2026:0.8609557021525375},
          "uplift":1.0807131962372147,"ann":0.013762990218234572},
}
EVENTS = {2021:(2113,2057,0.01637536845441919),2022:(2098,2037,0.01830089665570266),
          2023:(2120,2027,0.01723613732665561),2024:(2720,2253,0.018331585322104018),
          2025:(2889,2186,0.014972788455354753),2026:(2785,2094,0.014195569570522603)}

lines=[]
def out(s=""): lines.append(s); print(s)

# assert against local 2575 landing if present
p=os.path.expanduser("~/workspace/helper2585/prior/2575_results.json")
if os.path.exists(p):
    d=json.load(open(p))
    for y in PRICE:
        assert abs(d["price_yearly"][str(y)]-PRICE[y])<1e-12
        assert abs(d["total_return_H00852"]["yearly"][str(y)]-TR[y])<1e-12
    out("ASSERT local 2575_results.json yearly price/TR match embedded values OK")
else:
    out("NOTE local 2575_results.json not found; embedded 2575 values used, unverified locally")

rows={}
for y in sorted(PRICE):
    diff=TR[y]-PRICE[y]; implied=TR[y]/PRICE[y]-1
    ew={h: EW[h]["adj"][y]/EW[h]["base"][y]-1 for h in EW}
    proxy=statistics.mean(ew.values())
    rows[y]={"price":PRICE[y],"tr":TR[y],"diff_pp":diff,"implied":implied,
             "ew_odd":ew["odd"],"ew_even":ew["even"],"ew_proxy_mean":proxy,
             "ratio_implied_over_proxy":implied/proxy,
             "proxy_x0.9":proxy*0.9,"proxy_x0.8":proxy*0.8,
             "events":EVENTS[y][0],"payer_stocks":EVENTS[y][1],"mean_y":EVENTS[y][2]}
    out(f"YEAR {y} price={PRICE[y]:.4f} tr={TR[y]:.4f} diff_pp={diff:+.4f} implied_tr_over_price-1={implied:.4f} "
        f"ew_gross_uplift odd={ew['odd']:.4f} even={ew['even']:.4f} mean={proxy:.4f} ratio={implied/proxy:.4f} "
        f"proxy_tax10hyp={proxy*0.9:.4f} proxy_tax20hyp={proxy*0.8:.4f} events={EVENTS[y][0]} payers={EVENTS[y][1]} mean_y={EVENTS[y][2]:.4f}")

imps=[rows[y]["implied"] for y in rows]; prox=[rows[y]["ew_proxy_mean"] for y in rows]
def corr(a,b):
    ma,mb=statistics.mean(a),statistics.mean(b)
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
cum_ratio=1.0686524800528112
out(f"RANGE diff_pp {min(r['diff_pp'] for r in rows.values()):.4f}..{max(r['diff_pp'] for r in rows.values()):.4f} "
    f"implied {min(imps):.4f}..{max(imps):.4f} ew_proxy {min(prox):.4f}..{max(prox):.4f} "
    f"ratio {min(r['ratio_implied_over_proxy'] for r in rows.values()):.4f}..{max(r['ratio_implied_over_proxy'] for r in rows.values()):.4f}")
out(f"MEAN implied={statistics.mean(imps):.4f} ew_proxy={statistics.mean(prox):.4f} ratio_of_means={statistics.mean(imps)/statistics.mean(prox):.4f} corr_yearly={corr(imps,prox):.4f} n_years=6 (2026 to 2026-11-30)")
out(f"CUM 2020-12-31..2026-11-30 tr_over_price={cum_ratio:.4f} implied_cum={cum_ratio-1:.4f} "
    f"ew_gross_uplift odd={EW['odd']['uplift']:.4f} even={EW['even']['uplift']:.4f} ann odd={EW['odd']['ann']:.4f} even={EW['even']['ann']:.4f} "
    f"cum_ratio_over_ew_uplift_excess odd={(cum_ratio-1)/(EW['odd']['uplift']-1):.4f} even={(cum_ratio-1)/(EW['even']['uplift']-1):.4f}")
out("SCENARIO hypothetical only: if proxy universe/weights were identical to H00852 (they are NOT, unverified), "
    "ratio_of_means would arithmetically correspond to ~1-ratio withholding; this is NOT a tax-rate inference")
out("VERDICT implied gap same order as 2564 main-board EW gross dividend proxy and yearly co-moving, "
    "but ratio 0.73..1.00 is equally consistent with gross-with-lower-constituent-yield and net-of-hypothetical-10/20%-withholding; "
    "pre/post-tax basis remains unverified (2585), formal_pass=0")
out("DONE")

here=os.path.dirname(os.path.abspath(__file__))
open(os.path.join(here,"output.txt"),"w").write("\n".join(lines)+"\n")
res={"task":"2591 H00852 total-return minus price gap vs dividend-yield proxy (2564 caliber), diagnostic, formal_pass=0",
 "formal_pass":0,
 "sources":{"2575":"local ~/workspace/helper2585/prior/2575_results.json (asserted) / repo research/helper/2575_topic/",
            "2564":"https://raw.githubusercontent.com/angle1597/ashare-data/main/research/helper/2564_topic/results.json (pulled 2026-12-14)",
            "2585":"repo research/helper/2585_topic/ tax basis unverified"},
 "proxy_definition":"2564 main-board (3446) equal-weight gross dividend uplift from ex-div RAW reference-price drop y; NOT CSI1000 constituents/weights (unverified); 2564 biases: y<=0.05% small dividends missed (biased low), negative-y anomalies excluded, magnitude unverified",
 "yearly":{str(y):rows[y] for y in rows},
 "summary":{"diff_pp_range":[min(r['diff_pp'] for r in rows.values()),max(r['diff_pp'] for r in rows.values())],
   "implied_range":[min(imps),max(imps)],"ew_proxy_range":[min(prox),max(prox)],
   "ratio_range":[min(r['ratio_implied_over_proxy'] for r in rows.values()),max(r['ratio_implied_over_proxy'] for r in rows.values())],
   "mean_implied":statistics.mean(imps),"mean_ew_proxy":statistics.mean(prox),
   "ratio_of_means":statistics.mean(imps)/statistics.mean(prox),"corr_yearly":corr(imps,prox),
   "cum_tr_over_price":cum_ratio,"ew_uplift_odd":EW['odd']['uplift'],"ew_uplift_even":EW['even']['uplift']},
 "tax_basis":"未核实 (2585: official methodology text not obtained); 10%/20% are hypothetical scenarios only, not asserted rates",
 "verdict":"gap magnitude consistent with dividend-yield proxy order; cannot distinguish gross vs net-of-tax from this proxy; formal_pass=0"}
json.dump(res,open(os.path.join(here,"results.json"),"w"),ensure_ascii=False,indent=2)
