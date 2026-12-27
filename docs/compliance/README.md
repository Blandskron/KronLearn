# Privacidad y Cumplimiento Normativo — KronLearn

> **Documento:** informe de estado, registro de riesgos, checklist y decisiones de privacidad (`docs/compliance/README.md`).
> **Estado actualizado:** 2026-12-06. La auditoría original es del 2026-12-01; las brechas técnicas que encontró se cerraron en los ciclos de privacidad posteriores.
> **Alcance:** `backend/`, `frontend/kronlearn-app/`, `db/`, `deploy/` y `.github/workflows/`.

| Documento | Contenido |
| --- | --- |
| [NORMATIVE_AND_GAP_MATRIX.md](NORMATIVE_AND_GAP_MATRIX.md) | Normas aplicables (ley vs estándar) y matriz de brechas GAP-01…GAP-12 con su estado actual. |
| [DATA_INVENTORY_AND_FLOWS.md](DATA_INVENTORY_AND_FLOWS.md) | Inventario de datos personales por servicio y tabla, clasificación y flujos internos y externos. |

---

## 1. Estado actual

**KronLearn** es una plataforma educativa Open Source (MIT) de microservicios (`FastAPI` + `Angular 20` + `PostgreSQL` + **KronIAM** `blandskron/kroniam:1.1.0`) que perfila estudiantes, genera cursos y preguntas con `LLMGateway` (Groq, Gemini, Ollama local o respaldo determinista), evalúa, acompaña y emite certificados.

Controles técnicos implementados:
- **Consentimiento y aviso:** `consent_records` (ISO/IEC TS 27560:2023) con revocación y aviso versionado en `GET /api/v1/privacy/notice`.
- **Derechos ARCO/ARCOP:** `GET /api/v1/privacy/export` y `DELETE /api/v1/privacy/me` orquestan los 9 servicios con datos personales, con trazas en `dsar_requests` y reintento desde `outbox_events` (la identidad y credenciales viven en KronIAM).
- **Sesión:** OpenID Connect Authorization Code + PKCE `S256` con KronIAM; tokens solo en memoria (`tokenStore`), sin tokens ni perfil en `localStorage`, y validación en servidor por introspección RFC 7662 con roles acotados a `organization`.
- **IA:** `PIIRedactor` antes de proveedores externos, modo `LLM_PRIVACY_MODE=strict-local`, aviso de IA (EU AI Act Art. 50) y apelación con revisión humana (GDPR Art. 22).
- **Menores:** *age-gate* con autorización parental para `age < 14`.
- **Cifrado, retención y auditoría:** `FieldEncryptor` en datos afectivos y de perfil, `db/scripts/retention_manager.py` y `privacy_audit_logs` sin PII en claro. `pseudonymize_ref` en rankings y logs.

## 2. Obligaciones que requieren decisión humana, jurídica o contractual
El código no las resuelve; las debe tomar quien opere el despliegue:
- [ ] Definir Responsable (Controller) vs Encargado (Processor) según el modelo de despliegue.
- [ ] Designar DPO / encargado de protección de datos (GDPR Art. 37, Ley 21.719).
- [ ] Firmar DPA y SCCs con proveedores LLM externos, o decidir usar solo `Ollama` local.
- [ ] Aprobar los textos legales de Política de Privacidad, Consentimiento, Términos y Aviso de Menores, y el umbral de edad por jurisdicción.
- [ ] Ejecutar y firmar la DPIA / EIPD (ISO/IEC 29134) antes de habilitar el perfilamiento en producción.
- [ ] Definir el protocolo de notificación de brechas (72 h GDPR Art. 33 / Agencia de Protección de Datos, Ley 21.719).

## 3. Registro de riesgos

| ID | Riesgo | Brecha | Nivel inicial | Estado |
| --- | --- | --- | --- | --- |
| R-01 | Tratamiento sin consentimiento verificable ni aviso | GAP-01, GAP-02 | Crítico | Mitigado (técnico); falta texto legal |
| R-02 | Incumplimiento de derechos ARCO/ARCOP | GAP-03 | Crítico | Mitigado |
| R-03 | Robo de JWT y perfil desde `localStorage` ante XSS | GAP-04 | Alto | Mitigado |
| R-04 | PII en prompts a proveedores LLM externos | GAP-06 | Alto | Mitigado (técnico); faltan DPA/SCCs |
| R-05 | Perfilamiento de menores sin autorización parental | GAP-05 | Alto | Mitigado (técnico) |
| R-06 | Opacidad en evaluación automatizada por IA | GAP-07 | Alto | Mitigado |
| R-07 | Acumulación indefinida de conversaciones y trazas | GAP-08 | Alto | Mitigado |
| R-08 | Lectura en claro de datos afectivos o cognitivos | GAP-09 | Medio | Mitigado |
| R-09 | Correlación de identidad en telemetría | GAP-11 | Medio | Mitigado (`ai_traces` retirada en `0016`) |
| R-10 | Respuesta tardía (>72 h) ante una brecha | GAP-12 | Medio | Abierto: requiere protocolo organizacional |

## 4. Pruebas de cumplimiento (Compliance as Code)

| Prueba | Alcance | Evidencia |
| --- | --- | --- |
| Migraciones (`db/tests`) | Tablas de privacidad y rollback | `upgrade head` → `downgrade` → `upgrade head` sin pérdida. |
| Redacción PII (`kronlearn-shared`) | `PIIRedactor`, `strict-local` | El payload saliente simulado no contiene emails, nombres ni teléfonos. |
| ARCO/ARCOP | Exportación y supresión por servicio | Cada servicio prueba su `internal/privacy` (export y erasure); `tests/e2e_http/run_arco_cascade.py` recorre la cascada. |
| Frontend | Sesión y privacidad | Specs: `localStorage` sin JWT ni PII; e2e con axe. |
| CI | `.github/workflows/kronlearn-ci.yml` | `kronforge validate` y `kronforge score`. |

## 5. Decisiones de arquitectura de privacidad (ADRs)
- **ADR-PRIV-01:** `consent_records` sigue ISO/IEC TS 27560:2023 para interoperabilidad y trazabilidad probatoria.
- **ADR-PRIV-02:** `Ollama` local como ruta de soberanía de datos (`strict-local`); `PIIRedactor` obligatorio antes de cualquier proveedor remoto.
- **ADR-PRIV-03:** Toda creación y purga de esquema vive en `db/` (`db_manager.py`, `retention_manager.py`); los microservicios no ejecutan DDL.
- **ADR-PRIV-04:** Los contenidos compartidos (cursos de catálogo) sobreviven a la supresión de su autor con la referencia reemplazada por `erased`; los datos del estudiante se borran.
