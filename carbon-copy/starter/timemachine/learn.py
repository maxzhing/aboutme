"""Votes and trust, learned walk-forward from finished results only."""
import numpy as np,signals as g
OTHER=.07*.73   # analysts that need filings, news or posts stay at their starting guess
def learn(A,b,F,votes0=(20,6,1),mu=.02,tau=.03,every=4,pretrain=None,freeze=False):
    """Walk forward. At week k only results that were already finished by then are used."""
    na,nw,N=A.shape;W=b['W'];ok=b['ok'];iA=np.full((na,nw),np.nan)
    for a in range(na):
        for k in range(nw): iA[a,k]=g.ic(A[a,k],F[k]/(b['vol'][k]*.5),ok[k])
    v=np.array(votes0,float);pm=.07*np.array(votes0)/100;p0=1/tau**2;S=np.full((nw,N),np.nan);TR=np.full(nw,mu);VP=np.zeros((nw,na));iS=np.full(nw,np.nan);tr=mu
    for k in range(nw):
        done=np.where(W+63<=W[k])[0]
        if k and k%every==0 and len(done) and not freeze:
            post=[]
            for a in range(na):
                x=iA[a,done];x=x[np.isfinite(x)];n=len(x)*5/63;p1=n/max(x.std(),.10)**2 if len(x)>1 else 0;post.append((pm[a]*p0+(x.mean() if len(x) else 0)*p1)/(p0+p1))
            post=np.maximum(post,0);tgt=np.minimum(100*post/(post.sum()+OTHER),30);v=v+np.clip(tgt-v,-2,2)
        if k and k%every==0 and len(done):
            x=iS[done];x=x[np.isfinite(x)]
            if len(x)>1: p1=len(x)*5/63/max(x.std(),.10)**2;tr=(mu*p0+x.mean()*p1)/(p0+p1)
        VP[k]=v;TR[k]=tr;S[k]=g.std(np.nansum(np.where(np.isfinite(A[:,k]),A[:,k],0)*(v/100)[:,None],0)*np.where(ok[k],1,np.nan));iS[k]=g.ic(S[k],F[k]/(b['vol'][k]*.5),ok[k])
    return S,TR,VP,iA,iS
