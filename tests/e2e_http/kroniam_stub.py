"""Servidor HTTP ligero de introspección OAuth 2.0 (RFC 7662) para pruebas E2E de KronLearn.

Implementa únicamente con biblioteca estándar los endpoints mínimos que consumen los
microservicios FastAPI de KronLearn (``kronlearn_shared.security.kroniam``):
- ``GET /.well-known/openid-configuration``
- ``GET /health/ready``
- ``POST /oauth/introspect`` (con autenticación HTTP Basic del cliente confidencial ``api``)

Permite emitir tokens opacos, revocarlos y verificar ``sub``, ``iss``, ``aud``, ``exp``,
``organization``, ``roles`` y ``subject_type`` por HTTP real sin claves RS256 locales.
"""

from __future__ import annotations

import base64
import hmac
import json
import secrets
import threading
import time
from collections.abc import Iterable
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs


class KronIAMStubServer:
    """Stub HTTP compatible con el contrato de introspección RFC 7662 de KronIAM 1.1.0."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 0,
        *,
        issuer: str | None = None,
        resource: str = "http://localhost:4200",
        client_id: str = "kronlearn-e2e-api",
        client_secret: str | None = None,
        organization: str = "org-kronlearn-e2e",
    ) -> None:
        self._requested_host = host
        self._requested_port = port
        self._custom_issuer = issuer
        self.resource = resource
        self.client_id = client_id
        self.client_secret = client_secret if client_secret is not None else secrets.token_urlsafe(24)
        self.organization = organization

        self._lock = threading.Lock()
        self._tokens: dict[str, dict[str, Any]] = {}
        self._service_clients: dict[str, dict[str, Any]] = {}
        self._introspection_count = 0
        self._discovery_count = 0
        self._token_issue_count = 0
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def host(self) -> str:
        if self._httpd is not None:
            return str(self._httpd.server_address[0])
        return self._requested_host

    @property
    def port(self) -> int:
        if self._httpd is not None:
            return int(self._httpd.server_address[1])
        return self._requested_port

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def issuer(self) -> str:
        return self._custom_issuer or self.base_url

    @property
    def introspection_count(self) -> int:
        with self._lock:
            return self._introspection_count

    @property
    def discovery_count(self) -> int:
        with self._lock:
            return self._discovery_count

    @property
    def token_issue_count(self) -> int:
        with self._lock:
            return self._token_issue_count

    def register_service_client(
        self,
        client_id: str,
        client_secret: str,
        *,
        roles: Iterable[str],
        subject_type: str = "service",
        organization: str | None = ...,  # type: ignore[assignment]
        ttl_seconds: float = 600.0,
    ) -> tuple[str, str]:
        resolved_org = self.organization if organization is ... else organization
        with self._lock:
            self._service_clients[client_id] = {
                "secret": client_secret,
                "roles": list(roles),
                "subject_type": subject_type,
                "organization": resolved_org,
                "ttl_seconds": ttl_seconds,
            }
        return client_id, client_secret

    def start(self) -> KronIAMStubServer:
        if self._httpd is not None:
            return self
        stub = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

            def _send_json(
                self,
                status: HTTPStatus,
                payload: dict[str, Any],
                extra_headers: dict[str, str] | None = None,
            ) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(int(status))
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                if extra_headers:
                    for key, value in extra_headers.items():
                        self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:  # noqa: N802
                if self.path == "/.well-known/openid-configuration":
                    with stub._lock:
                        stub._discovery_count += 1
                    base = stub.base_url
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "issuer": stub.issuer,
                            "authorization_endpoint": f"{base}/oauth/authorize",
                            "token_endpoint": f"{base}/oauth/token",
                            "introspection_endpoint": f"{base}/oauth/introspect",
                            "revocation_endpoint": f"{base}/oauth/revoke",
                            "end_session_endpoint": f"{base}/oauth/logout",
                        },
                    )
                    return

                if self.path in ("/health", "/health/ready"):
                    self._send_json(HTTPStatus.OK, {"status": "ok"})
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0") or 0)
                raw_body = self.rfile.read(length) if length > 0 else b""
                form = parse_qs(raw_body.decode("utf-8", errors="replace"), keep_blank_values=True)

                if self.path == "/oauth/token":
                    creds = stub._extract_basic_auth(self.headers.get("Authorization"))
                    if creds is None:
                        self._send_json(
                            HTTPStatus.UNAUTHORIZED,
                            {"error": "invalid_client"},
                            extra_headers={"WWW-Authenticate": 'Basic realm="kroniam"'},
                        )
                        return
                    cid, csec = creds
                    with stub._lock:
                        client = stub._service_clients.get(cid)
                    if client is None or not hmac.compare_digest(csec, str(client["secret"])):
                        self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "invalid_client"})
                        return
                    if (form.get("grant_type") or [""])[0] != "client_credentials":
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "unsupported_grant_type"})
                        return
                    resource = (form.get("resource") or [""])[0].strip()
                    if not resource or resource.rstrip("/").lower() != stub.resource.rstrip("/").lower():
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_target"})
                        return
                    ttl = float(client["ttl_seconds"])
                    tok = stub.issue_token(
                        cid,
                        roles=client["roles"],
                        organization=client["organization"],
                        subject_type=str(client["subject_type"]),
                        aud=[stub.resource],
                        ttl_seconds=ttl,
                    )
                    with stub._lock:
                        stub._token_issue_count += 1
                    self._send_json(
                        HTTPStatus.OK,
                        {"access_token": tok, "token_type": "Bearer", "expires_in": int(ttl)},
                    )
                    return

                if self.path != "/oauth/introspect":
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                    return

                if not stub._verify_basic_auth(self.headers.get("Authorization")):
                    self._send_json(
                        HTTPStatus.UNAUTHORIZED,
                        {"error": "invalid_client"},
                        extra_headers={"WWW-Authenticate": 'Basic realm="kroniam"'},
                    )
                    return

                token_value = (form.get("token") or [""])[0]

                with stub._lock:
                    stub._introspection_count += 1
                    record = stub._tokens.get(token_value)
                    payload = dict(record) if record is not None else None

                if payload is None:
                    self._send_json(HTTPStatus.OK, {"active": False})
                    return

                exp = payload.get("exp")
                if isinstance(exp, (int, float)) and float(exp) <= time.time():
                    self._send_json(HTTPStatus.OK, {"active": False})
                    return

                self._send_json(HTTPStatus.OK, payload)

        self._httpd = ThreadingHTTPServer((self._requested_host, self._requested_port), _Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, name="kroniam-e2e-stub", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    def __enter__(self) -> KronIAMStubServer:
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()

    @staticmethod
    def _extract_basic_auth(header: str | None) -> tuple[str, str] | None:
        if not header or not header.startswith("Basic "):
            return None
        try:
            decoded = base64.b64decode(header[6:].strip()).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            return None
        client_id, sep, client_secret = decoded.partition(":")
        if not sep:
            return None
        return client_id, client_secret

    def _verify_basic_auth(self, header: str | None) -> bool:
        creds = self._extract_basic_auth(header)
        if creds is None:
            return False
        client_id, client_secret = creds
        return hmac.compare_digest(client_id, self.client_id) and hmac.compare_digest(
            client_secret, self.client_secret
        )

    def issue_token(
        self,
        user_ref: str,
        *,
        roles: Iterable[str] | None = None,
        organization: str | None = ...,  # type: ignore[assignment]
        email: str | None = None,
        name: str | None = None,
        subject_type: str = "user",
        aud: Iterable[str] | str | None = None,
        iss: str | None = None,
        ttl_seconds: float = 3600.0,
    ) -> str:
        """Emite y registra un token opaco activo en el stub."""
        now = time.time()
        opaque = f"kroniam_e2e_{secrets.token_urlsafe(24)}"
        resolved_org = self.organization if organization is ... else organization
        resolved_aud: list[str]
        if aud is None:
            resolved_aud = [self.resource]
        elif isinstance(aud, str):
            resolved_aud = [aud]
        else:
            resolved_aud = list(aud)

        payload: dict[str, Any] = {
            "active": True,
            "sub": user_ref,
            "iss": iss or self.issuer,
            "aud": resolved_aud,
            "iat": int(now),
            "exp": now + ttl_seconds,
            "roles": list(roles) if roles is not None else ["user"],
            "subject_type": subject_type,
            "email": email or f"{user_ref}@e2e.kronlearn.local",
            "name": name or user_ref,
        }
        if resolved_org is not None:
            payload["organization"] = resolved_org

        with self._lock:
            self._tokens[opaque] = payload
        return opaque

    def revoke_token(self, token: str) -> None:
        """Revoca un token opaco para que las siguientes introspecciones devuelvan active=false."""
        with self._lock:
            self._tokens.pop(token, None)

    def revoke_user(self, user_ref: str) -> int:
        """Revoca todos los tokens activos emitidos para ``user_ref``."""
        with self._lock:
            to_delete = [tok for tok, rec in self._tokens.items() if rec.get("sub") == user_ref]
            for tok in to_delete:
                self._tokens.pop(tok, None)
            return len(to_delete)

    @staticmethod
    def bearer_headers(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def env_vars(self, *, admin_subs: str = "") -> dict[str, str]:
        """Variables de entorno KronIAM listas para inyectar en cualquier microservicio FastAPI."""
        return {
            "KRONIAM_SERVER_URL": self.base_url,
            "KRONIAM_ISSUER": self.issuer,
            "KRONIAM_RESOURCE": self.resource,
            "KRONIAM_API_CLIENT_ID": self.client_id,
            "KRONIAM_API_CLIENT_SECRET": self.client_secret,
            "KRONIAM_ALLOWED_ORGANIZATIONS": self.organization,
            "KRONIAM_ADMIN_SUBS": admin_subs,
        }
