"""Read-only market research. No account or transaction routes."""
from datetime import datetime, timezone
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
import subprocess
import sys
from threading import Lock
from market import DATA, ROOT
from refresh import refresh, stale
from review import review

ADDRESS = '127.0.0.1:3019'
PAGES = {'/':'index.html','/app.js':'app.js','/app.css':'app.css','/geist.woff2':'geist.woff2','/icon.svg':'icon.svg'}
TYPES = {'html':'text/html; charset=utf-8','js':'text/javascript','css':'text/css','woff2':'font/woff2','svg':'image/svg+xml'}
writer = Lock()


class Problem(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


def packed(data):
    return gzip.compress(json.dumps(data,allow_nan=False,separators=(',',':')).encode(), compresslevel=2)


class Snapshot:
    def __init__(self, study):
        self.data = study
        self.body = packed(study)

    def comparison(self):
        path = DATA/'comparison.json'
        if path.is_file():
            report = json.loads(path.read_text())
            if report['recorded'] == self.data['recorded']:
                return packed(report)
        return packed(dict(recorded=self.data['recorded'],runs=[]))

    def analyze(self, request):
        if set(request) != {'symbol','horizon','recorded'} or not all(type(s) is str for s in request.values()):
            raise Problem(400,'Check the selected instrument and horizon.')
        if request['recorded'] != self.data['recorded']:
            raise Problem(409,'The study has changed. Reload to review the latest snapshot.')
        asset = next((a for a in self.data['assets'] if a['symbol']==request['symbol']),None)
        if not asset or request['horizon'] not in asset['forecasts']:
            raise Problem(400,'Unknown market or horizon.')
        if stale(asset,datetime.now(timezone.utc).date()):
            raise Problem(409,'This close is stale. Refresh before reviewing.')
        return review(asset,request['horizon'])


class Handler(BaseHTTPRequestHandler):
    timeout = 12

    def reply(self, status, body, mime='application/json', zipped=False):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if zipped:
            self.send_header('Content-Encoding','gzip')
        self.end_headers()
        self.wfile.write(body)

    def dispatch(self):
        if self.headers.get('Host') != ADDRESS or self.headers.get('Origin','http://'+ADDRESS) != 'http://'+ADDRESS:
            raise Problem(403,'Use the local QuantLab address.')
        if self.command == 'GET':
            if self.path == '/api/study':
                return self.reply(200,self.server.snapshot.body,zipped=True)
            if self.path == '/api/comparison':
                return self.reply(200,self.server.snapshot.comparison(),zipped=True)
            if self.path not in PAGES:
                raise Problem(404,'Unknown page.')
            file = ROOT/'web'/PAGES[self.path]
            return self.reply(200,file.read_bytes(),TYPES[file.suffix[1:]])
        if self.path not in ('/api/review','/api/refresh','/api/comparison'):
            raise Problem(404,'Unknown research operation.')
        size = self.headers.get('Content-Length','')
        if self.headers.get_content_type() != 'application/json' or not size.isdecimal() or int(size)>512 or self.headers.get('Transfer-Encoding'):
            raise Problem(400,'Expected a short JSON request.')
        try:
            body = json.loads(self.rfile.read(int(size)))
        except (ValueError,UnicodeError):
            raise Problem(400,'Invalid request.')
        if type(body) is not dict:
            raise Problem(400,'Expected a JSON object.')
        if not writer.acquire(blocking=False):
            raise Problem(429,'A study or review is running. Please retry shortly.')
        try:
            if self.path == '/api/comparison':
                if body != {'recorded': self.server.snapshot.data['recorded']}:
                    raise Problem(409,'Reload the study before starting the comparison.')
                subprocess.run([sys.executable,'-B','compare.py'],cwd=ROOT,check=True)
                return self.reply(200,self.server.snapshot.comparison(),zipped=True)
            if self.path == '/api/refresh':
                if body:
                    raise Problem(400,'Refresh uses fixed public sources.')
                self.server.snapshot = Snapshot(refresh())
                return self.reply(200,self.server.snapshot.body,zipped=True)
            result = self.server.snapshot.analyze(body)
            return self.reply(200,json.dumps(result,allow_nan=False).encode())
        finally:
            writer.release()

    def do_GET(self):
        try:
            self.dispatch()
        except Problem as exc:
            self.reply(exc.status,json.dumps(dict(error=str(exc))).encode())
        except (BrokenPipeError,ConnectionResetError,TimeoutError):
            self.close_connection=True
        except Exception:
            logging.exception('Research request failed')
            self.reply(503,b'{"error":"Research unavailable. The previous view is still displayed. Check the local server log."}')

    do_POST=do_GET


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',3019),Handler) as server:
        server.snapshot = Snapshot(json.loads((DATA/'study.json').read_text()))
        print('QuantLab at http://'+ADDRESS,flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
