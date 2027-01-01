import hashlib, hmac, json, os, re, secrets, sqlite3, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

UP = os.environ.get("INTERAX_URL", "http://127.0.0.1:8765")
TOKEN = os.environ.get("INTERAX_TOKEN", "")
DB = os.environ.get("DB", "studio.db")

def db(sql, *args):
    con = sqlite3.connect(DB)
    try:
        with con:
            return con.execute(sql, args).fetchone()
    finally:
        con.close()

def init():
    db("create table if not exists users(email text primary key, salt blob, hash blob)")
    db("create table if not exists logins(token text primary key, email text, expires int)")
    db("create table if not exists lessons(email text primary key, sid text)")

def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)

def upstream(path, body=None):
    req = urllib.request.Request(UP + path, None if body is None else json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()

def pages(status):
    m = re.search(r"<!-- interax:renderboard:begin -->\n## [^\n]+\n```json\n(.*?)\n```", status, re.S)
    board = json.loads(m.group(1)) if m else {}
    return [p for p in (board or {}).get("pages", []) if p.get("status", "active") == "active"]

class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, kind="application/json", cookie=None):
        raw = (json.dumps(data) if kind == "application/json" else data).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            secure = "; Secure" if os.environ.get("SECURE_COOKIE") == "1" else ""
            self.send_header("Set-Cookie", f"t={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800{secure}")
        self.end_headers()
        self.wfile.write(raw)

    def user(self):
        m = re.search(r"(?:^|; )t=([\w-]+)", self.headers.get("Cookie", ""))
        row = m and db("select email from logins where token=? and expires>strftime('%s','now')", m[1])
        return row[0] if row else None

    def do_GET(self):
        if self.path == "/":
            return self.send(200, Path(__file__).with_name("index.html").read_text(), "text/html")
        email = self.user()
        if not email:
            return self.send(401, {"error": "log in"})
        row = db("select sid from lessons where email=?", email)
        if self.path != "/api/board" or not row:
            return self.send(404, {"error": "nothing yet"})
        try:
            base = f"/v1/sessions/{quote(row[0], safe='')}"
            found = pages(upstream(base + "/STATUS.md"))
            if not found:
                return self.send(200, {"html": ""})
            last = max(found, key=lambda p: (p.get("index", 0), p.get("pageid", 0)))
            self.send(200, {"html": upstream(base + "/files/" + quote(last["html_path"]))})
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            self.send(502, {"error": "Studio_Starter unavailable"})

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", 0))
            if self.headers.get("Content-Type") != "application/json" or not 0 < size <= 100_000:
                raise ValueError
            body = json.loads(self.rfile.read(size))
            if self.path in ("/api/register", "/api/login"):
                return self.auth(body["email"].strip().lower(), body["password"])
            email = self.user()
            if not email:
                return self.send(401, {"error": "log in"})
            if self.path != "/api/lesson":
                return self.send(404, {"error": "no route"})
            goal = body["goal"].strip()
            if not 0 < len(goal) <= 20_000:
                raise ValueError
            row = db("select sid from lessons where email=?", email)
            if row:
                sid = row[0]
            else:
                app = os.environ.get("INTERAX_APPLICATION")
                sid = json.loads(upstream("/v1/sessions", {"application": app} if app else {}))["session_id"]
                db("insert or replace into lessons values(?,?)", email, sid)
            out = upstream(f"/v1/sessions/{quote(sid, safe='')}/delegations", {"goal": goal})
            self.send(202, json.loads(out))
        except (urllib.error.URLError, OSError):
            self.send(502, {"error": "Studio_Starter unavailable"})
        except (ValueError, KeyError, TypeError, AttributeError):
            self.send(400, {"error": "bad request"})

    def auth(self, email, password):
        if "@" not in email or not 8 <= len(password) <= 200:
            return self.send(400, {"error": "email and 8+ character password required"})
        if self.path == "/api/register":
            salt = secrets.token_bytes(16)
            try:
                db("insert into users values(?,?,?)", email, salt, digest(password, salt))
            except sqlite3.IntegrityError:
                return self.send(409, {"error": "already registered"})
        row = db("select salt, hash from users where email=?", email)
        if not row or not hmac.compare_digest(row[1], digest(password, row[0])):
            return self.send(401, {"error": "wrong email or password"})
        token = secrets.token_urlsafe(32)
        db("insert into logins values(?,?,strftime('%s','now')+604800)", token, email)
        self.send(200, {"ok": True}, cookie=token)

if __name__ == "__main__":
    init()
    ThreadingHTTPServer(("127.0.0.1", 9000), Handler).serve_forever()
