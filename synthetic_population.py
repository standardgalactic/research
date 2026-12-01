"""Synthetic population experiments for 'The Heritability of a Definition'.
All parameters are stipulated. Nothing here is estimated from human data."""
import numpy as np
from scipy.stats import norm, multivariate_normal
from scipy.optimize import brentq

rng = np.random.default_rng(20261201)
traits = ["culinary","acoustic","procedural","linguistic","interruption"]
h2 = np.array([0.80,0.70,0.60,0.50,0.40])
N = 1_000_000          # twin pairs of each zygosity
K = 0.02               # prevalence imposed by the threshold
t = norm.ppf(1-K)

def pairs(r):
    k = len(h2)
    s  = rng.standard_normal((N,k))
    a1 = np.sqrt(r)*s + np.sqrt(1-r)*rng.standard_normal((N,k))
    a2 = np.sqrt(r)*s + np.sqrt(1-r)*rng.standard_normal((N,k))
    x1 = np.sqrt(h2)*a1 + np.sqrt(1-h2)*rng.standard_normal((N,k))
    x2 = np.sqrt(h2)*a2 + np.sqrt(1-h2)*rng.standard_normal((N,k))
    return x1,x2

mz, dz = pairs(1.0), pairs(0.5)
W = {"Uniform":[1,1,1,1,1],"Culinary":[4,1,1,1,1],"Acoustic":[1,4,1,1,1],
     "Procedural":[1,1,4,1,1],"Linguistic":[1,1,1,4,1],"Interruption":[1,1,1,1,4]}
W = {n:np.array(w,float)/np.linalg.norm(w) for n,w in W.items()}

def tetra(d1,d2):
    p = d1.mean()/2 + d2.mean()/2
    both = (d1&d2).mean()
    th = norm.ppf(1-p)
    f = lambda r: multivariate_normal.cdf([-th,-th],cov=[[1,r],[r,1]]) - both
    return brentq(f,-0.5,0.995), both/p

print("scheme analytic estimated MZconc DZconc overlapUniform")
base = (mz[0]@W["Uniform"])>t
for n,w in W.items():
    d = [(x@w)>t for x in (*mz,*dz)]
    rm,cm = tetra(d[0],d[1]); rd,cd = tetra(d[2],d[3])
    print(n, round(float(w**2@h2),4), round(2*(rm-rd),4), round(cm,3), round(cd,3),
          round((d[0]&base).sum()/base.sum(),3), "rMZ",round(rm,4),"rDZ",round(rd,4))

X = mz[0]
C = np.corrcoef(X.T); print("pop max |r|", np.abs(C-np.eye(5)).max())
Cc = np.corrcoef(X[base].T); off = Cc[~np.eye(5,dtype=bool)]
print("case r range", off.min(), off.max(), off.mean())
print("case means", X[base].mean(0))

# fictitious groups: stipulated mean shifts, exact classification rates
G = {"Mathematicians":[0,0,1,1,0],"Editors":[0,0,0,1.5,0],"Musicians":[0,1.5,0,0,0],
     "Engineers":[0,0,1.5,0,0],"Vegetable refusers":[1.5,0,0,0,0]}
for g,d in G.items():
    print(g,[round(float(norm.sf(t-W[n]@np.array(d))/K),1) for n in W])

# ---- conjunctive diagnosis: two independent domains, both required (exact, no sampling)
def joint_tail(th, r):
    return multivariate_normal.cdf([-th,-th], cov=[[1,r],[r,1]], abseps=1e-12, releps=1e-12)

def fitted_r(K, J):
    th = norm.ppf(1-K)
    return brentq(lambda r: joint_tail(th, r) - J, -0.5, 0.999)

print("\nconjunctive rule: hU2 hV2 K MZconc DZconc rMZ rDZ ratio falconer")
for hu, hv in [(0.8,0.8),(0.8,0.5),(0.5,0.5)]:
    for K_ in [0.02, 0.10]:
        a = norm.ppf(1-np.sqrt(K_))
        J = {z: joint_tail(a, f*hu)*joint_tail(a, f*hv) for z,f in [("mz",1.0),("dz",0.5)]}
        rm, rd = fitted_r(K_, J["mz"]), fitted_r(K_, J["dz"])
        print(hu, hv, K_, round(J["mz"]/K_,3), round(J["dz"]/K_,3), round(rm,4), round(rd,4),
              round(rm/rd,3), round(2*(rm-rd),4))

print("\nagreement between raters: error, raw, kappa, positive agreement")
for s_ in [0,0.1,0.25,0.5,1.0]:
    L = mz[0] @ W["Uniform"]; th = t*np.sqrt(1+s_*s_)
    r1 = (L+s_*rng.standard_normal(N))>th; r2 = (L+s_*rng.standard_normal(N))>th
    po=(r1==r2).mean(); p1,p2=r1.mean(),r2.mean(); pe=p1*p2+(1-p1)*(1-p2)
    print(s_, round(po,4), round((po-pe)/(1-pe),3), round(2*(r1&r2).sum()/(r1.sum()+r2.sum()),3))

# ---- robustness: skewed and heavy-tailed components, same variances and sharing
def draw(kind, n):
    if kind=="gaussian": return rng.standard_normal(n)
    if kind=="student":  return rng.standard_t(5, n)/np.sqrt(5/3)
    z = np.exp(rng.standard_normal(n))          # log-normal, log-scale sd 1
    return (z-np.exp(0.5))/np.sqrt((np.e-1)*np.e)

def twins(kind, h, mono):
    k = len(h); halves = lambda: draw(kind,(N,k))
    s,u = halves(), halves()
    a1 = (s+u)/np.sqrt(2)
    a2 = a1 if mono else (s+halves())/np.sqrt(2)
    return [np.sqrt(h)*a + np.sqrt(1-h)*halves() for a in (a1,a2)]

print("\nrobustness")
for kind in ["gaussian","student","lognormal"]:
    m, d = twins(kind,h2,True), twins(kind,h2,False)
    base = None
    for n,w in W.items():
        sc = [x@w for x in (*m,*d)]
        cut = np.quantile(np.concatenate(sc[:2]),1-K)
        D = [v>cut for v in sc]
        if base is None:
            base = D[0]; cc = np.corrcoef(m[0][base].T)[~np.eye(5,dtype=bool)]
            print(kind,"case r", round(cc.min(),3), round(cc.max(),3))
        rm,cm = tetra(D[0],D[1]); rd,cd = tetra(D[2],D[3])
        print(kind,n,"MZ",round(cm,3),"DZ",round(cd,3),"fit",round(2*(rm-rd),3),
              "overlap",round((D[0]&base).mean()/base.mean(),3))
    for hu,hv in [(0.8,0.8),(0.5,0.5)]:
        h = np.array([hu,hv]); out=[]
        for mono in (True,False):
            x1,x2 = twins(kind,h,mono)
            cut = np.quantile(x1,1-np.sqrt(K),axis=0)
            out.append(tetra((x1>cut).all(1),(x2>cut).all(1)))
        (rm,cm),(rd,cd) = out
        print(kind,"conj",hu,hv,"MZ",round(cm,3),"DZ",round(cd,3),"r",round(rm,3),round(rd,3),"ratio",round(rm/rd,2))
