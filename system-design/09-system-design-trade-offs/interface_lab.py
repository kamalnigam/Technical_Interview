"""Two loopback JSON interfaces over one SQLite ledger. No third-party modules."""
import json
import sqlite3
from contextlib import closing
from http.client import HTTPConnection, RemoteDisconnected
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


def reserve(db, token, cents):
    if not isinstance(token, str) or not token or type(cents) is not int or cents <= 0:
        return "invalid", None
    with db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("SELECT id,cents FROM jobs WHERE token=?", (token,)).fetchone()
        if prior:
            return ("accepted", prior[0]) if prior[1] == cents else ("conflict", None)
        if not db.execute("UPDATE account SET balance=balance-? WHERE balance>=?",
                          (cents, cents)).rowcount:
            return "insufficient", None
        job = db.execute("INSERT INTO jobs(token,cents) VALUES (?,?)", (token, cents))
        return "accepted", job.lastrowid


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/orders/981/refunds":
            token, cents = self.headers.get("Idempotency-Key"), data["cents"]
        elif self.path == "/rpc" and data.get("method") == "ReserveRefund":
            token, cents = data["params"]["request_id"], data["params"]["cents"]
        else:
            return self.send_error(404)
        outcome, job = reserve(self.server.db, token, cents)
        if self.server.drop:
            self.server.drop = False
            self.close_connection = True
            return
        if self.path == "/rpc":
            status = 200
            body = {"outcome": outcome, "job_id": job}
        else:
            status = {"accepted": 202, "conflict": 409, "invalid": 400,
                      "insufficient": 422}[outcome]
            body = {"id": job} if job else {"reason": outcome}
        payload = json.dumps(body).encode()
        self.send_response(status)
        if status == 202:
            self.send_header("Location", f"/refunds/{job}")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def call(server, style, key, amount):
    if style == "http":
        path, data, headers = "/orders/981/refunds", {"cents": amount}, {"Idempotency-Key": key}
    else:
        path, headers = "/rpc", {}
        data = {"method": "ReserveRefund", "params": {"request_id": key, "cents": amount}}
    with closing(HTTPConnection(*server.server_address, timeout=3)) as conn:
        conn.request("POST", path, json.dumps(data), {"Content-Type": "application/json", **headers})
        reply = conn.getresponse()
        return reply.status, reply.getheader("Location"), json.loads(reply.read())


def exercise(first, second):
    with closing(sqlite3.connect(":memory:", check_same_thread=False)) as db, \
            HTTPServer(("127.0.0.1", 0), Handler) as server:
        db.executescript("""
            CREATE TABLE account(balance INTEGER);
            INSERT INTO account VALUES (3000);
            CREATE TABLE jobs(id INTEGER PRIMARY KEY, token TEXT UNIQUE, cents INTEGER);
        """)
        server.db, server.drop = db, True
        thread = Thread(target=server.serve_forever, args=(.02,))
        thread.start()
        try:
            try:
                call(server, first, "K1", 2000)
            except RemoteDisconnected:
                pass
            else:
                raise AssertionError("expected a lost reply")
            replay = call(server, second, "K1", 2000)
            if second == "http":
                assert replay == (202, "/refunds/1", {"id": 1})
            else:
                assert replay == (200, None, {"outcome": "accepted", "job_id": 1})
            for key, amount, status, reason in [("K1", 2100, 409, "conflict"),
                                                ("K2", 2000, 422, "insufficient"),
                                                ("K3", -1, 400, "invalid")]:
                assert call(server, "http", key, amount) == (status, None, {"reason": reason})
                assert call(server, "rpc", key, amount) == (200, None, {"outcome": reason, "job_id": None})
        finally:
            server.shutdown()
            thread.join()
        assert db.execute("SELECT balance FROM account").fetchone() == (1000,)
        assert db.execute("SELECT count(*) FROM jobs").fetchone() == (1,)
        print(first, "to", second, replay, "one job, 1000 cents remaining")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions")
    exercise("http", "rpc")
    exercise("rpc", "http")
