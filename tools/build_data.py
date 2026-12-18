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
        commits.append(dict(repo=repo,who=MAP[c["login"]],d=d,msg=c["msg"],sha=c["sha"]))
RAW_TOTAL=len(commits)
# the same change is often cherry-picked into many client branches (ijuridica): keep one per (repo, author, message), earliest date
_u={}
for c in sorted(commits,key=lambda x:x["d"]):
    if re.match(r"^Merge (branch|pull request|remote)",c["msg"]): continue
    _u.setdefault((c["repo"],c["who"],c["msg"].strip().lower()),c)
commits=list(_u.values())
print("commits",len(commits),"unique of",RAW_TOTAL,"merges skipped",merges)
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
PFX=re.compile(r"^\(?\s*(feat|fix|chore|refactor|style|docs|ci|build|test|perf|revert)\s*(\([^)]*\))?\s*:?\s*\)?\s*:?\s*",re.I)
def clean(m):
    m=PFX.sub("",m.strip()); return m[:1].upper()+m[1:] if m else m
def ctype(m):
    k=PFX.match(m.strip()); return k.group(1).lower() if k else None
words=C.Counter(t for t in (ctype(c["msg"]) for c in commits) if t)
FILES=json.load(open("files.json",encoding="utf-8"))
import os
NOISE=re.compile(r"(\.(png|jpe?g|gif|svg|ico|ttf|woff2?|lock|pdf|docx?|xlsx?|csv|keystore|bundle|gitkeep|gitignore|gitattributes|map)$|package-lock\.json|assets/dist|/vendor/)",re.I)
LANG={".php":"PHP",".ts":"TypeScript",".tsx":"React (TSX)",".jsx":"React (TSX)",".js":"JavaScript",".mjs":"JavaScript",".sql":"SQL",".html":"HTML",".hbs":"HTML",".css":"CSS / SCSS",".scss":"CSS / SCSS",".py":"Python",".kt":"Android nativo",".java":"Android nativo",".gradle":"Android nativo",".swift":"iOS nativo",".plist":"iOS nativo",".pbxproj":"iOS nativo",".yml":"Docker / CI",".yaml":"Docker / CI",".sh":"Docker / CI",".conf":"Docker / CI",".md":"Docs (Markdown)",".bru":"API tests (Bruno)",".xml":"XML"}
def lang_of(f):
    n=f.lower(); b=os.path.basename(n); e=os.path.splitext(n)[1]
    if b in("dockerfile",".dockerignore") or b.startswith("docker-compose"): return "Docker / CI"
    return LANG.get(e)
STACK=[("Laravel",re.compile(r"\.blade\.php|app/Http/|routes/(web|api)|artisan",re.I),re.compile(r"laravel")),
 ("CodeIgniter",re.compile(r"application/(controllers|models|views|libraries)/"),re.compile(r"codeigniter")),
 ("Angular",re.compile(r"\.component\.ts|angular\.json"),re.compile(r"angular")),
 ("NestJS",re.compile(r"\.(dto|entity|guard|resolver)\.ts|nest-cli"),re.compile(r"nestjs|\bnest\b")),
 ("React / React Native",re.compile(r"\.tsx$"),re.compile(r"react")),
 ("Ionic / Capacitor",re.compile(r"ionic\.config|capacitor\.config"),re.compile(r"ionic|capacitor")),
 ("Expo / EAS",re.compile(r"(^|/)app\.json$|eas\.json"),re.compile(r"\bexpo\b|\beas\b")),
 ("Docker",re.compile(r"dockerfile|docker-compose|\.dockerignore",re.I),re.compile(r"docker")),
 ("GitHub Actions",re.compile(r"\.github/workflows"),re.compile(r"github actions|workflow")),
 ("Railway",re.compile(r"railway"),re.compile(r"railway")),
 ("Migraciones SQL",re.compile(r"database/migrations|\.sql$|/migrations/"),re.compile(r"migration|migraci")),
 ("TypeORM",re.compile(r"typeorm"),re.compile(r"typeorm")),
 ("Swagger / OpenAPI",re.compile(r"swagger"),re.compile(r"swagger|openapi")),
 ("Bruno (API tests)",re.compile(r"\.bru$|/bruno/"),re.compile(r"bruno")),
 ("PDF / Reportes",re.compile(r"pdf|dompdf|report",re.I),re.compile(r"\bpdf\b|report")),
 ("Excel",re.compile(r"spreadsheet|xlsx",re.I),re.compile(r"excel|xlsx")),
 ("Android / iOS",re.compile(r"(^|/)(android|ios)/"),re.compile(r"android|\bios\b")),
 ("Offline-first",re.compile(r"offline",re.I),re.compile(r"offline")),
 ("Reconocimiento facial / huella",re.compile(r"fingerprint|facial|biometric",re.I),re.compile(r"fingerprint|facial|huella|biometr")),
 ("OCR",re.compile(r"ocr"),re.compile(r"\bocr\b"))]
THEMES=[("Auditorías y riesgos",r"audit|riesgo|risk|matriz|plan(es)? de|hallazgo|control interno"),
 ("Entregas y beneficiarios",r"entrega|beneficiari|deliver|m[oó]dulo|modulo|dependenc|catalog|cat[aá]logo|commune|comuna|municipi|ganad|livestock|crop|cultivo"),
 ("Reportes, PDF y Excel",r"report|pdf|excel|informe|export|indicador|dashboard|estad[ií]stic|summary|panel"),
 ("Login, seguridad y permisos",r"login|auth|token|role|rol\b|permis|secur|sanitiz|password|contrase|sesi|session|encrypt|jwt|escape"),
 ("Móvil y offline",r"offline|mobile|m[oó]vil|ios|android|expo|native|nativ|camera|c[aá]mara|toast|swipe|gps|geoloc|signature|firma|ocr|huella|fingerprint|facial"),
 ("Formularios y campos",r"form|field|campo|input|validaci|validat|required|select"),
 ("Notificaciones y correo",r"notif|mail|correo|alert|cron|email|sms|whatsapp"),
 ("Diseño y UI",r"\bui\b|style|theme|design|dise[nñ]o|responsive|logo|layout|font|icon|color|css|modal|redesign|view|vista|screen|button|label|toast"),
 ("Infra y DevOps",r"docker|railway|deploy|\bci\b|build|env|config|gitignore|workflow|nginx|pipeline|release|version|dependenc|upgrade|migrat.*framework|package|lint|husky"),
 ("Base de datos",r"migrat|sql|table|tabla|soft delete|seed|index|query|schema|column|relation|database|typeorm|mysql|postgres"),
 ("Correcciones menores",r"fix|correc|bug|error|typo|adjust|ajust|update|actualiz|restore|revert|remove|delete|clean")]
THEMES=[(n,re.compile(p,re.I)) for n,p in THEMES]
def theme_of(m):
    for n,rx in THEMES:
        if rx.search(m): return n
    return "Otros"
STOP=set("the a an and or of to in on for with from at by is are be as it this that into per add added adds new use used using update updated fix fixed feat chore para con por los las del que una uno uns the and when only not all any via has have make made allow allowed after before also more less than then else null undefined true false handling enhance improve implement change handle ensure proper readability formatting better code logic method methods support include includes including views view page pages some other same these those their there when where which while should would could about make makes making ajustes cambios nuevo nueva mejoras mejora para sin sobre cada entre como desde hasta este esta estos esas solo todos todas ser son fue era ya los las del al un en el la de y a o se su sus lo le les mas más menos ver get set remove delete fixes correction correcciones".split())
def toks(m): return [w for w in re.findall(r"[a-záéíóúñü]{4,}",clean(m).lower()) if w not in STOP]
def analyse(cs):
    ls=C.Counter();st=C.Counter();th=C.Counter();ex={};wd=C.Counter();add=dele=0
    for c in cs:
        o=FILES.get(c["sha"],{"files":[]}); langs=set(); seen=set()
        add+=sum(f["a"] for f in o["files"] if not NOISE.search(f["f"])); dele+=sum(f["d"] for f in o["files"] if not NOISE.search(f["f"]))
        for f in o["files"]:
            if NOISE.search(f["f"]): continue
            l=lang_of(f["f"])
            if l: ls[l]+=1
        blob="\n".join(f["f"] for f in o["files"]); low=c["msg"].lower()
        for name,prx,mrx in STACK:
            if prx.search(blob) or mrx.search(low): st[name]+=1
        t=theme_of(clean(c["msg"])); th[t]+=1
        if t not in("Correcciones menores","Otros"): ex.setdefault(t,[]).append(clean(c["msg"]))
        for w in set(toks(c["msg"])): wd[w]+=1
    exs={t:sorted(set(v),key=lambda x:abs(len(x)-62))[:3] for t,v in ex.items()}
    return dict(langs=dict(ls.most_common(8)),stack=dict(st.most_common(9)),themes=[[t,n,exs.get(t,[])] for t,n in th.most_common(8)],
      words=wd.most_common(40),add=add,dele=dele,files=sum(len([f for f in FILES.get(c["sha"],{"files":[]})["files"]]) for c in cs))
for w in people: people[w].update(analyse([c for c in commits if c["who"]==w]))
ALL=analyse(commits)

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
  months=[months[i] for i in range(1,13)],days={k:dict(v) for k,v in days.items()},people=people,types=dict(words.most_common(8)),typedTotal=sum(words.values()),rawTotal=RAW_TOTAL,all=ALL,
  activeDays=len(days)))
json.dump(out,open("data.json","w",encoding="utf-8"),ensure_ascii=False)
print(json.dumps({k:v for k,v in out["tickets"].items() if k!="days"},ensure_ascii=False,indent=0)[:2500])
print(json.dumps({k:v for k,v in out["commits"].items() if k not in("days","people")}))
for w,p in people.items(): print(w,{k:v for k,v in p.items() if k not in("days","hours","wd")})
