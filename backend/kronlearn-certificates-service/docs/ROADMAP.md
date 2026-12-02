# Roadmap — `kronlearn-certificates-service`

- [x] **Ciclo 0**: Auditoría del microservicio y contratos existentes.
- [x] **Ciclo 1**: Identidad visual (`KronLearn Certificate Design System`), design tokens y plantilla A4 horizontal.
- [x] **Ciclo 2**: Motor de generación PDF vectorial (WeasyPrint + fallback A4 sin GTK).
- [x] **Ciclo 3**: Reglas deterministas de emisión por tipo de certificado e idempotencia.
- [x] **Ciclo 4**: Verificación pública con QR SVG y rate limiting anti-enumeración.
- [x] **Ciclo 5**: Integridad SHA-256, firma HMAC opcional, revocación y auditoría.
- [x] **Ciclo 6**: Internacionalización (`es`/`en`), XSS escaping y muestras ficticias (`scripts/generate_demo_samples.py`).
- [x] **Ciclo 7**: Exportación interoperable W3C Verifiable Credentials 2.0 / Open Badges 3.0.
- [x] **Ciclo 8**: Pruebas unitarias/integración/E2E y documentación completa.
- [ ] **Futuro (Fuera de alcance actual)**: Firma electrónica PAdES/Ed25519 con HSM/KMS externo y soporte de fuentes `.woff2` empaquetadas localmente en Docker.
