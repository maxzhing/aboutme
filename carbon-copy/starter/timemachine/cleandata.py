"""python cleandata.py         63 years of US stock groups, WITH the companies that later died: which company clues really worked?
   python cleandata.py votes   turn the answer into starting votes and save them in ../starter_brain.json
   Data: Kenneth R. French's data library (Dartmouth), built from CRSP. Value-weighted monthly returns, in percent."""
import io,json,os,re,sys,urllib.request,zipfile,numpy as np
from paths import p
SITE='https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{}_CSV.zip'
A='https://raw.githubusercontent.com/Racuden28/30-quant-research-projects/HEAD/17-five-factor-holdout/data/raw/{}.csv';B='https://raw.githubusercontent.com/a91quaini/SparsePortfolioSelection/HEAD/data-raw/managed_portfolios_monthly/{}.csv'   # copies, used if the official site can't be reached
# name: (file, copy, best column in each size row, rough yearly trading cost)
CLUES={'Quality: most profitable':('25_Portfolios_ME_OP_5x5',A,4,.0010,'quality'),'Quality: cash-backed profit':('25_Portfolios_ME_AC_5x5',B,0,.0015,'quality'),'Quality: careful growth':('25_Portfolios_ME_INV_5x5',A,0,.0012,'quality'),
 'Value: cheapest':('25_Portfolios_5x5',A,4,.0010,'value'),'Trend: 12-month winners':('25_Portfolios_ME_Prior_12_2',B,4,.0060,'trend'),'Owners: buying back shares':('25_Portfolios_ME_NI_5x5',B,0,.0010,'owners'),'Stability: calm stocks':('25_Portfolios_ME_VAR_5x5',B,0,.0030,'stability'),'Stability: low market swing':('25_Portfolios_ME_BETA_5x5',B,0,.0008,'stability')}
OLD,NEW=(196307,201212),(201301,209912)
def text(name,copy):
    f=p('clean',name+'.csv');os.makedirs(p('clean'),exist_ok=True)
    if not os.path.exists(f):
        try:
            z=zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(SITE.format(name),timeout=30).read()));t=z.read(z.namelist()[0]).decode('latin1')
        except Exception: t=urllib.request.urlopen(copy.format(name),timeout=60).read().decode('latin1')
        open(f,'w',encoding='latin1').write(t)
    return open(f,encoding='latin1').read()
def table(name,copy):          # the first table in each file is the value-weighted monthly one
    d,v=[],[]
    for l in text(name,copy).splitlines():
        q=[x.strip().strip('"') for x in l.split(',')]
        if re.fullmatch(r'(19|20)\d{4}',q[0]): d.append(int(q[0]));v.append([float(x) if x not in ('','NA') else np.nan for x in q[1:]])
        elif d: break
    v=np.array(v);v[v<-99]=np.nan;return np.array(d),v
def market(): d,v=table('F-F_Research_Data_5_Factors_2x3',A);return dict(zip(d,v[:,0]+v[:,5]))
def clue(n):
    f,c,b,cost,_=CLUES[n];d,v=table(f,c);k=v.shape[1]//5;big=(2,3,4)       # medium and large companies only
    return d,np.nanmean(v[:,[s*k+b for s in big]],1)-100*cost/12,np.nanmean(v[:,[s*k+j for s in big for j in range(k)]],1)   # the clue's picks, and a random picker from the same companies
def yearly(x): return 100*(np.prod(1+x/100)**(12/len(x))-1)
def t(x): return x.mean()/x.std(ddof=1)*np.sqrt(len(x))
def main():
    M=market();G={n:clue(n) for n in CLUES}
    for lab,(lo,hi) in (('1963 to 2012',OLD),('2013 on, after most of these clues were published',NEW)):
        print('\n'+lab)
        for n,(d,x,a) in G.items(): i=(d>=lo)&(d<=hi);m=np.array([M[q] for q in d[i]]);print(f'  {n:<30} {yearly(x[i])-yearly(m):+5.1f}% a year vs the market (t {t(x[i]-m):+.1f}) | {yearly(x[i])-yearly(a[i]):+5.1f}% vs a random picker (t {t(x[i]-a[i]):+.1f}) | to {d[i][-1]}')
    d,v=table('10_Portfolios_Prior_12_2',A);win=dict(zip(d,v[:,9]-.10));d,v=table('25_Portfolios_OP_INV_5x5',B);cor=dict(zip(d,v[:,[15,16,20,21]].mean(1)-.01));g=lambda n:dict(zip(G[n][0],G[n][1]))
    five=[win,cor,g('Quality: most profitable'),g('Trend: 12-month winners'),g('Owners: buying back shares')];D=sorted(set.intersection(*map(set,five)));mix={q:np.mean([s[q] for s in five]) for q in D};grow=lambda s,lo,hi:20000*np.prod([1+s[q]/100 for q in s if lo<=q<=hi])
    print('\nEvery clue with t of 4 or more on the old years, in equal parts. $20,000 became:')
    for lo,hi in ((196307,201212),(201301,D[-1])): print(f'  {lo} to {hi}: mix ${grow(mix,lo,hi):,.0f} | market ${grow(M,lo,hi):,.0f}')
    e=max(q for q in win if q in M);print(f'Strongest 10% of winners alone, 201301 to {e}: ${grow(win,201301,e):,.0f} | market ${grow(M,201301,e):,.0f}')
    if 'votes' in sys.argv: votes(G)
def votes(G):
    """Old years count a quarter, years after 2012 count in full, and 10 years of 'no edge' are added to stay humble."""
    s={}
    for n,(d,x,a) in G.items():
        z=0;w=10
        for (lo,hi),k in ((OLD,.25),(NEW,1.)): i=(d>=lo)&(d<=hi);q=(x-a)[i];y=len(q)/12*k;z+=y*q.mean()/q.std(ddof=1)*np.sqrt(12);w+=y
        s.setdefault(CLUES[n][4],[]).append(z/w)
    s={k:round(float(np.mean(v)),3) for k,v in s.items()};guess=dict(growth=.12,ripple=.055,news=.055,boom=.028,crowd=.009,candles=0)      # no clean data for these, so they stay below the tested ones
    allv={**{k:max(v,0) for k,v in s.items()},**guess};cap='owners';rest=sum(v for k,v in allv.items() if k!=cap);ex={k:(25 if k==cap else 75*v/rest) for k,v in allv.items()};out={k:int(v) for k,v in ex.items()}
    for k in sorted(ex,key=lambda k:ex[k]-out[k],reverse=True)[:100-sum(out.values())]: out[k]+=1
    f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','starter_brain.json');b=json.load(open(f));b['votes']=out;b['learned_from']=dict(source='Ken French data library, 1963 to 2026, dead companies included',edge_over_random_picker=s,candles='20 years of S&P 500 prices gave it a slightly negative score');b['votes_note']='Trend, quality, value, owners and stability come from clean data. Owners is capped at 25 because only the share-count part was tested. Growth, ripple, news, boom and crowd are still guesses.';json.dump(b,open(f,'w'),indent=2);print('\nedge over a random picker',s,'\nnew starting votes',out,sum(out.values()))
if __name__=='__main__': main()
