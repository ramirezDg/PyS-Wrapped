import json, re, collections as C, openpyxl, datetime as dt, statistics as st
from datetime import timezone, timedelta
BOG=timezone(timedelta(hours=-5))
# ---------- commits
MAP={"ramirezDg":"Daniel","Doandres":"Cristian","Mafe03":"Mafe","xbedoya":"Ximena"}
raw=json.load(open("raw.json",encoding="utf-8"))
commits=[]; merges=0
for repo,l in raw.items():
    for c in l:
        if c["login"] not in MAP: continue
        if c["parents"]>1: merges+=1; continue
        d=dt.datetime.fromisoformat(c["date"].replace("Z","+00:00")).astimezone(BOG)
        if d.year!=2026: continue
        commits.append(dict(repo=repo,who=MAP[c["login"]],d=d,msg=c["msg"]))
print("commits",len(commits),"merges skipped",merges)
days=C.defaultdict(lambda:C.Counter())   # date -> who -> n
for c in commits: days[c["d"].date().isoformat()][c["who"]]+=1
by_who=C.Counter(c["who"] for c in commits)
by_repo=C.Counter(c["repo"] for c in commits)
repo_who=C.defaultdict(C.Counter)
for c in commits: repo_who[c["repo"]][c["who"]]+=1
hours=C.Counter(c["d"].hour for c in commits)
wd=C.Counter(c["d"].weekday() for c in commits)
months=C.Counter(c["d"].month for c in commits)
def streak(ds):
    ds=sorted(dt.date.fromisoformat(x) for x in ds); best=cur=0; prev=None
    for x in ds:
        cur=cur+1 if prev and (x-prev).days==1 else 1; best=max(best,cur); prev=x
    return best
def wdstreak(ds): # business-day streak (skip weekends)
    ds=set(dt.date.fromisoformat(x) for x in ds); best=cur=0
    x=dt.date(2026,1,1)
    while x.year==2026:
        if x.weekday()<5:
            if x in ds: cur+=1; best=max(best,cur)
            else: cur=0
        x+=dt.timedelta(1)
    return best
people={}
for w in ["Daniel","Cristian","Mafe","Ximena"]:
    cs=[c for c in commits if c["who"]==w]
    dd=C.Counter(c["d"].date().isoformat() for c in cs)
    hh=C.Counter(c["d"].hour for c in cs); ww=C.Counter(c["d"].weekday() for c in cs)
    rr=C.Counter(c["repo"] for c in cs)
    top=dd.most_common(1)[0] if dd else ("",0)
    people[w]=dict(total=len(cs),activeDays=len(dd),streak=wdstreak(dd.keys()),topDay=top[0],topDayN=top[1],
      topRepo=rr.most_common(1)[0] if rr else None,hours=[hh[i] for i in range(24)],wd=[ww[i] for i in range(7)],
      days=dict(dd),repos=dict(rr),
      night=sum(v for h,v in hh.items() if h>=20 or h<6), early=sum(v for h,v in hh.items() if 5<=h<8))
words=C.Counter()
for c in commits:
    m=re.match(r"^(\w+)(\(.*?\))?!?:",c["msg"])
    if m: words[m.group(1).lower()]+=1
print(words.most_common(10))
# ---------- tickets
wb=openpyxl.load_workbook(r"C:/Users/ramir_m439d6v/Downloads/glpi (1).xlsx",read_only=True)
rows=list(wb.active.iter_rows(values_only=True))[1:]
P=lambda s: dt.datetime.strptime(s,"%d-%m-%Y %H:%M") if s else None
TEAM={"Daniel Ramirez Gil":"Daniel","Cristian Andres Duque Aricapa":"Cristian","Maria Fernanda Villada Ballesteros":"Mafe","Ximena Bedoya":"Ximena","Estefania Infante":"Stefania"}
T=[]
for r in rows:
    tecs=[x.strip() for x in (r[7] or "").split("\n") if x.strip()]
    sol=[x.strip() for x in (r[6] or "").split("\n") if x.strip()]
    T.append(dict(id=r[0],title=re.sub(r"\s*\(\d+\)$","",r[1]),estado=r[2],open=P(r[4]),sol=P(r[9]),prio=r[5],
      cat=(r[8] or "Sin categoría"),tecs=tecs,req=sol))
tm=C.Counter(t["open"].month for t in T)
cat=C.Counter(t["cat"].split(" > ")[0] for t in T)
sub=C.Counter(t["cat"].split(" > ")[1] for t in T if " > " in t["cat"])
kind=C.Counter()
for t in T:
    m=re.match(r"\[(\w+)\]",t["title"]); kind[m.group(1) if m else "OTRO"]+=1
res=[(t["sol"]-t["open"]).total_seconds()/86400 for t in T if t["sol"] and t["sol"]>=t["open"]]
dayt=C.Counter(t["open"].date().isoformat() for t in T)
tpeople={}
for full,w in TEAM.items():
    mine=[t for t in T if full in t["tecs"]]
    rs=[(t["sol"]-t["open"]).total_seconds()/86400 for t in mine if t["sol"] and t["sol"]>=t["open"]]
    tpeople[w]=dict(n=len(mine),closed=sum(1 for t in mine if t["estado"]=="Cerrado"),
      median=round(st.median(rs),1) if rs else None,same=sum(1 for x in rs if x<1),
      cats=dict(C.Counter(t["cat"].split(" > ")[0] for t in mine).most_common(3)),
      solo=sum(1 for t in mine if len(t["tecs"])==1),
      urgent=sum(1 for t in mine if t["prio"] in("Alta","Muy urgente")),
      days=dict(C.Counter(t["open"].date().isoformat() for t in mine)))
other=C.Counter()
for t in T:
    for x in t["tecs"]:
        if x not in TEAM: other[x]+=1
reqs=C.Counter()
for t in T:
    for x in t["req"]: reqs[x]+=1
longest=max((t for t in T if t["sol"] and t["sol"]>=t["open"]),key=lambda t:t["sol"]-t["open"])
tickets=dict(total=len(T),closed=sum(1 for t in T if t["estado"]=="Cerrado"),months=[tm[i] for i in range(1,13)],
  cats=dict(cat.most_common()),subs=dict(sub.most_common()),kind=dict(kind),prio=dict(C.Counter(t["prio"] for t in T)),
  estado=dict(C.Counter(t["estado"] for t in T)),median=round(st.median(res),1),mean=round(st.mean(res),1),
  same=sum(1 for x in res if x<1),week=sum(1 for x in res if x<=7),
  busiest=dayt.most_common(1)[0],people=tpeople,others=dict(other),
  topReq=reqs.most_common(5),longest=dict(title=longest.title if hasattr(longest,'title') else "",days=round((longest["sol"]-longest["open"]).total_seconds()/86400)),
  days=dict(dayt),
  longestTitle=longest["title"])
tickets.pop("longest")
tickets["longest"]=dict(title=longest["title"],days=round((longest["sol"]-longest["open"]).total_seconds()/86400))
out=dict(year=2026,tickets=tickets,commits=dict(total=len(commits),byWho=dict(by_who),byRepo=dict(by_repo.most_common()),
  repoWho={k:dict(v) for k,v in repo_who.items()},hours=[hours[i] for i in range(24)],wd=[wd[i] for i in range(7)],
  months=[months[i] for i in range(1,13)],days={k:dict(v) for k,v in days.items()},people=people,types=dict(words.most_common(8)),typedTotal=sum(words.values()),
  activeDays=len(days)))
json.dump(out,open("data.json","w",encoding="utf-8"),ensure_ascii=False)
print(json.dumps({k:v for k,v in out["tickets"].items() if k!="days"},ensure_ascii=False,indent=0)[:2500])
print(json.dumps({k:v for k,v in out["commits"].items() if k not in("days","people")}))
for w,p in people.items(): print(w,{k:v for k,v in p.items() if k not in("days","hours","wd")})
