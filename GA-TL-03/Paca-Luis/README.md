# GA-TL-03 — Taller de diseño y documentación del API REST con OpenAPI 3 (`GA-TL-03/Paca-Luis/`)

Entrega individual de **Luis Alberto Paca Pilataza (`@Luis-paca`)** para el taller **GA-TL-03 —SUM— Taller de diseño y documentación del API REST con OpenAPI 3** (referenciado como `FORM-TL-03` en el encuadre de la Semana 6), ubicada en la carpeta asignada `GA-TL-03/Paca-Luis/` del repositorio del Proyecto Fin de Curso (**Bolsa de Empleos para Graduados UTEQ**, asignatura **Aplicaciones Distribuidas `ISR-701`**, UTEQ, SPA 2026–2027).

Actividad preparatoria para la Práctica Experimental de la Unidad 2 (`PE-U2` / `GA-SUM-03`) y la Entrega 2 del Proyecto Fin de Curso (`TA-PFC-E2`).

## Microservicio documentado

Se especifica el contrato **OpenAPI 3.0.3** del microservicio central **Servicio de Ofertas y Validación**, definido en el diagrama de componentes de `FORM-TL-02` y expuesto al exterior a través de **Kong API Gateway** bajo el prefijo `/api/v1`.

Endpoints documentados:
- `GET /api/v1/ofertas` — Listado paginado y filtrado de ofertas vigentes (público, `RF-03`, `RF-10`, `RNF-01`).
- `POST /api/v1/ofertas` — Registro de una nueva vacante en estado `PENDIENTE_VALIDACION` (`Bearer JWT`, `RF-07`, `RNF-04`).
- `GET /api/v1/ofertas/{ofertaId}` — Consulta detallada de una oferta por identificador (público, `RF-03`, `RF-10`).
- `PUT /api/v1/ofertas/{ofertaId}` — Actualización completa de una oferta por identificador (`Bearer JWT`, `RF-07`, `RNF-04`).
- `DELETE /api/v1/ofertas/{ofertaId}` — Cierre y baja lógica a estado `CERRADA` con evento `oferta.cerrada` (`Bearer JWT`, `RF-07`, `RF-09`).
- `POST /api/v1/ofertas/{ofertaId}/revisiones` — Dictamen administrativo de aprobación o rechazo (`Bearer JWT`, `RF-09`, `RNF-06`).

## Datos académicos

- **Estudiante:** Luis Alberto Paca Pilataza (`@Luis-paca`)
- **Carpeta asignada en el PFC:** `GA-TL-03/Paca-Luis/`
- **Nivel y paralelo:** Séptimo nivel, paralelo A
- **Docente:** Gleiston Cicerón Guerrero Ulloa, PhD
- **Periodo:** SPA 2026–2027

## Estructura de esta entrega (`GA-TL-03/Paca-Luis/`)

```text
GA-TL-03/Paca-Luis/
├── docs/
│   ├── api/
│   │   ├── openapi.yaml                                 # Contrato OpenAPI 3.0.3 validado sin errores
│   │   ├── bolsa_uteq_ofertas.postman_collection.json   # Colección Postman v2.1 (6 endpoints, 28 respuestas)
│   │   └── bolsa_uteq_local.postman_environment.json    # Entorno Postman con variables baseUrl y token
│   ├── evidencias/
│   │   ├── validacion_swagger_editor.png                # Validación sin errores en Swagger Editor (cabecera y Authorize, con fecha/hora)
│   │   ├── validacion_swagger_editor_endpoints.png      # Vista completa de los 6 endpoints REST y candados JWT (con fecha/hora)
│   │   └── validacion_swagger_editor_schemas.png        # Vista de esquemas de datos y formato único ErrorResponse (con fecha/hora)
│   ├── main.tex                                         # Fuente LaTeX del documento justificativo (2 páginas)
│   ├── main.pdf                                         # PDF compilado del documento justificativo
│   ├── hoja_sga.tex                                     # Fuente LaTeX de la hoja única de entrega (1 página)
│   └── hoja_sga.pdf                                     # PDF compilado (1 página) para subir al SGA
├── .gitignore
└── README.md
```

## Compilación reproducible en LaTeX

Ambos documentos PDF (`docs/main.pdf` y `docs/hoja_sga.pdf`) pueden regenerarse directamente tras clonar el repositorio del PFC:

- **Compilador:** `pdflatex` (distribución **MiKTeX 25.x** o **TeX Live 2024+**).
- **Archivos principales:**
  - `GA-TL-03/Paca-Luis/docs/main.tex` — Informe justificativo de diseño del API REST (2 páginas).
  - `GA-TL-03/Paca-Luis/docs/hoja_sga.tex` — Carátula única de entrega para el SGA (1 página).
- **Dependencias (paquetes LaTeX estándar):** `inputenc`, `fontenc`, `babel` (idioma `spanish`), `geometry`, `amsmath`, `booktabs`, `tabularx`, `array`, `enumitem`, `xurl`, `graphicx` y `hyperref`.
- **Orden de comandos** (se ejecutan dos pasadas de `pdflatex` para estabilizar enlaces y diseño; no requiere `biber`/`biblatex` porque el documento breve no incorpora bibliografía):

```bash
cd GA-TL-03/Paca-Luis/docs
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Para regenerar la hoja única del SGA:

```bash
cd GA-TL-03/Paca-Luis/docs
pdflatex -interaction=nonstopmode hoja_sga.tex
pdflatex -interaction=nonstopmode hoja_sga.tex
```

## Validación del contrato OpenAPI 3.0.3

1. **En Swagger Editor (web):** abrir [https://editor.swagger.io/](https://editor.swagger.io/), seleccionar *File → Import file* y cargar `GA-TL-03/Paca-Luis/docs/api/openapi.yaml`. Verificar 0 errores en el panel de validación.
2. **En línea de comandos (opcional):**
   ```bash
   npx --yes @redocly/cli lint GA-TL-03/Paca-Luis/docs/api/openapi.yaml
   ```

## Uso de la colección de Postman

1. Importar `GA-TL-03/Paca-Luis/docs/api/bolsa_uteq_ofertas.postman_collection.json` en Postman.
2. Importar `GA-TL-03/Paca-Luis/docs/api/bolsa_uteq_local.postman_environment.json` y activar el entorno **Bolsa de Empleos UTEQ — Entorno Local (GA-TL-03 / PE-U2)**.
3. Verificar las variables `baseUrl` (`http://localhost:8000`) y `token` (JWT Bearer para las rutas protegidas `POST`, `PUT` y `DELETE`).
