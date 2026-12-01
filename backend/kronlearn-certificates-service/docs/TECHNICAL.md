# Documentación Técnica — `kronlearn-certificates-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/`, `/health`, `/ready` | Pública | Observabilidad |
| `POST` | `/certificates/` | JWT | Emite un certificado en BD |
| `GET` | `/certificates/me` | JWT | Lista certificados del usuario |
| `GET` | `/certificates/{code}` | Pública | Verifica validez de un certificado |
| `GET` | `/certificates/{code}/html` | Pública | Renderiza certificado HTML |
| `GET` | `/certificates/{code}/download` | Pública | Descarga PDF generado con WeasyPrint |

## Modelos de Datos (`app/models/certificate.py`)
- `Certificate` (`certificates`: `certificate_code`, `user_ref`, `student_name`, `course_name`, `issued_at`)
