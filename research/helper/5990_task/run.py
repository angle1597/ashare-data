import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
L=lambda a,b:(b-a)/math.log(b/a)
vals=[]
for name,a,b in [("lo-mid",lo,mid),("mid-hi",mid,hi)]:
    u=0.5*math.log(b/a); v=L(a,b)/((a+b)/2); vals.append(v)
    assert abs(v-math.tanh(u)/u)<1e-12
    print(f"{name} relspan={(b/a-1)*100:.4f}% u={u:.6f} L_over_A={v:.6f} discount={1-v:.6f} approx_err={v-(1-u*u/3):.6f}")
print(f"diff={vals[1]-vals[0]:.6f}")
print("formal_pass=0")
