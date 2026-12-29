"""Audit of Astra's world supplement, part 1: counts, reference formula, expected numbers and the worked example, recomputed from the definitions."""
from fractions import Fraction as F
import itertools, statistics as st
ok=lambda n,a,b: print(("ok   " if a==b or (isinstance(b,float) and abs(float(a)-b)<6e-4) else "WRONG"),n,a if not isinstance(a,F) else float(a),b)
E=20; P=E*(E-1); ok("ordered pairs",P,380); ok("atoms",2*E+5*P,1940); ok("relation atoms",5*P,1900); ok("bits",3*P,1140); ok("ground rules",8*P,3040); ok("free pairs",P-168,212); ok("unused",P-168-192,20)
slots=(0,1,2,3,5,6,7,8); n=[91+40+s for s in slots]; ok("counts",n,[131,132,133,134,136,137,138,139]); ok("reports",sum(n),1080); ok("variance",F(sum((x-F(sum(n),8))**2 for x in n),8),F(15,2)); ok("reported atoms",224+504+192,920)
old=[14*2+63+(72+40)//8+d for d in (-14,-10,-6,-2,2,6,10,14)]; ok("old counts",old,[91,95,99,103,107,111,115,119])
print("smallest multiple of four:",[e for e in range(16,29,4) if e*(e-1)-168>=192][0])
# moments from the strata (jitter has mean zero and is independent, so products of distinct sources use the centres)
c=[F(600+50*h,1000) for h in range(8)]; mu=sum(c)/8; g=sum(a*b for a,b in itertools.permutations(c,2))/56; b=sum((1-x)*(1-y) for x,y in itertools.permutations(c,2))/56; q=1-g-b
b3=sum((1-x)*(1-y)*(1-z) for x,y,z in itertools.permutations(c,3))/336; b1=sum((1-x)*y*z for x,y,z in itertools.permutations(c,3))/336
ok("mu",mu,.775); ok("g",g,.59875); ok("b",b,.04875); ok("q",q,.3525); ok("b3",b3,.010125); ok("b100",b1,.137625)
for name,ind,rep,V in (("on",120,40,(102.85,14.85,42.3,734.15,228.15)),("off",160,0,(95.8,7.8,56.4,741.2,235.2))):
    ok(name+" both right",ind*g+rep*mu,V[0]); ok(name+" both wrong",ind*b+rep*(1-mu),V[1]); ok(name+" disagree",ind*q,V[2])
    ok(name+" OR right",760*mu+ind*(1-b)+rep*mu,V[3]); ok(name+" OR wrong",760*(1-mu)+ind*(1-g)+rep*(1-mu),V[4])
pf=F(1,4); near_r=112*((1-pf)*q/2+pf*b); near_w=112*((1-pf)*q/2+pf*g); weak_r=112*((1-pf)*b+pf*q/2); weak_w=112*((1-pf)*g+pf*q/2)
for nme,a,v in (("D near right",near_r,16.17),("D near wrong",near_w,31.57),("D weak right",weak_r,9.03),("D weak wrong",weak_w,55.23),("D R right",168*(b1+b3),24.822),("D R wrong",168*2*b1,46.242),("D total",near_r+near_w+weak_r+weak_w+168*(3*b1+b3),183.064)): ok(nme,a,v)
qc=(1-pf)*q+pf*(1-q); qr=3*b1+b3; ok("C conflicts",112*qc,47.74); ok("R conflicts",168*qr,71.064); ok("implicated on",2*120*q+224*qc+504*qr,393.272); ok("copies that change the sign",40*q,14.1)
L=2**64-1; ok("L",L,18446744073709551615); K=6148914691236517205; ok("K=L/3",3*K,L)
rho=lambda Rs,Ro,n,K: F(n*L*Rs+40*K*(Ro-Rs),1000*n*L)
ok("rho3",rho(600,900,136,K),F(107,170)); ok("rho3 by its meaning",F(96*600+40*(F(2,3)*600+F(1,3)*900),136*1000),F(107,170))
tr=[(1,900,599,0),(0,899,600,K),(0,0,1,K-1),(1,955,611,L-1)]; out=[]
for t,a,bb,cp in tr: o=t if a<900 else 1-t; s=t if bb<600 else 1-t; out.append((o,s,int(cp<K),o if cp<K else s))
ok("example rows",out,[(0,1,1,0),(0,1,0,1),(0,0,1,0),(0,0,0,0)])
print("agreement .60/.65:",F(3,5)*F(13,20)+F(2,5)*F(7,20),"| with c=.75:",.75+.25*.53,"| .90/.95:",.9*.95+.1*.05)
print("smallest and largest possible degree with 28+63+40 =",28+63+40,"checks:",round(1/133,5),round(132/133,5),"| far membership at the prototype 1/129 =",round(1/129,5))
print("matchings",sum(1 for p in itertools.permutations(range(8)) if False) or 40320//384)
