# Quality Gates — `kronlearn-evaluation-service`

1. Toda evaluación retorna un `EvaluationAndAdaptationSignal` válido según `kronlearn_shared.contracts`.
2. `/api/v1/forum/current` requiere JWT (`401` sin credenciales).
3. Funciona tanto con `OPENAI_API_KEY` configurado como en modo respaldo determinista.

```bash
PYTHONPATH=backend/kronlearn-evaluation-service python -m pytest backend/kronlearn-evaluation-service/tests -v
```
