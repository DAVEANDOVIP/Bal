import json
import math
import sqlite3
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "presence.sqlite3"
lock = threading.Lock()


def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS presence (
            role TEXT PRIMARY KEY,
            x REAL NOT NULL,
            z REAL NOT NULL,
            yaw REAL NOT NULL,
            motion TEXT NOT NULL,
            offering TEXT NOT NULL,
            lit INTEGER NOT NULL,
            updated_at REAL NOT NULL
        )
        """
    )
    return connection


def valid_presence(state):
    if not isinstance(state, dict):
        return False
    if state.get("role") not in ("davo", "mysh"):
        return False
    for key, minimum, maximum in (("x", -4, 4), ("z", -154, 10), ("yaw", -math.pi, math.pi)):
        value = state.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            return False
        if value < minimum or value > maximum:
            return False
    if state.get("motion") not in ("idle", "walk", "approach", "dance", "eat", "candle"):
        return False
    if state.get("offering") not in ("", "Rosas", "Veladora"):
        return False
    return isinstance(state.get("lit"), bool)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "public"), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        if urlparse(self.path).path != "/api/presence":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            state = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            state = None
        if not valid_presence(state):
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"error":"invalid presence"}')
            return

        import time

        now = time.time()
        role = state["role"]
        partner_role = "mysh" if role == "davo" else "davo"
        with lock:
            connection = db()
            connection.execute(
                """
                INSERT INTO presence(role,x,z,yaw,motion,offering,lit,updated_at)
                VALUES(?,?,?,?,?,?,?,?)
                ON CONFLICT(role) DO UPDATE SET
                    x=excluded.x,z=excluded.z,yaw=excluded.yaw,motion=excluded.motion,
                    offering=excluded.offering,lit=excluded.lit,updated_at=excluded.updated_at
                """,
                (
                    role,
                    state["x"],
                    state["z"],
                    state["yaw"],
                    state["motion"],
                    state["offering"],
                    int(state["lit"]),
                    now,
                ),
            )
            row = connection.execute(
                "SELECT role,x,z,yaw,motion,offering,lit,updated_at FROM presence WHERE role=? AND updated_at>?",
                (partner_role, now - 15),
            ).fetchone()
            connection.commit()
            connection.close()

        partner = None
        if row:
            partner = {
                "role": row["role"],
                "x": row["x"],
                "z": row["z"],
                "yaw": row["yaw"],
                "motion": row["motion"],
                "offering": row["offering"],
                "lit": bool(row["lit"]),
            }
        payload = json.dumps({"partner": partner}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    connection = db()
    connection.close()
    server = ThreadingHTTPServer(("0.0.0.0", 8890), Handler)
    print("Hosting Caminando juntos on http://0.0.0.0:8890")
    server.serve_forever()
