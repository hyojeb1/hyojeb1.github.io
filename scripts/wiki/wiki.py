"""Read-only wiki renderer. Only approved snapshots can be exported."""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from html import escape as e, unescape
import json
from pathlib import Path
import re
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

def read_docs(root, approvals=None, omit=None):
    source = root / '위키'
    if source.is_symlink() or source.is_junction() or not source.is_dir():
        raise ValueError('위키 폴더를 확인하세요.')
    docs = {}
    terms = {}
    if approvals is not None:
        if not isinstance(approvals,dict):
            raise ValueError('승인 목록 형식 오류')
        terms = {key[4:]:value for key,value in approvals.items() if key.startswith('용어집#')}
        approvals = {key:value for key,value in approvals.items() if not key.startswith('용어집#')}
    for path in source.glob('*.md'):
        title = path.stem
        if approvals is not None and title not in approvals and not (title=='용어집' and terms):
            continue
        if path.is_symlink() or path.resolve().parent != source.resolve():
            raise ValueError('외부 파일 참조')
        raw = path.read_bytes()
        if title=='용어집' and terms:
            entries = glossary(raw.decode('utf-8-sig').replace('\r\n','\n'))
            selected = []
            for term,digest in terms.items():
                if term not in entries or sha256(entries[term].encode()).hexdigest()!=digest:
                    raise ValueError('용어 승인 버전 확인 필요')
                selected.append('### '+term+'\n'+entries[term])
            docs[title] = Doc(title,'공통','관리','\n\n'.join(selected))
            approvals[title] = ''
            continue
        if approvals is not None:
            if title in ('기록','목록','용어집','AGENTS','CLAUDE') or title.startswith('진술'):
                raise ValueError('공개 제외 문서')
            if sha256(raw).hexdigest() != approvals[title]:
                raise ValueError('승인한 버전과 다릅니다.')
        body = raw.decode('utf-8-sig').replace('\r\n','\n')
        for line in (omit or {}).get(title,[]):
            # 승인 해시는 원본 기준. 지정한 줄이 정확히 한 번 있어야 뺀다.
            if body.count(line+'\n') != 1:
                raise ValueError(f'뺄 줄 확인 필요: {title}')
            body = body.replace(line+'\n','')
        meta = {}
        if body.startswith('---\n'):
            meta_text, body = body[4:].split('\n---\n', 1)
            meta = yaml.safe_load(meta_text)
        if approvals is not None:
            if meta.get('종류') not in ('자료','개념') or not meta.get('도메인'):
                raise ValueError('분류 누락')
        body = re.sub(r'\A\s*# [^\n]*\n','',body,count=1)
        docs[title] = Doc(title,meta.get('도메인','공통'),meta.get('종류','관리'),body,str(meta.get('수집일','')))
    if not docs or approvals is not None and docs.keys() != approvals.keys():
        raise ValueError('공개 목록 또는 문서 누락')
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

class Render(mistune.HTMLRenderer):
    def __init__(self, title, docs, backlinks, strict):
        super().__init__(escape=True)
        self.title, self.docs, self.backlinks, self.strict = title, docs, backlinks, strict
        self.toc, self.fragments = [], []
        self.ids = set()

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

def page(title, main, private, article=False, site=None):
    prefix = '../../' if article else './'
    head, foot = site or ('','')
    blog = f'<link rel="stylesheet" href="{prefix}../style.css">' if site else ''
    icon = prefix+'../assets/profile_icon.png' if site else 'data:,'
    mode = '개인' if private else '공개'
    logout = '<form method="post" action="'+prefix+'logout"><button>로그아웃</button></form>' if private else ''
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="same-origin"><link rel="icon" href="{icon}">
<title>{e(title)} · 위키</title>{blog}<link rel="stylesheet" href="{prefix}wiki.css">
<script defer src="{prefix}search.js"></script></head><body data-root="{prefix}">
<a class="skip" href="#main">본문으로</a>{head}
<header class="bar"><nav><a class="brand" href="{prefix}"><b>W</b>위키</a><span class="mode">{mode}</span>
<div class="search"><input type="search" aria-label="위키 검색" placeholder="문서, 용어, 본문 검색" autocomplete="off">
<div hidden id="results" aria-live="polite"></div></div>{logout}</nav></header>
<main id="main">{main}</main><footer class="foot"><a href="{prefix}">전체 문서</a><a href="#">맨 위로</a></footer>{foot}</body></html>'''

def build(docs, private=False, site=None):
    files = {f:(HERE/f).read_bytes() for f in ('wiki.css','search.js')}
    groups, backlinks = defaultdict(list),defaultdict(set)
    rendered, index = {}, []
    for title,d in sorted(docs.items()):
        if not private and re.search(r'(?i)[a-z]:[\\/](?!/)|\b(?:\d{1,3}\.){3}\d{1,3}\b|원본/|[\w.-]+@[\w.-]+\.\w+|!\[',title+'\n'+d.body+'\n'+d.domain+'\n'+d.date):
            raise ValueError('공개 전 본문 점검 필요')
        groups[d.domain].append(title)
        r = Render(title,docs,backlinks,not private)
        html = mistune.create_markdown(renderer=r,plugins=[wiki_links,'table','url','strikethrough'])(d.body)
        rendered[title] = (r,html)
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
        aside = f'<aside><details open><summary>목차</summary>{toc}</details></aside>' if toc else ''
        related = f'<section><h2>이 문서를 링크한 문서 ({len(backlinks[title])})</h2><ul>{refs}</ul></section>' if refs else ''
        main = f'''<div class="layout"><article><div class="meta"><a href="../../#d-{quote(d.domain)}">{e(d.domain)}</a> · {e(d.kind)}{date}</div>
<h1>{e(title)}</h1>{html}{related}</article>{aside}</div>'''
        files[f'w/{title}/index.html'] = page(title,main,private,True,site).encode()
    menu = sections = ''
    for domain,titles in sorted(groups.items()):
        menu += f'<a href="#d-{quote(domain)}">{e(domain)} <small>{len(titles)}</small></a>'
        items = ''.join(f'<li><a href="{url(t)}"><small>{e(docs[t].kind)}</small>{e(t)}</a></li>'
                        for t in sorted(titles,key=lambda t:docs[t].kind))
        sections += f'<section id="d-{e(domain)}"><h2>{e(domain)} <small>{len(titles)}</small></h2><ul class="list">{items}</ul></section>'
    home = f'<div class="meta">문서 {len(docs)}개 · 도메인 {len(groups)}개</div><h1>전체 문서</h1><nav class="domains">{menu}</nav>{sections}'
    files['index.html'] = page('전체 문서',home,private,site=site).encode()
    return files
