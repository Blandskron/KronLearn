# THIRD_PARTY_NOTICES

Este archivo lista dependencias de terceros y sus licencias. **Se genera y actualiza
automatizadamente en CI**. Si observas omisiones o errores, abre un ticket interno
(origen privado) o escribe a security@blandskron.com.

---

## Generación automática (referencia)

### Python (Django/FastAPI)
```bash
pip install pip-licenses
pip-licenses --format=markdown --with-urls --with-license-file --output-file THIRD_PARTY_NOTICES.md
```

### Node.js (si aplica)
```bash
npm i -g license-checker
license-checker --production --markdown > THIRD_PARTY_NOTICES.md
```

### SBOM (opcional, recomendado)
```bash
# Python
pip install cyclonedx-bom
cyclonedx-py --format json --outfile sbom-cyclonedx.json

# Node
npx @cyclonedx/cyclonedx-npm --output-file sbom-cyclonedx.json --output-format json
```

---

## Resumen (ejemplo)
| Paquete | Versión | Licencia | URL |
|---|---:|---|---|
| (auto) | (auto) | (auto) | (auto) |
