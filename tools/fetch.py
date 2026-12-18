import subprocess, json, sys
O="Proyectos-y-Soluciones-T-I"
def gh(path):
    out=subprocess.run(["gh","api",path,"--paginate","--jq",
      '.[] | {sha:.sha,login:.author.login,name:.commit.author.name,email:.commit.author.email,date:.commit.author.date,msg:(.commit.message|split("\n")[0]),parents:(.parents|length)}'],
      capture_output=True,text=True,encoding="utf-8")
    if out.returncode: print("ERR",path,out.stderr[:200],file=sys.stderr); return []
    return [json.loads(l) for l in out.stdout.splitlines() if l.strip()]
def branches(r):
    out=subprocess.run(["gh","api",f"repos/{O}/{r}/branches","--paginate","--jq",".[].name"],capture_output=True,text=True,encoding="utf-8")
    return out.stdout.split()
plan={"tu-informe":["feat/development"],"fiscalizacion":["main"],"ayudando-v2":["development"],
"ayudando":["fingerprintFacialRecognition"],"medicion-obras":["main"],"ijuridica":"ALL",
"sai-superior":["main"],"emergencias":["test"]}
res={}
for r,bs in plan.items():
    if bs=="ALL": bs=branches(r)
    seen={}
    for b in bs:
        for c in gh(f"repos/{O}/{r}/commits?sha={b}&since=2025-12-01T00:00:00Z&per_page=100"):
            if c["sha"] not in seen: c["branch"]=b; seen[c["sha"]]=c
    res[r]=list(seen.values()); print(r,len(bs),"branches",len(seen),"commits")
json.dump(res,open("raw.json","w",encoding="utf-8"))
