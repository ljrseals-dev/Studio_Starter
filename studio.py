"""Standalone Studio_Starter: accounts, lesson writing and board in one process.
Reuses gateway.py for accounts. Standard library only; no agent server needed."""
import json, os, re, urllib.request
from http.server import ThreadingHTTPServer
import gateway

SYSTEM = ("Write one short lesson as an HTML fragment using headings, paragraphs, lists, tables "
          "and inline styles. No scripts, links, images or forms.")
HEAD = ('<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
        'content="default-src \'none\'; style-src \'unsafe-inline\'">')
BLOCKED = re.compile(r"<\s*/?\s*(script|iframe|object|embed|form|meta|link|base)\b|\son\w+\s*=|javascript:", re.I)

def ask_model(goal):
    body = {"model": os.environ.get("STUDIO_MODEL", "grok-4.5"), "max_tokens": 3000,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": goal}]}
    req = urllib.request.Request("https://api.x.ai/v1/chat/completions", json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["XAI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"]

def check(html):
    """Simple rule gate, not a fact check."""
    html = re.sub(r"^```(?:html)?\s*|\s*```$", "", html.strip())
    return html if html and not BLOCKED.search(html) else None

class Studio(gateway.Handler):
    def do_GET(self):
        if self.path != "/api/board":
            return super().do_GET() if self.path == "/" else self.send(404, {"error": "no route"})
        email = self.user()
        if not email:
            return self.send(401, {"error": "log in"})
        row = gateway.db("select html from boards where email=?", email)
        self.send(200, {"html": HEAD + row[0] if row else ""})

    def do_POST(self):
        if self.path != "/api/lesson":
            return super().do_POST()
        email = self.user()
        if not email:
            return self.send(401, {"error": "log in"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if self.headers.get("Content-Type") != "application/json" or not 0 < size <= 100_000:
                raise ValueError
            goal = json.loads(self.rfile.read(size))["goal"].strip()
            if not 0 < len(goal) <= 20_000:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.send(400, {"error": "bad request"})
        try:
            html = check(ask_model(goal))
        except (OSError, KeyError, ValueError, IndexError, TypeError, AttributeError):
            return self.send(502, {"error": "model request failed; check XAI_API_KEY"})
        if not html:
            return self.send(422, {"error": "lesson blocked by safety check; try again"})
        gateway.db("insert or replace into boards values(?,?)", email, html)
        self.send(202, {"ok": True})

def init():
    gateway.init()
    gateway.db("create table if not exists boards(email text primary key, html text)")

if __name__ == "__main__":
    init()
    print("Studio_Starter on http://127.0.0.1:9000")
    ThreadingHTTPServer(("127.0.0.1", 9000), Studio).serve_forever()
