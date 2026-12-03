"""Local-only API for the separate Vue application."""
import csv
import io
import json
import logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.indicator_dictionary import dictionary
from src.input_validation import validate, mapped_csv
from src import analysis_store
from src.statement_ratios import calculate, FIELDS

from src.web_service import (
    load_bundles, public_bundle, read_csv, risk_predict, cost_predict, benchmark,
)


def main():
    bundles = load_bundles()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, payload, content_type="application/json; charset=utf-8"):
            if isinstance(payload, dict):
                payload = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)

        def route(self, post=False):
            url = urlsplit(self.path)
            if not post and url.path == "/api/models":
                self.reply(200, {"models": [public_bundle(b) for b in bundles.values()]})
                return
            if not post and url.path == "/api/benchmark":
                self.reply(200, benchmark())
                return
            if url.path == "/api/statement-ratios":
                if post:
                    self.reply(200, calculate(json.loads(self.upload_body().decode("utf-8-sig"))))
                else:
                    self.reply(200, {"fields": FIELDS})
                return
            query = parse_qs(url.query)
            if not post and url.path == "/api/analyses":
                self.reply(200, analysis_store.listing())
                return
            if not post and url.path == "/api/analysis":
                self.reply(200, analysis_store.read(query.get("id", [""])[0]))
                return
            if not post and url.path == "/api/company":
                self.reply(200, analysis_store.company_history(query.get("company", [""])[0]))
                return
            if post and url.path == "/api/outcomes":
                self.reply(200, analysis_store.outcomes(query.get("id", [""])[0], self.upload_body()))
                return
            allowed = ["/api/predict", "/api/validate", "/api/save"] if post else ["/api/template", "/api/example", "/api/dictionary"]
            if url.path not in allowed:
                self.reply(404, {"error": "Ismeretlen végpont."})
                return
            identifier = parse_qs(url.query).get("model", [""])[0]
            if identifier not in bundles:
                raise ValueError("Válassz egy elérhető modellt.")
            bundle = bundles[identifier]
            if not post and url.path == "/api/dictionary":
                self.reply(200, dictionary(bundle))
                return
            if not post:
                content = bundle["example"]
                if url.path == "/api/template":
                    stream = io.StringIO(newline="")
                    names = bundle["columns"]
                    if bundle["task"] == "risk":
                        names = ["company_id", *names]
                    csv.writer(stream).writerow(names)
                    content = stream.getvalue()
                self.reply(200, content.encode("utf-8-sig"), "text/csv; charset=utf-8")
                return
            body = self.upload_body()
            mapping = json.loads(query.get("mapping", ["{}"])[0])
            report = validate(bundle, body, mapping)
            if url.path == "/api/validate":
                self.reply(200, report)
                return
            if not report["ok"]:
                self.reply(400, {"error": "A fájl javítandó hibákat tartalmaz.", "validation": report})
                return
            expected = query.get("fingerprint", [None])[0]
            if expected and expected != report["fingerprint"]:
                self.reply(409, {"error": "Megváltozott a fájl, a hozzárendelés vagy a modell. Ellenőrizd újra."})
                return
            frame, delimiter, _ = mapped_csv(body, mapping)
            predict = risk_predict if bundle["task"] == "risk" else cost_predict
            result = predict(bundle, frame, delimiter)
            if url.path == "/api/save":
                self.reply(201, analysis_store.save(bundle, body, mapping, result, report))
            else:
                self.reply(200, result)

        def upload_body(self):
            size = self.headers.get("Content-Length", "")
            if not size.isascii() or not size.isdecimal() or len(size) > 9 or not 0 < int(size) <= 2_000_000:
                raise ValueError("A feltöltés mérete 1 bájt és 2 MB közötti lehet.")
            self.connection.settimeout(30)
            body = self.rfile.read(int(size))
            if len(body) != int(size):
                raise ValueError("A feltöltés megszakadt.")
            return body

        def handle_request(self, post=False):
            try:
                self.route(post)
            except (ValueError, UnicodeError, csv.Error) as error:
                self.reply(400, {"error": str(error)})
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                logging.warning("A kliens kapcsolata megszakadt.")
            except Exception:
                logging.exception("API hiba")
                self.reply(500, {"error": "A feldolgozás sikertelen. Részletek az API termináljában."})

        def do_GET(self):
            self.handle_request()

        def do_POST(self):
            self.handle_request(True)

    print(f"{len(bundles)} mentett modell. API: http://127.0.0.1:8000", flush=True)
    with HTTPServer(("127.0.0.1", 8000), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
