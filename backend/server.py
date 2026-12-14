"""Local First Voice API. Deploy behind HTTPS and a rate-limiting proxy."""
import os, sqlite3, json, secrets, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
DB=os.environ.get("GRATIPHI_DB","gratiphi.sqlite")
ORIGIN=os.environ.get("GRATIPHI_ORIGIN","http://localhost:5173")
TOKEN=os.environ.get("GRATIPHI_ADMIN_TOKEN","")
def connect():
    c=sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS entries(id TEXT PRIMARY KEY, body TEXT NOT NULL, created INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected')))")
    return c
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data):
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Access-Control-Allow-Origin",ORIGIN)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin",ORIGIN)
        self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type")
        self.end_headers()
    def admin(self):
        return bool(TOKEN) and secrets.compare_digest(self.headers.get("Authorization",""),"Bearer "+TOKEN)
    def do_GET(self):
        if self.path not in ("/entries","/moderation"): return self.reply(404,{"error":"Not found"})
        if self.path=="/moderation" and not self.admin(): return self.reply(403,{"error":"Forbidden"})
        status="pending" if self.path=="/moderation" else "approved"
        with connect() as c:
            rows=c.execute("SELECT id,body,created FROM entries WHERE status=? ORDER BY created DESC,id LIMIT 50",(status,)).fetchall()
        self.reply(200,{"entries":[dict(zip(("id","body","created"),r)) for r in rows]})
    def do_POST(self):
        if self.path not in ("/entries","/moderation"): return self.reply(404,{"error":"Not found"})
        if self.path=="/moderation" and not self.admin(): return self.reply(403,{"error":"Forbidden"})
        if self.path=="/entries" and self.headers.get("Origin")!=ORIGIN: return self.reply(403,{"error":"Origin refused"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096: return self.reply(413,{"error":"Invalid size"})
            if self.headers.get_content_type()!="application/json": return self.reply(415,{"error":"JSON required"})
            data=json.loads(self.rfile.read(n))
            if not isinstance(data,dict): raise ValueError()
        except (ValueError,UnicodeError): return self.reply(400,{"error":"Invalid request"})
        with connect() as c:
            if self.path=="/entries":
                body=data.get("body")
                if not isinstance(body,str) or not 1<=len(body.strip())<=500: return self.reply(400,{"error":"Enter 1–500 characters"})
                if c.execute("SELECT count(*) FROM entries WHERE status='pending'").fetchone()[0]>=1000: return self.reply(503,{"error":"Queue full"})
                ident=secrets.token_hex(16)
                c.execute("INSERT INTO entries VALUES(?,?,?,?)",(ident,body.strip(),int(time.time()),"pending"))
                c.commit()
                return self.reply(201,{"id":ident,"status":"pending"})
            status=data.get("status")
            ident=data.get("id")
            if status not in ("approved","rejected") or not isinstance(ident,str): return self.reply(400,{"error":"Invalid decision"})
            changed=c.execute("UPDATE entries SET status=? WHERE id=? AND status='pending'",(status,ident)).rowcount
            c.commit()
            self.reply(200 if changed else 404,{"updated":bool(changed)})
if __name__=="__main__":
    ThreadingHTTPServer(("127.0.0.1",int(os.environ.get("PORT","8000"))),Handler).serve_forever()
