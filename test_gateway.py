import json, os, tempfile, threading, unittest, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import gateway

class Fake(BaseHTTPRequestHandler):
    def reply(self, text):
        self.send_response(200); self.end_headers(); self.wfile.write(text.encode())
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.reply(json.dumps({"delegationId": "d1"} if "delegations" in self.path else {"session_id": "s1"}))
    def do_GET(self):
        board = json.dumps({"pages": [{"pageid": 0, "html_path": "renderboard/p.html"}]})
        self.reply(f"<!-- interax:renderboard:begin -->\n## renderboard\n```json\n{board}\n```\n" if "STATUS" in self.path else "<h1>board</h1>")
    def log_message(self, *a): pass

def serve(handler):
    s = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}"

class Flow(unittest.TestCase):
    def test_flow(self):
        gateway.DB = os.path.join(tempfile.mkdtemp(), "t.db"); gateway.init()
        gateway.UP = serve(Fake); url = serve(gateway.Handler)
        def call(path, body=None, cookie=""):
            req = urllib.request.Request(url + path, body and json.dumps(body).encode(), {"Content-Type": "application/json", "Cookie": cookie})
            try:
                with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read()), r.headers.get("Set-Cookie", "")
            except urllib.error.HTTPError as e: return e.code, {}, ""
        creds = {"email": "a@b.co", "password": "longpassword"}
        self.assertEqual(call("/api/board")[0], 401)
        self.assertEqual(call("/api/login", creds)[0], 401)
        cookie = call("/api/register", creds)[2].split(";")[0]
        self.assertEqual(call("/api/register", creds)[0], 409)
        self.assertEqual(call("/api/login", creds)[0], 200)
        self.assertEqual(call("/api/lesson", {"goal": "hi"}, cookie)[:2], (202, {"delegationId": "d1"}))
        self.assertEqual(call("/api/board", cookie=cookie)[1], {"html": "<h1>board</h1>"})

if __name__ == "__main__":
    unittest.main()
