# Privacidad, Protección de Datos y Cumplimiento (`PRIVACY.md`)

Documento único y canónico de privacidad, inventario de datos personales, flujos, matriz normativa, registro de riesgos y decisiones de arquitectura (ADRs) de **KronLearn**.

---

## 1. Controles Técnicos Implementados
- **Consentimiento Granular y Aviso Versionado**: catálogo cerrado (`educational_profiling`, `ai_external_processing`, `affective_coaching`) en `consent_records` (ISO/IEC TS 27560:2023) atado a la versión del aviso en `GET /api/v1/privacy/notice` (ISO/IEC 29184). Sin `ai_external_processing`, ningún dato del usuario sale a LLM externos (`ConsentChecker`, caché de 60 s, fallo cerrado); sin `affective_coaching`, `coaching` no detecta ni persiste estado emocional.
- **Derechos ARCO / ARCOP**:
  - **Acceso/Portabilidad**: `GET /api/v1/privacy/export` (`learner-profile`) reúne los 7 servicios con exportación (`gamification`, `curriculum`, `evaluation`, `coaching`, `activities`, `learning-paths`, `notifications`). Si un servicio no responde, queda listado en `unavailable_services` y el DSAR en `partial`.
  - **Rectificación**: `PATCH /api/v1/profile/me` corrige datos sin repetir diagnóstico.
  - **Supresión**: `DELETE /api/v1/privacy/me` ejecuta la cascada en paralelo sobre los 9 servicios de dominio (`dsar_requests` + reintento vía `outbox_events` y `POST /privacy/internal/erasure/retry`). El contenido compartido (cursos de catálogo, glosario, actividades) se conserva reemplazando referencias de autoría por `erased`. La cuenta/credenciales de acceso se gestionan y eliminan en **KronIAM**.
  - **Oposición pública**: el estudiante puede ocultarse del ranking global y la liga semanal (`PUT /gamification/preferences/me`).
- **Identidad y Sesión Segura (KronIAM `blandskron/kroniam:1.1.0`)**:
  - Frontend con OpenID Connect Authorization Code + **PKCE `S256`**, `state`, `nonce` y verificación de `iss` (RFC 9207); tokens exclusivamente en memoria (`tokenStore`), sin tokens ni perfil en `localStorage`.
  - Backend con introspección RFC 7662 de tokens opacos, aislamiento de roles por `organization` y tabla `user_identities` (`0021`) indexada únicamente por `(issuer, subject)` (nunca por correo).
- **IA con Redacción PII y Soberanía Local**: `PIIRedactor` en `backend/shared` enmascara PII antes de proveedores externos; `LLM_PRIVACY_MODE=strict-local` opera exclusivamente con `Ollama` local. Transparencia IA (EU AI Act Art. 50) en `/api/v1/evaluation/ai-transparency` y apelación con revisión humana (GDPR Art. 22) en `/api/v1/evaluation/appeal`.
- **Protección de Menores**: *age-gate* en `learner-profile` (`MIN_AGE = 14`; solo se guarda `age_band`, nunca edad exacta).
- **Cifrado, Seudonimización, Auditoría y Retención**: `FieldEncryptor` en datos de perfil y coaching, `pseudonymize_ref` HMAC-SHA256 en rankings/ligas/auditoría, `privacy_audit_logs` sin PII en claro y job de purga [`db/scripts/retention_manager.py`](db/scripts/retention_manager.py) (plazos en [`db/docs/TECHNICAL.md`](db/docs/TECHNICAL.md)).

---

## 2. Inventario de Datos Personales y Flujos

| Categoría | Campos | Servicio / Tabla | Clasificación | Base de Licitud |
| --- | --- | --- | --- | --- |
| **Identidad y Autenticación** | `sub` (UUID), `issuer`, `organization_id`, `legacy_user_ref`, roles por organización; credenciales en KronIAM | **KronIAM** (`blandskron/kroniam:1.1.0`) + `user_identities` (`0021`) | PII Directa / Vínculo `(iss, sub)` | Contrato (GDPR Art. 6.1.b) |
| **Perfil Educativo** | `user_ref`, `full_name` y `country` (cifrados), `age_band`, `target_topic`, `prior_knowledge_level`, `pace`, `language`, `status`, `profile_payload`, diagnóstico | `backend/learner-profile` (`learner_profiles`, `diagnostic_scenarios`) | PII / Perfilamiento educativo | Consentimiento `educational_profiling` |
| **Progreso Académico** | `overall_score`, `objective_met`, `signal_payload`, `score`, `passed`, `feedback`, `progress_ratio`, `artifacts`, `notes` | `backend/evaluation`, `backend/learning-paths`, `backend/activities` | PII Académica | Contrato + Transparencia IA |
| **Acompañamiento Afectivo** | `display_name`, `emotional_state`, `key_points`, turnos e interacciones | `backend/coaching` (`coaching_*`) | PII Sensible / Afectiva | Consentimiento explícito `affective_coaching` (GDPR Art. 6.1.a / 9) |
| **Certificación Pública** | `student_name`, `course_name`, `certificate_code`, `pdf_url`, `issued_at` | `backend/certificates` (`certificates`, `user_course_completions`) | PII Verificable | Contrato / Interés legítimo verificable |
| **Social y Gamificación** | `challenger_ref`, `challenged_ref`, `message`, `debate_answers`, `total_points`, ledger `points_transactions`, `user_streaks` (zona horaria), `user_study_days`, `user_badges`, `hidden_from_leaderboard` | `backend/challenges`, `backend/evaluation`, `backend/gamification` | PII Seudonimizada / Hábitos | Contrato; visibilidad pública opcional |
| **Auditoría y Trazabilidad** | `trace_id`, `actor_ref_hash`, `dsar_requests`, `consent_records`, `outbox_events` | `kronlearn_db` + logs JSON stdout | Metadatos / Evidencia legal | Interés legítimo / Obligación legal |
| **Cliente (Navegador)** | Tokens OIDC solo en memoria (`tokenStore`); marcador booleano no sensible en `sessionStorage`; preferencias de tema/UI en `localStorage` | `frontend/kronlearn-app` | Credencial efímera en RAM | Minimización / Privacidad por defecto |

```mermaid
flowchart LR
    U["Estudiante (Angular 20)"] -->|HTTPS + OIDC PKCE S256| IAM["KronIAM (1.1.0)"]
    U -->|HTTPS + Bearer opaco| API["10 Microservicios FastAPI"]
    API -->|Introspección RFC 7662| IAM
    API -->|SQLAlchemy / psycopg| DB[("PostgreSQL kronlearn_db")]
    API -->|Prompts + PIIRedactor| GW{"LLMGateway (backend/shared)"}
    GW -->|Modo Remoto| EXT["Groq / Gemini"]
    GW -->|Soberanía Local| LOC["Ollama Local"]
    GW -->|Contingencia| DET["DeterministicFallbackProvider"]
```

---

## 3. Marco Normativo y Matriz de Brechas (`GAP-01`…`GAP-12`)

**Obligaciones legales aplicables según jurisdicción**: GDPR (UE 2016/679), Ley N° 19.628 y Ley N° 21.719 / 21.855 (Chile, vigencia 15 oct 2027), EU AI Act (UE 2024/1689, Art. 50 y Anexo III). **Estándares voluntarios de referencia**: ISO/IEC 27701, 27001/27002, 29100, 29134, 29151, 29184, TS 27560:2023, 31700-1 y NIST Privacy Framework.

| ID | Dominio | Estado | Evidencia Verificada | Riesgo |
| --- | --- | --- | --- | --- |
| **GAP-01** | Aviso de privacidad y transparencia | **Cumplido (técnico)** | `GET /api/v1/privacy/notice` + `PrivacyApiService`; falta texto legal definitivo | Crítico (mitigado técnico) |
| **GAP-02** | Consentimiento y revocación | **Cumplido** | `consent_records` (ISO/IEC TS 27560) + `ConsentChecker` | Crítico (mitigado) |
| **GAP-03** | Derechos ARCO / ARCOP | **Cumplido** | Exportación y supresión en cascada en los servicios de dominio + `dsar_requests` + reintento | Crítico (mitigado) |
| **GAP-04** | Sesión segura en frontend | **Cumplido** | OIDC PKCE `S256` con KronIAM; tokens solo en RAM; `localStorage` libre de tokens/PII | Alto (mitigado) |
| **GAP-05** | Protección de menores (*age-gate*) | **Cumplido (técnico)** | Bloqueo `age < MIN_AGE` (14) y guardado exclusivo de `age_band`; umbral legal por jurisdicción | Alto (mitigado técnico) |
| **GAP-06** | Transferencias PII a LLM externos | **Cumplido (técnico)** | `PIIRedactor` + `LLM_PRIVACY_MODE=strict-local` (`Ollama`); faltan DPA/SCCs si usa APIs externas | Alto (mitigado técnico) |
| **GAP-07** | Transparencia IA y apelación humana | **Cumplido** | `/api/v1/evaluation/ai-transparency` y `/api/v1/evaluation/appeal` | Alto (mitigado) |
| **GAP-08** | Retención y purga automática | **Cumplido** | `db/scripts/retention_manager.py` con consolidación de ledger y purga por tabla | Alto (mitigado) |
| **GAP-09** | Cifrado de datos sensibles | **Cumplido** | `FieldEncryptor` en perfil y coaching | Medio (mitigado) |
| **GAP-10** | Aislamiento por `user_ref` y RBAC | **Cumplido** | Introspección KronIAM RFC 7662, aislamiento por `organization`, `admin_subs`, cuentas de servicio `client_credentials` (`subject_type="service"`, roles `service.*`) y `APIKeyValidator` | Medio (mitigado) |
| **GAP-11** | Auditoría sin PII en claro | **Cumplido** | `privacy_audit_logs` seudonimizado (`ai_traces` retirada en `0016`) | Medio (mitigado) |
| **GAP-12** | Incidentes (72 h), DPIA y Compliance-as-Code | **Parcialmente cumplido** | CI con `kronforge validate`, Ruff, Bandit, Vitest, ESLint (`--max-warnings=0`), `npm audit --omit=dev` y Playwright `axe` (WCAG 2.2 AA); faltan DPIA formal y protocolo organizacional | Medio (abierto org.) |

---

## 4. Obligaciones Pendientes de Decisión Humana / Jurídica
- [ ] Definir Responsable (*Controller*) vs Encargado (*Processor*) según modelo de despliegue.
- [ ] Designar DPO / encargado de protección de datos (GDPR Art. 37, Ley 21.719).
- [ ] Firmar DPA y SCCs con proveedores LLM externos, o operar exclusivamente con `Ollama` local.
- [ ] Aprobar textos legales definitivos (Política de Privacidad, Consentimiento, Términos, Aviso de Menores) y umbral de edad jurisdiccional.
- [ ] Ejecutar y firmar la DPIA / EIPD (ISO/IEC 29134) antes de habilitar perfilamiento en producción.
- [ ] Formalizar el protocolo organizacional de notificación de brechas ≤ 72 h (complementando el runbook técnico en [`RUNBOOK.md`](RUNBOOK.md)).

## 5. Decisiones de Arquitectura de Privacidad (ADRs)
- **ADR-PRIV-01**: `consent_records` sigue ISO/IEC TS 27560:2023 para trazabilidad probatoria.
- **ADR-PRIV-02**: `Ollama` local como vía de soberanía de datos (`strict-local`); `PIIRedactor` obligatorio antes de proveedores remotos.
- **ADR-PRIV-03**: Toda creación, migración y purga de esquema vive exclusivamente en `db/` (`db_manager.py`, `retention_manager.py`, `migrate_user_refs_to_kroniam.py`).
- **ADR-PRIV-04**: Los contenidos compartidos (cursos de catálogo) sobreviven a la supresión del autor reemplazando su referencia por `erased`; los datos personales del estudiante se eliminan.
- **ADR-PRIV-05**: La identidad de acceso se vincula exclusivamente por `(issuer, subject)` de KronIAM (`user_identities`), nunca por correo electrónico.
