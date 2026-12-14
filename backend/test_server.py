import json, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
import server

class GuardianTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        server.DB=str(Path(self.tmp.name)/"test.sqlite")
        server.TOKEN="test-only-secret"
        self.http=server.ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
        self.thread=threading.Thread(target=self.http.serve_forever,daemon=True)
        self.thread.start()
        self.url="http://127.0.0.1:"+str(self.http.server_port)
    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.thread.join()
        self.tmp.cleanup()
    def request(self,path,data=None,admin=False,origin=None):
        headers={"Origin":origin or server.ORIGIN}
        if admin: headers["Authorization"]="Bearer "+server.TOKEN
        if data is not None: headers["Content-Type"]="application/json"
        req=urllib.request.Request(self.url+path,data=None if data is None else json.dumps(data).encode(),headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=5) as r: return r.status,json.load(r)
        except urllib.error.HTTPError as r:
            return r.code,json.load(r)
    def test_pending_then_approved(self):
        status,receipt=self.request("/entries",{"body":"Morning coffee"})
        self.assertEqual(status,201)
        self.assertEqual(self.request("/entries")[1]["entries"],[])
        self.assertEqual(self.request("/moderation")[0],403)
        self.assertEqual(self.request("/moderation",{"id":receipt["id"],"status":"approved"})[0],403)
        self.assertEqual(self.request("/moderation",admin=True)[1]["entries"][0]["body"],"Morning coffee")
        self.assertEqual(self.request("/moderation",{"id":receipt["id"],"status":"approved"},True)[0],200)
        self.assertEqual(self.request("/entries")[1]["entries"][0]["body"],"Morning coffee")
        self.assertEqual(self.request("/moderation",{"id":receipt["id"],"status":"rejected"},True)[0],404)
    def test_rejected_never_public(self):
        _,receipt=self.request("/entries",{"body":"Example"})
        self.assertEqual(self.request("/moderation",{"id":receipt["id"],"status":"rejected"},True)[0],200)
        self.assertEqual(self.request("/entries")[1]["entries"],[])
    def test_invalid(self):
        for body in ("","   ","x"*501,42,None):
            self.assertEqual(self.request("/entries",{"body":body})[0],400)
        self.assertEqual(self.request("/entries",{"body":"test"},origin="https://invalid.example")[0],403)
        self.assertEqual(self.request("/missing")[0],404)
    def test_persistence(self):
        _,receipt=self.request("/entries",{"body":"Persistent"})
        with server.connect() as c:
            self.assertEqual(c.execute("SELECT body FROM entries WHERE id=?",(receipt["id"],)).fetchone()[0],"Persistent")

if __name__=="__main__": unittest.main()
