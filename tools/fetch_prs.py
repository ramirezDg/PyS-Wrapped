import json, subprocess
ORG="Proyectos-y-Soluciones-T-I"
REPOS=["tu-informe","fiscalizacion","ayudando-v2","ayudando","medicion-obras","ijuridica","sai-superior","emergencias"]
out=[]
for r in REPOS:
    p=subprocess.run(["gh","pr","list","--repo",f"{ORG}/{r}","--state","all","--limit","2000","--json",
        "number,author,createdAt,mergedAt,closedAt,state,additions,deletions,changedFiles,reviews,comments,baseRefName,headRefName,title,isDraft"],
        capture_output=True,text=True,encoding="utf-8")
    if p.returncode: print(r,"ERR",p.stderr[:200]); continue
    d=json.loads(p.stdout); n=0
    for x in d:
        if not x["createdAt"].startswith("2026"): continue
        n+=1
        out.append({"repo":r,"n":x["number"],"author":(x["author"] or {}).get("login"),"created":x["createdAt"],"merged":x["mergedAt"],"closed":x["closedAt"],
          "state":x["state"],"add":x["additions"],"del":x["deletions"],"files":x["changedFiles"],"base":x["baseRefName"],"head":x["headRefName"],"title":x["title"],
          "reviews":[{"u":(v["author"] or {}).get("login"),"s":v["state"],"t":v["submittedAt"]} for v in x["reviews"]],
          "comments":[(c["author"] or {}).get("login") for c in x["comments"]]})
    print(r,len(d),"->",n)
json.dump(out,open("prs.json","w",encoding="utf-8"),ensure_ascii=False)
print(len(out))
