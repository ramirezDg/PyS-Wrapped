import json, statistics as st
from datetime import datetime
P=json.load(open('prs.json',encoding='utf-8')); G=json.load(open('gh.json',encoding='utf-8')); D=json.load(open('data.json',encoding='utf-8'))
NAME={'ramirezDg':'Daniel','Doandres':'Cristian','Mafe03':'Mafe','xbedoya':'Ximena'}
pt=lambda s:datetime.fromisoformat(s.replace('Z','+00:00'))
merged=[x for x in P if x['merged']]
mins=sorted((pt(x['merged'])-pt(x['created'])).total_seconds()/60 for x in merged)
by_month=[0]*12
for x in P: by_month[int(x['created'][5:7])-1]+=1
by_author={}
for x in P:
    n=NAME.get(x['author'],x['author']); a=by_author.setdefault(n,{'n':0,'merged':0,'add':0,'del':0}); a['n']+=1; a['merged']+=1 if x['merged'] else 0; a['add']+=x['add']; a['del']+=x['del']
base={}
for x in P:
    k={'testing':'testing','development':'development'}.get(x['base'],'main / producción'); base[k]=base.get(k,0)+1
repos={}
for x in P: repos[x['repo']]=repos.get(x['repo'],0)+1
size=sorted(x['add']+x['del'] for x in P)
reviewed=sum(1 for x in P if x['reviews'] or x['comments'])
pr={'total':len(P),'merged':len(merged),'closed':sum(1 for x in P if x['state']=='CLOSED'),'open':sum(1 for x in P if x['state']=='OPEN'),
 'medMin':round(st.median(mins),1),'under1h':sum(1 for m in mins if m<=60),'over1d':sum(1 for m in mins if m>1440),
 'add':sum(x['add'] for x in P),'del':sum(x['del'] for x in P),'medSize':int(st.median(size)),'files':sum(x['files'] for x in P),
 'byMonth':by_month,'byAuthor':by_author,'byBase':dict(sorted(base.items(),key=lambda kv:-kv[1])),'byRepo':dict(sorted(repos.items(),key=lambda kv:-kv[1])),
 'firstPR':min(x['created'] for x in P)[:10],'flowStart':min(x['created'] for x in P if x['created'][5:7]>='10')[:10],'reviewed':reviewed,'reviews':sum(len(x['reviews']) for x in P),'comments':sum(len(x['comments']) for x in P)}
R=[r for r in G['runs'] if r['res']!='skipped']
wf={}
for r in R:
    w=wf.setdefault(r['wf'],{'n':0,'ok':0,'fail':0,'cancel':0}); w['n']+=1
    w['ok']+= r['res']=='success'; w['fail']+= r['res']=='failure'; w['cancel']+= r['res']=='cancelled'
wfl=sorted(({'name':k,**v} for k,v in wf.items()),key=lambda w:-w['n'])
dep=wf.get('Deploy web',{'n':0,'ok':0})
ci={'runs':len(R),'skipped':sum(1 for r in G['runs'] if r['res']=='skipped'),'ok':sum(w['ok'] for w in wfl),'fail':sum(w['fail'] for w in wfl),'cancel':sum(w['cancel'] for w in wfl),
 'workflows':wfl,'deploys':dep['n'],'deploysOk':dep['ok'],'since':min(r['created'] for r in R if r['created'][:4]=='2026' and r['created'][5:7]>='10')[:10]}
D['gh']={'pr':pr,'ci':ci,'branches':dict(sorted(G['branches'].items(),key=lambda kv:-kv[1])),'branchTotal':sum(G['branches'].values())}
json.dump(D,open('data.json','w',encoding='utf-8'),ensure_ascii=False)
print(json.dumps(D['gh'],ensure_ascii=False)[:1800])
