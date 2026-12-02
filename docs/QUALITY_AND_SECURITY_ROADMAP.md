# Plan de Mejora Continua y Evolución Técnica (`QUALITY_AND_SECURITY_ROADMAP.md`)

> **Alcance:** Auditoría 1 a 1 de los 12 módulos backend, `db/` y `frontend/kronlearn-app`, alineada con estándares **SQLAlchemy 2.0 ORM**, **SonarQube** (mantenibilidad, code smells, tipado, cobertura) y **Trivy / OWASP** (vulnerabilidades de dependencias, contenedores, configuración y SAST).

---

## 1. Diagnóstico 1 a 1 de Todos los Backends y Frontend

| Módulo | ORM / Persistencia | Hallazgos SonarQube / Calidad | Hallazgos Trivy / Seguridad | Estado |
| --- | --- | --- | --- | --- |
| `kronlearn-shared` | N/A (contratos Pydantic v2) | 0 `utcnow`, 0 Pydantic v1, 19 tests PASS | `0` secretos, `PyJWT[cryptography]`, `PIIRedactor`, `FieldEncryptor` | **Óptimo** |
| `kronlearn-learner-profile-service` | SQLAlchemy 2.0 (`45 Mapped`, `0` legacy) | Sin code smells críticos | *Age-gate* + `/api/v1/privacy/*` activos | **Óptimo** |
| `kronlearn-coaching-service` | SQLAlchemy 2.0 (`22 Mapped`, `0` legacy) | Pendiente integrar `FieldEncryptor` en `coaching_conversation_turns` | Sin vulnerabilidades en `requirements.txt` | **Bueno** |
| `kronlearn-curriculum-service` | SQLAlchemy 2.0 (`25 Mapped`, `0` legacy) | Sin code smells críticos | Sin vulnerabilidades en `requirements.txt` | **Óptimo** |
| `kronlearn-evaluation-service` | SQLAlchemy 2.0 (`23 Mapped`, `0` legacy) | Sin code smells críticos | Transparencia IA + `/appeal` activos | **Óptimo** |
| `kronlearn-activities-service` | SQLAlchemy 2.0 (`24 Mapped`, `0` legacy) | Sin code smells críticos | Sin vulnerabilidades en `requirements.txt` | **Óptimo** |
| `kronlearn-learning-paths-service` | SQLAlchemy 2.0 (`37 Mapped`, `0` legacy) | Sin code smells críticos | Sin vulnerabilidades en `requirements.txt` | **Óptimo** |
| `kronlearn-auth-service` | Django ORM (`0` SQL crudo) | `requests.post(...)` sin `timeout=` en `accounts/views/register_view.py:76` | `requirements.txt` sin versiones fijadas; usa `psycopg2-binary` | **Mejorable** |
| `kronlearn-certificates-service` | **SQLAlchemy 1.x legacy** (`7 Column()`) | `2` `datetime.utcnow()`, `1` Pydantic v1 `class Config:` | `PyPDF2` (paquete archivado -> migrar a `pypdf`), `psycopg2-binary`, sin pins | **Requiere Modernización** |
| `kronlearn-challenges-service` | **Mixto**: `challenge.py` (SA 2.0 `10 Mapped`) + 6 modelos legacy muertos (`43 Column()`) | Archivos muertos heredados (`profile.py`, `module.py`, `animal_archetype.py`, etc.) | `python-jose` (CVEs conocidos -> eliminar y usar `PyJWT`), sin pins | **Requiere Limpieza + Hardening** |
| `kronlearn-gamification-service` | **SQLAlchemy 1.x legacy** (`3 Column()`) + `init_db()` `create_all` | `1` Pydantic v1 `class Config:`, DDL `create_all` en modelo | `python-jose` (CVEs), `psycopg2-binary`, sin pins | **Requiere Modernización** |
| `kronlearn-notifications-service` | **Mixto**: `notification.py` (SA 2.0 `6 Mapped`) + `animal.py` (`10 Column()`) | `2` `datetime.utcnow()`, `1` Pydantic v1 `class Config:` | `requirements.txt` sin versiones fijadas | **Requiere Modernización** |
| `frontend/kronlearn-app` | Angular 20 SSR/SPA | `npm test` (Karma/Vitest) no integrado en CI; `baseline-browser-mapping` desactualizado | Revisar `npm audit` y CSP/headers en Nginx | **Bueno (mejorable en CI/test)** |

---

## 2. Roadmap de Mejora Continua y Evolución (Ciclos 1 al 5)

### Ciclo 1 — Unificación ORM SQLAlchemy 2.0 y Limpieza de Código Muerto
- **`EVOL-C1-T1`**: Migrar `kronlearn-certificates-service/app/models/certificate.py`, `kronlearn-gamification-service/app/models/base_model.py` (eliminando `init_db()`/`create_all`), y revisar `kronlearn-notifications-service/app/models/animal.py` a **SQLAlchemy 2.0 (`Mapped` / `mapped_column`)**.
- **`EVOL-C1-T2`**: Eliminar los 6 archivos de modelo heredados sin uso en `kronlearn-challenges-service/app/models/` (`animal_archetype.py`, `certificate.py`, `module.py`, `profile.py`, `user_module_progress.py`, `user_points.py`) dejando únicamente `challenge.py`.
- **`EVOL-C1-T3`**: Reemplazar `datetime.utcnow()` por `datetime.now(timezone.utc)` y Pydantic v1 `class Config:` por `model_config = ConfigDict(from_attributes=True)` en `certificates`, `gamification` y `notifications`.
- **Quality Gate C1**: `0` ocurrencias de `Column(`, `datetime.utcnow` y `class Config:` en `backend/`; todas las suites `pytest` en verde.

### Ciclo 2 — Hardening de Dependencias y Supply Chain (Estilo Trivy)
- **`EVOL-C2-T1`**: Eliminar `python-jose` de `kronlearn-challenges-service` y `kronlearn-gamification-service` (ya delegan JWT a `kronlearn-shared` con `PyJWT[cryptography]`).
- **`EVOL-C2-T2`**: Reemplazar `PyPDF2` por `pypdf` en `kronlearn-certificates-service` y estandarizar `psycopg[binary]>=3.2.0` en lugar de `psycopg2-binary` en `auth`, `certificates` y `gamification`.
- **`EVOL-C2-T3`**: Fijar versiones mínimas seguras (`>=`) en todos los `requirements.txt` y añadir `timeout=5.0` a `requests.post` en `kronlearn-auth-service/accounts/views/register_view.py`.
- **Quality Gate C2**: `pip-audit` y `trivy fs . --severity HIGH,CRITICAL` sin vulnerabilidades críticas/altas sin mitigar.

### Ciclo 3 — Calidad Estática Avanzada (Estilo SonarQube)
- **`EVOL-C3-T1`**: Configurar `ruff` (lint + format + security rules `S`) y `mypy` en `pyproject.toml` raíz / `kronlearn-shared` para todo `backend/` y `db/`.
- **`EVOL-C3-T2`**: Configurar `bandit -r backend/ db/` para detección continua de SAST.
- **`EVOL-C3-T3`**: Ampliar cobertura de pruebas unitarias e integración en `certificates`, `gamification`, `challenges`, `notifications` y `activities` (casos negativos 401/403/404 y bordes).
- **Quality Gate C3**: `ruff check`, `bandit` (`0` High/Medium) y `pytest` en verde.

### Ciclo 4 — Hardening Frontend Angular 20 y Nginx
- **`EVOL-C4-T1`**: Ejecutar pruebas unitarias headless de Angular (`ng test --watch=false --browsers=ChromeHeadless`) en CI, incluyendo `user.store.spec.ts`, `auth.guard.spec.ts` y nuevos tests para `PrivacyApiService`.
- **`EVOL-C4-T2`**: Endurecer cabeceras HTTP de seguridad en `frontend/kronlearn-app/nginx.conf` (`Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`).
- **`EVOL-C4-T3`**: Añadir UI dedicada "Mi Privacidad y Datos" conectada a `PrivacyApiService` (descarga ARCO/ARCOP, revocación de consentimiento, eliminación de cuenta y badge EU AI Act Art. 50).
- **Quality Gate C4**: `ng test` + `ng build` + `npm audit --audit-level=high` sin errores.

### Ciclo 5 — Automatización Total en GitHub Actions (DevSecOps)
- **`EVOL-C5-T1`**: Integrar en `.github/workflows/kronlearn-ci.yml` jobs de `ruff` + `bandit` + `pip-audit` + `trivy` (filesystem & Dockerfiles) + `ng test`.
- **`EVOL-C5-T2`**: Activar pruebas E2E con PostgreSQL real en CI ejecutando `db_manager.py install` -> tests de integración -> `db_manager.py rollback --target base`.
- **Quality Gate C5**: Pipeline CI completo en verde en cada `push` y `pull_request` hacia `main`.
