from pathlib import Path
from threading import Thread
from subprocess import run
import sys,secrets
from wiki import build,read_docs
from serve import server
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

with server(build(read_docs(Path(sys.argv[1])),True)) as s, ThreadingHTTPServer(
    ('127.0.0.1',0),partial(Quiet,directory='preview')) as demo:
    s.code = secrets.token_urlsafe()
    def reset():
        s.session = None
    s.reset = reset
    for site in (s,demo):
        Thread(target=site.serve_forever,daemon=True).start()
    try:
        run(['node','browser.cjs',s.host,str(demo.server_port)],input=s.code,text=True,check=True)
    finally:
        s.shutdown()
        demo.shutdown()
