"""The unearned part of Delta for S-16: n1_bilesim.py (own simplified world, equal reliabilities 0.775, copying on) with S-16 added
and only S-14 and S-14R kept beside it. New random numbers. n1_s16.py PART [check]"""
import sys
s=open("n1_bilesim.py",encoding="utf-8").read()
a=s.index("f,_=T.flagged"); b=s.index("# world B, reduced")
new='''
pr2=M[:,:,2]==9; lo=np.minimum(M[:,:,0],M[:,:,1]); hi=np.maximum(M[:,:,0],M[:,:,1]); code=np.where(pr2,lo*8+hi,0); cf=(code+64*ar).ravel()
m_=np.bincount(cf,pr2.astype(float).ravel(),64*W).reshape(W,64); h_=np.bincount(cf,(pr2&H).astype(float).ravel(),64*W).reshape(W,64)
qa=(R14[:,:,None]*R14[:,None,:]+(1-R14[:,:,None])*(1-R14[:,None,:])).reshape(W,64); k_=h_/(m_+2)
v_=np.where(h_>0,np.minimum(1,qa*(1-k_)/((1-qa)*np.maximum(k_,1e-9))),1.); V=np.where(pr2&H,v_[ar,code],1.); D["S-16"]=T.s14(M,H,V)
if len(sys.argv)>2:
    import adaylar as A
    for z in range(3):
        C=[(("same",tuple(int(x) for x in M[z,c,:2]),bool(H[z,c])) if M[z,c,2]==9 else ("rule",tuple(int(x) for x in M[z,c]),bool(H[z,c]))) for c in range(M.shape[1])]
        q,_=A.S16(C); print("largest difference to the reference program:",max(abs(float(q[t])-D["S-16"][z,t]) for t in range(8)))
    sys.exit()
'''
s=(s[:a]+new+s[b:]).replace("[20261231,part]","[20261229,part]").replace('f"n1_{part}.npz"','f"s16_{part}.npz"'); exec(compile(s,"n1_s16","exec"))
