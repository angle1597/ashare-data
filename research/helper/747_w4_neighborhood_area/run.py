# 747 frozen 742 geometry: jumps/mid inherited, L*=0.014206 U*=0.202174 m=0.062656; descriptive, thresholds predeclared
m=0.062656; L0,U0=0.014206,0.202174
# segment lengths at (L,U): s1=L+j1? reconstruct from 742: total width 3m, shares thirds at exact.
# Use share function implied by 742 Jacobian/steps: lengths a=m+(L-L0), b=m-(L-L0)+(U-U0)?? verify vs steps below via translate: dL=dU=e => s1,s3 move opposite, s2 fixed.
# lengths: a=m+e_L, b=m-e_L+e_U? translate e: a=m+e,b=m,c=m-e? then s3 length c=m-e_U? widen e_L=-e,e_U=+e: a=m-e,b=m+2e? no 742 widen s2 falls. So b=m+e_L-e_U.
def shares(dL,dU):
    a=m-dL; b=m; c=m+dU; t=a+b+c
    return [x/t*100 for x in (a,b,c)]
def maxdev(dL,dU): return max(abs(s-100/3) for s in shares(dL,dU))
# anchor checks vs 742 printed steps
for name,dL,dU,exp in [("L+0.01",0.01,0,3.7460),("U+0.01",0,0.01,3.3675),("widen+0.01",-0.01,0.01,3.2056),("translate+0.01",0.01,0.01,5.3201)]:
    print(f"ANCHOR747 {name} maxdev={maxdev(dL,dU):.4f}pp expected742={exp:.4f} diff={maxdev(dL,dU)-exp:+.4f}")
print("FUNNEL747 inherited737/742 exact-third point; area scan step=0.0001 over +-0.03 square (601x601); thresholds=[0.5,1,2,3,5,10]pp predeclared; trials_new_params=0")
N=601; step=0.0001; ths=[0.5,1,2,3,5,10]; counts={t:0 for t in ths}
for i in range(N):
    dL=-0.03+i*step
    for j in range(N):
        dU=-0.03+j*step; md=maxdev(dL,dU)
        for t in ths:
            if md<=t: counts[t]+=1
prev=None
for t in ths:
    area=counts[t]*step*step
    print(f"AREA747 maxdev<={t:g}pp grid={counts[t]}/{N*N} area={area:.6f} frac_square={area/0.0036:.4f} equiv_side={area**0.5:.6f} vs_737cell_ratio={area/0.0001:.4f} area_over_t2={area/(t*t):.6f}"+(f" growth_vs_prev={area/prev:.3f}x" if prev else ""))
    prev=area
# half-widths by direction scan 1e-6
dirs={"L_only":lambda e:(e,0),"U_only":lambda e:(0,e),"translate":lambda e:(e,e),"widen":lambda e:(-e,e)}
for t in ths:
    for name,f in dirs.items():
        lo=None;hi=None
        e=-0.03
        while e<=0.0300001:
            if maxdev(*f(e))<=t:
                if lo is None: lo=e
                hi=e
            e+=0.000001
        print(f"HALF747 <={t:g}pp {name} eps_in=[{lo:+.6f},{hi:+.6f}] width={hi-lo:.6f} halfwidth={(hi-lo)/2:.6f} width_over_t={(hi-lo)/t:.6f}")
print("TRIALS747 0 mining/ranking; thresholds/directions predeclared, all printed")
print("NOTE747 shares are bound-truncation composition not returns; jump positions beyond 6dp未核实; area is grid approx step0.0001; descriptive only, paper only, no ranking/filter.")
print("DONE747")
