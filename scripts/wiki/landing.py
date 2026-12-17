"""Static navigation derived only from the documents included in this build."""
from html import escape as esc
from urllib.parse import quote
from math import ceil, sqrt

COLORS = ['#5354cc','#00877c','#dc663d','#ac498a','#3884c4','#928126','#7662ac','#578039','#ba504a']
PROJECTS = [
    ('VCS', '로봇청소기의 연애를 다룬 VR 게임', ['VCS - 프로젝트 정리','VCS - 발표 대본','진술 - VCS 회고'],
     '<ellipse cx="50" cy="55" rx="38" ry="19"/><ellipse cx="50" cy="46" rx="38" ry="19"/><path d="M43 44c-16-10-4-19 0-11 5-8 17 1 0 11Z" fill="#ee746d"/><path d="M65 53h9"/>'),
    ('Vampy', 'C++과 Direct2D로 도전한 게임잼', ['Vampy 회고'],
     '<path d="M48 41Q27 14 6 29Q19 33 14 54Q28 46 33 66L49 55 67 66Q72 46 86 54Q81 33 94 29Q73 14 52 41L42 28V44Z"/><path d="M44 46v3m9-3v3"/>'),
    ('Only_Won', '봇의 판단과 Unity 실행 과정', ['휴리스틱','도메인 리로드','배치 모드'],
     '<rect x="17" y="29" width="66" height="44" rx="15"/><path d="M50 29V17M10 46v10m80-10v10M35 46v6m30-6v6M42 61h16"/><circle cx="50" cy="13" r="5"/>')
]


def overview(docs, groups, backlinks, url, search):
    links = {t:set(backlinks[t]) for t in docs}
    for t, sources in backlinks.items():
        for source in sources:
            links[source].add(t)
    ranked = sorted(docs,key=lambda t:(-len(links[t]),t))
    domains = sorted(groups,key=lambda d:(-len(groups[d]),d))
    colors = {d:COLORS[i%len(COLORS)] for i,d in enumerate(domains)}
    ids = {t:i for i,t in enumerate(ranked)}

    def network(names, preview):
        # Place hubs first. Prefer free positions near already placed neighbours.
        cols = 6 if preview else max(5,ceil(sqrt(len(names)*1.4)))
        rows = max(4,ceil(len(names)/cols))
        slots = [(c*86+46+(r%2)*26,r*67+33) for r in range(rows) for c in range(cols)]
        width, height = cols*86+28, rows*67
        points, edges, nodes = {}, [], []
        for i,t in enumerate(names):
            near = [points[n] for n in sorted(links[t]) if n in points]
            targets = near or [(width/2,height/2)]
            x,y = min(slots,key=lambda p:sum((a-p[0])**2+(b-p[1])**2 for a,b in targets))
            slots.remove((x,y))
            points[t] = (x,y)
            for n in sorted(links[t]):
                if n in points:
                    a,b = points[n]
                    edges.append(f'<line x1="{x}" y1="{y}" x2="{a}" y2="{b}" data-pair="{ids[t]} {ids[n]}"/>')
            d = docs[t].domain
            title = esc(t)
            size = min(13,5+len(links[t])**.5*2)
            label = esc(t if len(t)<=7 else t[:6]+'…')
            text = f'<text y="29">{label}</text>' if not preview or i<7 else ''
            path = ('' if preview else '../')+url(t)
            nodes.append(f'''<a href="{path}" transform="translate({x} {y})" id="node-{ids[t]}" data-id="{ids[t]}" data-domain="{esc(d)}" aria-label="{title}">
<title>{title} · {esc(d)} · 연결 {len(links[t])}개</title><circle r="{size:.1f}" fill="{colors[d]}"/>{text}</a>''')
        return f'<svg class="webmap" viewBox="0 0 {width} {height}" aria-label="문서 연결도">{"".join(edges+nodes)}</svg>'

    def listing(names, detail):
        return ''.join(f'<a href="{url(t)}"><span>{esc(t)}</span><small>{esc(detail(t))}</small></a>' for t in names[:5])

    cards = ''
    for name,desc,titles,art in PROJECTS:
        items = [t for t in titles if t in docs]
        if items:
            anchors = ''.join(f'<a href="{url(t)}">{esc(t)}</a>' for t in items)
            cards += f'<section><svg viewBox="0 0 100 86" aria-hidden="true">{art}</svg><h3>{name}</h3><p>{desc}</p>{anchors}</section>'
    projects = f'<h2>프로젝트에서 찾아보기</h2><div class="projects">{cards}</div>' if cards else ''
    tiles = ''.join(f'<a id="d-{esc(d)}" href="all/#d-{quote(d)}"><i style="background:{colors[d]}"></i>{esc(d)}<small>{len(groups[d])}</small></a>' for d in domains)
    latest = sorted((t for t in docs if docs[t].date),key=lambda t:docs[t].date,reverse=True)
    script = '<script defer src="{}graph.js"></script>'
    front = f'''<div class="overview">
<div class="wiki-hero"><div><h1>Hyoje’s Wiki</h1>
<p>문서 {len(docs)}개　·　도메인 {len(groups)}개　·　연결 {sum(map(len,links.values()))//2}개</p>{search}
<a href="all/">전체 문서 보기 →</a></div>
<details open class="preview"><summary>문서 연결도</summary>
{network(ranked[:22],True)}<a href="graph/">전체 그래프 보기 ↗</a></details></div>
<h2>분야별 탐색</h2><nav class="domains tiles">{tiles}</nav>{projects}
<div class="columns"><section><h2>최근 수집한 문서</h2>{listing(latest,lambda t:docs[t].date)}</section>
<section><h2>많이 연결된 문서</h2>{listing(ranked,lambda t:f'{len(links[t])}개')}</section></div></div>{script.format('')}'''
    options = ''.join(f'<option>{esc(d)}</option>' for d in domains)
    graph = f'''<h1>문서 그래프</h1><div class="controls">
<select aria-label="도메인"><option value="">전체 도메인</option>{options}</select>
<input type="search" aria-label="그래프에서 찾기" placeholder="문서 제목 찾기">
<button id="less" aria-label="축소">−</button><button id="more" aria-label="확대">＋</button>
<button id="reset">초기화</button></div>
<p id="status" aria-live="polite">점을 선택하면 연결된 문서를 볼 수 있습니다.</p>
<div class="canvas">{network(ranked,False)}</div><div id="neighbors" class="domains"></div>{script.format('../')}'''
    return front,graph
