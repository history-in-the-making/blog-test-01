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
    custom=re.search(r'<meta\s+name=["\']x-post["\']\s+content="([^"]*)"',source,re.I)
    en=key.startswith('trend-en/')
    if custom:
        value=html.unescape(custom.group(1)).strip()
        if value:
            if not en:
                for a,b in [('している','してる'),('されている','されてる'),('という','って'),('。','\n'),('、',' ')]:
                    value=value.replace(a,b)
            return value.strip()[:110]
    return None
def thumbnail(key,title):
    from PIL import Image, ImageDraw, ImageFont
    import io, glob
    site=key.split('/')[0]
    label,color={'hololive':('HOLOLIVE NEWS','#087e99'),'nijisanji':('NIJISANJI NEWS','#6544a5'),'trend-ja':('急上昇速報','#a83249'),'trend-en':('TREND NEWS','#245e99')}.get(site,('ネット文化史','#386b4d'))
    fonts=glob.glob('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
    font=fonts[0] if fonts else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    im=Image.new('RGB',(1200,630),'#101827')
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1200,16),fill=color)
    d.rounded_rectangle((64,60,1136,145),radius=16,fill=color)
    d.text((90,78),label,font=ImageFont.truetype(font,42),fill='white')
    ft=ImageFont.truetype(font,55)
    lines=[]
    line=''
    for ch in title:
        if d.textlength(line+ch,font=ft)>1040:
            lines.append(line)
            line=ch
        else:
            line+=ch
    if line: lines.append(line)
    if len(lines)>5: lines=lines[:5]; lines[-1]=lines[-1][:-2]+'…'
    for i,line in enumerate(lines):
        d.text((80,185+i*73),line,font=ft,fill='white')
    d.text((80,570),'みお＠トレ速',font=ImageFont.truetype(font,26),fill='#aebbd0')
    buf=io.BytesIO()
    im.save(buf,format='JPEG',quality=85,optimize=True)
    return buf.getvalue()
def upload_thumbnail(host,session,key,title):
    data=thumbnail(key,title)
    req=urllib.request.Request(host+'/xrpc/com.atproto.repo.uploadBlob',data=data,headers={'Authorization':'Bearer '+session['accessJwt'],'Content-Type':'image/jpeg'})
    with urllib.request.urlopen(req,timeout=30) as response:
        blob=json.load(response)['blob']
    return blob
def main():
    handle=os.environ.get('BSKY_HANDLE')
    password=os.environ.get('BSKY_APP_PASSWORD')
    if not handle or not password:
        print('Bluesky credentials required')
        return
    state=Path('analytics/bsky-announced.json')
    seen=set(json.loads(state.read_text()) if state.exists() else [])
    candidates=[]
    for site in ('trend-ja','trend-en','hololive','nijisanji',''):
        page=Path(site,'index.html').read_text()
        for path,title in re.findall(r'<a\s+href="(posts/[^"]+\.html)"[^>]*>(.*?)</a>',page,re.S):
            key=str(Path(site,path))
            if key not in seen and key not in {k for k,t in candidates} and Path(key).is_file():
                candidates.append((key,html.unescape(re.sub('<[^>]+>','',title)).strip()))
    candidates=[(key,title) for key,title in candidates if caption(key,title)]
    if not candidates: return
    session=request('https://bsky.social/xrpc/com.atproto.server.createSession',{'identifier':handle,'password':password},'')
    host=next((v['serviceEndpoint'] for v in session.get('didDoc',{}).get('service',[]) if v.get('id')=='#atproto_pds'),'https://bsky.social')
    for key,title in candidates[:4]:
        url='https://history-in-the-making.github.io/blog-test-01/'+key
        url += '?utm_source=bluesky&utm_medium=social&utm_campaign=article_announcement'
        tags={'hololive':['ホロライブ'],'nijisanji':['にじさんじ'],'trend-ja':['ニュース'],'trend-en':['News']}.get(key.split('/')[0],['ネット文化'])
        prefix=caption(key,title)[:max(0,299-len(url))]+'\n'
        record={'$type':'app.bsky.feed.post','text':prefix+url,'createdAt':datetime.now(timezone.utc).isoformat(),'langs':['en' if key.startswith('trend-en/') else 'ja'],'tags':tags,'facets':[{'index':{'byteStart':len(prefix.encode()),'byteEnd':len((prefix+url).encode())},'features':[{'$type':'app.bsky.richtext.facet#link','uri':url}]}]}
        external={'uri':url,'title':title[:300],'description':caption(key,title) or title[:300]}
        try:
            external['thumb']=upload_thumbnail(host,session,key,title)
        except Exception as exc:
            print('Thumbnail unavailable; posting link card:',type(exc).__name__)
        record['embed']={'$type':'app.bsky.embed.external','external':external}
        request(host+'/xrpc/com.atproto.repo.createRecord',{'repo':session['did'],'collection':'app.bsky.feed.post','record':record},'Bearer '+session['accessJwt'])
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
