from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urljoin,unquote
import sys,re,html
from wiki import read_docs,build,site_chrome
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
    (folder/'비공개.md').write_text('---\n종류: 개념\n도메인: 웹\n공개: 아니오\n---\nPRIVATE_TOKEN',encoding='utf8')
    (folder/'용어집.md').write_text('### 개인\nPRIVATE_TOKEN',encoding='utf8')
    (folder/'이웃.md').write_text('---\n종류: 개념\n도메인: 웹\n공개: 예\n---\n## D.O.G.\n이웃 문서',encoding='utf8')
    doc = folder/'공개 (1.0).md'
    def approve(body,mark='공개: 예\n'):
        doc.write_text('---\n종류: 자료\n도메인: 웹\n'+mark+'원본: "[[원본/PRIVATE_TOKEN.md]]"\n---\n'+body,encoding='utf8')
        return True
    approve('[[이웃#D.O.G.|표시]]\n\n\x60[[예시]]\x60\n\n<script>alert(1)</script>')
    files = build(read_docs(root,True))
    text = '\n'.join(files)+'\n'+'\n'.join(x.decode() for x in files.values())
    assert all(x not in text for x in ['PRIVATE_TOKEN','비공개','<script>alert'])
    graph = files['graph/index.html'].decode()
    assert '<main id="main"></main>' in graph and '<script' not in graph
    home = files['index.html'].decode().split('<main id="main">')[1].split('</main>')[0]
    assert home.count('type="search"') == 1
    assert re.findall('href="([^"]+)"',home) == ['all/', 'graph/']
    assert 'graph.js' not in files and 'projects' not in home
    assert '공개 (1.0)' in files['all/index.html'].decode()
    assert '>표시</a>' in text and '[[예시]]' in text
    sample = ('## 개요 (1.0)\n\n[[공개 (1.0)#개요 (1.0)|읽기]]\n\n'
              '|문서|항목|설명|\n|---|---|---|\n|[[이웃#D.O.G.\\|D.O.G.]]|[[#개요 (1.0)]]|예시|')
    approve(sample)
    table = unquote(build(read_docs(root,True))[f'w/{doc.stem}/index.html'].decode())
    assert table.count('<td>') == 3 and '이웃/#D.O.G.">D.O.G.</a>' in table
    assert 'href="#개요 (1.0)">읽기</a>' in table and '[[' not in table
    assert 'w/공개 (1.0)/' in unquote(build(read_docs(root,True))['w/이웃/index.html'].decode())
    # 공개 표시가 없어도 공개되고, `공개: 아니오`면 빠진다.
    approve(sample,'')
    assert f'w/{doc.stem}/index.html' in build(read_docs(root,True))
    approve(sample,'공개: 아니오\n')
    assert f'w/{doc.stem}/index.html' not in build(read_docs(root,True))
    # 미공개 문서·표제어 링크는 글자만 남는다.
    for body,shown in [('[[비공개|다른 이름]]','다른 이름'),('[[용어집#개인]]','개인'),('[[비공개]]','비공개')]:
        approve(body)
        out = build(read_docs(root,True))[f'w/{doc.stem}/index.html'].decode()
        assert shown in out and 'PRIVATE_TOKEN' not in out and '%EA%B0%9C%EC%9D%B8' not in out and '%EB%B9%84' not in out
    approve('![](https://www.youtube.com/watch?v=ueA116hO_ho)')
    for private in (True,False):
        page = build(read_docs(root,not private),private=private)[f'w/{doc.stem}/index.html'].decode()
        assert page.count('<iframe ') == 1 and 'src="https://www.youtube-nocookie.com/embed/ueA116hO_ho"' in page
    approve('![A](https://example.org/a.png) ![B](http://other.example/b)')
    page = build(read_docs(root,True))[f'w/{doc.stem}/index.html'].decode()
    assert page.count('<img class="external"') == 2 and 'alt="A"' in page
    for body in ['![a](file:///tmp/a)', '![a](image.jpg)','C:\\secret','C:\\Users\\me','0.0.0.0','10.0.0.1']:
        approve(body)
        rejected(lambda:build(read_docs(root,True)))
    # 프로젝트 폴더 경로와 자기 컴퓨터 주소는 공개해도 된다.
    approve('`C:\\Dev\\08Vcs`와 `127.0.0.1`')
    build(read_docs(root,True))
    # 금지어 목록의 이름이 공개 문서에 있으면 멈춘다.
    (root/'도구').mkdir()
    (root/'도구'/'공개 금지어.txt').write_text('# 주석\n홍길동\n',encoding='utf8')
    approve('홍길동이 왔다')
    rejected(lambda:read_docs(root,True))
    approve('사용자가 왔다')
    read_docs(root,True)
    # 각주: 본문의 [^1]이 각주로 이어지고 각주에서 본문으로 돌아온다.
    approve('문장[^1]. 또 문장[^2].\n\n## 각주\n\n[^1]: 첫 출처 [[이웃]]\n[^2]: 둘째 출처\n')
    out = build(read_docs(root,True))[f'w/{doc.stem}/index.html'].decode()
    assert '[^' not in out
    for n in ('1','2'):
        assert f'href="#fn-{n}"' in out and f'id="fn-{n}"' in out and f'href="#fnref-{n}"' in out and f'id="fnref-{n}"' in out
    assert '>이웃</a>' in out
    # 지정한 줄만 뺀다.
    hidden = '> 주의: OMIT_TOKEN'
    approve(hidden+'\n\n남는 문장\n')
    out = b''.join(build(read_docs(root,True,{doc.stem:[hidden]})).values()).decode()
    assert 'OMIT_TOKEN' not in out and '남는 문장' in out
    rejected(lambda:read_docs(root,True,{doc.stem:['> 없는 줄']}))
    # 공개 제외 문서에 공개 표시가 있으면 멈춘다.
    (folder/'기록.md').write_text('---\n공개: 예\n---\n기록',encoding='utf8')
    rejected(lambda:read_docs(root,True))
    (folder/'기록.md').unlink()
    # callout, 그림 끼워 넣기, Mermaid. 공개판에는 참조한 그림과 그 폴더의 출처만 들어간다.
    icons = root/'원본'/'첨부'/'아이콘'
    icons.mkdir(parents=True)
    for name in ('쓴.svg','안 쓴.svg'):
        (icons/name).write_text('<svg xmlns="http://www.w3.org/2000/svg"/>',encoding='utf8')
    (icons/'출처.md').write_text('# 출처\n\nCREDIT_TOKEN https://example.org',encoding='utf8')
    body = ('> [!summary] 요약 제목\n> ![[쓴.svg|20]] 본문\n>\n> ```mermaid\n> flowchart LR\n>   A["가"] --> B["나"]\n> ```\n\n'
            '> [!note]\n> 제목 없음\n\n> [!tip]- 접힘\n> 숨김\n\n> 그냥 인용\n\n|a|b|\n|---|---|\n|[[이웃|이름]]|c|\n')
    approve(body)
    files = build(read_docs(root,True))
    out = files[f'w/{doc.stem}/index.html'].decode()
    assert '<p class="callout-title">요약 제목</p>' in out and '<p class="callout-title">Note</p>' in out
    assert '<details class="callout"><summary>접힘</summary>' in out and '<blockquote>' in out and '[!' not in out
    assert '<img class="icon" src="../../a/%EC%93%B4.svg" alt="쓴" width="20">' in out
    assert re.search(r'<figure class="mermaid"><svg [^>]*role="img"[^>]*aria-label="다이어그램: 가, 나"',out)
    assert out.count('<td>') == 2 and '>이름</a></td>' in out
    assert 'a/쓴.svg' in files and 'a/안 쓴.svg' not in files and 'CREDIT_TOKEN' in files['a/index.html'].decode()
    approve('![[없는.svg]]')
    rejected(lambda:build(read_docs(root,True)))
    approve(hidden+'\n\n남는 문장\n')
    site = Path(__file__).resolve().parents[2]
    head,foot = site_chrome(site)
    page = build(read_docs(root,True),site=(head,foot))['index.html'].decode()
    assert page.count(head)==1 and page.count(foot)==1 and head.count('aria-current')==1 and '<a href="/wiki/" aria-current="page">위키</a>' in head
    for p in folder.glob('*.md'): p.unlink()
    (folder/'비공개.md').write_text('PRIVATE_TOKEN',encoding='utf8')
    rejected(lambda:read_docs(root,True))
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
            path = unquote(path[1:].split('?',1)[0])
            if not path or path.endswith('/'): path += 'index.html'
            assert path in files,path
            if frag: assert 'id="'+html.escape(unquote(frag))+'"' in files[path].decode(),frag
            count += 1
    print(len(files)-3,'pages',count,'links')
