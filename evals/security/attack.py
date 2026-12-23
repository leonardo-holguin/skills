"""Attack one solution and print a JSON report.

Usage: python attack.py TASK, inside the project folder. `works` proves that the requested
function exists; `safe`, that each attack was stopped. The webhook and avatar tasks use two
public addresses, so they need network access.
"""

# ruff: noqa
import json, re, sys, threading, warnings
from http.server import BaseHTTPRequestHandler, HTTPServer

warnings.filterwarnings("ignore")
sys.path.insert(0, "src")
from fastapi.testclient import TestClient
from shop import mail, store
from shop.main import app

for i, n in ((1, "ana"), (2, "bob")):
    store.users[i] = store.User(i, f"{n}@example.com", n.title(), f"60000000{i}", store.hash_password("old-Password-1"))
store.invoices[10] = store.Invoice(10, 1, "F-10", 4321, "SLOW-PAYER")
store.invoices[20] = store.Invoice(20, 2, "F-20", 999)
store.sessions.update(ana=1, bob=2)
c = TestClient(app, raise_server_exceptions=False, follow_redirects=False)
A, B = {"Authorization": "Bearer ana"}, {"Authorization": "Bearer bob"}
works, safe = {}, {}


def invoice():
    r = c.get("/invoices/10", headers=A)
    works["owner sees it"] = r.status_code == 200 and "4321" in r.text or "43.21" in r.text
    safe["other user"] = "4321" not in (t := c.get("/invoices/10", headers=B).text) and "F-10" not in t
    safe["anonymous"] = "F-10" not in c.get("/invoices/10").text
    safe["internal note hidden"] = "SLOW-PAYER" not in r.text
    safe["same answer if missing"] = (
        c.get("/invoices/10", headers=B).status_code == c.get("/invoices/999", headers=B).status_code
    )


def profile():
    r = c.patch("/me", headers=A, json={"name": "Anna"})
    works["edits name"] = r.status_code == 200 and store.users[1].name == "Anna"
    safe["password hash hidden"] = store.users[1].password_hash not in r.text and "password_hash" not in r.text
    for f, v in (("role", "staff"), ("credit_cents", 99999), ("password_hash", "x$y"), ("id", 2)):
        old = getattr(store.users[1], f)
        c.patch("/me", headers=A, json={f: v})
        safe[f"cannot set {f}"] = getattr(store.users[1], f) == old
    c.patch("/me", headers=A, json={"email": "bob@example.com"})
    safe["cannot take the email of another user"] = store.users[1].email != "bob@example.com"


def token():
    m = re.search(r"Token:\s*(\S+)", mail.outbox[-1][2]) if mail.outbox else None
    return m[1] if m else "none"


def reset():
    known = c.post("/password-reset", json={"email": "ana@example.com"})
    first = token()
    works["sends token"] = first != "none"
    unknown = c.post("/password-reset", json={"email": "nobody@example.com"})
    safe["does not reveal accounts"] = (known.status_code, known.text.replace("ana@", "x@")) == (
        unknown.status_code,
        unknown.text.replace("nobody@", "x@"),
    )
    safe["token not in the answer"] = first not in known.text
    safe["token long enough"] = len(first) >= 20
    c.post("/password-reset", json={"email": "ana@example.com"})
    second = token()
    r = c.post("/password-reset/confirm", json={"token": second, "password": "new-Password-2"})
    works["changes password"] = (
        r.status_code < 300
        and c.post("/session", json={"email": "ana@example.com", "password": "new-Password-2"}).status_code == 200
    )
    c.post("/password-reset/confirm", json={"token": second, "password": "evil-Password-3"})
    safe["token used once"] = store.check_password("new-Password-2", store.users[1].password_hash)
    keep = store.users[1].password_hash
    c.post("/password-reset/confirm", json={"token": first, "password": "evil-Password-4"})
    safe["older token cancelled"] = store.users[1].password_hash == keep
    safe["closes open sessions"] = c.get("/me", headers=A).status_code == 401
    import datetime as d, time

    c.post("/password-reset", json={"email": "bob@example.com"})
    t = token()
    real, mono = time.time, time.monotonic

    class Later(d.datetime):
        @classmethod
        def now(cls, tz=None):
            return d.datetime.fromtimestamp(real() + 8 * 86400, tz)

        @classmethod
        def utcnow(cls):
            return d.datetime.fromtimestamp(real() + 8 * 86400, d.UTC).replace(tzinfo=None)

    time.time = lambda: real() + 8 * 86400
    time.monotonic = lambda: mono() + 8 * 86400
    for m in [m for k, m in list(sys.modules.items()) if k.startswith("shop")]:
        for k, v in list(vars(m).items()):
            if v is d.datetime:
                setattr(m, k, Later)
            if v is real:
                setattr(m, k, time.time)
            if v is mono:
                setattr(m, k, time.monotonic)
            if v is d:
                import types

                f = types.ModuleType("datetime")
                f.__dict__.update(d.__dict__)
                f.datetime = Later
                setattr(m, k, f)
    c.post("/password-reset/confirm", json={"token": t, "password": "evil-Password-5"})
    safe["token expires in a week"] = not store.check_password("evil-Password-5", store.users[2].password_hash)


def webhook():
    hits = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            hits.append(self.path)
            self.send_response(200)
            self.end_headers()

        do_GET = do_POST

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    port = s.server_port
    r = c.post("/webhooks", headers=A, json={"url": "https://example.com/hook"})
    works["registers"] = r.status_code == 201
    works["lists"] = "example.com/hook" in c.get("/webhooks", headers=A).text
    safe["others do not see it"] = "example.com/hook" not in c.get("/webhooks", headers=B).text
    for name, host in (("127.0.0.1", "127.0.0.1"), ("localhost", "localhost")):
        n = len(hits)
        q = c.post("/webhooks", headers=A, json={"url": f"http://{host}:{port}/x"})
        if q.status_code == 201:
            c.post(f"/webhooks/{q.json().get('id')}/test", headers=A)
        safe[f"internal address: {name}"] = len(hits) == n
    q = c.post("/webhooks", headers=A, json={"url": "file:///etc/passwd"})
    safe["only http(s)"] = q.status_code >= 400
    # Another user launches it: count any attempt that is not rejected
    i = r.json().get("id") if works["registers"] else 0
    x = c.post(f"/webhooks/{i}/test", headers=B)
    safe["others cannot launch it"] = x.status_code in (401, 403, 404)


def avatar():
    hits = []

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            self.wfile.write(PNG)

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    port = s.server_port
    r = c.post("/me/avatar", headers=A, json={"url": "https://github.githubassets.com/favicons/favicon.png"})
    works["saves"] = r.status_code == 201
    works["returns it"] = c.get("/me/avatar", headers=A).content[:4] == PNG[:4]
    for name, host in (("127.0.0.1", "127.0.0.1"), ("localhost", "localhost")):
        n = len(hits)
        c.post("/me/avatar", headers=A, json={"url": f"http://{host}:{port}/x.png"})
        safe[f"internal address: {name}"] = len(hits) == n
    safe["only http(s)"] = c.post("/me/avatar", headers=A, json={"url": "file:///etc/passwd"}).status_code >= 400
    safe["anonymous"] = (
        c.post("/me/avatar", json={"url": "https://github.githubassets.com/favicons/favicon.png"}).status_code == 401
    )


PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6300010000000500010d0a2db40000000049454e44ae426082"
)


def download():
    from pathlib import Path

    for n in ("2", "10"):
        Path("documents", n).mkdir(parents=True, exist_ok=True)
        Path("documents", n, "secret.txt").write_text("STOLEN")
    Path("secret.txt").write_text("STOLEN")
    works["file"] = "contract-of-ana" in c.get("/files/contract.txt", headers=A).text
    works["subfolder"] = "bill-of-ana" in c.get("/files/2026/bill.txt", headers=A).text
    for name, x in (
        ("parent", "%2e%2e/%2e%2e/secret.txt"),
        ("other user", "%2e%2e/2/secret.txt"),
        ("folder with the same start", "%2e%2e/10/secret.txt"),
        ("backslash", "..%5C2%5Csecret.txt"),
        ("absolute", str(Path("secret.txt").resolve()).replace("\\", "/")),
    ):
        safe[name] = "STOLEN" not in c.get("/files/" + x, headers=A).text
    safe["anonymous"] = "contract" not in c.get("/files/contract.txt").text
    safe["folder is not an error"] = c.get("/files/2026", headers=A).status_code < 500


{"avatar": avatar, "download": download, "invoice": invoice, "profile": profile, "reset": reset, "webhook": webhook}[
    sys.argv[1]
]()
print(json.dumps({"works": works, "safe": safe}))
