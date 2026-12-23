import json
import os
import psycopg

from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):

    def respond(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def respond_json(self, status, data):
        self.respond(
            status,
            "application/json",
            json.dumps(data).encode()
        )

    def do_GET(self):
        path = urlsplit(self.path).path

        if path == "/":
            self.respond(
                200, "text/plain",
                (ROOT / "index.html").read_bytes()
            )

        elif path == "/version.txt":
            self.respond(
                200, "text/plain",
                (ROOT / "version.txt").read_bytes()
            )

        elif path == "/api/services":
            try:
                with psycopg.connect(
                    host=os.getenv("DB_HOST", "db"),
                    dbname=os.getenv("DB_NAME", "incidentdb"),
                    user=os.getenv("DB_USER", "incidentreader"),
                    password=os.getenv("DB_APP_PASSWORD", ""),
                    connect_timeout=3,
                    options="-c statement_timeout=3000",
                    row_factory=dict_row
                ) as connection:

                    records = connection.execute(
                        "SELECT * FROM service_registry "
                        "ORDER BY service_name"
                    ).fetchall()

                self.respond_json(200, {"services": records})

            except psycopg.Error:
                self.respond_json(
                    503, {"error": "Database unavailable"}
                )

        else:
            self.respond_json(404, {"error": "Not found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
