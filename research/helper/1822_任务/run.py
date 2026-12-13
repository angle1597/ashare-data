# 1822 self-consistent bucket [1500,3500) wan A/B intersection sensitivity to p*
# Verified inputs only, transcribed from 1812/1817 reports (gh_pat get-file 2026-12-13):
#  bucket [1500,3500) n=12342 p*=0.648% A=7.6/16.7 B=[9.7,22.7) wan (1812/1817)
#  1774 62-single 1% cap p10/med=11.7/25.8 wan; binding med amt 2579 wan (1812/1817)
#  other-bucket p* 0.883/0.399/0.233/0.115% and 1774 1%档 used ONLY as sensitivity scenarios;
#  applying them to this bucket is hypothetical, applicability unverified. No new data/backtest.
LO,HI=1500.0,3500.0          # bucket bounds, wan
CAP10,CAPMED=11.7,25.8       # 1774 1% cap, wan
BIND_MED=2579.0              # 1812 binding median amt, wan
scenarios=[(0.115,'[30000,inf)桶p*情景'),(0.233,'[10000,30000)桶p*情景'),
 (0.399,'[3500,10000)桶p*情景'),(0.648,'本桶p*(1812)'),(0.883,'[0,1500)桶p*情景'),
 (1.000,'1774的1%档参照(非p*)')]
print("1822 bucket [1500,3500) wan: A_med=25.8*p*/1%, A_p10=11.7*p*/1%, B=[1500,3500)*p*")
print("coverage 73/3446=%.2f%% insufficient unverified (1812/1817)"%(73/3446*100))
print("p*_pct scenario A_p10 A_med B_lo B_hi Amt*_p10 Amt*_med med_pos_in_bucket Amed_in_B Ap10_vs_Blo Blo/Amed Bhi/Amed")
for p,label in scenarios:
    a10,a_med=CAP10*p,CAPMED*p            # p in pct points: cap*(p/1)
    blo,bhi=LO*p/100,HI*p/100
    amt10,amtmed=a10/(p/100),a_med/(p/100)  # intersection amount where B(amt)=A
    pos=(amtmed-LO)/(HI-LO)
    print(f"{p:.3f} {label} {a10:.2f} {a_med:.2f} {blo:.2f} {bhi:.2f} {amt10:.0f} {amtmed:.0f} {pos:.3f} "
          f"{'yes' if blo<=a_med<bhi else 'no'} {a10-blo:+.2f} {blo/a_med:.3f} {bhi/a_med:.3f}")
print(f"\nintersection amt invariant: med {CAPMED*100:.0f} wan (1812 binding med {BIND_MED:.0f}, diff {CAPMED*100-BIND_MED:.0f} wan rounding), "
      f"pos {(CAPMED*100-LO)/(HI-LO):.3f} of bucket width; p10 {CAP10*100:.0f} wan, {LO-CAP10*100:.0f} wan below LO ({(LO-CAP10*100)/LO*100:.1f}% below)")
print(f"ratios invariant in p*: B_lo/A_med={LO/(CAPMED*100):.3f} B_hi/A_med={HI/(CAPMED*100):.3f} "
      f"B_lo/A_p10={LO/(CAP10*100):.3f} B_hi/A_p10={HI/(CAP10*100):.3f}")
print(f"slope per +0.1pp p*: dA_med={CAPMED*0.1:.2f} dA_p10={CAP10*0.1:.2f} dB_lo={LO*0.001:.2f} dB_hi={HI*0.001:.2f} wan; elasticity=1.0 all")
p=0.648
print(f"check p*=0.648: A {CAP10*p:.2f}/{CAPMED*p:.2f} vs transcribed 7.6/16.7; B {LO*p/100:.2f}/{HI*p/100:.2f} vs 9.7/22.7 (0.1 wan rounding)")
print("conclusion: p* scales A and B proportionally, intersection amount/ratios invariant; A_med always inside B, A_p10 always below B_lo; observation only, no pass claim")
