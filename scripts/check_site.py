"""Check the deployed site: GitHub Pages serves the tracked files of main as they are."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import re
import subprocess

ROOT = Path(__file__).resolve().parent.parent


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ('href', 'src', 'poster') and value:
                self.urls.append(value)


def main():
    # 커밋되지 않은 파일은 로컬에서만 보이고 배포에서는 없다. 링크 대상은 추적 파일이어야 한다.
    listed = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout
    tracked = {(ROOT / name).resolve() for name in listed.decode('utf-8').split('\0') if name}
    errors = []
    count = 0

    def reference(source, url):
        nonlocal count
        parsed = urlsplit(url)
        if parsed.scheme or parsed.netloc or not parsed.path:
            return
        path = unquote(parsed.path)
        target = (ROOT / path.lstrip('/') if path.startswith('/') else source.parent / path).resolve()
        if target.is_dir() or path.endswith('/'):
            target /= 'index.html'
        count += 1
        if target not in tracked:
            errors.append(f'{source.relative_to(ROOT)} missing or uncommitted: {url}')

    files = sorted(tracked)
    pages = [p for p in files if p.suffix == '.html']
    for page in pages:
        parser = References()
        parser.feed(page.read_text(encoding='utf-8'))
        for url in parser.urls:
            reference(page, url)
    for css in (p for p in files if p.suffix == '.css'):
        for url in re.findall(r'url\(\s*[\'\"]?([^\)\'\"]+)', css.read_text(encoding='utf-8')):
            reference(css, url.strip())
    for script in (ROOT / 'home').glob('*.js'):
        for url in re.findall(r'from\s+[\'\"]([^\'\"]+)', script.read_text(encoding='utf-8')):
            reference(script, url)
    assert (ROOT / '.nojekyll').resolve() in tracked, '.nojekyll keeps Pages from dropping _-prefixed files'
    portfolio = (ROOT / 'portfolio/index.html').read_text(encoding='utf-8')
    projects = ('dog', 'aurora', 'sinclair', 'rescue-strike', 'gdi-geometrydash', 'rhythm-console')
    for slug in projects:
        assert f'id="{slug}"' in portfolio and f'href="../works/{slug}.html"' in portfolio, slug
        detail = (ROOT / 'works' / f'{slug}.html').read_text(encoding='utf-8')
        assert f'href="../portfolio/#{slug}"' in detail, f'Missing return link for {slug}'
    assert 'href="./resume.pdf"' in portfolio, 'Missing resume link'
    for detail in (ROOT / 'works').glob('*.html'):
        assert '../index.html#works' not in detail.read_text(encoding='utf-8'), 'Stale portfolio return link'
    # 헤더·푸터는 빌드 없이 페이지마다 복사돼 있다. 현재 페이지 표시만 빼고 모두 같아야 한다.
    for tag, pattern in (('header', r'<header class="site-header">.*?</header>'),
                         ('footer', r'<footer class="site-footer".*?</footer>')):
        copies = {}
        for page in pages:
            found = re.findall(pattern, page.read_text(encoding='utf-8'), re.S)
            if len(found) != 1:
                errors.append(f'{page.relative_to(ROOT)} needs exactly one shared {tag}, found {len(found)}')
                continue
            copies.setdefault(' '.join(found[0].replace(' aria-current="page"', '').split()), []).append(str(page.relative_to(ROOT)))
        if len(copies) > 1:
            errors.append(f'Shared {tag} differs between pages: ' + ' | '.join(', '.join(names) for names in copies.values()))
    assert not errors, '\n'.join(errors)
    print(f'PASS: {count} local references; six portfolio cards; {len(pages)} identical headers and footers')


if __name__ == '__main__':
    main()
