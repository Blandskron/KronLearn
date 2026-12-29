# `kronlearn-shared`

Paquete Python compartido (`kronlearn_shared`) que provee los **contratos estructurados**, la **seguridad estándar** (introspección KronIAM RFC 7662, cuentas de servicio/agente OAuth 2.0 `client_credentials` con `ServiceTokenProvider` y `verify_internal_caller`, respaldo `X-API-KEY` y simulador en memoria `KronIAMMock` para pruebas), la **observabilidad** (`/health`, `/ready`, `X-Trace-ID`, logging JSON) y el **orquestador extensible** para todos los microservicios de **KronLearn**.

## Estructura

```text
kronlearn-shared/
├── pyproject.toml
├── AGENTS.md
├── docs/
│   └── TECHNICAL.md
├── kronlearn_shared/
│   ├── contracts/         # Esquemas Pydantic v2 compartidos (incluye gamification.py)
│   ├── security/          # KronIAM RFC 7662 + ServiceTokenProvider, verify_internal_caller / APIKeyValidator y KronIAMMock (testing.py)
│   ├── observability/     # /health, /ready, CorrelationIdMiddleware, JSON logging, ErrorResponse
│   ├── orchestration/     # AgentOrchestrator y validadores pedagógicos
│   └── cors.py            # build_cors_config seguro
└── tests/                 # Suite pytest
```

## Instalación y Uso

```bash
pip install -e ./backend/shared
```

```python
from fastapi import FastAPI
from kronlearn_shared.observability import CorrelationIdMiddleware, create_health_router
from kronlearn_shared.security import create_kroniam_dependency

app = FastAPI(title="KronLearn-Service")
app.add_middleware(CorrelationIdMiddleware)
app.include_router(create_health_router("KronLearn-Service"))
get_current_user = create_kroniam_dependency(
    server_url_provider=lambda: "http://kroniam:8000",
    client_id_provider=lambda: "api-client-id",
    client_secret_provider=lambda: "api-client-secret",
    resource_provider=lambda: "http://localhost:4200",
)
```

## Pruebas

```bash
PYTHONPATH="backend/shared;db" python -m pytest backend/shared/tests -v
```
