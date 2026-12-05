# GA-TL-03 — Luis Jeremy Jaramillo Acosta

Contrato OpenAPI 3 de `servicio-ofertas` (Bolsa de Empleos UTEQ) y su colección de Postman.

## Contenido

- `docs/api/openapi.yaml`: contrato OpenAPI 3.0.3 (6 endpoints).
- `docs/api/jeremy_servicio_ofertas.postman_collection.json`: colección de Postman v2.1.
- `docs/api/jeremy_kong_local.postman_environment.json`: entorno con `baseUrl` y `token`.
- `docs/evidencias/`: capturas de validación en Swagger Editor (`jeremy_swagger_validacion_04dic.png` y `jeremy_swagger_endpoints_04dic.png`).
- `docs/informe.tex` y `docs/informe.pdf`: informe breve; `docs/referencias.bib`: bibliografía.

## Compilar el informe

Requiere pdfLaTeX, Biber y los paquetes `biblatex` y `biblatex-ieee` (incluidos en TeX Live y MiKTeX). Desde `docs/`:

```bash
pdflatex informe.tex
biber informe
pdflatex informe.tex
pdflatex informe.tex
```

En Overleaf: archivo principal `informe.tex`, compilador pdfLaTeX (Biber se ejecuta solo).

## Probar la colección

En Postman, importar la colección y el entorno, seleccionar el entorno y pegar un token válido en la variable `token`.
