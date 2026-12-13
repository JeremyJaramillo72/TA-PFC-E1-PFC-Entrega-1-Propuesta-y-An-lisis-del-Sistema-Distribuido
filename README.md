# Bolsa de Empleos para Graduados UTEQ — Sistema Distribuido (PFC)

Proyecto Fin de Curso — Entregas 1 y 2 (`TA-PFC-E1` / `TA-PFC-E2`), asignatura **Aplicaciones Distribuidas (`ISR-701`)**, Universidad Técnica Estatal de Quevedo (UTEQ), SPA 2026-2027.

## Entregables del Taller `GA-TL-03` — Diseño y Documentación del API REST con OpenAPI 3

Conforme a la indicación docente para la modalidad individual en el SGA dentro del repositorio del PFC, cada integrante del equipo **EJPZ** mantiene su entrega completa en su propia carpeta bajo `GA-TL-03/` (respetando internamente `docs/api/` y `docs/`):

| Integrante | Usuario GitHub | Carpeta asignada | Contenido principal |
| :--- | :--- | :--- | :--- |
| Luis Jeremy Jaramillo Acosta | `@JeremyJaramillo72` | [`GA-TL-03/Jaramillo-Jeremy/`](GA-TL-03/Jaramillo-Jeremy/) | `docs/api/openapi.yaml`, colección y entorno Postman, captura Swagger Editor e `informe.pdf` |
| Kenny Isaías España Vera | `@kespanav` | [`GA-TL-03/Espana-Kenny/`](GA-TL-03/Espana-Kenny/) | Entrega individual de `GA-TL-03` (`docs/api/`, evidencia Swagger Editor e informe) |
| Heiner Ariel Zambrano Ronquillo | `@Heiner-ZZZ` | [`GA-TL-03/Zambrano-Heiner/`](GA-TL-03/Zambrano-Heiner/) | Entrega individual de `GA-TL-03` (`docs/api/`, evidencia Swagger Editor e informe) |
| Luis Alberto Paca Pilataza | `@Luis-paca` | [`GA-TL-03/Paca-Luis/`](GA-TL-03/Paca-Luis/) | Entrega individual de `GA-TL-03` (`docs/api/`, evidencia Swagger Editor e informe) |

---

## Descripción del proyecto
Plataforma distribuida basada en microservicios para gestionar la inserción laboral de los graduados de la UTEQ, integrando validación administrativa de vacantes publicadas por empresas colaboradoras, importación periódica de ofertas externas mediante *web scraping* y alertas personalizadas.

## Integrantes y roles
| Integrante | Rol en el proyecto  |
| :--- | :--- |
| Luis Jeremy Jaramillo Acosta | Arquitecto |
| Kenny Isaías España Vera | Líder de Desarrollo |
| Heiner Ariel Zambrano Ronquillo | Responsable de Calidad |
| Luis Alberto Paca Pilataza | Responsable de Documentación |

> **Nota de autoría en GitHub:** la cuenta principal de **Luis Alberto Paca Pilataza** es `@Luis-paca`. El commit `395b1ad` (19/11/2026, Issue `#16`) también corresponde a su autoría y se registró puntualmente bajo su cuenta personal secundaria `@Luispaca2002` debido a una configuración previa en el `.gitconfig` local, corregida posteriormente a `@Luis-paca`.

## Videos de presentación

### Práctica Experimental de la Unidad 2 (`GA-SUM-03 / PE-U2`) — Contenerización y despliegue de microservicios
Video de respaldo del equipo **EJPZ** (5–7 min, participación con rostro y voz de los cuatro integrantes) mostrando el despliegue reproducible con Docker Compose, Portainer, las pruebas en Postman y la demostración experimental de `servicio-ofertas`.

- **Enlace (YouTube):** https://youtu.be/5oW-XKHsL7s
- **Fecha de grabación:** 12 de diciembre de 2026.

### Entrega 2 (`TA-PFC-E2`) — Arquitectura de microservicios, API REST y Docker
Video de presentación del equipo **EJPZ** (5–7 min) demostrando la arquitectura de siete microservicios, Kong API Gateway, el contrato OpenAPI 3 y la prueba de concepto con `docker compose up`.

- **Enlace (YouTube):** https://youtu.be/HctNI_bXYZE
- **Fecha de grabación:** 5 de diciembre de 2026.

### Entrega 1 (`TA-PFC-E1`) — Propuesta, análisis distribuido y esqueleto gRPC
Video de presentación del proyecto (5–7 min) correspondiente a la entrega `TA-PFC-E1` de **Aplicaciones Distribuidas (`ISR-701`)**.

- **Enlace (YouTube):** https://youtu.be/5rmrwwglcD4
- **Fecha de grabación:** 21 de noviembre de 2026.

## Levantamiento real de información (Evidencia 1)
Las transcripciones fieles con marcas de tiempo, los enlaces públicos verificados a las grabaciones originales en Google Drive y la matriz de trazabilidad hacia los 10 RF y 6 RNF se encuentran en [`evidencias/levantamiento/`](evidencias/levantamiento/README.md) *(los archivos de audio/video se mantienen alojados externamente en Drive por privacidad y control de acceso)*:

- **Índice y matriz de trazabilidad:** [`evidencias/levantamiento/README.md`](evidencias/levantamiento/README.md)
- **Carpeta pública de entrevistas (grabaciones originales en Drive):** https://drive.google.com/drive/folders/1Tuj7LALrMUyvxrVDbiNIE_z8ARsqIixv?usp=sharing
- **Carpeta pública de verificación de requisitos con PO (Drive):** https://drive.google.com/drive/folders/1f9duhgVlw0f6uexOz3nxi4n83_o8gerG?usp=sharing

## Estructura del repositorio
```text
├── api/
│   └── openapi.yaml        # Contrato REST único publicado por el API Gateway (OpenAPI 3.0.3)
├── proto/                  # Contratos de interfaz Protocol Buffers (.proto)
├── gateway/                # Kong Gateway OSS 3.7 en modo declarativo (rutas, JWT y límites)
├── src/
│   ├── generated/          # Stubs gRPC generados desde proto/bolsa_uteq.proto
│   └── servicio_*/         # Un directorio y un Dockerfile por microservicio
├── docs/
│   ├── adr/                # Registros de decisiones de arquitectura (ADR)
│   ├── diagramas/          # Diagramas editables (.drawio)
│   ├── eventos/            # Esquemas JSON de los eventos publicados en RabbitMQ
│   ├── figuras/            # Exportaciones gráficas para el informe
│   ├── main.tex            # Documento LaTeX principal
│   ├── referencias.bib     # Bibliografía en formato IEEE
│   └── main.pdf            # Informe técnico compilado
├── scripts/                # Utilidades (stubs gRPC, auditoría de contratos y prueba del Gateway)
├── tests/                  # Pruebas unitarias, de contrato e integración
├── evidencias/             # Actas/encuestas, fotografías de diseño y capturas
│   └── levantamiento/      # Transcripciones, enlaces a grabaciones y trazabilidad (Evidencia 1)
├── GA-TL-03/               # Entregas individuales del taller GA-TL-03
├── docker-compose.yml      # Orquestación de la prueba de concepto (E2)
├── .env.example            # Plantilla de variables de entorno (se copia como .env)
├── requirements.txt        # Dependencias de Python
├── BITACORA.md             # Registro cronológico de sesiones del equipo
└── README.md               # Guía general, de ejecución y de compilación
```

## Ejecución del esqueleto gRPC (E1)
El esqueleto está formado por dos procesos que se comunican mediante gRPC según el contrato `proto/bolsa_uteq.proto` (ver `docs/adr/ADR-002-mecanismo-comunicacion.md`):

| Proceso | Archivo | Rol gRPC |
| :--- | :--- | :--- |
| `servicio-perfiles` | `src/servicio_perfiles/servidor_perfiles.py` | Servidor de `PerfilService` en el puerto `50051` |
| `servicio-postulaciones` | `src/servicio_postulaciones/cliente_postulaciones.py` | Cliente que invoca `VerificarElegibilidad` y registra postulaciones |

> **Datos de prueba:** el padrón en memoria usa solo identificadores ficticios (`GRAD-TEST-001`, `GRAD-TEST-002`, `GRAD-TEST-003`). El servidor rechaza con `INVALID_ARGUMENT` cualquier ID vacío o que no siga el formato `GRAD-XXXX-NNN`; nunca se usan números de cédula reales.

### 1. Clonar el repositorio
```bash
git clone https://github.com/JeremyJaramillo72/TA-PFC-E1-PFC-Entrega-1-Propuesta-y-An-lisis-del-Sistema-Distribuido.git
cd TA-PFC-E1-PFC-Entrega-1-Propuesta-y-An-lisis-del-Sistema-Distribuido
```

### 2. Instalar dependencias
Requiere Python 3.10 o superior.
```bash
pip install -r requirements.txt
```

### 3. Compilar `proto/bolsa_uteq.proto` hacia `src/generated/`
Los stubs ya están versionados en `src/generated/`; este paso es obligatorio solo si se modifica el `.proto`.
```bash
python scripts/generar_stubs.py
```
Comando equivalente sin el script:
```bash
python -m grpc_tools.protoc -I proto --python_out=src/generated --grpc_python_out=src/generated proto/bolsa_uteq.proto
```

### 4. Terminal 1: iniciar `servicio-perfiles`
```bash
python src/servicio_perfiles/servidor_perfiles.py
```
Salida esperada: `[servicio-perfiles] Escuchando gRPC en puerto 50051 | Equipo=... | PID=...`. Dejar esta terminal abierta.

### 5. Terminal 2: ejecutar `servicio-postulaciones`
```bash
python src/servicio_postulaciones/cliente_postulaciones.py
```
El cliente ejecuta estos casos y muestra un resumen al final:

| Caso | ID enviado | Resultado esperado |
| :--- | :--- | :--- |
| (a) Postulación válida | `GRAD-TEST-002` → `OF-2026-001` | `ACEPTADA` |
| (b) Reintento duplicado (RNF-05) | `GRAD-TEST-002` → `OF-2026-001` | `DUPLICADA` (no se registra dos veces) |
| (c) ID mal formado | `ID-INVALIDO` | `RECHAZADA` por `INVALID_ARGUMENT` |
| (c) ID vacío | `""` | `RECHAZADA` por `INVALID_ARGUMENT` |
| (d) ID válido no registrado | `GRAD-TEST-999` | `RECHAZADA` (`NO ELEGIBLE`) |

Cada llamada usa un *deadline* de 2 s. Los errores `UNAVAILABLE` (servidor apagado), `DEADLINE_EXCEEDED` (servidor lento) e `INVALID_ARGUMENT` se informan por consola sin detener el script.

Para apuntar a `servicio-perfiles` en otro equipo de la red, definir `PERFILES_ADDR` antes de ejecutar el cliente:
- Bash: `export PERFILES_ADDR=<ip>:50051`
- PowerShell: `$env:PERFILES_ADDR="<ip>:50051"`

### 6. Pruebas de contrato e integración
```bash
python -m unittest discover -s tests -v
```

## Ejecución de la prueba de concepto con Docker Compose (E2)
La prueba de concepto levanta los contenedores de la plataforma en una sola red de Docker. Todo el tráfico
externo entra por **Kong API Gateway** en `http://localhost:8000`, que valida el JWT `RS256` antes de
reenviar la petición al microservicio (ver `docs/adr/ADR-005-estrategia-contenerizacion.md` y
`docs/adr/ADR-006-api-gateway-y-seguridad-jwt.md`).

### Requisitos
| Herramienta | Versión probada | Uso |
| :--- | :--- | :--- |
| Docker Desktop (Windows/macOS) o Docker Engine (Linux) | 29.x con Compose v2 | Construir y ejecutar los contenedores |
| Git | 2.40 o superior | Clonar el repositorio |
| PowerShell 5.1+ o una terminal con `curl` | — | Probar los endpoints a través del Gateway |

- **Recursos mínimos asignados a Docker:** 2 CPU y 3 GB de RAM.
- **Puertos libres en el equipo:** `8000` (Kong), `5672` y `15672` (RabbitMQ). Las bases de datos y los
  microservicios no publican puertos: solo son accesibles dentro de las redes internas de Docker.

### 1. Configurar las variables de entorno
`docker compose` lee las credenciales desde un archivo `.env` en la raíz. Ese archivo está en `.gitignore`
y **nunca se versiona**; se crea copiando la plantilla:

- PowerShell: `Copy-Item .env.example .env`
- Bash: `cp .env.example .env`

Con `APP_ENV=development` los valores `CHANGE_ME_*` de la plantilla sirven para una ejecución local. En
cualquier otro entorno el servicio se niega a arrancar si conserva alguno, por lo que deben reemplazarse por
claves propias. Variables principales:

| Variable | Propósito |
| :--- | :--- |
| `APP_ENV` | `development` habilita las cuentas de demostración y acepta los valores de ejemplo |
| `KONG_HTTP_PORT` | Puerto público del API Gateway (por defecto `8000`) |
| `JWT_ISSUER`, `JWT_AUDIENCE` | Emisor y audiencia que Kong y los servicios exigen en cada token |
| `*_DB_NAME`, `*_DB_USER`, `*_DB_PASSWORD` | Credenciales de la base exclusiva de cada microservicio (ADR-003) |
| `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS` | Credenciales del bróker de eventos `bolsa.eventos` |
| `DEMO_GRAD_EMAIL`, `DEMO_GRAD_INITIAL_SECRET` | Cuenta ficticia de graduado que se crea solo en desarrollo |

> El par de claves RSA para firmar los JWT lo genera `servicio-identidad` al arrancar, dentro de un volumen
> de Docker. Kong y los demás servicios solo montan la clave **pública** en modo lectura.

### 2. Construir y levantar los contenedores
Desde la raíz del repositorio:
```bash
docker compose up -d --build
```
La primera vez descarga las imágenes base y construye los servicios (varios minutos según la conexión).
Se levantan 14 contenedores:

| Capa | Contenedores |
| :--- | :--- |
| Borde | `bolsa-kong-gateway`, `bolsa-redis-gateway` |
| Mensajería | `bolsa-rabbitmq` |
| Microservicios | `bolsa-servicio-identidad`, `bolsa-servicio-perfiles`, `bolsa-servicio-ofertas`, `bolsa-servicio-postulaciones` |
| Datos (PostgreSQL 16) | `bolsa-bd-identidad`, `bolsa-bd-perfiles`, `bolsa-bd-ofertas`, `bolsa-bd-postulaciones`, `bolsa-bd-ingesta`, `bolsa-bd-notificaciones`, `bolsa-bd-reportes` |

Los servicios que aún están en desarrollo (`ingesta`, `notificaciones` y `reportes`) pertenecen al
perfil `completo` y se agregan con `docker compose --profile completo up -d --build`.

### 3. Verificar que todo esté saludable
```bash
docker compose ps
```
Todos los contenedores deben mostrar `Up ... (healthy)`. Kong espera a que `servicio-identidad` publique la
clave pública, así que es el último en quedar listo. Para revisar un servicio en particular:
```bash
docker compose logs -f servicio-ofertas
```

### 4. Probar los endpoints a través del API Gateway
El script [`scripts/probar_gateway.ps1`](scripts/probar_gateway.ps1) muestra `whoami`, `hostname` y la fecha
del equipo antes de cada llamada, para que la salida sirva como evidencia. Lee la cuenta de demostración
desde `.env` y no imprime la contraseña ni el token completo.

**a) Llamada con token JWT válido.** Inicia sesión en `POST /api/v1/auth/login` y usa el `accessToken`
recibido para consultar `GET /api/v1/ofertas`:
```powershell
powershell -ExecutionPolicy Bypass -File scripts\probar_gateway.ps1 -Caso ConToken
```
Resultado esperado: `HTTP 200` con la página de ofertas (`contenido` y `pagina`) y la cabecera
`X-Correlation-ID`.

**b) Llamada sin token.** Consulta el mismo recurso sin la cabecera `Authorization`:
```powershell
powershell -ExecutionPolicy Bypass -File scripts\probar_gateway.ps1 -Caso SinToken
```
Resultado esperado: `HTTP 401` con el cuerpo `ErrorResponse` (`codigo: NO_AUTENTICADO`). La petición la
rechaza Kong y no llega al microservicio.

Las mismas pruebas con `curl` (Bash o Git Bash):
```bash
# Sin token: 401 Unauthorized
curl -i http://localhost:8000/api/v1/ofertas

# Con token: 200 OK
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"correo":"graduado.demo@uteq.edu.ec","contrasena":"<DEMO_GRAD_INITIAL_SECRET de su .env>"}' \
  | python -c "import json,sys; print(json.load(sys.stdin)['accessToken'])")
curl -i http://localhost:8000/api/v1/ofertas -H "Authorization: Bearer $TOKEN"
```

**c) Registro, perfil y postulación.** Todas las rutas pasan por Kong (`http://localhost:8000`) con el
`accessToken` de la cuenta correspondiente; el detalle de cada cuerpo y respuesta está en
[`api/openapi.yaml`](api/openapi.yaml).

| Paso | Endpoint | Rol | Resultado esperado |
| :--- | :--- | :--- | :--- |
| 1 | `POST /api/v1/auth/registro` | Público | `201` con la cuenta creada; `409` si el correo ya existe |
| 2 | `PUT /api/v1/perfiles/me` | `GRADUADO` | `200`; el nombre y la carrera salen del padrón ficticio de graduados |
| 3 | `PUT /api/v1/perfiles/me/cv` (`application/pdf`, máx. 5 MB) | `GRADUADO` | `204`; `413` si supera el tamaño |
| 4 | `POST /api/v1/postulaciones` con `Idempotency-Key` | `GRADUADO` | `201`; repetir la misma clave devuelve `200` con la misma postulación |
| 5 | `GET /api/v1/perfiles/{graduadoId}` | `EMPRESA` | `200` solo si el graduado postuló a una de sus ofertas; `403` en otro caso |
| 6 | `PUT /api/v1/postulaciones/{id}/estado` | `EMPRESA` | `200`; una transición no permitida responde `409` |
| 7 | `DELETE /api/v1/ofertas/{id}` | `EMPRESA` | `204`; la saga de `oferta.cerrada` pasa a `CERRADA` las postulaciones abiertas |

En el paso 4, `servicio-postulaciones` consulta por gRPC a `servicio-perfiles` (`VerificarElegibilidad`) y a
`servicio-ofertas` (`VerificarVacante`) con plazo de 2 s, reintentos y *circuit breaker*; si alguno no
responde, la API devuelve `503` con `Retry-After`. El evento `postulacion.registrada` es el que habilita a la
empresa para ver el perfil y el CV del postulante (paso 5).

### Evidencias de autenticación en el API Gateway
Capturas tomadas con el entorno levantado con `docker compose up -d --build`; en cada una se ven el usuario
(`whoami`), el equipo (`hostname`) y la fecha y hora del sistema.

| Caso | Resultado | Captura |
| :--- | :--- | :--- |
| Llamada con token JWT válido | `200 OK` | [`evidencias/captura_gateway_con_token.png`](evidencias/captura_gateway_con_token.png) |
| Llamada sin token JWT | `401 Unauthorized` | [`evidencias/captura_gateway_sin_token.png`](evidencias/captura_gateway_sin_token.png) |

### 5. Detener el entorno
```bash
docker compose down        # detiene y elimina los contenedores; conserva los datos
docker compose down -v     # además borra los volúmenes (bases de datos y claves RSA)
```

### Solución de problemas
| Síntoma | Causa probable y solución |
| :--- | :--- |
| `Defina ... en .env` al ejecutar `docker compose` | No existe `.env`: copiar `.env.example` como `.env` |
| `bind: address already in use` en el puerto `8000` | Otro programa usa el puerto: cambiar `KONG_HTTP_PORT` en `.env` |
| `dependency failed to start: container bolsa-rabbitmq is unhealthy` | RabbitMQ tardó más que su chequeo de salud (equipos con poca RAM): esperar a que quede `healthy` y repetir `docker compose up -d` |
| Kong queda en `starting` o se reinicia | `servicio-identidad` aún no generó la clave pública: revisar `docker compose logs servicio-identidad` |
| `401` aun enviando un token | El token venció (15 min) o se generó antes de recrear el volumen de claves: volver a iniciar sesión |
| `502` de Kong justo después de reconstruir un servicio | Kong conserva la dirección del contenedor anterior: ejecutar `docker compose restart kong-gateway` |
| `429 LIMITE_EXCEDIDO` en el login | Se superaron 10 intentos por minuto: esperar el tiempo indicado en `Retry-After` |

## Compilación del informe técnico (LaTeX)
- **Compilador y procesador bibliográfico:** `pdflatex` (TeX Live 2023+ o MiKTeX) y `biber` (para `biblatex` con estilo `ieee`).
- **Archivo principal:** `docs/main.tex` (usa `docs/referencias.bib`, las figuras en `docs/figuras/` y las capturas en `evidencias/`).
- **Dependencias de paquetes LaTeX:** `inputenc`, `fontenc`, `babel` (`spanish`, `es-tabla`), `geometry`, `amsmath`, `graphicx`, `booktabs`, `tabularx`, `xurl`, `hyperref`, `biblatex` y `biber`.

Orden exacto de comandos desde la raíz del repositorio:
```bash
cd docs
pdflatex main.tex
biber main
pdflatex main.tex
pdflatex main.tex
```
Al finalizar se genera `docs/main.pdf` con tabla de contenido, referencias cruzadas y bibliografía IEEE resueltas.

---

## Práctica Experimental de la Unidad 2 (`GA-SUM-03 / PE-U2` — `GA-PE-U2`)

### Objetivo y estado real de avance

La práctica experimental `GA-SUM-03 / PE-U2` (código oficial `GA-PE-U2`, *Contenerización y despliegue de microservicios*) evalúa de forma reproducible sobre el microservicio principal `servicio-ofertas` cuatro objetivos experimentales: **(OE-PE1 / B1)** empaquetado *multi-stage*, reutilización de caché de capas y arranque saludable; **(OE-PE2 / B2)** degradación controlada (`HTTP 503` con `ErrorResponse`) ante caída de base de datos y recuperación ante fallo de proceso; **(OE-PE3 / B3)** escalado horizontal de `1` a `3` réplicas detrás de **Kong API Gateway** bajo carga concurrente (`600` solicitudes, `20` clientes); y **(OE-PE4)** reproducibilidad mediante auditoría de entorno, análisis determinista y verificación criptográfica `SHA-256`. El informe técnico definitivo incluye además el análisis de **transparencias de distribución aplicadas al PFC** (acceso/ubicación, replicación, reubicación/portabilidad, fallos parcial y relación entre escalabilidad y disponibilidad).

> **Estado definitivo — Versión `1.0` (`12/12/2026`, sincronizado con `origin/main` al corte `d2a9299`):**
> - **Publicado y verificado en `origin/main` (`35` commits técnicos, excluyendo *merges* `000440c` y `9f36dc6`):** despliegue base reproducible de los **15 contenedores `healthy`** (`ev01`/`ev02a` de Jeremy y clon limpio `ev07`/`ev07a`/`ev07b` de Luis sobre `eb689f3`); ejecución y CSV reales de los tres experimentos —**B1** (`data/b1_multistage.csv`, `ev02b`), **B2** (`data/b2_fallos.csv`, `ev03`/`ev04`, con inyección `SIGTERM` al PID 1 en `4856733`) y **B3** (`data/b3_escalado.csv`, `ev05`, con corrección DNS en `8a69dc6`)—; verificación en vivo de la colección **Postman `PE-U2`** (`34/34` aserciones aprobadas: ejecución original el `11/12/2026` en `ff831ae` y captura actualizada `ev06` con identificación `hp\heiner`/`HP` y fecha `12/12/2026` en `d2a9299`); validación integral de los tres CSV, **3 tablas LaTeX** (`docs/tablas/tabla_b1.tex`–`tabla_b3.tex`), **12 archivos gráficos** (`analysis/` y `docs/figuras/`), manifiesto verificado [`data/SHA256SUMS`](data/SHA256SUMS) (`9efa55a`, `ev08a`–`ev08c`) y preservación `CRLF` multiplataforma en [`.gitattributes`](.gitattributes) (`c2793c6`); discusión crítica y amenazas a la validez [`docs/seccion_discusion_pe_u2.tex`](docs/seccion_discusion_pe_u2.tex) (`0d1f42c`, alineada con `HEALTHCHECK interval=10s, retries=6` en `d2a9299`, Sesión 31 `c4b11aa` de Heiner Zambrano); evidencia personal reproducible en Windows CMD [`ev08_luis_analysis_sha256_latex.png`](docs/figuras/evidencias_pe_u2/ev08_luis_analysis_sha256_latex.png) (`701a8df`); suite estática [`tests/test_coherencia_pe_u2.py`](tests/test_coherencia_pe_u2.py) (`322318a`), diagrama de arquitectura, enlace público del **video grupal** (`5b791ca`, https://youtu.be/5oW-XKHsL7s, `5 min 59 s`), informe Versión `1.0` con transparencias de distribución y hoja de entrega SGA independiente [`docs/hoja_sga_pe_u2.tex`](docs/hoja_sga_pe_u2.tex) / [`docs/hoja_sga_pe_u2.pdf`](docs/hoja_sga_pe_u2.pdf) (1 página exacta, publicados en `e7e8bd2`).
> - **Consolidación documental final (`d2a9299`):** recompilación de [`docs/informe_pe_u2.pdf`](docs/informe_pe_u2.pdf) incorporando la captura `EV06` actualizada y el texto alineado `retries=6` de `d2a9299`, retirando la nota editorial previa sobre `retries=3` y actualizando la tabla de aportes a `35` commits técnicos.

### Video de presentación (`GA-SUM-03 / PE-U2` — `GA-PE-U2`) y documentos de entrega

- **Informe técnico experimental (Versión `1.0`):** [`docs/informe_pe_u2.pdf`](docs/informe_pe_u2.pdf) (fuente: [`docs/informe_pe_u2.tex`](docs/informe_pe_u2.tex), discusión modular: [`docs/seccion_discusion_pe_u2.tex`](docs/seccion_discusion_pe_u2.tex), bibliografía IEEE 2022–2026: [`docs/referencias_pe_u2.bib`](docs/referencias_pe_u2.bib)).
- **Hoja de entrega SGA (`GA-PE-U2`, 1 página exacta, Versión `1.0`):** [`docs/hoja_sga_pe_u2.pdf`](docs/hoja_sga_pe_u2.pdf) (fuente: [`docs/hoja_sga_pe_u2.tex`](docs/hoja_sga_pe_u2.tex); independiente de [`docs/hoja_sga.pdf`](docs/hoja_sga.pdf) de la Entrega 2 `TA-PFC-E2`).
- **Video de presentación grupal (`5 min 59 s`, equipo EJPZ):** https://youtu.be/5oW-XKHsL7s *(publicado el 12 de diciembre de 2026 en modalidad no listada, accesible sin permisos especiales)*.

### Arquitectura distribuida y diagrama de despliegue

El despliegue de `PE-U2` materializa el subconjunto operativo de la arquitectura de siete microservicios (`ADR-003` a `ADR-006`): el tráfico externo entra únicamente por **Kong API Gateway** (`:8000`, modo *DB-less*, validación local de JWT `RS256`, `X-Correlation-ID`, complemento Lua `bolsa-error-formatter`, *rate limiting* respaldado en `redis-gateway` y balanceador *round-robin* `upstream-ofertas`), mientras los microservicios operan sobre `net_servicios`, se comunican por gRPC/AMQP (`rabbitmq`) y acceden a sus bases de datos PostgreSQL 16 dedicadas a través de siete redes aisladas con `internal: true`. Las claves RSA se segregan en volúmenes independientes (`vol_jwt_private` exclusivo de `servicio-identidad` y `vol_jwt_keys` montado en `:ro` en consumidores) y **Portainer CE** (`:9000`, con *bind mount* `/var/run/docker.sock:ro`) habilita la inspección visual del estado `healthy` y de las réplicas.

> **Precisión de seguridad sobre `/var/run/docker.sock:ro`:** montar el socket del motor Docker con la bandera `:ro` restringe únicamente modificaciones sobre la ruta en el sistema de archivos del contenedor, pero **no garantiza que las operaciones enviadas a la API del *daemon* Docker sean exclusivamente de lectura**; para entornos productivos se recomienda interponer un *proxy* de autorización de solo lectura sobre el socket (manteniendo sin cambios `docker-compose.yml` en esta práctica académica).

- **Diagrama editable (Draw.io):** [`docs/diagramas/arquitectura_pe_u2.drawio`](docs/diagramas/arquitectura_pe_u2.drawio)
- **Diagrama exportado (PNG, `4084 × 2972 px`):** [`docs/figuras/arquitectura_pe_u2.png`](docs/figuras/arquitectura_pe_u2.png)

### Distribución de los 15 contenedores del despliegue base

Al ejecutar `docker compose up -d --build` sin perfiles adicionales se inician **15 contenedores** (y **17 contenedores** al escalar con `--scale servicio-ofertas=3`):

| Capa | Cantidad | Contenedores (`docker compose ps`) | Puertos / Redes principales |
| :--- | :---: | :--- | :--- |
| API Gateway y borde | 2 | `bolsa-kong-gateway`, `bolsa-redis-gateway` | `8000:8000` (Kong), interno `6379` (Redis); `net_edge` y `net_servicios` |
| Observabilidad | 1 | `bolsa-portainer` (`portainer-ce:2.21.5-alpine`) | `9000:9000`, `/var/run/docker.sock:ro` *(solo limita el sistema de archivos, no la API del daemon)*; `net_edge` |
| Mensajería | 1 | `bolsa-rabbitmq` (`rabbitmq:3.13-management-alpine`) | `5672:5672`, `15672:15672`; `net_servicios` |
| Microservicios implementados | 4 | `bolsa-servicio-identidad`, `bolsa-servicio-perfiles`, `bolsa-uteq-servicio-ofertas-1` *(sin `container_name` fijo para escalado 1↔3)*, `bolsa-servicio-postulaciones` | Internos `8001`–`8004`, gRPC `50051`/`50052`; `net_servicios` + red de BD propia |
| Bases de datos (`postgres:16-alpine`) | 7 | `bolsa-bd-identidad`, `bolsa-bd-perfiles`, `bolsa-bd-ofertas`, `bolsa-bd-postulaciones`, `bolsa-bd-ingesta`, `bolsa-bd-notificaciones`, `bolsa-bd-reportes` | Interno `5432` (sin publicación al host); 7 redes `net_db_*` con `internal: true` |

Los tres servicios pendientes para Entrega 3 (`servicio-ingesta`, `servicio-notificaciones` y `servicio-reportes`, marcados como `PLACEHOLDER_E3`) están asociados a `profiles: ["completo"]` y permanecen inactivos en el despliegue base.

### Requisitos de software y dependencias

| Componente | Requisito verificado | Propósito en PE-U2 |
| :--- | :--- | :--- |
| Docker Desktop / Docker Engine | `29.x` con Docker Compose `v2`/`v5` (verificado en `29.9.3` / `v5.7.0`) | Construcción *multi-stage*, orquestación de los 15 contenedores, escalado y `HEALTHCHECK` |
| Git | `2.40+` | Clonación limpia y trazabilidad por commit |
| Python | `3.12+` (biblioteca estándar `csv`, `statistics`, `hashlib`, `pathlib`, `urllib`) | Ejecución de `b1_multistage.py`, `b2_fallos.py` y `auditar_entorno_hashes.py` |
| Dependencias Python de pruebas | `pip install -r requirements.txt` (incluye `httpx>=0.27`, `jsonschema`, `PyYAML`) | Motor concurrente de `experimentos/b3_escalado.py` y suite `tests/` |
| Dependencia Python de gráficos | `pip install matplotlib` (probado en `3.11.2`) | Generación de figuras PNG (`300 dpi`) y PDF vectorial en `analysis/generar_resultados.py` |
| Herramienta opcional de carga | `hey` (opcional, solo si se emplea `--motor hey`) | Motor alternativo en `experimentos/b3_escalado.py` |
| Compilación documental | `pdflatex` (TeX Live / MiKTeX) y `biber` | Compilación del informe `docs/informe_pe_u2.tex` con bibliografía IEEE |

- **Puertos locales requeridos:** `8000` (Kong), `5672` y `15672` (RabbitMQ) y `9000` (Portainer, configurable mediante `PORTAINER_PORT` en `.env`).

### Despliegue reproducible desde un clon limpio

El siguiente procedimiento fue verificado en vivo en Windows CMD el `11/12/2026` sobre un clon limpio independiente (evidencias `ev07a`, `ev07b` y `ev07`):

1. **Clonar el repositorio e ingresar al directorio de trabajo:**
   ```bat
   git clone https://github.com/JeremyJaramillo72/TA-PFC-E1-PFC-Entrega-1-Propuesta-y-An-lisis-del-Sistema-Distribuido.git bolsa-uteq-clon
   cd bolsa-uteq-clon
   git status
   ```
2. **Crear `.env` a partir de la plantilla `.env.example`** (nunca versionar `.env` ni publicar credenciales reales):
   - Windows CMD: `copy .env.example .env`
   - PowerShell: `Copy-Item .env.example .env`
   - Bash / Linux / macOS: `cp .env.example .env`
3. **Validar la configuración de Docker Compose antes de levantar contenedores:**
   ```bat
   docker compose config --quiet
   ```
4. **Construir las imágenes y levantar los 15 contenedores del despliegue base:**
   ```bat
   docker compose up -d --build
   ```
5. **Comprobar que los 15 contenedores alcancen estado `healthy`:**
   ```bat
   docker compose ps
   ```
   Todos los contenedores deben reportar `Up ... (healthy)`. Opcionalmente, inspeccionar la interfaz de monitoreo en `http://localhost:9000` (Portainer CE).
6. **Detener los contenedores conservando estado o datos persistentes:**
   ```bat
   docker compose stop        :: detiene los contenedores conservándolos y manteniendo todos los volúmenes
   docker compose down        :: detiene y remueve contenedores/redes temporales conservando los 11 volúmenes nombrados
   ```
   *(Utilice `docker compose stop` cuando únicamente requiera pausar los contenedores para reiniciarlos rápidamente con `docker compose start`; use `docker compose down` para limpiar contenedores sin perder los datos de PostgreSQL, claves RSA, RabbitMQ ni Portainer; y reserve `docker compose down -v` exclusivamente para restablecer por completo los volúmenes locales).*

### Experimentos B1, B2 y B3 y comandos de los scripts

| Bloque | Script y responsable | Estado real (`12/12/2026`) | Salida, contraste de hipótesis y limitaciones reales |
| :---: | :--- | :--- | :--- |
| **B1** | [`experimentos/b1_multistage.py`](experimentos/b1_multistage.py) (`@JeremyJaramillo72`) | **Ejecutado** (`4f796be`) | [`data/b1_multistage.csv`](data/b1_multistage.csv) (6 filas: 3 `single-stage` + 3 `multi-stage`). **H1 (umbrales alcanzados con salvedades):** reducción de tamaño `80,85 %` (`1516,78` → `290,51 MiB`, umbral `≥ 45 %`) y ahorro con caché `95,96 %` (`multi-stage`, umbral `≥ 70 %`) / `92,08 %` (`single-stage`). *Salvedades:* compara imágenes base distintas (`bookworm` vs `slim-bookworm`), alta dispersión inicial sin caché y convención decimal `MB`/`GB` (`docker images`) vs binaria `MiB` (CSV). |
| **B2** | [`experimentos/b2_fallos.py`](experimentos/b2_fallos.py) (`@kespanav`) | **Ejecutado** (`4856733`, `dac869c`, `a39cc95`) | [`data/b2_fallos.csv`](data/b2_fallos.csv) (10 filas: 5 `caida_bd` + 5 `caida_microservicio`). **H2 (respaldo parcial bajo condiciones ensayadas):** en `caida_bd`, `5/5` `HTTP 503` (`SERVICIO_NO_DISPONIBLE`), 7 campos de `ErrorResponse` en `ev03`, `4 unhealthy` y `1 healthy` (Rep. 2: `60.075,94 ms`), recuperación media `22.448,88 ± 21.870,05 ms`; en `caida_microservicio`, `os.kill(1, signal.SIGTERM)` al PID 1 activó `restart: unless-stopped` (`RestartCount` `0→5`, recuperación `8.038,02 ± 989,52 ms`, `5/5 < 15 s`). *Limitaciones:* no se midió latencia de respuesta `HTTP 503` (`≤ 2,5 s`) ni cabecera `Retry-After`, se usó `SIGTERM` en lugar de `SIGKILL`, y el umbral `< 15 s` corresponde únicamente a `caida_microservicio` (no a `caida_bd`). |
| **B3** | [`experimentos/b3_escalado.py`](experimentos/b3_escalado.py) (`@Heiner-ZZZ`) | **Ejecutado** (`8a69dc6`, `ff831ae`) | [`data/b3_escalado.csv`](data/b3_escalado.csv) (6 filas: 3 con `1` réplica + 3 con `3` réplicas, `600` solicitudes, `20` clientes, `0,00 %` de errores y `3.600/3.600` respuestas `HTTP 200` en `ev05`). **H3 (no se cumple globalmente):** latencia media `-1,44 %`, media de `p95` por repetición **`+30,98 %`** (`199,18` → `260,89 ms`), rendimiento **`-7,18 %` RPS** (`114,91` → `106,66`), cumpliendo únicamente `0 %` errores `HTTP 5xx` y reparto equilibrado `X-Replica-Host` (con corrección DNS `8a69dc6`, `RATE_LIMIT_AUTH_PER_MIN=20000` restaurado a `100` y calentamiento `30 req`). *Limitaciones:* `p95` es el promedio por repetición (no percentil global), causas no perfiladas y `ev05` recortada sin barra de tareas de Windows. |

Comandos verificados con `--help` desde la raíz del repositorio:

```bat
:: Verificación de rutas y esquemas sin modificar contenedores ni CSV
python experimentos/b1_multistage.py --verificar
python experimentos/b2_fallos.py --verificar
python experimentos/b3_escalado.py --verificar

:: Ejecución de corridas experimentales (requiere stack saludable)
python experimentos/b1_multistage.py --repeticiones 3
python experimentos/b2_fallos.py --repeticiones 5
python experimentos/b3_escalado.py --repeticiones 3 --solicitudes 600 --concurrencia 20 --niveles 1 3 --restaurar-una-replica
```

### Validación de CSV, tablas, gráficos, pruebas de coherencia y verificación `SHA-256`

El flujo reproducible de auditoría, validación de datos, generación de resultados y verificación criptográfica (ejecutado el `11/12/2026` y publicado en `9efa55a`) comprende:

```bat
:: 1. Auditar características reales del equipo local (sin leer .env ni secretos)
python experimentos/auditar_entorno_hashes.py --entorno

:: 2. Validar los 3 CSV oficiales sin sobrescribir salidas
python analysis/generar_resultados.py --solo-validar

:: 3. Reproducir las 3 tablas LaTeX (docs/tablas/) y los 12 gráficos PNG/PDF (analysis/ y docs/figuras/)
python analysis/generar_resultados.py

:: 4. Verificar integridad criptográfica SHA-256 contra el manifiesto publicado data/SHA256SUMS
python experimentos/auditar_entorno_hashes.py --verificar-sha256

:: 5. Suite de pruebas estáticas de coherencia PE-U2 (requiere PyYAML >= 6.0.2 de requirements.txt)
python -m unittest tests/test_coherencia_pe_u2.py -v
```

- **Resultados generados y publicados (`9efa55a`):**
  - Tablas LaTeX (`booktabs`): [`docs/tablas/tabla_b1.tex`](docs/tablas/tabla_b1.tex), [`docs/tablas/tabla_b2.tex`](docs/tablas/tabla_b2.tex) y [`docs/tablas/tabla_b3.tex`](docs/tablas/tabla_b3.tex).
  - Gráficos (`PNG 300 dpi` y `PDF` vectorial en `analysis/` con copias exactas en `docs/figuras/`): [`fig_b1_multistage.pdf`](docs/figuras/fig_b1_multistage.pdf) / [`.png`](docs/figuras/fig_b1_multistage.png), [`fig_b2_recuperacion.pdf`](docs/figuras/fig_b2_recuperacion.pdf) / [`.png`](docs/figuras/fig_b2_recuperacion.png) y [`fig_b3_escalado.pdf`](docs/figuras/fig_b3_escalado.pdf) / [`.png`](docs/figuras/fig_b3_escalado.png).
  - Manifiesto de integridad verificado (`OK` 3/3 CSV): [`data/SHA256SUMS`](data/SHA256SUMS) (generado mediante `--generar-sha256`; no regenerar ni usar `--forzar` salvo autorización expresa).
- [`tests/test_coherencia_pe_u2.py`](tests/test_coherencia_pe_u2.py) (publicado en `322318a` por `@JeremyJaramillo72`) verifica estáticamente `Dockerfile`, `Dockerfile.single`, `.dockerignore`, `docker-compose.yml`, `gateway/kong.yml`, `gateway/Dockerfile`, sincronización de `openapi.yaml`, colección Postman, sintaxis de scripts y estructura de CSV publicados. Depende de `PyYAML>=6.0.2` (incluido en `requirements.txt`, además de la biblioteca estándar de Python); su código fue inspeccionado estáticamente en esta documentación y su ejecución local requiere instalar `requirements.txt` previamente.

### Contrato OpenAPI y colección Postman (`PE-U2`)

- **Contrato sincronizado (OpenAPI 3.0.3):** [`docs/api/openapi.yaml`](docs/api/openapi.yaml) (idéntico en `SHA-256` a [`api/openapi.yaml`](api/openapi.yaml)).
- **Colección automatizada (9 peticiones):** [`docs/api/bolsa_uteq_pe_u2.postman_collection.json`](docs/api/bolsa_uteq_pe_u2.postman_collection.json) (rechazo `401` sin token JWT verificando `ErrorResponse`, inicio de sesión `EMPRESA`, ciclo CRUD completo sobre `/api/v1/ofertas` y casos negativos `400`/`409`, verificando `X-Correlation-ID` y `X-Replica-Host`).
- **Entorno Postman:** [`docs/api/bolsa_uteq_pe_u2.postman_environment.json`](docs/api/bolsa_uteq_pe_u2.postman_environment.json) (apunta a `http://localhost:8000` con credenciales de plantilla de desarrollo).
- *Estado:* **validado en vivo** por Heiner Zambrano mediante *Collection Runner* contra `http://localhost:8000` (ejecución original el `11/12/2026` en `ff831ae` y captura actualizada el `12/12/2026` en `d2a9299`), obteniendo **`34/34` aserciones aprobadas (`Failed: 0`, `Skipped: 0`, `Errors: 0`, duración `2 s 107 ms`, promedio `57 ms`)** con identificación CMD (`hp\heiner`, `HP`, `12/12/2026 22:36`) y barra de tareas (`22:37`), evidenciado en [`ev06_heiner_postman_tests_ok.png`](docs/figuras/evidencias_pe_u2/ev06_heiner_postman_tests_ok.png).

### Compilación del informe técnico y hoja SGA `GA-SUM-03 / PE-U2` (LaTeX)

El informe experimental utiliza una bibliografía independiente ([`docs/referencias_pe_u2.bib`](docs/referencias_pe_u2.bib), nueve referencias verificadas del periodo `2022–2026` en estilo IEEE mediante `biblatex`/`biber`) sin alterar la documentación ni las referencias de `E1`/`E2`. Desde la raíz del repositorio:

```bat
cd docs
pdflatex -interaction=nonstopmode -halt-on-error informe_pe_u2.tex
biber informe_pe_u2
pdflatex -interaction=nonstopmode -halt-on-error informe_pe_u2.tex
pdflatex -interaction=nonstopmode -halt-on-error informe_pe_u2.tex

pdflatex -interaction=nonstopmode -halt-on-error hoja_sga_pe_u2.tex
pdflatex -interaction=nonstopmode -halt-on-error hoja_sga_pe_u2.tex
```

Las salidas compiladas se ubican en [`docs/informe_pe_u2.pdf`](docs/informe_pe_u2.pdf) y [`docs/hoja_sga_pe_u2.pdf`](docs/hoja_sga_pe_u2.pdf).

### Estructura de directorios de `PE-U2`

```text
├── .gitattributes                                  # Preserva CRLF en data/*.csv para SHA256SUMS multiplataforma (c2793c6)
├── analysis/
│   ├── generar_resultados.py                       # Validación CSV, tablas booktabs y gráficos PNG/PDF
│   └── fig_b{1,2,3}_*.{pdf,png}                    # 6 gráficos generados (publicados en 9efa55a)
├── data/
│   ├── b1_multistage.csv                           # Datos crudos reales de B1 (publicado — 4f796be)
│   ├── b2_fallos.csv                               # Datos crudos reales de B2 (publicado — dac869c)
│   ├── b3_escalado.csv                             # Datos crudos reales de B3 (publicado — ff831ae)
│   └── SHA256SUMS                                  # Manifiesto SHA-256 verificado OK 3/3 (9efa55a)
├── docs/
│   ├── api/
│   │   ├── openapi.yaml                            # Contrato OpenAPI 3.0.3 sincronizado
│   │   ├── bolsa_uteq_pe_u2.postman_collection.json
│   │   └── bolsa_uteq_pe_u2.postman_environment.json
│   ├── diagramas/
│   │   └── arquitectura_pe_u2.drawio               # Diagrama editable de despliegue PE-U2
│   ├── figuras/
│   │   ├── arquitectura_pe_u2.png                  # Exportación 4084 × 2972 px en modo claro
│   │   ├── fig_b{1,2,3}_*.{pdf,png}                # 6 copias exactas de gráficos para LaTeX (9efa55a)
│   │   └── evidencias_pe_u2/                       # 14 capturas reales (ev01–ev08c)
│   ├── tablas/
│   │   ├── tabla_b1.tex                            # Tabla LaTeX automática B1 (9efa55a)
│   │   ├── tabla_b2.tex                            # Tabla LaTeX automática B2 (9efa55a)
│   │   └── tabla_b3.tex                            # Tabla LaTeX automática B3 (9efa55a)
│   ├── informe_pe_u2.tex                           # Informe técnico LaTeX de PE-U2 (v1.0)
│   ├── informe_pe_u2.pdf                           # Informe técnico compilado (v1.0)
│   ├── hoja_sga_pe_u2.tex                          # Hoja de entrega SGA de PE-U2 (1 página, v1.0, publicada en e7e8bd2)
│   ├── hoja_sga_pe_u2.pdf                          # Hoja de entrega SGA compilada (1 página, v1.0, publicada en e7e8bd2)
│   ├── seccion_discusion_pe_u2.tex                 # Discusión y amenazas a la validez (0d1f42c, retries=6 en d2a9299, Heiner)
│   └── referencias_pe_u2.bib                       # Bibliografía independiente (2022–2026, IEEE)
├── experimentos/
│   ├── auditar_entorno_hashes.py                   # Auditoría --entorno e integridad SHA-256
│   ├── b1_multistage.py                            # Automatización del experimento B1
│   ├── b2_fallos.py                                # Automatización del experimento B2 (SIGTERM en 4856733)
│   └── b3_escalado.py                              # Automatización del experimento B3 (fix DNS en 8a69dc6)
└── tests/
    └── test_coherencia_pe_u2.py                    # Pruebas estáticas de coherencia PE-U2 (322318a, requiere PyYAML)
```

### Evidencias reales publicadas (`docs/figuras/evidencias_pe_u2/`)

| ID | Responsable | Contenido verificado | Enlace relativo |
| :---: | :--- | :--- | :--- |
| `EV01` | Luis Jeremy Jaramillo | `docker compose ps` con los 15 contenedores en estado `healthy` (`10/12/2026`, estación B1) | [`ev01_jeremy_compose_healthy.png`](docs/figuras/evidencias_pe_u2/ev01_jeremy_compose_healthy.png) |
| `EV02a` | Luis Jeremy Jaramillo | Panel web Portainer CE `2.21.5` (`localhost:9000`) mostrando contenedores `healthy` | [`ev02a_jeremy_portainer.png`](docs/figuras/evidencias_pe_u2/ev02a_jeremy_portainer.png) |
| `EV02b` | Luis Jeremy Jaramillo | Comparativa `docker images bolsa-ofertas`: `b1-unaetapa` (`1.59 GB`) frente a `b1-multietapa` (`305 MB`) | [`ev02b_jeremy_b1_tamanos.png`](docs/figuras/evidencias_pe_u2/ev02b_jeremy_b1_tamanos.png) |
| `EV03` | Kenny Isaías España | Caída de `bd-ofertas`: `HTTP 503` con los 7 campos de `ErrorResponse` (`SERVICIO_NO_DISPONIBLE`) y `servicio-ofertas` en `unhealthy` (`11/12/2026 21:50`, `1920 × 1080 px`) | [`ev03_kenny_b2_caida_bd_503.png`](docs/figuras/evidencias_pe_u2/ev03_kenny_b2_caida_bd_503.png) |
| `EV04` | Kenny Isaías España | Ejecución completa `b2_fallos.py --repeticiones 5`: 5 corridas `caida_bd` + 5 corridas `caida_microservicio` (`SIGTERM` a PID 1, `RestartCount` `0→5`, `healthy < 15 s`, `11/12/2026 21:36–21:46`, `1920 × 1080 px`) | [`ev04_kenny_b2_recuperacion_servicio.png`](docs/figuras/evidencias_pe_u2/ev04_kenny_b2_recuperacion_servicio.png) |
| `EV05` | Heiner Ariel Zambrano | Ejecución real de `b3_escalado.py` (`1` y `3` réplicas, `600` req, `20` clientes, `0,00 %` errores, `codigos={'200': 600}` y reparto `X-Replica-Host`, `11/12/2026 20:25`) | [`ev05_heiner_b3_carga_replicas.png`](docs/figuras/evidencias_pe_u2/ev05_heiner_b3_carga_replicas.png) |
| `EV06` | Heiner Ariel Zambrano | *Collection Runner* de Postman contra `http://localhost:8000` (actualizada en `d2a9299`, `12/12/2026`, corrida `10:31:00 PM`, CMD `hp\heiner`/`HP` `22:36`, reloj `22:37`; actualiza la corrida del `11/12/2026` en `ff831ae`): **`34/34` aserciones aprobadas** (`Failed: 0`, `Errors: 0`, `2 s 107 ms`, promedio `57 ms`) | [`ev06_heiner_postman_tests_ok.png`](docs/figuras/evidencias_pe_u2/ev06_heiner_postman_tests_ok.png) |
| `EV07a` | Luis Alberto Paca | Preparación del clon limpio (`C:\temp_pe_u2_clon\bolsa-uteq-clon`), rama `main` y árbol limpio (`11/12/2026 09:42`) | [`ev07a_luis_clon_preparacion.png`](docs/figuras/evidencias_pe_u2/ev07a_luis_clon_preparacion.png) |
| `EV07b` | Luis Alberto Paca | Salida real de `docker compose up -d --build` (`Pulled`, `Built`, `Created`, `Started`/`Healthy`, `09:46`) | [`ev07b_luis_construccion_despliegue.png`](docs/figuras/evidencias_pe_u2/ev07b_luis_construccion_despliegue.png) |
| `EV07` | Luis Alberto Paca | Verificación final en CMD (`whoami`, `hostname`, `11/12/2026 09:48`, `15/15` contenedores `healthy`) | [`ev07_luis_clon_limpio_cmd.png`](docs/figuras/evidencias_pe_u2/ev07_luis_clon_limpio_cmd.png) |
| `EV08` | Luis Alberto Paca | Evidencia principal en Windows CMD (`desktop-osla9df\junior25`, `DESKTOP-OSLA9DF`, `12/12/2026 18:47`–`18:49`): `generar_resultados.py` (`15` archivos), `--verificar-sha256` (`3/3 OK`) y compilación reproducible de `informe_pe_u2.pdf` (`40 págs.`, `3.357.500 bytes`) | [`ev08_luis_analysis_sha256_latex.png`](docs/figuras/evidencias_pe_u2/ev08_luis_analysis_sha256_latex.png) |
| `EV08a` | Luis Alberto Paca | Complementaria (`11/12/2026 23:50`): validación `--solo-validar` y procesamiento de B1, B2 y B3 | [`ev08a_luis_validacion_resultados.png`](docs/figuras/evidencias_pe_u2/ev08a_luis_validacion_resultados.png) |
| `EV08b` | Luis Alberto Paca | Complementaria (`11/12/2026 23:50`): listado de `15` archivos escritos, `--generar-sha256` y `--verificar-sha256` (`3/3 OK`) | [`ev08b_luis_generacion_sha256.png`](docs/figuras/evidencias_pe_u2/ev08b_luis_generacion_sha256.png) |
| `EV08c` | Luis Alberto Paca | Complementaria (`11/12/2026 23:50`): creación manual del commit `9efa55a` (`20` archivos) | [`ev08c_luis_commit_resultados.png`](docs/figuras/evidencias_pe_u2/ev08c_luis_commit_resultados.png) |

### Aportes individuales verificables en `GA-SUM-03 / PE-U2` (35 commits técnicos publicados hasta `d2a9299`, excluyendo *merges* `000440c` y `9f36dc6`)

| Integrante (GitHub) | Rol en `PE-U2` | Commits técnicos publicados | Principales entregables |
| :--- | :--- | :---: | :--- |
| Luis Jeremy Jaramillo Acosta (`@JeremyJaramillo72`) | Arquitecto — Infraestructura y B1 | `11` (`8d14970`, `d705370`, `f8b59e9`, `b18d9b6`, `44dfde8`, `af930a2`, `4f796be`, `eb689f3`, `322318a`, `5b791ca`, `c2793c6`) | `Dockerfile`/`Dockerfile.single`, Portainer y escalado en `docker-compose.yml`, balanceo Kong, `experimentos/b1_multistage.py`, `data/b1_multistage.csv`, `EV01`–`EV02b`, `tests/test_coherencia_pe_u2.py`, enlace del video (`5b791ca`), `.gitattributes` CRLF (`c2793c6`), auditoría directa estación B1, Sesión 19 |
| Kenny Isaías España Vera (`@kespanav`) | Líder de Desarrollo — `503`, OpenAPI y B2 | `5` (`7945fa4`, `3c1d89b`, `4856733`, `dac869c`, `a39cc95`) | Manejo `PoolError` → `503`, `X-Replica-Host`, sincronización `docs/api/openapi.yaml`, `PORTAINER_PORT`, `experimentos/b2_fallos.py` (`SIGTERM`), `data/b2_fallos.csv`, `EV03`–`EV04` |
| Heiner Ariel Zambrano Ronquillo (`@Heiner-ZZZ`) | Responsable de Calidad — Postman/QA y B3 | `8` (`c2b2137`, `0eb8501`, `7ba1844`, `8a69dc6`, `ff831ae`, `0d1f42c`, `c4b11aa`, `d2a9299`) | Colección/entorno Postman (`34/34` en vivo), `experimentos/b3_escalado.py` (fix DNS), `data/b3_escalado.csv`, `EV05` y `EV06` (actualizada en `d2a9299`), `docs/seccion_discusion_pe_u2.tex` (`HEALTHCHECK retries=6` en `d2a9299`), Sesiones 23–24, 26 y 31 |
| Luis Alberto Paca Pilataza (`@Luis-paca`) | Documentación y Automatización Analítica | `11` (`c2ba9fd`, `7ecc8e3`, `1c8abeb`, `7ce5837`, `1b096ea`, `9efa55a`, `0fd4734`, `66fa77d`, `701a8df`, `761e915`, `e7e8bd2`) | `informe_pe_u2.{tex,pdf}` (v1.0 con transparencias de distribución), `hoja_sga_pe_u2.{tex,pdf}` (1 página, v1.0, publicados en `e7e8bd2`), `referencias_pe_u2.bib` (9 refs 2022–2026), `generar_resultados.py`, `auditar_entorno_hashes.py`, diagrama `arquitectura_pe_u2`, 3 tablas, 12 gráficos, `data/SHA256SUMS`, `EV07`–`EV08c`, `README.md`, Sesiones 20–22, 25, 27–30 y 32–35 |

**Entrega definitiva `GA-SUM-03 / PE-U2` (`GA-PE-U2`, Versión 1.0):** video publicado en https://youtu.be/5oW-XKHsL7s (`5 min 59 s`).
