"""Local HTTP surface for Forgehall.

One JSON API, one set of static assets, one loopback interface. The server
never receives a provider key: a live Scout reads the named environment
variable in the engine process. It accepts no remote connection and has no
market-feed or order route.
"""
from __future__ import annotations

import json
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import VERSION, WorkstationError
from .store import Store

MAX_BODY = 64 * 1024
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".webmanifest": "application/manifest+json",
}


class Api:
    def __init__(self, store):
        self.store = store

    def get(self, path, query):
        parts = [unquote(part) for part in path.strip("/").split("/") if part]
        if len(parts) == 3 and parts[:2] == ["api", "blind"]:
            return 200, self.store.blind_sheet(parts[2])
        if parts == ["api", "health"]:
            return 200, {"status": "OK", "version": VERSION}
        if parts == ["api", "overview"]:
            return 200, self.store.overview()
        if parts == ["api", "objectives"]:
            return 200, self.store.objectives_list()
        if len(parts) == 3 and parts[:2] == ["api", "reviews"]:
            return 200, self.store.scout_review(self.store.get_objective(parts[2]))
        if parts == ["api", "providers"]:
            return 200, self.store.provider_settings()
        if parts == ["api", "datasets"]:
            return 200, self.store.datasets()
        if parts == ["api", "datasets", "folds"]:
            try:
                index = int((query.get("index") or ["0"])[0])
            except ValueError as error:
                raise WorkstationError("DATASET_INDEX") from error
            return 200, self.store.dataset_folds(index)
        if parts == ["api", "builds"]:
            return 200, self.store.builds_list()
        if len(parts) == 3 and parts[:2] == ["api", "builds"]:
            return 200, self.store.build_detail(parts[2])
        if len(parts) == 4 and parts[:2] == ["api", "builds"] and parts[3] == "check":
            return 200, self.store.check_build(parts[2])
        if len(parts) == 4 and parts[:2] == ["api", "builds"] and parts[3] == "evidence":
            return 200, self.store.evidence(parts[2])
        if parts == ["api", "runs"]:
            return 200, self.store.builds_list()
        if len(parts) == 3 and parts[:2] == ["api", "runs"]:
            return 200, self.store.run_detail(parts[2])
        if len(parts) == 5 and parts[:2] == ["api", "runs"] and parts[3] == "experiments":
            return 200, self.store.experiment_detail(parts[2], parts[4])
        if parts == ["api", "memory"]:
            return 200, self.store.memory(
                (query.get("q") or [""])[0], (query.get("facet") or [""])[0],
                int((query.get("limit") or ["60"])[0]))
        if parts == ["api", "compare"]:
            left, right = (query.get("left") or [""])[0], (query.get("right") or [""])[0]
            if not left or not right:
                return 200, {"left": None, "right": None, "runs": self.store.complete_runs()}
            return 200, {**self.store.compare(left, right), "runs": self.store.complete_runs()}
        if parts == ["api", "findings"]:
            return 200, self.store.findings()
        if parts == ["api", "battle"]:
            return 200, self.store.battles()
        raise WorkstationError("NOT_FOUND")

    def post(self, path, body):
        parts = [unquote(part) for part in path.strip("/").split("/") if part]
        if parts == ["api", "objectives"]:
            return 201, self.store.create_objective(body.get("question"), body.get("owner"),
                                                    scout_request=body.get("scout"))
        if parts == ["api", "providers"]:
            return 200, self.store.save_provider(body)
        if parts == ["api", "datasets"]:
            return 201, self.store.register_dataset(body.get("manifest"))
        if parts == ["api", "live", "scout"]:
            ceilings = {key: body[key] for key in
                        ("max_calls", "max_tokens", "max_usd", "max_retries", "timeout_s")
                        if key in body}
            catalogue = body.get("catalogue")
            if catalogue is not None and not isinstance(catalogue, list):
                raise WorkstationError("LIVE_SCOUT_CATALOGUE")
            return 201, self.store.live_scout(
                body.get("objective_id"), ceilings=ceilings or None,
                catalogue=catalogue)
        if parts == ["api", "builds"]:
            return 201, self.store.create_build(
                body.get("objective_id"), dataset_manifest=body.get("dataset_manifest"),
                folds=body.get("folds"), max_stage_runs=body.get("max_stage_runs"))
        if len(parts) == 4 and parts[:2] == ["api", "builds"] and parts[3] == "check":
            return 200, self.store.check_build(parts[2])
        if len(parts) == 4 and parts[:2] == ["api", "builds"] and parts[3] == "evidence":
            return 201, self.store.capture_evidence(parts[2])
        if len(parts) == 4 and parts[:2] == ["api", "builds"] and parts[3] == "seal":
            return 202, self.store.seal_build(parts[2], body.get("owner"), body.get("confirm"))
        raise WorkstationError("NOT_FOUND")


class Handler(BaseHTTPRequestHandler):
    server_version = "Forgehall/" + VERSION
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------- plumbing
    def log_message(self, format, *args):
        if getattr(self.server, "verbose", False):
            sys.stderr.write("forgehall %s - %s\n" % (self.address_string(), format % args))

    def _host_ok(self):
        host = (self.headers.get("Host") or "").strip().lower()
        name = host.rsplit(":", 1)[0] if ":" in host and not host.endswith("]") else host
        return name in {"127.0.0.1", "localhost", "[::1]"}

    def _origin_ok(self):
        """Refuse a browser POST from another origin or site."""
        site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if site == "cross-site":
            return False
        origin = (self.headers.get("Origin") or "").strip()
        if not origin:
            return True
        try:
            parsed = urlsplit(origin)
            port = parsed.port
        except ValueError:
            return False
        host = (parsed.hostname or "").lower()
        return (host in {"127.0.0.1", "localhost", "::1"}
                and port == self.server.server_address[1])

    def _json_content_ok(self):
        """A body-bearing POST must declare JSON; empty POSTs stay allowed."""
        length = self.headers.get("Content-Length")
        if not length:
            return True
        try:
            size = int(length)
        except ValueError:
            return False
        if size <= 0:
            return True
        content_type = (self.headers.get("Content-Type") or "").split(";", 1)[0]
        return content_type.strip().lower() == "application/json"

    def _send(self, status, body, content_type="application/json; charset=utf-8",
              extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data:; "
                         "style-src 'self' 'unsafe-inline'; script-src 'self'; "
                         "font-src 'self'; connect-src 'self'; base-uri 'none'; "
                         "form-action 'self'; frame-ancestors 'none'")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        if status >= 400:
            self.close_connection = True
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (ConnectionError, OSError):
                self.close_connection = True

    def _json(self, status, value):
        self._send(status, (json.dumps(value, allow_nan=False) + "\n").encode(),
                   extra={"X-Forgehall-Version": VERSION})

    def _error(self, status, message, code="REFUSED"):
        self._json(status, {"error": message, "code": code, "authorises": []})

    def _body(self):
        length = self.headers.get("Content-Length")
        if not length:
            return {}
        try:
            size = int(length)
        except ValueError as error:
            raise WorkstationError("BODY_LENGTH") from error
        if size < 0 or size > MAX_BODY:
            raise WorkstationError("BODY_TOO_LARGE")
        raw = self.rfile.read(size)
        if not raw.strip():
            return {}
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as error:
            raise WorkstationError("BODY_JSON") from error
        if not isinstance(value, dict):
            raise WorkstationError("BODY_OBJECT")
        return value

    def _static(self, path):
        relative = "index.html" if path in {"", "/"} else path.lstrip("/")
        target = (self.server.store.web / relative).resolve()
        base = self.server.store.web.resolve()
        if base not in target.parents or not target.is_file():
            self._error(404, "NOT_FOUND")
            return
        suffix = target.suffix.lower()
        content_type = CONTENT_TYPES.get(suffix, "application/octet-stream")
        cache = "public, max-age=86400" if suffix == ".woff2" else "no-store"
        self._send(200, target.read_bytes(), content_type, extra={"Cache-Control": cache})

    # --------------------------------------------------------------- methods
    def do_GET(self):
        if not self._host_ok():
            self._error(403, "HOST_REFUSED")
            return
        split = urlsplit(self.path)
        if split.path.startswith("/api/"):
            try:
                status, value = self.server.api.get(split.path, parse_qs(split.query))
            except WorkstationError as error:
                code = str(error).split(":")[0]
                self._error(404 if code == "NOT_FOUND" else 400, str(error), code)
            except (ValueError, OSError, KeyError, TypeError) as error:
                self._error(400, str(error)[:400] or "REFUSED")
            except Exception as error:  # a fault must stay visible, not silent
                traceback.print_exc()
                self._error(500, f"SERVER_FAULT: {str(error)[:200]}")
            else:
                self._json(status, value)
            return
        self._static(split.path)

    def do_POST(self):
        if not self._host_ok():
            self._error(403, "HOST_REFUSED")
            return
        if not self._origin_ok():
            self._error(403, "ORIGIN_REFUSED", "ORIGIN_REFUSED")
            return
        if not self._json_content_ok():
            self._error(415, "CONTENT_TYPE_REFUSED", "CONTENT_TYPE_REFUSED")
            return
        split = urlsplit(self.path)
        try:
            body = self._body()
            status, value = self.server.api.post(split.path, body)
        except WorkstationError as error:
            self._error(400, str(error), str(error).split(":")[0])
        except (ValueError, OSError, KeyError, TypeError) as error:
            self._error(400, str(error)[:400] or "REFUSED")
        except Exception as error:
            traceback.print_exc()
            self._error(500, f"SERVER_FAULT: {str(error)[:200]}")
        else:
            self._json(status, value)

    def do_HEAD(self):
        if not self._host_ok():
            self._error(403, "HOST_REFUSED")
            return
        split = urlsplit(self.path)
        if split.path.startswith("/api/") or split.path in {"", "/"} or Path(split.path).suffix:
            self._static(split.path)
        else:
            self._error(404, "NOT_FOUND")


class WorkstationServer(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows SO_REUSEADDR lets a second process bind the live loopback port.
    # Keep the engine exclusive there; POSIX reuse remains available for restart.
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, address, store, verbose=False):
        self.store = store
        self.api = Api(store)
        self.verbose = verbose
        super().__init__(address, Handler)


def make_server(store, port=0, host="127.0.0.1", verbose=False):
    if not isinstance(store, Store):
        store = Store()
    return WorkstationServer((host, int(port)), store, verbose=verbose)


def serve(store=None, port=8787, host="127.0.0.1", verbose=False):
    return make_server(store or Store(), port=port, host=host, verbose=verbose)
