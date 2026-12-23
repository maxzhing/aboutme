"""Ten price clues, the three price analysts, and the answer key. Every clue at date t uses rows up to t only."""
import numpy as np
from scipy.stats import norm,rankdata
HZ=(21,63,252);MAINH=63
def zrank(x,ok,sec):
    z=np.full(x.shape,np.nan);i=np.where(ok&np.isfinite(x))[0]
    if len(i)<30: return z
    z[i]=norm.ppf((rankdata(x[i])-.5)/len(i))
    for s in np.unique(sec[i]):
        q=i[sec[i]==s]
        if s>=0 and len(q)>=10: z[q]-=z[q].mean()
    return z
def std(x):
    i=np.isfinite(x);y=np.full(x.shape,np.nan)
    if i.sum()<30: return y
    y[i]=(x[i]-x[i].mean())/x[i].std();return y
def avg(zs,ws):
    Z=np.stack(zs);W=np.array(ws)[:,None]*np.isfinite(Z);n=np.isfinite(Z).sum(0);d=W.sum(0)
    with np.errstate(all='ignore'): a=np.nansum(np.where(np.isfinite(Z),Z,0)*W,0)/d
    a[n<len(zs)/2]=np.nan;return a
def candles(o,h,l,c,v):
    T,N=c.shape;s=np.zeros((T,N));b=np.abs(c-o);up=c>o;dn=c<o;P=lambda x,k:np.vstack([np.full((k,N),np.nan),x[:-k]])
    av=np.full((T,N),np.nan);cs=np.nancumsum(np.nan_to_num(v),0);av[20:]=(cs[20:]-cs[:-20])/20;hv=v>=1.5*P(av,1)
    with np.errstate(all='ignore'):
        r5=c/P(c,5)-1;us=h-np.maximum(o,c);ls=np.minimum(o,c)-l
        s+=(P(dn*1.,1)==1)&up&(o<=P(c,1))&(c>=P(o,1));s-=1.*((P(up*1.,1)==1)&dn&(o>=P(c,1))&(c<=P(o,1)))
        s+=(ls>=2*b)&(us<=.5*b)&(b>0)&(P(r5,1)<0);s-=1.*((us>=2*b)&(ls<=.5*b)&(b>0)&(P(r5,1)>0))
        s+=(P(dn*1.,2)==1)&(P(b,1)<.5*P(b,2))&up&(c>(P(o,2)+P(c,2))/2);s-=1.*((P(up*1.,2)==1)&(P(b,1)<.5*P(b,2))&dn&(c<(P(o,2)+P(c,2))/2))
        s+=(o>P(h,1))&(c>o);s-=1.*((o<P(l,1))&(c<o))
        ins=(P(h,1)<P(h,2))&(P(l,1)>P(l,2));s+=ins&(c>P(h,2));s-=1.*(ins&(c<P(l,2)))
        hi=np.full((T,N),np.nan);lo=hi.copy()
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            for t in range(55,T): hi[t]=np.nanmax(c[t-55:t],0);lo[t]=np.nanmin(c[t-55:t],0)
        s+=c>hi;s-=1.*(c<lo)
    s=np.where(hv,s,0.);w=np.zeros((T,N));cs=np.cumsum(s,0);w[5:]=cs[5:]-cs[:-5];return w
def build(z,step=5,first=253):
    o,h,l,c,v,raw,dv,inn,sec,spy=(z[k] for k in ('o','h','l','c','v','raw','dv','inn','sec','spy'))
    T,N=c.shape;c=c.copy()
    for t in range(1,T): m=~np.isfinite(c[t])&np.isfinite(c[t-1])&inn[t];c[t,m]=c[t-1,m]
    with np.errstate(all='ignore'): R=np.zeros((T,N));R[1:]=c[1:]/c[:-1]-1
    M=np.zeros(T);M[1:]=spy[3][1:]/spy[3][:-1]-1
    lc=np.log(c);cnd=candles(o,h,l,c,v);W=np.arange(first,T,step);nw=len(W)
    names=['r12_1','r6_1','resid','near_high','smooth','rev5','idio','maxday','beta1','candle']
    S=np.full((len(names),nw,N),np.nan,np.float32);vol=np.full((nw,N),np.nan);dvol=vol.copy();ok=np.zeros((nw,N),bool);jump=ok.copy();above=np.full(nw,np.nan)
    tt=np.arange(126)-62.5;tt/=np.sqrt((tt**2).sum())
    for k,t in enumerate(W):
        w=slice(t-251,t+1);Rw=R[w];full=np.isfinite(lc[t-252:t+1]).all(0);good=inn[t]&full&(raw[t]>5.5);ok[k]=good
        Mw=M[w];md=Mw-Mw.mean()
        with np.errstate(all='ignore'):
            be=(md[:,None]*(Rw-Rw.mean(0))).sum(0)/(md**2).sum();e=Rw-be*Mw[:,None]
            x=[c[t-21]/c[t-252]-1,c[t-21]/c[t-126]-1,e[:-21].sum(0)/e[:-21].std(0),c[t]/c[t-251:t+1].max(0)]
            y=lc[t-125:t+1]-lc[t-125:t+1].mean(0);x.append((tt[:,None]*y).sum(0)/np.sqrt((y**2).sum(0)))
            x.append(-(c[t]/c[t-5]-1));iv=e[-63:].std(0)*np.sqrt(252);x+= [-iv,-R[t-20:t+1].max(0),-np.abs(be-1),cnd[t]]
        for q,xx in enumerate(x): S[q,k]=zrank(xx,good,sec)
        sm=np.full(N,np.nanmedian(iv[good]) if good.any() else np.nan)
        for s in np.unique(sec[good]) if good.any() else []:
            g=good&(sec==s)
            if s>=0 and g.sum()>=10: sm[sec==s]=np.median(iv[g])
        vol[k]=np.clip((iv+sm)/2,.18,.80);dvol[k]=np.minimum(R[t-62:t+1].std(0),.04);jump[k]=c[t]/c[t-10]-1>.25
        ma=c[t-199:t+1].mean(0);above[k]=np.mean((c[t]>ma)[good]) if good.any() else np.nan
    return dict(names=names,W=W,S=S,vol=vol,dvol=dvol,ok=ok,jump=jump,above=above,c=c,R=R,M=M)
def analysts(S):
    nw=S.shape[1];A=np.full((3,)+S.shape[1:],np.nan,np.float32)
    for k in range(nw):
        A[0,k]=np.clip(std(avg([S[q,k] for q in range(6)],[1,1,1,1,1,.5])),-3,3);A[1,k]=np.clip(std(avg([S[q,k] for q in (6,7,8)],[1,1,1])),-3,3);A[2,k]=np.clip(std(S[9,k]),-3,3)
    return A
def forward(z,b,h):
    # result of buying at the next day's average price and holding h days, beyond the S&P 500 fund
    W=b['W'];c=b['c'];T,N=c.shape;a=(z['o']+z['h']+z['l']+z['c'])/4;sa=z['spy'].mean(0);sc=z['spy'][3];F=np.full((len(W),N),np.nan)
    for k,t in enumerate(W):
        if t+h<T:
            with np.errstate(all='ignore'): F[k]=c[t+h]/a[t+1]-sc[t+h]/sa[t+1]
    return F
def ic(x,y,ok):
    i=ok&np.isfinite(x)&np.isfinite(y)
    if i.sum()<30: return np.nan
    a,b=rankdata(x[i]),rankdata(y[i]);return np.corrcoef(a,b)[0,1]
