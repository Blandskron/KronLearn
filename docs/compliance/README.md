# Auditoría Universal de Privacidad y Cumplimiento Normativo — KronLearn

> **Documento:** Informe Ejecutivo de Auditoría e Índice Maestro (`docs/compliance/README.md`)  
> **Fecha de corte:** 2026-12-01  
> **Alcance:** Ecosistema completo **KronLearn** (`backend/`, `frontend/kronlearn-app/`, `db/`, `deploy/`, `.github/workflows/`, documentación y gobernanza KronForge).  
> **Naturaleza de esta fase:** Exclusivamente investigación, inspección, auditoría, planificación y documentación (sin modificaciones funcionales).

---

## 1. Resumen Ejecutivo

**KronLearn** es una plataforma educativa Open Source (MIT) basada en microservicios (`Django` + `FastAPI` + `Angular 20` + `PostgreSQL`) que perfila cognitivamente a estudiantes en temáticas universales, genera cursos y rúbricas mediante `LLMGateway` (Groq, Gemini, Ollama local o fallback determinístico), evalúa progreso, brinda acompañamiento conversacional (`kronlearn-coaching-service`) y emite certificados PDF (`kronlearn-certificates-service`).

### Postura Actual (Evidencia Verificada)
El proyecto cuenta con **buenas bases de seguridad técnica** (JWT asimétrico `RS256`, cookies `HttpOnly; SameSite=Strict` configuradas en backend, `APIKeyValidator` en tiempo constante, aislamiento por `user_ref`, logging JSON sin secretos y escaneo KronForge PASS con `0` secretos detectados), **pero presenta brechas críticas y altas en ingeniería de privacidad y cumplimiento normativo**:

1. **Ausencia de gestión de consentimiento y avisos de privacidad (Crítico):** No existe tabla de registros de consentimiento (`ISO/IEC TS 27560:2023`), versionado de políticas ni banner/modal de consentimiento en `frontend/kronlearn-app`.
2. **Inexistencia de flujo técnico para derechos ARCO / ARCOP (Crítico):** `kronlearn-auth-service` y los servicios de dominio no exponen endpoints ni UI para portabilidad/exportación (`GET /me/export`), rectificación integral ni supresión/anonimización en cascada (`DELETE /me`).
3. **Exposición de tokens y PII en `localStorage` del navegador (Alto):** Aunque `kronlearn-auth-service` soporta cookies `HttpOnly`, `frontend/kronlearn-app` (`token.store.ts`, `user.store.ts`, `dashboard.page.ts`) persiste tokens y perfil en `localStorage`, ampliando la superficie ante XSS.
4. **Transferencias internacionales y prompts hacia LLM externos sin redacción PII (Alto):** `LLMGateway` envía contexto educativo y conversacional a proveedores externos (Groq / Gemini) sin capa previa de seudonimización/redacción PII ni validación contractual (DPA/SCCs/ZDR) en configuración.
5. **Tratamiento de menores y datos afectivos/emocionales sin controles reforzados (Alto):** `learner_profiles` captura `age` y `age_band` sin *age-gate* ni autorización parental; `coaching_user_context` y `coaching_conversation_turns` almacenan `emotional_state` y conversaciones sin TTL ni cifrado adicional.
6. **Sin políticas de retención, purga automática ni transparencia IA (Alto):** No existen TTLs ni tareas de anonimización/eliminación en `db/`, ni avisos explícitos de interacción con IA exigidos por el **EU AI Act Art. 50** (en vigor desde el 2 de agosto de 2026).

---

## 2. Obligaciones que Requieren Revisión Humana, Jurídica o Contractual
El código por sí solo **no** puede resolver las siguientes obligaciones; requieren acción explícita de los responsables legales/organizacionales del despliegue:

- **Determinación de Responsable (Controller) vs Encargado (Processor)** según el modelo de despliegue (instancia propia Open Source, SaaS o institución educativa).
- **Designación de DPO / Encargado de Prevención de Delitos y Protección de Datos** (GDPR Art. 37, Ley 21.719).
- **Firma de DPA (Data Processing Agreements) y Cláusulas Contractuales Tipo (SCCs)** con proveedores LLM externos (Groq, Google Gemini) o restricción exclusiva a inferencia local (`Ollama`).
- **Redacción legal definitiva de Política de Privacidad, Términos de Uso y Aviso de Menores** adaptados a la jurisdicción de operación.
- **Evaluación de Impacto (DPIA / EIPD formal)** firmada antes de habilitar perfilamiento educativo automatizado en producción (GDPR Art. 35, ISO/IEC 29134, EU AI Act Anexo III).
- **Procedimiento organizacional de notificación de brechas** (72 horas ante autoridad bajo GDPR Art. 33 y notificación a la Agencia de Protección de Datos Personales bajo Ley 21.719).

---

## 3. Índice de Entregables de Auditoría

| Documento | Contenido |
| --- | --- |
| [NORMATIVE_AND_GAP_MATRIX.md](NORMATIVE_AND_GAP_MATRIX.md) | Investigación normativa vigente (leyes vs estándares), aplicabilidad y matriz completa de trazabilidad y brechas. |
| [DATA_INVENTORY_AND_FLOWS.md](DATA_INVENTORY_AND_FLOWS.md) | Inventario de datos personales (`user_kronlearn_db` + 30 tablas de `kronlearn_db`), clasificación, flujos internos/externos y superficie IA. |
| [PRIVACY_ARCHITECTURE_AND_RISKS.md](PRIVACY_ARCHITECTURE_AND_RISKS.md) | Registro de riesgos (R-01 a R-12) y diseño de arquitectura objetivo (*Privacy by Design & Default*). |
| [QUALITY_GATES_AND_CHECKLIST.md](QUALITY_GATES_AND_CHECKLIST.md) | Estrategia de pruebas, Quality Gates (*Compliance as Code*), checklist operativo y registro de decisiones (ADRs). |
