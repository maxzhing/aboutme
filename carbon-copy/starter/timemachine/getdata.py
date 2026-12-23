"""Download the free files, check them, unpack them. About 500 MB. Old prices are from Microsoft's Qlib project (collected from Yahoo Finance) and are for personal research. New prices are from akane-cooo/us-stock-data (MIT licence)."""
import hashlib,os,sys,tarfile,urllib.request,zipfile
from paths import ROOT,p
FILES={'us.zip':('https://github.com/SunsetWolf/qlib_dataset/releases/download/v2/qlib_data_us_1d_latest.zip','20e3283009784843dcfe690488bf3aa739e64159f1da51a9ec33dd3fb647187f'),
 'eq.bz2':('https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/compression/equities.bz2',None),   # company sectors; updated often, so no fixed checksum
 'nasdaq.csv.gz':('https://raw.githubusercontent.com/skfolio/skfolio-datasets/main/datasets/nasdaq_dataset.csv.gz',None),
 'vix.csv':('https://raw.githubusercontent.com/datasets/finance-vix/main/data/vix-daily.csv',None),
 'new.tar.gz':('https://github.com/akane-cooo/us-stock-data/releases/download/2026-12-21/us_stock-2026-12-21.tar.gz','7c6883fa88a4aceb172399a6b6e817a0a13b86389c96b63fdaec4ba550881bf2'),   # 2018 to December 2026
 'funds.csv':('https://raw.githubusercontent.com/Racuden28/30-quant-research-projects/HEAD/10-market-terminal/data/etf_daily_log_returns.csv',None)}   # daily returns of the S&P 500 fund, 2006 to November 2026
def main():
    os.makedirs(ROOT,exist_ok=True)
    for n,(u,h) in FILES.items():
        if not os.path.exists(p(n)): print('downloading',n);urllib.request.urlretrieve(u,p(n)+'.part');os.replace(p(n)+'.part',p(n))
        if h:
            d=hashlib.sha256()
            with open(p(n),'rb') as f:
                for b in iter(lambda:f.read(1<<20),b''): d.update(b)
            if d.hexdigest()!=h: sys.exit(n+' does not match its checksum. Delete it and try again.')
    if not os.path.isdir(p('us','features')):
        z=zipfile.ZipFile(p('us.zip'))
        if any(i.startswith('/') or '..' in i for i in z.namelist()): sys.exit('unsafe file names in the zip')
        z.extractall(p('us'))
    if not os.path.isdir(p('new')):
        with tarfile.open(p('new.tar.gz')) as t: t.extractall(p('new'),filter='data')
    print('data ready in',ROOT)
if __name__=='__main__': main()
