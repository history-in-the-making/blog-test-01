import os, json, re, base64, urllib.request, urllib.parse, subprocess, html
from pathlib import Path
from datetime import datetime, timezone
def request(url, data, auth, form=False):
    body=urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    req=urllib.request.Request(url, data=body, headers={'Authorization':auth,'Content-Type':'application/x-www-form-urlencoded' if form else 'application/json'})
    with urllib.request.urlopen(req,timeout=30) as response:
        return json.load(response)
def caption(key,title):
    source=Path(key).read_text()
    custom=re.search(r'<meta\s+name="x-post"\s+content="([^"]*)"',source)
    if custom: return html.unescape(custom.group(1))[:110]
    paragraphs=re.findall(r'<p(?:\s[^>]*)?>(.*?)</p>',source,re.S)
    for p in paragraphs:
        p=html.unescape(re.sub('<[^>]+>','',p)).strip()
        if len(p)>35:
            sentence=re.split(r'(?<=。)|(?<=！)|(?<=？)',p)[0]
            if len(sentence)<=100: return sentence
    return title[:110]
def main():
    for key in ('X_CLIENT_ID','X_CLIENT_SECRET','X_REFRESH_TOKEN','GH_TOKEN'):
        if not os.environ.get(key): raise SystemExit('Missing configuration: '+key)
    state=Path('analytics/x-announced.json')
    seen=set(json.loads(state.read_text()) if state.exists() else [])
    candidates=[]
    for site in ('trend-ja','trend-en','hololive','nijisanji',''):
        page=Path(site,'index.html').read_text()
        for path,title in re.findall(r'<a\s+href="(posts/[^"]+\.html)"[^>]*>(.*?)</a>',page,re.S):
            key=str(Path(site,path))
            if key not in seen and key not in {k for k,t in candidates}:
                candidates.append((key,html.unescape(re.sub('<[^>]+>','',title)).strip()))
    if not state.exists():
        # Establish a baseline rather than posting the entire archive.
        seen.update(k for k,t in candidates)
        save(state,seen)
        return
    if not candidates: return
    basic=base64.b64encode((os.environ['X_CLIENT_ID']+':'+os.environ['X_CLIENT_SECRET']).encode()).decode()
    token=request('https://api.x.com/2/oauth2/token',{'grant_type':'refresh_token','refresh_token':os.environ['X_REFRESH_TOKEN']},'Basic '+basic,True)
    refresh=token.get('refresh_token')
    if refresh:
        subprocess.run(['gh','secret','set','X_REFRESH_TOKEN','--repo','history-in-the-making/blog-test-01'],input=refresh,text=True,check=True,stdout=subprocess.DEVNULL)
    for key,title in candidates[:4]:
        url='https://history-in-the-making.github.io/blog-test-01/'+key
        request('https://api.x.com/2/tweets',{'text':caption(key,title)+'\n'+url},'Bearer '+token['access_token'])
        seen.add(key)
        save(state,seen)
def save(state,seen):
    state.parent.mkdir(exist_ok=True)
    state.write_text(json.dumps(sorted(seen),ensure_ascii=False,indent=2)+'\n')
    subprocess.run(['git','config','user.name','github-actions[bot]'],check=True)
    subprocess.run(['git','config','user.email','41898282+github-actions[bot]@users.noreply.github.com'],check=True)
    subprocess.run(['git','add',str(state)],check=True)
    subprocess.run(['git','commit','-m','Record X announcement state'],check=True)
    subprocess.run(['git','pull','--rebase'],check=True)
    subprocess.run(['git','push'],check=True)
if __name__=='__main__': main()
