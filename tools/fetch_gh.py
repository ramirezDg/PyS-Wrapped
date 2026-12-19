import json, subprocess
ORG="Proyectos-y-Soluciones-T-I"
REPOS=["tu-informe","fiscalizacion","ayudando-v2","ayudando","medicion-obras","ijuridica","sai-superior","emergencias"]
def api(path,jq):
    p=subprocess.run(["gh","api","--paginate",path,"--jq",jq],capture_output=True,text=True,encoding="utf-8")
    return p.stdout if p.returncode==0 else ""
out={"runs":[],"branches":{}}
for r in REPOS:
    t=api(f"repos/{ORG}/{r}/actions/runs?per_page=100&created=%3E2026-01-01",'.workflow_runs[]|[.name,.conclusion,.created_at,.run_started_at,.updated_at,.event,.head_branch]|@json')
    n=0
    for line in t.splitlines():
        if line.strip():
            a=json.loads(line); out["runs"].append({"repo":r,"wf":a[0],"res":a[1],"created":a[2],"start":a[3],"end":a[4],"event":a[5],"branch":a[6]}); n+=1
    b=api(f"repos/{ORG}/{r}/branches?per_page=100",'.[].name')
    out["branches"][r]=len([x for x in b.splitlines() if x.strip()])
    print(r,"runs",n,"branches",out["branches"][r])
json.dump(out,open("gh.json","w",encoding="utf-8"),ensure_ascii=False)
