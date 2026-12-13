# 1817 capacity dual-caliber unified table
# Sources hardcoded transcribed: 1812 report (p*, A anchored, B bucket) and 1774 report (1%/3%/5% caps)
# No new backtest, no minute data.
buckets=[
 ("[0,1500)",4052,0.883,10.3,22.8,0.0,13.2),
 ("[1500,3500)",12342,0.648,7.6,16.7,9.7,22.7),
 ("[3500,10000)",27961,0.399,4.7,10.3,14.0,39.9),
 ("[10000,30000)",25750,0.233,2.7,6.0,23.3,70.0),
 ("[30000,inf)",23392,0.115,1.3,3.0,34.5,None),
]
cap62={1:(11.7,25.8),3:(35.1,77.4),5:(58.4,128.9)} # 1774
capw4={1:(75.2,257.8),3:(225.5,773.3),5:(375.9,1288.9)}
print("1817 unified: A=1812 anchored (1774 binding amt fixed x p*/1%), B=1812 bucket-amt absolute (p* x bucket bounds), orig=1774")
print("coverage 73/3446=%.2f%% insufficient unverified"%(73/3446*100))
print(f"\n[62 single tail30 cross0.195%] 1774 orig 1% p10/med={cap62[1][0]}/{cap62[1][1]} 3%={cap62[3][0]}/{cap62[3][1]} 5%={cap62[5][0]}/{cap62[5][1]} wan")
print("bucket_wan n p*% A_p10 A_med A/1774_1%_med diff_med_vs1774_1% B_lo B_hi B_lo/A_med B_hi/A_med")
for name,n,pstar,a10,amed,blo,bhi in buckets:
    print(f"{name} {n} {pstar:.3f} {a10:.1f} {amed:.1f} {amed/cap62[1][1]:.3f} {amed-cap62[1][1]:+.1f} {blo:.1f} {('%.1f'%bhi) if bhi else 'N/A'} {blo/amed:.2f} {('%.2f'%(bhi/amed)) if bhi else 'N/A'}")
print(f"A_med range {buckets[-1][4]:.1f}-{buckets[0][4]:.1f} wan falling x{buckets[0][4]/buckets[-1][4]:.1f}; B_lo range {buckets[0][5]:.1f}-{buckets[-1][5]:.1f} wan rising")
print("self-consistent bucket [1500,3500): 62 binding med 2579 wan (1774) inside; A_med 16.7 vs B [9.7,22.7) overlap")
print("\n[W4 limit-up next day, open5, cross 0.228%] p*=0.454% A=34.1/117.0 B=N/A (1812: no amt dist)")
for k in (1,3,5): print(f"1774 orig {k}% p10/med={capw4[k][0]:.1f}/{capw4[k][1]:.1f}")
print(f"A/1774_1% med={117.0/capw4[1][1]:.3f} diff={117.0-capw4[1][1]:+.1f} wan; p10 ratio={34.1/capw4[1][0]:.3f}")
print("\nchecks: A approx 1774_1%*p*/1% (rounding in source 0.1 wan):")
for name,n,pstar,a10,amed,blo,bhi in buckets:
    print(name, f"calc {cap62[1][0]*pstar/100*100:.2f}/{cap62[1][1]*pstar:.2f} vs A {a10}/{amed}")
print(f"W4 calc {capw4[1][0]*0.454:.2f}/{capw4[1][1]*0.454:.2f} vs A 34.1/117.0")
print("conclusion: p* all <1% so A all below 1774 1% cap; B rises with bucket amt - do not mix calibers; observation only, no pass claim")
