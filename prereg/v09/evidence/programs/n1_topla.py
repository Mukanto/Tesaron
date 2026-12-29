import numpy as np, glob
F=[np.load(f) for f in sorted(glob.glob("n1_*.npz"))]; print("worlds",sum(f["S-14"].shape[1] for f in F),"| equal personal reliabilities 0.775, copying on; mean (standard error), t scaled to 1,000 pairs")
for n in F[0].files:
    x=np.concatenate([f[n] for f in F],1); k=x.shape[1]; print(f"{n:7}"," ".join(f"{a} {v.mean():+.5f} ({v.std(ddof=1)/k**.5:.5f}; t {v.mean()/v.std(ddof=1)*1000**.5:+.1f})" for a,v in zip(("G","Delta","OR part","D part"),x)))
