"""The hand example of SPEC_v0.9_S16F.md, section 3, by plain enumeration of error patterns (no formula of the text is used)."""
import itertools
from fractions import Fraction as F
q=F(3,4)
def facts(ch):
    """ch: [(i, j, holds)] of one class fact; returns P(fact wrong), [(P(i wrong), P(j wrong))], all q = 3/4"""
    tot=bad=F(0); w=[[F(0)]*2 for _ in ch]
    for f in (0,1):
        for e in itertools.product((0,1),repeat=2*len(ch)):
            if any(((f+e[2*k]+e[2*k+1])%2==0)!=c[2] for k,c in enumerate(ch)): continue
            p=(1-q if f else q)
            for x in e: p*=(1-q if x else q)
            tot+=p; bad+=p*f
            for k in range(len(ch)):
                for m in (0,1): w[k][m]+=p*e[2*k+m]
    return bad/tot,[[x/tot for x in y] for y in w]
for name,ch in (("both hold",[(0,1,True),(0,2,True)]),("one violated",[(0,1,True),(0,2,False)]),("alone, holds",[(0,1,True)]),("alone, violated",[(0,1,False)])): print(name,*facts(ch))
for name,ch in (("both hold",[(0,1,True),(0,2,True)]),("one violated",[(0,1,True),(0,2,False)])):
    pi,w=facts(ch); one=[facts([(0,1,c[2])]) for c in ch]
    F_=[(2-w[0][0]-w[1][0]+1)/F(4),(1-w[0][1]+1)/F(3),(1-w[1][1]+1)/F(3),(1-pi+1)/F(3)]; O=[(2-one[0][1][0][0]-one[1][1][0][0]+1)/F(4),(2-one[0][1][0][1])/F(3),(2-one[1][1][0][1])/F(3),(2-one[0][0]-one[1][0]+1)/F(4)]
    print(name,"| S-14F: s0 %s s1 %s s2 %s fact %s"%tuple(F_),"| S-14: s0 %s s1 %s s2 %s fact %s"%tuple(O),[round(float(x),3) for x in F_+O])
