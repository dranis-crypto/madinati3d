# tiny HTTP server with Range support + one injected failure, for testing the loader
import http.server,os,sys,re
ROOT=sys.argv[1]; fails={'n':0}
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p=os.path.join(ROOT,self.path.lstrip('/').split('?')[0])
        if not os.path.isfile(p): self.send_error(404); return
        d=open(p,'rb').read(); r=self.headers.get('Range')
        if r and 'zip' in p:
            a,b=map(int,re.match(r'bytes=(\d+)-(\d+)',r).groups())
            if a>0 and fails['n']==0: fails['n']=1; self.send_error(503); return   # simulate a drop once
            self.send_response(206); self.send_header('Content-Range',f'bytes {a}-{b}/{len(d)}'); body=d[a:b+1]
        else: self.send_response(200); body=d
        self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,*a): sys.stderr.write(self.requestline+'\n')
http.server.HTTPServer(('127.0.0.1',8765),H).serve_forever()
