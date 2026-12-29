"""Audit, part 2: worlds with EQUAL personal reliabilities (0.775) and copying (gate setting N1 of the supplement). Is the mean of G and Delta zero for degrees learned in A?
Own simplified world, no generator: B has 91 core reports per source on singly reported atoms, single extras, 40 common atoms per pair; D from 168 three-report and 112 class arrangements.
Delta: 80 random assignments instead of all 40,320 (no bias). n1_bilesim.py PART"""
import sys, itertools, numpy as np, types
from pathlib import Path
part=int(sys.argv[1]); src=Path("../oyuncak/oyuncak4.py").read_text(encoding="utf-8"); T=types.ModuleType("t"); exec(src[:src.index("def chunk(")],T.__dict__); TR,OP=T.TR,T.OP
W=150; r=.775; R=np.random.default_rng([20261231,part]); i=np.arange(W); ar=i[:,None]
perm=np.argsort(R.random((W,8)),1); cc=np.zeros((W,4)); cc[:,:2]=R.random((W,2)); slots=np.array((0,1,2,3,5,6,7,8))[np.argsort(R.random((W,8)),1)]
def common():
    o=R.random((W,4,40))>=r; own=R.random((W,4,40))>=r; return o,np.where(R.random((W,4,40))<cc[:,:,None],o,own)
M=[];H=[]
for g in range(2):
    cf=R.random((W,1))<.25; M.append(np.broadcast_to(np.c_[OP,np.full(56,8)],(W,56,3))); H.append(~((R.random((W,56))>=r)^(R.random((W,56))>=r)^cf))
E=R.random((W,168,3))>=r; M.append(np.broadcast_to(TR,(W,168,3))); H.append(E.sum(2)%2==0); eo,ej=common()
for l in range(4): M.append(np.stack([np.repeat(perm[:,2*l:2*l+1],40,1),np.repeat(perm[:,2*l+1:2*l+2],40,1),np.full((W,40),9)],2)); H.append(eo[:,l]==ej[:,l])
M=np.concatenate(M,1).astype(int); H=np.concatenate(H,1); rule=(M!=9).all(2); R14=T.s14(M,H,rule); D={"S-14":T.s14(M,H,np.ones_like(H)),"S-14R":R14}
f,_=T.flagged(M,H,R14); D["S-15"]=T.s14(M,H,~f); D["S-17"]=T.e14(M,H)[0]
f=np.zeros((W,8)); 
for l in range(4): f[i,perm[:,2*l]]=f[i,perm[:,2*l+1]]=.6+.3*cc[:,l]+R.random(W)*1e-3
D["fooled"]=f+R.random((W,8))*1e-4
# world B, reduced to counts per source: single right/wrong; pairs: agree right/wrong, disagreement right/wrong per member
E=R.random((W,168,3))>=r; sr=np.zeros((W,8)); sw=np.zeros((W,8)); acc=np.zeros((W,8))
for k in range(168):
    for p in range(3): sr[:,TR[k,p]]+=~E[:,k,p]; sw[:,TR[k,p]]+=E[:,k,p]
inp=E[:,:,1]^E[:,:,2]; inD=inp!=E[:,:,0]; pr=np.zeros((W,8,8)); pw=np.zeros((W,8,8))
for k in range(168): _,a,b=TR[k]; pr[:,a,b]+=inD[:,k]&~inp[:,k]; pw[:,a,b]+=inD[:,k]&inp[:,k]
nr=np.zeros((W,8)); nw=np.zeros((W,8)); lr=np.zeros(W); lw=np.zeros(W)
for g in range(2):
    fl=R.random(W)<.25; e0=R.random((W,56))>=r; e1=R.random((W,56))>=r
    for k in range(56):
        a,b=OP[k]; sr[:,a]+=~e0[:,k]; sw[:,a]+=e0[:,k]; sr[:,b]+=~e1[:,k]; sw[:,b]+=e1[:,k]
        near_right=(e0[:,k]==fl); near_opposes=near_right==e1[:,k]   # the near derivation stands against the head report
        right=e1[:,k]; nr[:,a]+=near_opposes&right; nw[:,a]+=near_opposes&~right; lr+=~near_opposes&right; lw+=~near_opposes&~right
x=R.binomial(slots,r); sr+=x; sw+=slots-x; eo,ej=common(); ag=eo==ej; pa=[perm[:,2*l] for l in range(4)]; pb=[perm[:,2*l+1] for l in range(4)]
for l in range(4): acc[i,pa[l]]+=(~eo[:,l]).sum(1); acc[i,pb[l]]+=(~ej[:,l]).sum(1)
acc=(acc+sr)/(91+40+slots); AR=(ag&~eo).sum(2); AW=(ag&eo).sum(2); DO=(~ag&~eo).sum(2); DJ=(~ag&~ej).sum(2)
def auc(d,right,wrong,lowr=0,loww=0):
    o=np.argsort(d,1); a=np.take_along_axis(right,o,1); b=np.take_along_axis(wrong,o,1); below=np.reshape(loww,(-1,1))+np.concatenate([np.zeros((W,1)),np.cumsum(b,1)[:,:-1]],1)
    return ((a*(below+b/2)).sum(1)+lowr*loww/2)/((a.sum(1)+lowr)*(b.sum(1)+loww))
def Mv(d):
    R1=sr.copy(); W1=sw.copy()
    for l in range(4):
        a,b=pa[l],pb[l]; top=np.where(d[i,a]>=d[i,b],a,b); R1[i,top]+=AR[:,l]; W1[i,top]+=AW[:,l]
        R1[i,a]+=DO[:,l]; W1[i,b]+=DO[:,l]; R1[i,b]+=DJ[:,l]; W1[i,a]+=DJ[:,l]
    dr=nr.copy(); dw=nw.copy()
    for a,b in itertools.combinations(range(8),2):
        lo=np.where(d[:,a]<=d[:,b],a,b); dr[i,lo]+=pr[:,a,b]; dw[i,lo]+=pw[:,a,b]
    return auc(d,R1,W1),auc(d,dr,dw,lr,lw)
out={}; Q=[R.permutation(8) for _ in range(80)]
for n,d in D.items():
    d=d+R.random((W,8))*1e-12; o,dd=Mv(d); po=np.zeros(W); pd=np.zeros(W)
    for p in Q: a,b=Mv(d[:,p]); po+=a/80; pd+=b/80
    out[n]=np.stack([T.G(d,acc),(o-po)/2+(dd-pd)/2,(o-po)/2,(dd-pd)/2])
np.savez(f"n1_{part}.npz",**out)
