"""Build zfwhh_world_airports.txt for the worldwide airport name box on zfwhh.html.

US airports: FAA NASR airport data, with the FAA's shortened words spelled out.
Other countries: OurAirports (public domain, no accuracy guarantee).
"""
import collections,csv,datetime,io,re,sys,urllib.request,zipfile
from pathlib import Path

OUT=Path(__file__).resolve().parent.parent/'zfwhh_world_airports.txt'
OURAIRPORTS='https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/'
FAA_ZIP='https://nfdc.faa.gov/webContent/28DaySub/extra/%s_APT_CSV.zip'
CYCLE=datetime.date(2026,12,24)  # FAA publishes every 28 days from here
TODAY=datetime.datetime.now(datetime.timezone.utc).date()

def fetch(url):
    with urllib.request.urlopen(url,timeout=180) as r:return r.read()

def faa_csv():
    """The cycle in effect today, or the one before if it can't be downloaded."""
    start=CYCLE+datetime.timedelta(days=28*((TODAY-CYCLE).days//28))
    for day in(start,start-datetime.timedelta(days=28)):
        stamp='%02d_%s_%d'%(day.day,'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[day.month-1],day.year)
        try:
            with zipfile.ZipFile(io.BytesIO(fetch(FAA_ZIP%stamp))) as z:return z.read('APT_BASE.csv').decode('utf-8-sig','replace')
        except Exception as e:print('FAA',stamp,'not available:',e)
    sys.exit('No FAA airport file could be downloaded; keeping the current list.')

def rows(f):
    return csv.DictReader(io.StringIO(fetch(OURAIRPORTS+f).decode('utf-8')))
C={r['code']:r['name'] for r in rows('countries.csv')}; C['US']='USA'
R={r['code']:r['name'] for r in rows('regions.csv')}
def ok(c):
    c=(c or '').strip(); return c if re.fullmatch(r'[A-Z0-9]{3,4}',c) else ''
cl=lambda s:re.sub(r'\s+',' ',s or '').strip()
ABBR=dict(FLD='Field',MUNI='Municipal',RGNL='Regional',REG='Regional',MEML='Memorial',MEM='Memorial',INTL='International',INTCNTL='Intercontinental',EXEC='Executive',CNTR='Center',CTR='Center',MED='Medical',HOSP='Hospital',NTL='National',TRML='Terminal',LNDG='Landing',BLDG='Building',UNIV='University',MTN='Mountain')
UP={'AFB','AAF','NAS','AF','LLC','II','III','IV','HQ','STOL','TV','LZ','VFD','LRRS','SSM','BHMC','PVT','NW','NE','SW','SE','HH','USA','US'}
SMALL={'OF','THE','AND','AT','IN','ON','FOR'}
def title(t):
    t=cl(t)
    def w(m):
        x=m.group(0)
        if x in ABBR:return ABBR[x]
        if x in UP:return x
        if m.start() and x in SMALL:return x.lower()
        if x.startswith("O'") and len(x)>3:return "O'"+x[2:].capitalize()
        if x.startswith('MC') and len(x)>3:return 'Mc'+x[2:].capitalize()
        if 2<=len(x)<=3 and not re.search('[AEIOUY]',x) and x not in('ST','MR','MRS','DR','JR','SR','MT','FT','LT','WM','MC','NR'):return x
        return x.capitalize()
    return re.sub(r"[A-Z][A-Z']*",w,t)
KIND=dict(A='Airport',H='Heliport',C='Seaplane Base',U='Ultralight Flightpark',G='Gliderport',B='Balloonport')
def faaname(f):
    n=title(f['ARPT_NAME']); k=KIND.get(f['SITE_TYPE_CODE'],'')
    a,s,b=n.partition('/')
    if k and not re.search(r'(Airport|Airfield|Airpark|Airstrip|Heliport|Helipad|Helistop|Seaplane Base|Gliderport|Flightpark|Balloonport|Ultralightport|AFB|AAF|NAS|Base)\)?$',a): a=a.rstrip()+' '+k
    return a+s+b
FAA={}
for r in csv.DictReader(io.StringIO(faa_csv())):
    eff=r['EFF_DATE'].replace('/','-')
    if r['ARPT_STATUS']=='CP' or r['COUNTRY_CODE'] not in('US','PR'):continue
    FAA[r['ARPT_ID'].strip()]=r
US={'US','PR','GU','VI','AS','MP','UM'}
places={};out=[];idx=collections.defaultdict(list);used=set();stat=collections.Counter()
def place(a,b):return places.setdefault(a+'\x1f'+b,len(places))
def add(code,iata,loc,extra,name,city,pl,src,nav,note=''):
    extra=[x for x in dict.fromkeys(extra) if x and x not in(code,iata,loc)]
    out.append('\t'.join([code,iata,loc,' '.join(extra),name,city,str(pl),src,nav,note]))
    for x in{code,iata,loc,*extra}-{''}:idx[x].append(name)
    stat[src]+=1
def addfaa(k,iata='',extra=()):
    f=FAA[k];used.add(k);icao=ok(f['ICAO_ID']);st=title(f['STATE_NAME'])
    add(icao or k,iata,k if icao else '',extra,faaname(f),title(f['CITY']),place(st,'' if st=='Puerto Rico' else 'USA'),'F',icao or k,'closed' if f['ARPT_STATUS']=='CI' else '')
for r in rows('airports.csv'):
    if r['type']=='closed':continue
    us=r['iso_country'] in US
    icao,ident,gps,iata=ok(r['icao_code']),ok(r['ident']),ok(r['gps_code']),ok(r['iata_code'])
    loc=ok(r['local_code']) if us or r['iso_country']=='CA' else ''
    if us:
        hit=None;stale=set()
        for k in dict.fromkeys([loc,ident,gps,(icao or gps)[1:]]):
            f=FAA.get(k)
            if not f:continue
            if abs(float(f['LAT_DECIMAL'])-float(r['latitude_deg']))<.2 and abs(float(f['LONG_DECIMAL'])-float(r['longitude_deg']))<.2: hit=k;break
            stale|={k}
        if hit:
            if hit not in used: addfaa(hit,iata,[x for x in(gps,) if x[1:]==hit])
            continue
        icao,ident,gps,loc=[('' if x in stale else x) for x in(icao,ident,gps,loc)]
        stat['stale']+=bool(stale)
    code=icao or gps or ident
    if not(code or iata or loc):continue
    reg=R.get(r['iso_region'],'')
    if re.search('unassigned|unknown',reg,re.I):reg=''
    add(code,iata,loc,[ident,gps],cl(r['name']),cl(r['municipality']),place(reg,C.get(r['iso_country'],r['iso_country'])),'O','')
for k in FAA:
    if k not in used and ok(k):addfaa(k)
if stat['F']<17000 or stat['O']<20000 or 'KERV' not in idx or 'EGLL' not in idx:
    sys.exit('The new list looks incomplete (%s); keeping the current list.'%dict(stat))
OUT.write_text(eff+'\t'+TODAY.isoformat()+'\n\n'+'\n'.join(p.replace('\x1f','\t') for p in places)+'\n\n'+'\n'.join(out)+'\n',encoding='utf-8')
print('FAA',eff,dict(stat))
