# Quality Gates — `kronlearn-shared`

## Criterios Obligatorios de Aceptación
1. **Validación de esquemas**: `RubricSpec` debe rechazar pesos cuya suma difiera de `1.0` en más de `0.05`.
2. **Seguridad**:
   - `create_jwt_dependency` debe retornar `401` ante tokens ausentes, expirados o sin identificador de usuario.
   - `APIKeyValidator` debe retornar `401` sin header, `403` con clave inválida y `503` si no hay claves configuradas.
   - `build_cors_config("*", allow_credentials=True)` debe lanzar `ValueError`.
3. **Orquestación**: El ciclo cerrado (`start_journey` + `evaluate_and_adapt`) debe pasar en las 4 temáticas del golden dataset (`test_orchestration_e2e.py`) con `schema_valid=True` y propagación íntegra de `trace_id`.

## Comando de Verificación

```bash
python -m pytest backend/kronlearn-shared/tests -v
```
