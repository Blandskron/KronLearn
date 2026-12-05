# `kronlearn-shared`

Paquete Python compartido (`kronlearn_shared`) que provee los **contratos estructurados**, la **seguridad estándar** (JWT RS256 y `X-API-KEY`), la **observabilidad** (`/health`, `/ready`, `X-Trace-ID`, logging JSON) y el **orquestador extensible** para todos los microservicios de **KronLearn**.

## Estructura

```text
kronlearn-shared/
├── pyproject.toml
├── AGENTS.md
├── docs/
│   ├── TECHNICAL.md
│   └── QUALITY_GATES.md
├── .agents/skills/contract-and-orchestration-evolution/SKILL.md
├── kronlearn_shared/
│   ├── contracts/         # Esquemas Pydantic v2 compartidos (incluye gamification.py)
│   ├── security/          # JWT RS256 y APIKeyValidator (hmac.compare_digest)
│   ├── observability/     # /health, /ready, CorrelationIdMiddleware, JSON logging, ErrorResponse
│   ├── orchestration/     # AgentOrchestrator y validadores pedagógicos
│   └── cors.py            # build_cors_config seguro
└── tests/                 # Suite pytest
```

## Instalación y Uso

```bash
pip install -e ./kronlearn-shared
```

```python
from fastapi import FastAPI
from kronlearn_shared.observability import CorrelationIdMiddleware, create_health_router
from kronlearn_shared.security import create_jwt_dependency

app = FastAPI(title="KronLearn-Service")
app.add_middleware(CorrelationIdMiddleware)
app.include_router(create_health_router("KronLearn-Service"))
get_current_user = create_jwt_dependency(public_key_path="./keys/jwt_public.pem")
```

## Pruebas

```bash
python -m pytest backend/kronlearn-shared/tests -v
```
