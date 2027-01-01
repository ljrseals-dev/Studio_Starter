import json, os, tempfile, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
import gateway, studio

class Flow(unittest.TestCase):
    def test_lesson_and_block(self):
        gateway.DB = os.path.join(tempfile.mkdtemp(), "t.db"); studio.init()
        answers = iter(["<h1>Fractions</h1>", "<script>x()</script>"])
        studio.ask_model = lambda goal: next(answers)
        server = ThreadingHTTPServer(("127.0.0.1", 0), studio.Studio)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        def call(path, body=None, cookie=""):
            req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}",
                body and json.dumps(body).encode(), {"Content-Type": "application/json", "Cookie": cookie})
            try:
                with urllib.request.urlopen(req) as r: return r.status, json.load(r), r.headers.get("Set-Cookie", "")
            except urllib.error.HTTPError as e: return e.code, {}, ""
        self.assertEqual(call("/api/lesson", {"goal": "g"})[0], 401)
        cookie = call("/api/register", {"email": "a@b.co", "password": "longpassword"})[2].split(";")[0]
        self.assertEqual(call("/api/lesson", {"goal": "fractions"}, cookie)[0], 202)
        self.assertEqual(call("/api/lesson", {"goal": "again"}, cookie)[0], 422)
        self.assertIn("Fractions", call("/api/board", cookie=cookie)[1]["html"])
        server.shutdown()

if __name__ == "__main__":
    unittest.main()
