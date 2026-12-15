from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urljoin,unquote
from hashlib import sha256
import sys,re,html
from wiki import read_docs,build,glossary,site_chrome
from publish import demo
from serve import server

def rejected(fn):
    try: fn()
    except ValueError: return
    raise AssertionError('공개 차단 실패')

with TemporaryDirectory() as temp:
    root = Path(temp)
    folder = root/'위키'
    folder.mkdir()
    (folder/'비공개.md').write_text('PRIVATE_TOKEN',encoding='utf8')
    doc = folder/'공개 (1.0).md'
    terms = '### 이름\n- 별칭: name\n- 관련: [[#D.O.G.]]\n\n### D.O.G.\n- 관련: [[#이름]]\n\n### 개인\nPRIVATE_TOKEN'
    (folder/'용어집.md').write_text(terms,encoding='utf8')
    def approve(body):
        doc.write_text('---\n종류: 자료\n도메인: 웹\n원본: "[[원본/PRIVATE_TOKEN.md]]"\n---\n'+body,encoding='utf8')
        return {doc.stem:sha256(doc.read_bytes()).hexdigest(),
                '용어집#D.O.G.':sha256(glossary(terms)['D.O.G.'].encode()).hexdigest(),
                '용어집#이름':sha256(glossary(terms)['이름'].encode()).hexdigest()}
    approved = approve('[[용어집#이름|표시]]\n\n\x60[[예시]]\x60\n\n<script>alert(1)</script>')
    files = build(read_docs(root,approved))
    text = '\n'.join(files)+'\n'+'\n'.join(x.decode() for x in files.values())
    assert all(x not in text for x in ['PRIVATE_TOKEN','비공개','<script>alert'])
    assert '>표시</a>' in text and '[[예시]]' in text
    sample = ('## 개요 (1.0)\n\n[[공개 (1.0)#개요 (1.0)|읽기]]\n\n'
              '|문서|항목|설명|\n|---|---|---|\n|[[용어집#D.O.G.\\|D.O.G.]]|[[#개요 (1.0)]]|예시|')
    version = approve(sample)
    table = unquote(build(read_docs(root,version))[f'w/{doc.stem}/index.html'].decode())
    assert table.count('<td>') == 3 and '용어집/#D.O.G.">D.O.G.</a>' in table
    assert 'href="#개요 (1.0)">읽기</a>' in table and '[[' not in table
    assert 'w/공개 (1.0)/' in unquote(files['w/용어집/index.html'].decode())
    approve(sample.replace('읽기','미승인 문구'))
    rejected(lambda:read_docs(root,version))
    # 미공개 문서·표제어 링크는 글자만 남는다.
    for body,shown in [(sample.replace('D.O.G.\\|','개인\\|'),'D.O.G.'),('[[비공개|다른 이름]]','다른 이름'),('[[용어집#개인]]','개인'),('[[비공개]]','비공개')]:
        out = build(read_docs(root,approve(body)))[f'w/{doc.stem}/index.html'].decode()
        assert shown in out and 'PRIVATE_TOKEN' not in out and '%EA%B0%9C%EC%9D%B8' not in out and '%EB%B9%84' not in out
    for body in ['![a](image.jpg)','C:\\secret']:
        rejected(lambda:build(read_docs(root,approve(body))))
    # 지정한 줄만 빼고, 승인 해시는 원본 기준이다.
    hidden = '> 주의: OMIT_TOKEN'
    version = approve(hidden+'\n\n남는 문장\n')
    out = b''.join(build(read_docs(root,version,{doc.stem:[hidden]})).values()).decode()
    assert 'OMIT_TOKEN' not in out and '남는 문장' in out
    rejected(lambda:read_docs(root,version,{doc.stem:['> 없는 줄']}))
    # callout, 그림 끼워 넣기, Mermaid. 공개판에는 참조한 그림과 그 폴더의 출처만 들어간다.
    icons = root/'원본'/'첨부'/'아이콘'
    icons.mkdir(parents=True)
    for name in ('쓴.svg','안 쓴.svg'):
        (icons/name).write_text('<svg xmlns="http://www.w3.org/2000/svg"/>',encoding='utf8')
    (icons/'출처.md').write_text('# 출처\n\nCREDIT_TOKEN https://example.org',encoding='utf8')
    body = ('> [!summary] 요약 제목\n> ![[쓴.svg|20]] 본문\n>\n> ```mermaid\n> flowchart LR\n>   A["가"] --> B["나"]\n> ```\n\n'
            '> [!note]\n> 제목 없음\n\n> [!tip]- 접힘\n> 숨김\n\n> 그냥 인용\n\n|a|b|\n|---|---|\n|[[용어집#이름|이름]]|c|\n')
    files = build(read_docs(root,approve(body)))
    out = files[f'w/{doc.stem}/index.html'].decode()
    assert '<p class="callout-title">요약 제목</p>' in out and '<p class="callout-title">Note</p>' in out
    assert '<details class="callout"><summary>접힘</summary>' in out and '<blockquote>' in out and '[!' not in out
    assert '<img class="icon" src="../../a/%EC%93%B4.svg" alt="쓴" width="20">' in out
    assert re.search(r'<figure class="mermaid"><svg [^>]*role="img"[^>]*aria-label="다이어그램: 가, 나"',out)
    assert out.count('<td>') == 2 and '>이름</a></td>' in out
    assert 'a/쓴.svg' in files and 'a/안 쓴.svg' not in files and 'CREDIT_TOKEN' in files['a/index.html'].decode()
    rejected(lambda:build(read_docs(root,approve('![[없는.svg]]'))))
    approve(hidden+'\n\n남는 문장\n')
    site = Path(__file__).resolve().parents[2]
    head,foot = site_chrome(site)
    page = build(read_docs(root,version),site=(head,foot))['index.html'].decode()
    assert page.count(head)==1 and page.count(foot)==1 and head.count('aria-current')==1 and '<a href="/wiki/" aria-current="page">위키</a>' in head
    rejected(lambda:read_docs(root,approved))
    rejected(lambda:read_docs(root,{}))
    print('public isolation OK')

with server(build(demo(),True)) as s:
    s.code = 'test'
    Thread(target=s.serve_forever,daemon=True).start()
    def request(path,code=None,cookie='',origin=None):
        c = HTTPConnection(s.host,timeout=3)
        c.request('GET' if code is None else 'POST',path,code,
                  {'Cookie':cookie,'Origin':origin or 'http://'+s.host})
        r = c.getresponse()
        r.read()
        c.close()
        assert r.getheader('Cache-Control')=='no-store'
        return r
    assert request('/index.json').status==403
    assert request('/login','code=test',origin='https://example.org').status==403
    assert request('/login','code=bad').status==403
    r = request('/login','code=test')
    assert r.status==303
    cookie = r.getheader('Set-Cookie').split(';')[0]
    assert request('/index.json',cookie=cookie).status==200
    assert request('/../wiki.py',cookie=cookie).status==404
    assert request('/login','code=test').status==403
    s.reset = lambda:setattr(s,'session',None)
    assert request('/logout','',cookie).status==303
    assert request('/index.json',cookie=cookie).status==403
    s.shutdown()
    print('login OK')

for files in [build(demo()),build(read_docs(Path(sys.argv[1])),True)]:
    count = 0
    for name,body in files.items():
        if not name.endswith('.html'): continue
        for link in re.findall(r'(?:href|src)="([^"]+)"',body.decode()):
            if link.startswith(('data:', 'http:', 'https:')): continue
            path,_,frag = urljoin('/'+name,link).partition('#')
            path = unquote(path[1:])
            if not path or path.endswith('/'): path += 'index.html'
            assert path in files,path
            if frag: assert 'id="'+html.escape(unquote(frag))+'"' in files[path].decode(),frag
            count += 1
    print(len(files)-3,'pages',count,'links')

