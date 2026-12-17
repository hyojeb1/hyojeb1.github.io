"""Read-only wiki renderer. The public export holds every document except those marked `공개: 아니오`."""
from collections import defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
from html import escape as e, unescape
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'mistune-3.4.0-py3-none-any.whl'))
import mistune
import yaml

@dataclass
class Doc:
    title: str
    domain: str
    kind: str
    body: str
    date: str = ''
    files: dict = field(default_factory=dict)  # 끼워 넣은 그림 이름 → 원본 경로

def read_docs(root, public=False, omit=None):
    """public이면 `공개: 아니오` 문서와 관리 문서를 뺀다. 공개 문서에 금지어가 있으면 멈춘다."""
    source = root / '위키'
    if source.is_symlink() or source.is_junction() or not source.is_dir():
        raise ValueError('위키 폴더를 확인하세요.')
    banned = []
    words = root / '도구' / '공개 금지어.txt'
    if public and words.is_file():
        banned = [w.strip() for w in words.read_text('utf-8-sig').splitlines() if w.strip() and not w.startswith('#')]
    docs = {}
    for path in source.glob('*.md'):
        title = path.stem
        if path.is_symlink() or path.resolve().parent != source.resolve():
            raise ValueError('외부 파일 참조')
        body = path.read_bytes().decode('utf-8-sig').replace('\r\n','\n')
        meta = {}
        if body.startswith('---\n'):
            meta_text, body = body[4:].split('\n---\n', 1)
            meta = yaml.safe_load(meta_text) or {}
        if public:
            if title in ('기록','목록','용어집','AGENTS','CLAUDE'):
                if meta.get('공개') in ('예', True):
                    raise ValueError('공개 제외 문서')
                continue
            if meta.get('공개') in ('아니오', False):
                continue
            if meta.get('종류') not in ('자료','개념','구분') or not meta.get('도메인'):
                raise ValueError(f'분류 누락: {title}')
            hit = [w for w in banned if w in title or w in body]
            if hit:
                raise ValueError(f'공개 금지어: {title}')
        for line in (omit or {}).get(title,[]):
            # 지정한 줄이 정확히 한 번 있어야 뺀다.
            if body.count(line+'\n') != 1:
                raise ValueError(f'뺄 줄 확인 필요: {title}')
            body = body.replace(line+'\n','')
        body = re.sub(r'\A\s*# [^\n]*\n','',body,count=1)
        docs[title] = Doc(title,meta.get('도메인','공통'),meta.get('종류','관리'),body,str(meta.get('수집일','')))
    if not docs:
        raise ValueError('공개 목록 또는 문서 누락')
    attach = (root/'원본'/'첨부').resolve()
    found = {}
    for d in docs.values():
        for name in re.findall(r'!\[\[([^\]|\n]+)',d.body):
            if not found:
                for p in attach.rglob('*'):
                    if p.is_file() and p.resolve().is_relative_to(attach):
                        found.setdefault(p.name,[]).append(p)
            if len(found.get(name,[])) > 1:
                raise ValueError(f'첨부 이름 중복: {name}')
            if name in found:
                d.files[name] = found[name][0]
    return docs

def glossary(body):
    entries = re.findall(r'^### (.+?)\n(.*?)(?=^## |\Z|^### )',body,re.M|re.S)
    if len(dict(entries)) != len(entries):
        raise ValueError('중복 표제어')
    return dict(entries)

def plain(html):
    return unescape(re.sub('<[^>]+>', '', html)).strip()

def url(title):
    return 'w/' + quote(title,safe='') + '/'

def wiki_links(md):
    def parse(inline, match, state):
        state.append_token(dict(type='wiki',raw=match[0][2:-2]))
        return match.end()
    md.inline.register('wiki',r'\[\[[^\]\n]+\]\]',parse,before='link')
    def embed(inline, match, state):
        state.append_token(dict(type='embed',raw=match[0][3:-2]))
        return match.end()
    md.inline.register('embed',r'!\[\[[^\]\n]+\]\]',embed,before='wiki')

class Render(mistune.HTMLRenderer):
    def __init__(self, title, docs, backlinks, strict):
        super().__init__(escape=True)
        self.title, self.docs, self.backlinks, self.strict = title, docs, backlinks, strict
        self.toc, self.fragments = [], []
        self.ids, self.embeds, self.mermaid = set(), set(), {}

    def block_code(self,code,info=None):
        if (info or '').strip() != 'mermaid':
            return super().block_code(code,info)
        key = 'mermaid-'+sha256(code.encode()).hexdigest()[:12]
        self.mermaid[key] = code
        return f'<figure class="mermaid">\0{key}\0</figure>\n'

    def block_quote(self,text):
        # 옵시디언 callout: > [!type]± 제목. 접기 표시가 있으면 details로 열거나 닫는다.
        m = re.match(r'<p>\[!([\w-]+)\]([+-]?)[ \t]*(.*?)(\n|</p>\n?)',text,re.S)
        if not m:
            return super().block_quote(text)
        kind,fold,title,end = m.groups()
        body = ('<p>' if end=='\n' else '')+text[m.end():]
        title = title or e(kind.capitalize())
        if fold:
            return f'<details class="callout"{" open" if fold=="+" else ""}><summary>{title}</summary>{body}</details>\n'
        return f'<div class="callout" role="note"><p class="callout-title">{title}</p>{body}</div>\n'

    def embed(self,raw):
        name,_,width = raw.replace(r'\|','|').partition('|')
        if name not in self.docs[self.title].files:
            if self.strict:
                raise ValueError(f'첨부 확인 필요: {name}')
            return e(name)
        self.embeds.add(name)
        size = f' width="{width}"' if width.isdecimal() else ''
        return f'<img class="icon" src="../../a/{quote(name)}" alt="{e(Path(name).stem)}"{size}>'

    def heading(self,text,level,**kw):
        label = plain(text)
        key = label
        i = 1
        while key in self.ids:
            i += 1
            key = f'{label}-{i}'
        self.ids.add(key)
        self.toc.append((level,key,label))
        level = max(2,level)
        return f'<h{level} id="{e(key)}">{text}</h{level}>\n'

    def wiki(self,raw):
        target,_,alias = raw.replace(r'\|','|').partition('|')
        name,_,section = target.partition('#')
        name = name or self.title
        if name not in self.docs or name == '용어집' and section and section not in glossary(self.docs[name].body):
            # 공개하지 않은 문서·표제어로 가는 링크는 글자만 남긴다.
            return e(alias or (section if name == '용어집' else target))
        if name != self.title:
            self.backlinks[name].add(self.title)
        if section:
            self.fragments.append((name,section))
        href = '' if name == self.title and section else '../../'+url(name)
        if section:
            href += '#' + quote(section,safe='')
        return f'<a href="{href}">{e(alias or target.lstrip("#"))}</a>'

    def image(self,text,url,title=None):
        video = re.fullmatch(YOUTUBE,url)
        if video and not text and not title:
            return (f'<iframe class="youtube" title="{e(self.title)} - YouTube" loading="lazy" '
                    f'src="https://www.youtube-nocookie.com/embed/{video[1]}" '
                    'referrerpolicy="strict-origin-when-cross-origin" '
                    'allow="encrypted-media; picture-in-picture" allowfullscreen></iframe>')
        if re.match(r'https?://[^/\s]+',url,re.I):
            alt = e(unescape(re.sub(r'<[^>]*>', '', text)))
            return (f'<img class="external" src="{e(url)}" alt="{alt}" '
                    'loading="lazy" referrerpolicy="no-referrer">')
        if self.strict:
            raise ValueError('Expected HTTP(S) image URL')
        return text

    def link(self,text,url,title=None):
        if not url.startswith(('https://','http://')):
            if self.strict:
                raise ValueError('외부 주소 검토 필요')
            return text
        return f'<a rel="noreferrer" href="{e(url)}">{text}</a>'

def site_chrome(root):
    """블로그의 공통 헤더·푸터를 가져온다. 현재 페이지 표시는 위키 메뉴에만 둔다."""
    text = (root/'portfolio'/'index.html').read_text('utf8')
    found = [re.findall(p,text,re.S) for p in (r'<header class="site-header">.*?</header>',r'<footer class="site-footer".*?</footer>')]
    if any(len(f)!=1 for f in found):
        raise ValueError('블로그 헤더·푸터 확인 필요')
    head = found[0][0].replace(' aria-current="page"','')
    if head.count('<a href="/wiki/">') != 1:
        raise ValueError('블로그 헤더에 위키 메뉴 확인 필요')
    return head.replace('<a href="/wiki/">','<a href="/wiki/" aria-current="page">'), found[1][0]

def mermaid_svgs(sources):
    """Mermaid 소스를 생성 시점에 로컬 Chrome으로 SVG로 만든다. 같은 소스는 cache/에서 다시 쓴다."""
    salt = (HERE/'mermaid.cjs').read_bytes()
    path = {key:HERE/'cache'/(sha256(salt+src.encode()).hexdigest()+'.svg') for key,src in sources.items()}
    todo = [[key,src] for key,src in sources.items() if not path[key].exists()]
    if todo:
        font = HERE.parents[1]/'assets'/'onemobile-regular.woff2'
        out = subprocess.run(['node','mermaid.cjs',str(font)],cwd=HERE,input=json.dumps(todo),
                             capture_output=True,text=True,encoding='utf8',check=True).stdout
        (HERE/'cache').mkdir(exist_ok=True)
        for (key,_),svg in zip(todo,json.loads(out)):
            path[key].write_text(svg,'utf8')
    return {key:p.read_text('utf8') for key,p in path.items()}

SEARCH = '''<div class="search"><input type="search" aria-label="위키 검색" placeholder="문서, 용어, 본문 검색" autocomplete="off">
<div hidden id="results" aria-live="polite"></div></div>'''


def page(title, main, private, depth=0, site=None, landing=False):
    prefix = '../'*depth or './'
    head, foot = site or ('','')
    blog = f'<link rel="stylesheet" href="{prefix}../style.css">' if site else ''
    icon = prefix+'../assets/profile_icon.png' if site else 'data:,'
    mode = '개인' if private else '공개'
    logout = '<form method="post" action="'+prefix+'logout"><button>로그아웃</button></form>' if private else ''
    bar = logout if landing else f'''<header class="bar"><nav><a class="brand" href="{prefix}"><b>W</b>위키</a><span class="mode">{mode}</span>
{SEARCH}{logout}</nav></header>'''
    bottom = '' if landing else f'<footer class="foot"><a href="{prefix}all/">전체 문서</a><a href="#">맨 위로</a></footer>'
    script = f'<script defer src="{prefix}search.js"></script>' if main else ''
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="same-origin"><link rel="icon" href="{icon}">
<title>{e(title)} · 위키</title>{blog}<link rel="stylesheet" href="{prefix}wiki.css">
{script}</head><body data-root="{prefix}">
<a class="skip" href="#main">본문으로</a>{head}
{bar}<main id="main">{main}</main>{bottom}{foot}</body></html>'''

YOUTUBE = r'https://www\.youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})'

def build(docs, private=False, site=None):
    files = {f:(HERE/f).read_bytes() for f in ('wiki.css','search.js')}
    groups, backlinks = defaultdict(list),defaultdict(set)
    rendered, index = {}, []
    for title,d in sorted(docs.items()):
        if not private and re.search(r'(?i)[a-z]:[\\/](?!/)(?!dev[\\/])|\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b|원본/|[\w.-]+@[\w.-]+\.\w+',title+'\n'+d.body+'\n'+d.domain+'\n'+d.date):
            raise ValueError(f'공개 전 본문 점검 필요: {title}')
        groups[d.domain].append(title)
        r = Render(title,docs,backlinks,not private)
        # 표 줄의 위키링크 안 |는 칸 구분이 아니다(옵시디언처럼 \|로 읽는다).
        body = re.sub(r'^\|.*',lambda l:re.sub(r'\[\[[^\]\n]*\]\]',lambda m:re.sub(r'(?<!\\)\|',r'\\|',m[0]),l[0]),d.body,flags=re.M)
        html = mistune.create_markdown(renderer=r,plugins=[wiki_links,'table','url','strikethrough','footnotes'])(body)
        rendered[title] = (r,html)
    svgs = mermaid_svgs({k:v for r,_ in rendered.values() for k,v in r.mermaid.items()})
    credits = {}
    for title,(r,html) in rendered.items():
        d = docs[title]
        html = re.sub('\0(.+?)\0',lambda m:svgs[m[1]],html)
        rendered[title] = (r,html)
        for name in r.embeds:
            files['a/'+name] = d.files[name].read_bytes()
            credit = d.files[name].parent/'출처.md'
            if credit.is_file():
                credits[credit] = credit.read_text('utf-8-sig')
        index.append([title,url(title),plain(html),d.domain])
        if title == '용어집':
            for term,body in glossary(d.body).items():
                alias = re.search(r'^- 별칭: (.+)',body,re.M)
                index.append([term,url(title)+'#'+quote(term,safe=''),alias[1] if alias else '', '용어집'])
    files['index.json'] = json.dumps(index,ensure_ascii=False).replace('<',r'\u003c').encode()
    for title,(r,html) in rendered.items():
        for name,section in r.fragments:
            if section not in rendered[name][0].ids:
                raise ValueError(f'문단 확인 필요: {name} #{section}')
        d = docs[title]
        toc = ''.join(f'<a class="l{level}" href="#{quote(key,safe="")}">{e(label)}</a>' for level,key,label in r.toc)
        refs = ''.join(f'<li><a href="../../{url(t)}">{e(t)}</a></li>' for t in sorted(backlinks[title]))
        date = f' · 수집일 {e(d.date)}' if d.date else ''
        if r.embeds and credits:
            html += '<p class="meta"><a href="../../a/">그림 출처</a></p>'
        aside = f'<aside><details open><summary>목차</summary>{toc}</details></aside>' if toc else ''
        related = f'<section><h2>이 문서를 링크한 문서 ({len(backlinks[title])})</h2><ul>{refs}</ul></section>' if refs else ''
        main = f'''<div class="layout"><article><div class="meta"><a href="../../all/#d-{quote(d.domain)}">{e(d.domain)}</a> · {e(d.kind)}{date}</div>
<h1>{e(title)}</h1>{html}{related}</article>{aside}</div>'''
        files[f'w/{title}/index.html'] = page(title,main,private,2,site).encode()
    menu = sections = ''
    for domain,titles in sorted(groups.items()):
        menu += f'<a href="#d-{quote(domain)}">{e(domain)} <small>{len(titles)}</small></a>'
        items = ''.join(f'<li><a href="../{url(t)}"><small>{e(docs[t].kind)}</small>{e(t)}</a></li>'
                        for t in sorted(titles,key=lambda t:docs[t].kind))
        sections += f'<section id="d-{e(domain)}"><h2>{e(domain)} <small>{len(titles)}</small></h2><ul class="list">{items}</ul></section>'
    home = f'<div class="meta">문서 {len(docs)}개 · 도메인 {len(groups)}개</div><h1>전체 문서</h1><nav class="domains">{menu}</nav>{sections}'
    files['all/index.html'] = page('전체 문서',home,private,1,site).encode()
    front = f'''<div class="wiki-start">{SEARCH}
<nav class="shortcuts" aria-label="위키 탐색">
<a href="all/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h6l2 3h8v13H4zM8 12h8m-8 4h6"/></svg>전체 문서 보기</a>
<a href="graph/"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="6" cy="12" r="3"/><circle cx="18" cy="5" r="3"/><circle cx="18" cy="19" r="3"/><path d="m9 10 6-4m-6 8 6 4"/></svg>문서 연결도</a>
</nav></div>'''
    files['index.html'] = page('위키 홈',front,private,site=site,landing=True).encode()
    files['graph/index.html'] = page('문서 연결도','',False,1,site,landing=True).encode()
    if credits:
        md = mistune.create_markdown(escape=True,plugins=['table','url'])
        body = ''.join(md(re.sub(r'\A\s*# [^\n]*\n','',t)) for _,t in sorted(credits.items()))
        files['a/index.html'] = page('그림 출처','<h1>그림 출처</h1>'+body,private,1,site).encode()
    return files
