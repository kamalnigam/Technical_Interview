"""Local HTTP exercise. Two stateless handlers share a temporary SQLite store.
Only the fixed demo order and one simulated authenticated principal are modeled.
"""
import http.client
import json
import sqlite3
from contextlib import closing, ExitStack
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        if code == 202:
            self.send_header("Location", f"/operations/{body['operation']}")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/orders/981/refunds":
            return self.send_error(404)
        key = self.headers.get("Idempotency-Key")
        amount = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["cents"]
        if not key or type(amount) is not int or amount <= 0:
            return self.send_error(400)
        with closing(sqlite3.connect(self.server.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT cents,id FROM jobs WHERE token=?", (key,)).fetchone()
            if row:
                operation = row[1]
                code = 202 if row[0] == amount else 409
            elif db.execute("UPDATE balance SET cents=cents-? WHERE cents>=?",
                            (amount, amount)).rowcount:
                operation = db.execute("INSERT INTO jobs(token,cents) VALUES (?,?)",
                                       (key, amount)).lastrowid
                code = 202
            else:
                code = 422
        if self.server.drop:
            self.server.drop = False  # simulate a lost response after commit
            self.close_connection = True
            return
        self.reply(code, {"operation": operation} if code == 202 else {"error": code})

    def do_GET(self):
        prefix = "/operations/"
        if not self.path.startswith(prefix) or not self.path[len(prefix):].isdigit():
            return self.send_error(404)
        with closing(sqlite3.connect(self.server.path)) as db:
            row = db.execute("SELECT cents FROM jobs WHERE id=?",
                             (self.path[len(prefix):],)).fetchone()
        if not row:
            return self.send_error(404)
        self.reply(200, {"cents": row[0], "state": "pending"})


def call(server, key=None, cents=None):
    with closing(http.client.HTTPConnection(*server.server_address, timeout=3)) as conn:
        if key is None:
            conn.request("GET", "/operations/1")
        else:
            conn.request("POST", "/orders/981/refunds", json.dumps({"cents": cents}),
                         {"Idempotency-Key": key, "Content-Type": "application/json"})
        response = conn.getresponse()
        return response.status, response.getheader("Location"), json.loads(response.read())


def run(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
          CREATE TABLE balance(cents INTEGER);
          INSERT INTO balance VALUES (3000);
          CREATE TABLE jobs(id INTEGER PRIMARY KEY, token TEXT UNIQUE, cents INTEGER);
        """)
    with ExitStack() as stack:
        servers = []
        for drop in (True, False):
            server = stack.enter_context(HTTPServer(("127.0.0.1", 0), Handler))
            server.path, server.drop = path, drop
            Thread(target=server.serve_forever, args=(.02,), daemon=True).start()
            stack.callback(server.shutdown)
            servers.append(server)
        a, b = servers
        try:
            call(a, "K1", 2000)
        except http.client.RemoteDisconnected:
            print("A committed and disconnected before replying")
        else:
            raise AssertionError("expected disconnect")
        assert call(b, "K1", 2000) == (202, "/operations/1", {"operation": 1})
        assert call(b, "K1", 2100)[0] == 409
        assert call(a, "K2", 2000)[0] == 422
        assert call(a) == (200, None, {"cents": 2000, "state": "pending"})
        with closing(sqlite3.connect(path)) as db:
            assert db.execute("SELECT cents FROM balance").fetchone() == (1000,)
            assert db.execute("SELECT count(*) FROM jobs").fetchone() == (1,)
        print("B replayed 202, conflict 409, insufficient balance 422, status 200")
        print("One pending job, 1000 cents left")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    with TemporaryDirectory() as root:
        run(Path(root) / "demo.db")
