from __future__ import annotations

import hmac
import logging
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import TYPE_CHECKING

from adperf import errors
from adperf.contract.types import CONTRACT_VERSION, Envelope, RefusalPayload, Say

from . import routes, say
from .jobs import Stopping
from .routes import Refusal, Reply, Request

if TYPE_CHECKING:
    from .app import Service

log = logging.getLogger("adperf.service")

HEADER_TIMEOUT = 10.0


class ServiceHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, service: Service) -> None:
        self.service = service
        super().__init__(("127.0.0.1", 0), Handler)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = HEADER_TIMEOUT
    server: ServiceHTTPServer
    _body_read = False

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        self._serve("GET")

    def do_POST(self) -> None:
        self._serve("POST")

    def do_OPTIONS(self) -> None:
        self._serve("OPTIONS")

    def do_HEAD(self) -> None:
        self._serve("HEAD")

    def do_PUT(self) -> None:
        self._serve("PUT")

    def do_DELETE(self) -> None:
        self._serve("DELETE")

    def do_PATCH(self) -> None:
        self._serve("PATCH")

    def _serve(self, method: str) -> None:
        svc = self.server.service
        self._body_read = False
        try:
            denied = self._gate(svc)
            if denied is not None:
                self.close_connection = True
                return self._send(denied, b"")
            with svc.working():
                self._dispatch(svc, method)
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Refusal as refusal:
            self._refuse(refusal, "error")
        except Exception:
            log.exception("request failed")
            self._refuse(Refusal(500, "error", "The service could not answer that."), "error")

    def _gate(self, svc: Service) -> int | None:
        if self.headers.get("Host") != f"127.0.0.1:{svc.port}":
            return 421
        origin = self.headers.get("Origin")
        if origin is not None and origin not in svc.settings.service_origins:
            return 403
        header = self.headers.get("Authorization", "")
        scheme, _, given = header.partition(" ")
        if scheme != "Bearer" or not hmac.compare_digest(given.encode(), svc.token.encode()):
            return 401
        return None

    def _dispatch(self, svc: Service, method: str) -> None:
        path, query = routes.split(self.path)
        command = path.split("/")[0] or "error"
        match = routes.resolve(method, path)
        if match is None:
            if routes.exists(path):
                return self._refuse(
                    Refusal(405, "method", f"{method} is not allowed here"), command
                )
            return self._refuse(Refusal(404, "no_route", f"no route {path!r}"), command)
        route, arg = match
        command = route.command or command
        content_type = self.headers.get("Content-Type", "").partition(";")[0].strip().lower()
        if method == "POST":
            if "Transfer-Encoding" in self.headers:
                return self._refuse(Refusal(411, "length", "send a Content-Length"), command)
            if content_type not in route.accepts:
                return self._refuse(
                    Refusal(415, "content_type", f"send {' or '.join(route.accepts)}"), command
                )
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self._refuse(Refusal(411, "length", "send a Content-Length"), command)
            if length < 0 or length > route.max_body:
                return self._refuse(
                    Refusal(413, "too_large", f"the body may be {route.max_body:,} bytes"), command
                )
        else:
            length = 0
        request = Request(content_type, lambda: self._read(length))
        try:
            params = route.build(query, arg, request, svc.today())
            reply = route.handler(svc, params, request)
        except Refusal as refusal:
            return self._refuse(refusal, command)
        except errors.Refusal as refusal:
            return self._refuse_input(refusal, command)
        except Stopping:
            return self._refuse(Refusal(503, "stopping", say.STOPPING.text), command)
        self._reply(reply)

    def _refuse(self, refusal: Refusal, command: str) -> None:
        self._reply(
            Reply(
                refusal.status,
                Envelope[Say](
                    contract=CONTRACT_VERSION,
                    command=command,
                    as_of=date.today(),
                    data=refusal.say,
                ),
            )
        )

    def _refuse_input(self, refusal: errors.Refusal, command: str) -> None:
        self._reply(
            Reply(
                refusal.status,
                Envelope[RefusalPayload](
                    contract=CONTRACT_VERSION,
                    command=command,
                    as_of=date.today(),
                    data=refusal.payload(),
                ),
            )
        )

    def _reply(self, reply: Reply) -> None:
        self._send(reply.status, reply.env.model_dump_json().encode())
        if reply.after is not None:
            reply.after()

    def _read(self, length: int) -> bytes:
        self._body_read = True
        return self.rfile.read(length)

    def _body_unread(self) -> bool:
        if self._body_read:
            return False
        if "Transfer-Encoding" in self.headers:
            return True
        declared = self.headers.get("Content-Length", "0").strip()
        return not declared.isdigit() or int(declared) > 0

    def _send(self, status: int, body: bytes) -> None:
        self.send_response(status)
        if self._body_unread():
            self.send_header("Connection", "close")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)
