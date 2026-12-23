"""Training: ridge regression and gradient-boosted trees, refitted once a year on finished results only."""
import numpy as np,signals as g
from scipy.stats import norm,rankdata
from sklearn.ensemble import HistGradientBoostingRegressor as H
def target(F,vol,ok,h):
    Y=np.full(F.shape,np.nan)
    for k in range(len(F)):
        i=np.where(ok[k]&np.isfinite(F[k]))[0]
        if len(i)>=30: Y[k,i]=norm.ppf((rankdata(F[k,i]/(vol[k,i]*np.sqrt(h/252)))-.5)/len(i))
    return Y
def ridge(Xa,ya,al): 
    G=Xa.T@Xa;return np.linalg.solve(G+al*np.eye(len(G)),Xa.T@ya)
def walk(X,Y,W,days,ok,years,h,kinds,al=2e4,seed=0):
    y4=np.array([int(days[t][:4]) for t in W]);nf,nw,N=X.shape;P={q:np.full((nw,N),np.nan) for q in kinds};coef={}
    for yr in years:
        k0=np.where(y4==yr)[0][0];tr=np.where(W+h<=W[k0])[0];te=np.where(y4==yr)[0]
        M=ok[tr]&np.isfinite(Y[tr]);Xa=X[:,tr][:,M].T.astype(np.float64);ya=Y[tr][M];Mt=ok[te];Xt=X[:,te][:,Mt].T.astype(np.float64)
        pr={}
        if 'ridge' in kinds or 'blend' in kinds: w=ridge(np.nan_to_num(Xa),ya,al);coef[yr]=w;pr['ridge']=np.nan_to_num(Xt)@w
        if 'trees' in kinds or 'blend' in kinds: m=H(max_iter=150,learning_rate=.03,max_leaf_nodes=12,min_samples_leaf=800,l2_regularization=50,max_features=.5,random_state=seed).fit(Xa,ya);pr['trees']=m.predict(Xt)
        for q in kinds:
            if q=='blend': continue
            for_=np.full(Mt.shape,np.nan);for_[Mt]=pr[q];P[q][te]=np.stack([g.std(r) for r in for_])
        if 'blend' in kinds: P['blend'][te]=np.stack([g.std(r) for r in (P['ridge'][te]+P['trees'][te])/2])
    return P,coef
def score(P,F,vol,ok,ks,h):
    x=np.array([g.ic(P[k],F[k]/vol[k],ok[k]) for k in ks]);x=x[np.isfinite(x)];n=len(x)*5/h;return x.mean(),x.std(),x.mean()/x.std()*np.sqrt(n),x
