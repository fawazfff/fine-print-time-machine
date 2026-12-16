import json,os,re
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'..')
data=json.load(open(os.path.join(R,'data','findings.json')))
meta=json.load(open(os.path.join(R,'data','run_meta.json'))) if os.path.exists(os.path.join(R,'data','run_meta.json')) else {}
snaps=open(os.path.join(R,'data','policies_snapshots.txt')).read()
nsnap=len(re.findall(r'(?m)^=== .* \| as of \d{4}-\d\d-\d\d ===$',snaps)); plats=len(set(re.findall(r'(?m)^=== (.*?) \| Privacy',snaps)))
TH={"ai_training":"AI training","ai_chats":"AI chats & prompts","face_biometrics":"Faces & biometrics","location":"Location","children_teens":"Kids & teens","sharing_selling":"Sharing & selling","retention_deletion":"Keeping & deleting","government_requests":"Government requests","transfers_legal_basis":"Transfers & legal basis","opt_outs":"Opt-outs","sensitive_data":"Sensitive data","paid_tiers":"Paid tiers","inferences_profiling":"Profiling","other_people":"Data on other people"}
stats={"platforms":plats,"snapshots":nsnap,"tokens":len(snaps)//4,"quotes":sum(len(f['evidence']) for f in data),
 "candidates":meta.get('candidates',len(data)),"rewritten":sum(1 for f in data if f.get('original_headline')!=f.get('headline')),"names":sorted(set(re.findall(r'(?m)^=== (.*?) \| Privacy',snaps))),"dropped":meta.get('dropped',0)}
t=open(os.path.join(R,'site','template.html')).read()
t=t.replace('__DATA__',json.dumps(data)).replace('__STATS__',json.dumps(stats)).replace('__THEMES__',json.dumps(TH))
open(os.path.join(R,'site','index.html'),'w').write(t); print('built',len(data),'findings',stats)
