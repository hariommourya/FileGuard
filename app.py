"""FileGuard • ABES project 14. Python 3.10+ standard library only."""
import hashlib, sqlite3, json, secrets, os, webbrowser, io, csv, stat
from datetime import datetime
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(__file__).resolve().parent
SAMPLE = {'app.conf':'logging=on\n', 'notes.txt':'Draft\n', 'policy.txt':'Review changes weekly.\n',
          'assets/colors.css':'body {color: navy;}\n','archive.txt':'Retained\n','inventory.csv':'item,count\nMouse,4\n'}
def linked(info):
    return stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes',0) & 1024

def snapshot(folder):
    result = {}
    def visit(p):
        info = p.lstat()
        if linked(info):
            raise ValueError('Remove links or junctions from the monitored path.')
        if stat.S_ISDIR(info.st_mode):
            for child in sorted(p.iterdir()):
                visit(child)
        elif stat.S_ISREG(info.st_mode):
            digest = hashlib.sha256()
            with p.open('rb') as stream:
                for block in iter(lambda: stream.read(1048576), b''):
                    digest.update(block)
            after = p.lstat()
            if (info.st_size,info.st_mtime_ns,info.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino):
                raise ValueError('File changed while reading. Retry verification.')
            result[p.relative_to(folder).as_posix()] = digest.hexdigest()
        else:
            raise ValueError('Only regular files and folders are supported.')
    visit(folder)
    return result

def compare(old,new):
    rows = []
    for name in sorted(old.keys() | new.keys()):
        a,b = old.get(name,''),new.get(name,'')
        status = 'Added' if not a else 'Missing' if not b else 'Modified' if a!=b else 'Unchanged'
        rows.append(dict(name=name, before=a, after=b, status=status,review='',note=''))
    return sorted(rows,key=lambda r:['Modified','Missing','Added','Unchanged'].index(r['status']))

class Lab:
    def __init__(self,root):
        self.root=root
        self.db=sqlite3.connect(root/'history.sqlite3')
        self.db.execute('CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, area TEXT, stamp TEXT, kind TEXT, data TEXT)')
        (root/'Watch').mkdir(exist_ok=True)
    def history(self,area):
        return [dict(id=i,time=t,kind=k,rows=json.loads(d)) for i,t,k,d in self.db.execute(
            'SELECT id,stamp,kind,data FROM runs WHERE area=? ORDER BY id DESC',(area,))]
    def action(self,area,op,p):
        if area not in ['Demo','Watch']: raise ValueError('Unknown workspace')
        runs=self.history(area)
        base=next((r for r in runs if r['kind']=='Baseline'),None)
        folder=self.root/area
        if op=='read': return runs
        if op=='review':
            if not runs or runs[0]['id']!=p['id']: raise ValueError('Refresh the latest scan.')
            rows=runs[0]['rows']
            reason=p['note'].strip()
            if not reason or len(reason)>240 or p['review'] not in ['Expected','Unexpected']:
                raise ValueError('Select a decision and give a short reason.')
            for row in rows:
                if row['name']==p['name'] and row['status']!='Unchanged':
                    row.update(review=p['review'],note=reason)
                    with self.db: self.db.execute('UPDATE runs SET data=? WHERE id=?',(json.dumps(rows),p['id']))
                    return self.history(area)
            raise ValueError('Select a changed file.')
        if op=='start' and area=='Demo':
            if runs: raise ValueError('Demo already initialized.')
            folder.mkdir()
            for name,data in SAMPLE.items():
                path=folder/name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(data.encode())
            op='baseline'
        if op=='simulate' and area=='Demo' and base:
            old={r['name']:r['after'] for r in base['rows']}
            if len(runs)!=1 or snapshot(folder)!=old:
                raise ValueError('Simulation requires the original demo. Verify changes instead.')
            (folder/'app.conf').write_bytes(b'logging=off\n')
            (folder/'notes.txt').write_bytes(b'Final\n')
            (folder/'archive.txt').unlink()
            with (folder/'debug.log').open('xb') as f: f.write(b'Debug enabled\n')
            op='scan'
        if op not in ['baseline','scan']: raise ValueError('Invalid action')
        now=snapshot(folder)
        if op=='baseline':
            if not now: raise ValueError('Place files in Watch first.')
            if area=='Demo' and runs: raise ValueError('Demo baseline is fixed.')
            old=now
        elif base: old={r['name']:r['after'] for r in base['rows']}
        else: raise ValueError('Record a baseline first.')
        rows=compare(old,now)
        with self.db: self.db.execute('INSERT INTO runs(area,stamp,kind,data) VALUES(?,?,?,?)',
            (area,datetime.now().astimezone().isoformat(timespec='seconds'),'Baseline' if op=='baseline' else 'Verification',json.dumps(rows)))
        return self.history(area)

def main():
    lab=Lab(ROOT)
    token=secrets.token_hex(24)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,data,mime):
            self.send_response(200)
            self.send_header('Content-Type',mime+'; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.path!='/' or self.headers.get('Host')!=host: return self.send_error(404)
            self.send((ROOT/'dashboard.html').read_text(encoding='utf-8-sig').replace('TOKEN_HERE',token).encode(),'text/html')
        def do_POST(self):
            if self.path!='/api' or self.headers.get('Origin')!=url or self.headers.get('X-Key')!=token or self.headers.get('Host')!=host:
                return self.send_error(403)
            try:
                n=int(self.headers['Content-Length'])
                if not 0<n<8192: raise ValueError('Invalid size')
                p=json.loads(self.rfile.read(n))
                data=lab.action(p['area'],p['op'],p)
            except (ValueError,OSError,KeyError,sqlite3.Error,TypeError,AttributeError) as e:
                data={'error':str(e)}
            self.send(json.dumps(data).encode(),'application/json')
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        host='127.0.0.1:'+str(server.server_port)
        url='http://'+host
        print(url,flush=True)
        if not os.getenv('FILEGUARD_TEST'): webbrowser.open(url)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
        finally: lab.db.close()
if __name__=='__main__': main()
