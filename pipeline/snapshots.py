import subprocess,hashlib,json,sys,time
R='pga'
def g(*a,check=False):
    return subprocess.run(['git','-C',R,*a],capture_output=True,text=True,errors='replace').stdout
services=["Facebook","Instagram","Threads","WhatsApp","TikTok","Twitter","X","YouTube","Snapchat","Reddit","LinkedIn","Pinterest","Spotify","Twitch","Telegram","Bluesky","Discord","Tumblr","Quora","TruthSocial","BeReal","Mastodon"]
dates=["2022-09-30","2023-03-31","2023-09-30","2024-03-31","2024-09-30","2025-03-31","2025-09-30","2026-03-31","2026-12-16"]
out=[];seen={};t0=time.time();nblob=0
for sv in services:
    path=f"{sv}/Privacy Policy.md"
    if not g('ls-tree','HEAD',path).strip() and not g('log','--oneline','-1','--',path).strip(): continue
    prev=None
    for d in dates:
        rev=g('rev-list','-1',f'--before={d} 23:59','HEAD','--',path).strip()
        if not rev: continue
        blob=g('rev-parse',f'{rev}:{path}').strip()
        if not blob: continue
        if blob==prev:
            out.append(f"\n=== {sv} | Privacy Policy | as of {d} | UNCHANGED since previous snapshot ==="); continue
        if blob in seen:
            out.append(f"\n=== {sv} | Privacy Policy | as of {d} | SAME TEXT AS {seen[blob]} ==="); prev=blob; continue
        txt=g('show',blob); nblob+=1
        seen[blob]=f"{sv} {d}"; prev=blob
        out.append(f"\n=== {sv} | Privacy Policy | as of {d} ===\n{txt.strip()}\n")
    print(sv,'ok',round(time.time()-t0),'s blobs',nblob,flush=True)
s=''.join(out); open('xplat.txt','w').write(s)
print('chars',len(s),'~tokens',len(s)//4)
