# GA-TL-03 — Taller de diseño y documentación del API REST con OpenAPI 3

Entrega individual del contrato OpenAPI 3.0.3, colección Postman con pruebas automatizadas, validador QA y documentación técnica para el microservicio principal **`servicio-ofertas`** del Proyecto Fin de Curso **Bolsa de Empleos para Graduados UTEQ** (asignatura **Aplicaciones Distribuidas — `ISR-701`**).

## Autor
- **Estudiante:** Heiner Ariel Zambrano Ronquillo (`@Heiner-ZZZ`)
- **Rol en el PFC:** Responsable de Calidad
- **Modalidad:** Individual

## Estructura en el repositorio

```text
GA-TL-03/Zambrano-Heiner/
├── .gitignore
├── README.md
├── docs/
│   ├── api/
│   │   ├── openapi.yaml                           # Contrato OpenAPI 3.0.3 (servicio-ofertas)
│   │   ├── redocly.yaml                           # Reglas de linting OpenAPI (Redocly CLI)
│   │   ├── bolsa_ofertas.postman_collection.json  # Colección Postman v2.1.0 (6 endpoints, 40 ejemplos y pm.test)
│   │   └── bolsa_ofertas.postman_environment.json # Entorno Bolsa-UTEQ-Local (baseUrl y token)
│   ├── referencias/
│   │   └── referencias.bib                        # Bibliografía IEEE (Biber)
│   ├── main.tex                                   # Informe técnico breve (2 páginas)
│   └── main.pdf                                   # Informe técnico compilado
├── scripts/
│   └── validar_taller_ga_tl_03.py                 # Auditor QA reproducible (OpenAPI + Postman + PDF + evidencias)
└── evidencias/
    ├── 01-validacion-swagger.png                  # Validación OpenAPI 3.0 en Swagger Editor (con fecha/hora del sistema)
    ├── 02-validacion-swagger-endpoints.png        # Vista de los 6 endpoints en Swagger Editor (con fecha/hora del sistema)
    └── 03-validacion-swagger-schemas.png          # Vista de esquemas y formatos en Swagger Editor (con fecha/hora del sistema)
```

> **Nota sobre la hoja del SGA:** el PDF de una sola página con los datos del equipo y la URL completa del repositorio en una línea se entrega directamente en la plataforma SGA conforme a la guía de `GA-TL-03`.

## Endpoints documentados (`servicio-ofertas`)

| Método | Ruta | Operación (`operationId`) | Roles (`x-roles`) | Requisitos |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/ofertas` | `listarOfertas` | `GRADUADO`, `EMPRESA`, `ADMIN` | `RF-03`, `RF-10` |
| `POST` | `/api/v1/ofertas` | `crearOferta` | `EMPRESA` | `RF-07` |
| `GET` | `/api/v1/ofertas/{ofertaId}` | `obtenerOferta` | `GRADUADO`, `EMPRESA`, `ADMIN` | `RF-03` |
| `PUT` | `/api/v1/ofertas/{ofertaId}` | `actualizarOferta` | `EMPRESA` | `RF-07` |
| `DELETE` | `/api/v1/ofertas/{ofertaId}` | `cerrarOferta` | `EMPRESA`, `ADMIN` | `RF-07`, `RF-09` |
| `POST` | `/api/v1/ofertas/{ofertaId}/revisiones` | `revisarOferta` | `ADMIN` | `RF-09` |

## Compilación del informe LaTeX (`docs/main.pdf`)

Requiere `pdflatex` y `biber` (MiKTeX o TeX Live; o compilar en Overleaf seleccionando **pdfLaTeX**). Desde `GA-TL-03/Zambrano-Heiner/docs/`:

```powershell
pdflatex main.tex
biber main
pdflatex main.tex
pdflatex main.tex
```

## Verificación automatizada QA

Desde la raíz del repositorio:

```powershell
py -3.12 GA-TL-03/Zambrano-Heiner/scripts/validar_taller_ga_tl_03.py
```

Comprueba `openapi.yaml` (`0` errores OpenAPI 3.0.3, `43/43` ejemplos JSON válidos), reglas REST (`/api/v1/`, plural, paginación, `BearerAuth`, `ErrorResponse`), `redocly.yaml`, paridad de `3/3` cuerpos de solicitud y `40/40` respuestas entre OpenAPI y Postman, aserciones `pm.test` en los 6 endpoints, existencia de `docs/main.pdf` y capturas en `evidencias/`.
