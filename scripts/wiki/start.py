"""Local launchers, independent of the portfolio HTTP server."""
import sys
import webbrowser
from pathlib import Path
from wiki import HERE, build, read_docs
from serve import Local, Handler, server
from publish import demo

class Preview(Handler):
    def authorized(self):
        return True
    def do_POST(self):
        self.send(405)

if sys.argv[1:] == ['demo']:
    s = Local(('127.0.0.1',0),Preview)
    s.host = '127.0.0.1:'+str(s.server_port)
    s.files = build(demo())
    print('공개판 예시 · 실제 위키를 읽지 않습니다.')
elif sys.argv[1]=='private':
    root = Path(sys.argv[2]) if len(sys.argv)>2 else HERE.parents[2]/'11위키'
    docs = read_docs(root)
    s = server(build(docs,True))
    print(f'개인 위키 · 문서 {len(docs)}개')
    s.reset()
else:
    raise SystemExit('start.py demo | private [위키 경로]')
with s:
    print(f'http://{s.host}/ · 종료하려면 Ctrl+C')
    webbrowser.open('http://'+s.host+'/')
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
