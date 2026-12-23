"""The practice account on real prices. Decides on day t's close, trades at day t+1's average price. Rules are the ones in the prompt."""
import numpy as np
from numba import njit
KEYS='econ brakes cost fcost kelly cap maxact minpos minchg enter exitz minedge head maxsec maxn'.split()
DEF=dict(econ=.10,brakes=1,cost=.001,fcost=.0001,kelly=.25,cap=.10,maxact=.80,minpos=.015,minchg=.03,enter=1.75,exitz=.25,minedge=.004,head=.5,maxsec=.30,maxn=12)
STATS='trades buys big wins closed act held skipped emerg b1 b2 maxbuy sumbuy'.split()
def cfg(**k): d=dict(DEF);d.update(k);return np.array([float(d[q]) for q in KEYS])
@njit(cache=True)
def _run(wd,C,A,sC,sA,score,vol,dvol,ok,jump,sec,trust,warn,g):
    econ,brakes,cost,fcost,kelly,cap,maxact,minpos,minchg,enter,exitz,minedge,head,maxsec,maxn=g;maxn=int(maxn);T,N=C.shape;W=len(wd);V=np.full(T,np.nan);s=np.zeros(13)
    sh=np.zeros(N);tg=np.full(N,-1.);ep=np.ones(N);es=np.ones(N);rk=np.zeros(N);od=np.zeros(N,np.int64);q63=np.sqrt(63/252.)
    cash=0.;fund=20000/sC[wd[0]];peak=20000.;prel=0.;ref=0.;tro=0.;half=False;pause=-1;out=-1;k=0;pend=False;Vt=20000.;nd=0
    for t in range(wd[0],T):
        if pend:
            base=Vt
            for n in range(N):
                if sh[n]>0 and tg[n]>=0:
                    cur=sh[n]*C[t-1,n]/base;pr=A[t,n]
                    if not pr>0: pr=C[t-1,n]
                    if tg[n]<cur-1e-12 and (tg[n]==0 or cur-tg[n]>=minchg):
                        q=sh[n] if tg[n]==0 else sh[n]*(1-tg[n]/cur);cash+=q*pr*(1-cost);sh[n]-=q;s[0]+=1
                        if tg[n]==0: sh[n]=0;s[4]+=1;s[3]+=(pr*(1-cost)/ep[n])>(sA[t]/es[n])
            tot=cash+fund*sA[t]
            for n in range(N):
                if tg[n]>0:
                    cur=sh[n]*C[t-1,n]/base;pr=A[t,n]
                    if tg[n]>cur+1e-12 and (sh[n]==0 or tg[n]-cur>=minchg):
                        if (not pr>0) or pr>C[t-1,n]*(1+dvol[k-1,n]): s[7]+=1;continue
                        usd=min((tg[n]-cur)*base,tot)
                        if usd<=0: continue
                        tot-=usd;cash-=usd;q=usd/(pr*(1+cost))
                        if sh[n]==0:
                            ep[n]=pr*(1+cost);es[n]=sA[t];s[1]+=1;s[12]+=usd/base;s[2]+=usd/base>=.095;s[11]=max(s[11],usd/base)
                        sh[n]+=q;s[0]+=1
            keep=econ*warn[k-1]*base if econ>0 and k>0 else 0.;want=max(cash+fund*sA[t]-keep,0.);df=want-fund*sA[t];cash-=df+abs(df)*fcost;fund=want/sA[t];pend=False;tg[:]=-1.
        a=0.;h=0
        for n in range(N):
            if sh[n]>0: a+=sh[n]*C[t,n];h+=1
        v=cash+fund*sC[t]+a;Vt=v;V[t]=v;s[5]+=a/v;s[6]+=h;nd+=1;rel=v/sC[t];peak=max(peak,v);prel=max(prel,rel)
        if brakes>0:
            if not half and v<.8*peak: half=True;pause=t+20;ref=peak;tro=v;s[9]+=1
            if half:
                tro=min(tro,v)
                if v>=tro+.5*(ref-tro) and t>pause: half=False;peak=v
            if out<0 and rel<.8*prel:
                out=t+126;s[10]+=1
                for n in range(N):
                    if sh[n]>0: tg[n]=0.;pend=True
        for n in range(N):
            if sh[n]>0 and (C[t,n]/ep[n])/(sC[t]/es[n])<.75: tg[n]=0.;pend=True;s[8]+=1
        if k<W and wd[k]==t:
            tr=trust[k];nr=0;sw=np.zeros(16)
            if out>=0 and t>=out and tr>=.015: out=-1;prel=rel
            for n in range(N):
                gone=tg[n]==0 and pend and sh[n]>0;held=sh[n]>0 and not gone;zz=score[k,n];el=False
                if np.isfinite(zz) and ok[k,n] and tr>.002 and out<0:
                    if held: el=zz>=exitz
                    elif sh[n]==0 or gone: el=zz>=enter and tr*min(zz,3.)*vol[k,n]*q63>=minedge and not jump[k,n] and t>pause and not (econ>0 and warn[k]>=3)
                if el:
                    rk[n]=zz+(head if held else 0.);j=nr;nr+=1
                    while j>0 and rk[od[j-1]]<rk[n]: od[j]=od[j-1];j-=1
                    od[j]=n
                if not gone: tg[n]=0. if sh[n]>0 else -1.
            tot=0.
            for j in range(min(nr,maxn)):
                n=od[j];x=min(kelly*tr*min(score[k,n],3.)/(vol[k,n]*q63),cap);sc=sec[n] if sec[n]>=0 else 15
                if half: x*=.5
                x=min(x,maxact-tot)
                if sec[n]>=0: x=min(x,maxsec-sw[sc])
                if x<minpos: x=0.
                cur=sh[n]*C[t,n]/v
                if x>0 or sh[n]>0: tg[n]=x
                use=cur if (sh[n]>0 and x>0 and abs(x-cur)<minchg) else x;tot+=use;sw[sc]+=use
            pend=True;k+=1
    s[5]/=nd;s[6]/=nd;return V,s
class Market:
    def __init__(m,z,b):
        c=b['c'].copy()
        for t in range(1,len(c)): q=~np.isfinite(c[t]);c[t,q]=c[t-1,q]
        m.C=np.nan_to_num(c,nan=0.);m.A=(z['o']+z['h']+z['l']+z['c'])/4;m.sC=z['spy'][3].copy();m.sA=z['spy'].mean(0);m.W=b['W'].astype(np.int64);m.vol=b['vol'].astype(float);m.dv=b['dvol'].astype(float);m.ok=b['ok'];m.jump=b['jump'];m.sec=z['sec'].astype(np.int64);m.T,m.N=m.C.shape
        ma=np.convolve(m.sC,np.ones(200)/200)[:m.T];m.warn=np.array([int(m.sC[t]<ma[t])+int(b['above'][k]<.4)+int(z['vix'][t]>30) for k,t in enumerate(m.W)])
    def run(m,score,trust,g,k0=0):
        V,s=_run(m.W[k0:],m.C,m.A,m.sC,m.sA,score[k0:].astype(np.float64),m.vol[k0:],m.dv[k0:],m.ok[k0:],m.jump[k0:],m.sec,np.asarray(trust,np.float64)[k0:],m.warn[k0:],g);return V,dict(zip(STATS,s))
