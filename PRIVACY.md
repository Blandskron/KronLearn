# Privacidad y Protección de Datos (`PRIVACY.md`)

## Principios y Controles de Privacidad en KronLearn
- **Consentimiento Granular y Aviso Versionado**: Registro auditable de consentimientos y revocaciones en `consent_records` (ISO/IEC TS 27560:2023) y aviso versionado en `GET /api/v1/privacy/notice` (ISO/IEC 29184).
- **Derechos ARCO / ARCOP**: Exportación en JSON (`GET /api/v1/privacy/export`) y supresión/anonimización en cascada (`DELETE /api/v1/privacy/me`) en los servicios de dominio con trazabilidad en `dsar_requests`; las credenciales de acceso se gestionan en **KronIAM**.
- **IA con Redacción PII y Soberanía Local**: `PIIRedactor` enmascara correos, RUT/IDs, teléfonos y secretos antes de invocar proveedores LLM externos, con modo `LLM_PRIVACY_MODE=strict-local` para operar exclusivamente con `Ollama` local.
- **Protección de Menores y Transparencia IA**: *Age-gate* en perfilamiento (`MIN_AGE = 14`), divulgación de IA (EU AI Act Art. 50) y apelación para revisión humana (GDPR Art. 22).
- **Cifrado Selectivo, Retención y Sesión Segura**: `FieldEncryptor` en datos afectivos y de perfil, `pseudonymize_ref` HMAC-SHA256 en rankings y auditoría, job de purga `db/scripts/retention_manager.py` y sesión frontend OIDC (PKCE `S256`) con tokens exclusivamente en memoria (sin tokens ni PII en `localStorage`) y respaldo de identidad en `user_identities` por `(iss, sub)` (nunca por correo).

Para el detalle completo de auditoría, matrices normativas y arquitectura de privacidad, consulta [docs/compliance/README.md](docs/compliance/README.md).
