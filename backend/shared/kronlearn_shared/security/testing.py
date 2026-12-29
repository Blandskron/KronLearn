"""Utilidades reutilizables para simular introspección RFC 7662 de KronIAM en pruebas unitarias.

Intercepta únicamente las llamadas ``httpx.get`` / ``httpx.post`` dirigidas a ``server_url`` dentro de
``kronlearn_shared.security.kroniam``, dejando intacto el resto del tráfico HTTP. Ejecuta toda la
lógica real de ``introspect_kroniam_token`` (descubrimiento OIDC, HTTP Basic Auth, caché ≤ 60 s,
``exp``, ``iss``, ``aud``, ``organization``, ``roles`` y ``subject_type``) sin abrir sockets ni usar RS256.
"""

from __future__ import annotations

import hmac
import secrets
import threading
import time
from collections.abc import Iterable
from typing import Any
from unittest.mock import patch

import httpx

from kronlearn_shared.security import kroniam as kroniam_mod


class KronIAMMock:
    """Stub en memoria del servidor de introspección RFC 7662 de KronIAM 1.1.0 para pruebas rápidas."""

    def __init__(
        self,
        *,
        server_url: str = "http://kroniam.test",
        issuer: str | None = None,
        resource: str = "http://localhost:4200",
        client_id: str = "kronlearn-test-api",
        client_secret: str | None = None,
        organization: str = "org-kronlearn-test",
    ) -> None:
        self.server_url = server_url.rstrip("/")
        self.issuer = (issuer or self.server_url).rstrip("/")
        self.resource = resource
        self.client_id = client_id
        self.client_secret = client_secret if client_secret is not None else secrets.token_urlsafe(24)
        self.organization = organization

        self._lock = threading.Lock()
        self._tokens: dict[str, dict[str, Any]] = {}
        self._service_clients: dict[str, dict[str, Any]] = {}
        self._discovery_count = 0
        self._introspection_count = 0
        self._token_issue_count = 0
        self._patch_get: Any = None
        self._patch_post: Any = None

    @property
    def discovery_count(self) -> int:
        with self._lock:
            return self._discovery_count

    @property
    def introspection_count(self) -> int:
        with self._lock:
            return self._introspection_count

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
        """Registra una cuenta de servicio/agente capaz de pedir tokens vía ``client_credentials``."""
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

    def _handle_get(self, orig_get: Any, url: str, *args: Any, **kwargs: Any) -> httpx.Response:
        if isinstance(url, str) and url.rstrip("/") == f"{self.server_url}/.well-known/openid-configuration":
            with self._lock:
                self._discovery_count += 1
            return httpx.Response(
                200,
                json={
                    "issuer": self.issuer,
                    "authorization_endpoint": f"{self.server_url}/oauth/authorize",
                    "token_endpoint": f"{self.server_url}/oauth/token",
                    "introspection_endpoint": f"{self.server_url}/oauth/introspect",
                    "revocation_endpoint": f"{self.server_url}/oauth/revoke",
                    "end_session_endpoint": f"{self.server_url}/oauth/logout",
                },
                request=httpx.Request("GET", url),
            )
        return orig_get(url, *args, **kwargs)

    def _handle_post(self, orig_post: Any, url: str, *args: Any, **kwargs: Any) -> httpx.Response:
        if isinstance(url, str) and url.rstrip("/") == f"{self.server_url}/oauth/token":
            req = httpx.Request("POST", url)
            auth = kwargs.get("auth")
            data = kwargs.get("data") or {}
            if not isinstance(data, dict) or data.get("grant_type") != "client_credentials":
                return httpx.Response(400, json={"error": "unsupported_grant_type"}, request=req)
            if not isinstance(auth, tuple) or len(auth) != 2:
                return httpx.Response(401, json={"error": "invalid_client"}, request=req)
            cid, csec = str(auth[0]), str(auth[1])
            with self._lock:
                client = self._service_clients.get(cid)
            if client is None or not hmac.compare_digest(csec, str(client["secret"])):
                return httpx.Response(401, json={"error": "invalid_client"}, request=req)
            resource = str(data.get("resource") or "").strip()
            if not resource or resource.rstrip("/").lower() != self.resource.rstrip("/").lower():
                return httpx.Response(400, json={"error": "invalid_target"}, request=req)
            ttl = float(client["ttl_seconds"])
            token = self.issue_token(
                cid,
                roles=client["roles"],
                organization=client["organization"],
                subject_type=str(client["subject_type"]),
                aud=[self.resource],
                ttl_seconds=ttl,
            )
            with self._lock:
                self._token_issue_count += 1
            return httpx.Response(
                200,
                json={"access_token": token, "token_type": "Bearer", "expires_in": int(ttl)},  # nosec B105
                request=req,
            )

        if isinstance(url, str) and url.rstrip("/") == f"{self.server_url}/oauth/introspect":
            req = httpx.Request("POST", url)
            auth = kwargs.get("auth")
            if (
                not isinstance(auth, tuple)
                or len(auth) != 2
                or not hmac.compare_digest(str(auth[0]), self.client_id)
                or not hmac.compare_digest(str(auth[1]), self.client_secret)
            ):
                return httpx.Response(401, json={"error": "invalid_client"}, request=req)

            data = kwargs.get("data") or {}
            token_value = str(data.get("token") or "") if isinstance(data, dict) else ""

            with self._lock:
                self._introspection_count += 1
                record = self._tokens.get(token_value)
                payload = dict(record) if record is not None else None

            if payload is None:
                return httpx.Response(200, json={"active": False}, request=req)

            exp = payload.get("exp")
            if isinstance(exp, (int, float)) and float(exp) <= time.time():
                return httpx.Response(200, json={"active": False}, request=req)

            return httpx.Response(200, json=payload, request=req)
        return orig_post(url, *args, **kwargs)

    def start(self) -> KronIAMMock:
        """Activa el parche en memoria sobre ``kronlearn_shared.security.kroniam.httpx``."""
        if self._patch_get is not None:
            return self
        orig_get = kroniam_mod.httpx.get
        orig_post = kroniam_mod.httpx.post
        self._patch_get = patch.object(
            kroniam_mod.httpx,
            "get",
            side_effect=lambda url, *a, **kw: self._handle_get(orig_get, url, *a, **kw),
        )
        self._patch_post = patch.object(
            kroniam_mod.httpx,
            "post",
            side_effect=lambda url, *a, **kw: self._handle_post(orig_post, url, *a, **kw),
        )
        self._patch_get.start()
        self._patch_post.start()
        kroniam_mod.clear_kroniam_caches()
        return self

    def stop(self) -> None:
        """Desactiva los parches y limpia las cachés de introspección."""
        if self._patch_post is not None:
            self._patch_post.stop()
            self._patch_post = None
        if self._patch_get is not None:
            self._patch_get.stop()
            self._patch_get = None
        kroniam_mod.clear_kroniam_caches()

    def __enter__(self) -> KronIAMMock:
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()

    def install(self, monkeypatch: Any, *, admin_subs: str = "") -> KronIAMMock:
        """Configura variables ``KRONIAM_*`` y parchea ``httpx`` usando ``pytest.MonkeyPatch``."""
        orig_get = kroniam_mod.httpx.get
        orig_post = kroniam_mod.httpx.post
        monkeypatch.setattr(
            kroniam_mod.httpx,
            "get",
            lambda url, *a, **kw: self._handle_get(orig_get, url, *a, **kw),
        )
        monkeypatch.setattr(
            kroniam_mod.httpx,
            "post",
            lambda url, *a, **kw: self._handle_post(orig_post, url, *a, **kw),
        )
        for key, value in self.env_vars(admin_subs=admin_subs).items():
            monkeypatch.setenv(key, value)
        kroniam_mod.clear_kroniam_caches()
        return self

    def issue_token(
        self,
        user_ref: str,
        *,
        roles: Iterable[str] | None = None,
        organization: str | None = ...,  # type: ignore[assignment]
        email: str | None = None,
        username: str | None = None,
        name: str | None = None,
        subject_type: str = "user",
        token_type: str = "access",  # noqa: S107
        active: bool = True,
        aud: Iterable[str] | str | None = None,
        iss: str | None = None,
        ttl_seconds: float = 3600.0,
    ) -> str:
        """Emite y registra un token opaco en el mock RFC 7662."""
        now = time.time()
        opaque = f"kroniam_test_{secrets.token_urlsafe(24)}"
        resolved_org = self.organization if organization is ... else organization
        if aud is None:
            resolved_aud = [self.resource]
        elif isinstance(aud, str):
            resolved_aud = [aud]
        else:
            resolved_aud = list(aud)

        payload: dict[str, Any] = {
            "active": active,
            "sub": user_ref,
            "iss": iss or self.issuer,
            "aud": resolved_aud,
            "iat": int(now),
            "exp": now + ttl_seconds,
            "roles": list(roles) if roles is not None else ["user"],
            "subject_type": subject_type,
            "token_type": token_type,
            "email": email or f"{user_ref}@test.kronlearn.local",
            "username": username or name or user_ref,
            "name": name or username or user_ref,
        }
        if resolved_org is not None:
            payload["organization"] = resolved_org

        with self._lock:
            self._tokens[opaque] = payload
        return opaque

    def issue_service_token(
        self,
        service_name: str,
        *,
        subject_type: str = "service",
        roles: Iterable[str] | None = None,
        organization: str | None = ...,  # type: ignore[assignment]
        ttl_seconds: float = 600.0,
    ) -> str:
        """Emite un token opaco de cuenta de servicio o agente con el rol ``service.<service_name>``."""
        resolved_roles = list(roles) if roles is not None else [f"service.{service_name.strip().lower()}"]
        return self.issue_token(
            f"svc-{service_name.strip().lower()}",
            roles=resolved_roles,
            organization=organization,
            subject_type=subject_type,
            ttl_seconds=ttl_seconds,
        )

    def revoke_token(self, token: str) -> None:
        with self._lock:
            self._tokens.pop(token, None)

    def clear_tokens(self) -> None:
        with self._lock:
            self._tokens.clear()
        kroniam_mod.clear_kroniam_caches()

    @staticmethod
    def bearer_headers(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def env_vars(self, *, admin_subs: str = "") -> dict[str, str]:
        return {
            "KRONIAM_SERVER_URL": self.server_url,
            "KRONIAM_ISSUER": self.issuer,
            "KRONIAM_RESOURCE": self.resource,
            "KRONIAM_API_CLIENT_ID": self.client_id,
            "KRONIAM_API_CLIENT_SECRET": self.client_secret,
            "KRONIAM_ALLOWED_ORGANIZATIONS": self.organization,
            "KRONIAM_ADMIN_SUBS": admin_subs,
        }
