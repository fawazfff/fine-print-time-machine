"""Fine Print Time Machine: ask Savant cross-platform questions over ALL policies in one request,
then verify every quote against the exact platform it was attributed to, then have a second pass judge
whether the quotes really support the claim. Only supported claims are published."""
import json,re,time,sys,os,requests
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(HERE,'..','data')
RAW=open(os.path.join(DATA,'policies_snapshots.txt')).read()
os.makedirs(os.path.join(DATA,'raw'),exist_ok=True)
API="https://api.subq.ai/v1/responses"; MODEL="subq-savant-1.4"
HDR={"Authorization":"Bearer "+os.environ["SUBQ_API_KEY"]} if os.environ.get("SUBQ_API_KEY") else {}
def norm(s):
    s=re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',s); s=re.sub(r'[“”]','"',re.sub(r'[‘’]',"'",s)); s=re.sub(r'[*_#>`|\\]','',s)
    return re.sub(r'\s+',' ',s).strip().lower()
SNAPSHOTS={}
for sec in re.split(r'(?m)^=== ',RAW)[1:]:
    head,_,body=sec.partition(' ===')
    parts=head.split(' | ')
    if len(parts) >= 3:
        platform=parts[0].strip().lower()
        date_match=re.search(r'as of (\\d{4}-\\d{2}-\\d{2})',head)
        if date_match:
            SNAPSHOTS[(platform,date_match.group(1))]=norm(body)
ALIAS={'meta (facebook)':'facebook','meta':'facebook','truth social':'truthsocial'}
INTRO="""Above are the privacy policies of 21 social media and consumer platforms, captured every six months from September 2022 to December 2026. Each block starts with '=== <platform> | Privacy Policy | as of <date> ===' (some say UNCHANGED or SAME TEXT).
"""
TASK="""Task: find cross-platform findings about: __T__.
STRICT RULES: (1) Every statement in headline and insight must be directly supported by the quotes you give. (2) Do not say 'every', 'all', 'most', 'first', 'rare' or give causes unless the quotes show it. (3) Name only platforms from the list above. (4) Give 3 to 5 evidence quotes from DIFFERENT platforms, copied EXACTLY from that platform's text (under 35 words), with the snapshot date of the block they come from. (5) Prefer specific, surprising, concrete findings or sharp contrasts between platforms.
Return ONLY a JSON array of up to 5 findings: {"headline": short sentence, "insight": 2 sentences for an ordinary user, "evidence": [{"platform": name, "as_of": date, "quote": exact words}]}"""
THEMES={
"ai_training":"using user content, posts, photos, listening history or other data to train or improve AI and machine-learning models",
"ai_chats":"what platforms say they collect or keep when you use their AI features, chatbots, prompts and AI-generated content",
"face_biometrics":"face scans, facial recognition, selfies, voiceprints or other biometric data, including for age checks and account recovery",
"location":"precise or approximate location data: how it is collected, from which sources, and what it is used for",
"children_teens":"children and teenagers: minimum ages, defaults for minors, parental controls and special rules for under-18s",
"sharing_selling":"sharing, selling or disclosing user data to advertisers, data brokers, partners and group companies",
"retention_deletion":"how long data is kept, what happens when you delete content or an account, and anything kept after deletion",
"government_requests":"law enforcement and government requests for user data, preservation orders and transparency",
"transfers_legal_basis":"international data transfers and the legal basis relied on for processing (consent, legitimate interests, contract)",
"opt_outs":"which controls users get to opt out, object or limit processing, and where those controls are hard to find or limited",
"sensitive_data":"sensitive data such as health, religion, political views, sexual orientation, race or financial data",
"paid_tiers":"paid or ad-free subscription tiers and how they change data use or advertising",
"inferences_profiling":"profiling, inferences, interest categories and predictions platforms make about users",
"other_people":"data about people who are not users: contacts uploaded, tagged people, address books, and third-party sources",
}
def post(prompt,maxout,tries=10,tag=''):
    for a in range(tries):
        b={"model":MODEL,"input":prompt,"reasoning":{"effort":"low"},"max_output_tokens":maxout*(2 if a>2 else 1),"stream":True}
        out=[]
        try:
            with requests.post(API,json=b,headers=HDR,timeout=(30,1800),stream=True) as r:
                r.encoding='utf-8'
                if r.status_code!=200: time.sleep(25+10*a); continue
                for line in r.iter_lines(decode_unicode=True):
                    if not line.startswith('data:'):continue
                    try:e=json.loads(line[5:])
                    except:continue
                    if e.get('type')=='response.output_text.delta': out.append(e['delta'])
        except Exception: time.sleep(15); continue
        if ''.join(out).strip(): return ''.join(out)
    return ''
def parse(o,arr=True):
    m=re.search(r'\[.*\]' if arr else r'\{.*\}',o,re.S)
    if not m: return None
    try: return json.loads(m.group(0))
    except: return None
def scoped(e):
    p=e.get('platform','').strip().lower()
    p=ALIAS.get(p,p)
    as_of=str(e.get('as_of','')).strip()
    if not re.fullmatch(r'\\d{4}-\\d{2}-\\d{2}',as_of): return False
    snapshot=SNAPSHOTS.get((p,as_of))
    quote=norm(e.get('quote',''))
    return bool(snapshot) and len(quote)>12 and quote in snapshot

def stage1(name):
    s=time.time(); o=post(RAW+"\n\n"+INTRO+TASK.replace('__T__',THEMES[name]),24000)
    open(os.path.join(DATA,'raw',name+'.txt'),'w').write(o)
    items=parse(o) or []
    for f in items:
        f['theme']=name
        for e in f.get('evidence',[]): e['scoped']=scoped(e)
        f['scoped_ok']=sum(e['scoped'] for e in f.get('evidence',[]))
    print(name,'stage1',round(time.time()-s),'s',len(items),'items',flush=True); return items
JP="""You are a strict fact-checker. A claim was written about social-media privacy policies, with quotes as evidence.
HEADLINE: {h}
INSIGHT: {i}
EVIDENCE:
{ev}
Judge ONLY from these quotes. Return ONLY JSON: {{"supported": "yes"|"partly"|"no", "unsupported_parts": short text or "", "safe_headline": headline fully supported by the quotes, "safe_insight": 2 plain sentences stating only what the quotes show. Do NOT comment on what the quotes lack or do not say, and do not mention the quotes themselves, "interesting": 1-5 (how surprising or useful to an ordinary user)}}"""
def stage2(f):
    ev='\n'.join(f"- {e['platform']} ({e['as_of']}): {e['quote']}" for e in f['evidence'] if e['scoped'])
    if f['scoped_ok']<2: f['judge']={'supported':'no','why':'too few scoped quotes'}; return f
    o=post(JP.format(h=f['headline'],i=f['insight'],ev=ev),8000,tries=5)
    f['judge']=parse(o,False) or {'supported':'error'}; return f
if __name__=='__main__':
    args=[a for a in sys.argv[1:] if not a.startswith('--')]
    names=args or list(THEMES)
    T=time.time()
    if '--rejudge' in sys.argv:
        s1=[]
        for name in names:
            fp=os.path.join(DATA,'raw',name+'.txt')
            items=parse(open(fp).read()) if os.path.exists(fp) else []
            for f in items or []:
                f['theme']=name
                for e in f.get('evidence',[]): e['scoped']=scoped(e)
                f['scoped_ok']=sum(e['scoped'] for e in f.get('evidence',[]))
            s1.append(items or [])
    else:
        with ThreadPoolExecutor(2) as ex: s1=list(ex.map(stage1,names))
    flat=[f for l in s1 for f in l]
    with ThreadPoolExecutor(6) as ex: flat=list(ex.map(stage2,flat))
    final=[]
    for f in flat:
        j=f.get('judge',{})
        if j.get('supported') in('yes','partly') and f['scoped_ok']>=2 and j.get('safe_headline'):
            final.append({'theme':f['theme'],'headline':j['safe_headline'],'insight':j['safe_insight'],'interesting':j.get('interesting'),'judge':j['supported'],
                          'original_headline':f['headline'],'unsupported_parts':j.get('unsupported_parts',''),
                          'evidence':[{k:e[k] for k in('platform','as_of','quote')} for e in f['evidence'] if e['scoped']],'evidence_dropped':sum(1 for e in f['evidence'] if not e['scoped'])})
    json.dump(final,open(os.path.join(DATA,'findings.json'),'w'),indent=1)
    json.dump({'candidates':len(flat),'dropped':len(flat)-len(final)},open(os.path.join(DATA,'run_meta.json'),'w'))
    print('DONE',round(time.time()-T),'s candidates',len(flat),'published',len(final),flush=True)
