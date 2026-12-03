# Quality Gates — `kronlearn-certificates-service`

1. `/health` y `/ready` responden `200`; `/.well-known/jwks.json` expone JWKS válido.
2. `POST /api/v1/certificates/` (y alias `/certificates/`), `GET .../me`, `GET .../{code}`, `GET .../{code}/html` (CSS inline + CSP), `GET .../{code}/download` (sin side effects DB), `GET .../{code}/integrity`, `GET .../{code}/credential` (W3C VC 2.0 + `proof` Ed25519), `POST .../{code}/revoke` (`409` en re-revocación) y `POST .../internal/erasure/{user_ref}` pasan de extremo a extremo.
3. `Dockerfile` usa puerto `8008`, licencia MIT y `HEALTHCHECK` verificado contra `/ready`.
4. Pruebas unitarias y de integración en verde (0 `DeprecationWarning` de FastAPI):

```bash
PYTHONPATH="backend/kronlearn-certificates-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-certificates-service/tests -v
```
