from pathlib import Path
import re
loader='<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5062353308548156" crossorigin="anonymous"></script>'
ad='<!-- article-ad --><style>.article-ad:has(ins[data-ad-status="unfilled"]),.article-ad:has(ins[data-ad-status="unfill-optimized"]){display:none!important}</style><div class="article-ad" style="margin:32px 0;clear:both"><ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-5062353308548156" data-ad-slot="3700610152" data-ad-format="auto" data-full-width-responsive="true"></ins><script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div><!-- /article-ad -->'
for p in Path('.').rglob('*.html'):
    if 'posts' not in p.parts or '.git' in p.parts: continue
    s=p.read_text(encoding='utf-8')
    original=s
    s=re.sub(r'<!-- article-ad -->.*?<!-- /article-ad -->','',s,flags=re.S)
    if 'ca-pub-5062353308548156' not in s:
        s=re.sub(r'<head[^>]*>',lambda m:m.group()+loader,s,count=1,flags=re.I)
    matches=list(re.finditer(r'<h2\b[^>]*>',s,re.I))
    for m in reversed(matches[1:]):
        s=s[:m.start()]+ad+s[m.start():]
    end=re.search(r'</article\s*>',s,re.I) or re.search(r'</main\s*>',s,re.I)
    if end: s=s[:end.start()]+ad+s[end.start():]
    else: continue
    if s!=original: p.write_text(s,encoding='utf-8')
