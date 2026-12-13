# Bitácora del equipo

Proyecto: **Bolsa de Empleos para Graduados UTEQ — Sistema Distribuido (PFC)**
Asignatura: Aplicaciones Distribuidas (ISR-701) — SPA 2026-2027

| Integrante | Rol |
| :--- | :--- |
| Luis Jeremy Jaramillo Acosta | Arquitecto |
| Kenny Isaías España Vera | Líder de Desarrollo |
| Heiner Ariel Zambrano Ronquillo | Responsable de Calidad |
| Luis Alberto Paca Pilataza | Responsable de Documentación |

---

## Sesión 1 — 17/11/2026

- **Hora:** 22:15 – 00:05 (aprox.)
- **Modalidad:** Virtual — Discord / WhatsApp
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Paca

### Temas tratados
1. Creación del repositorio público en GitHub y de la estructura base de carpetas (`src/`, `docs/`, `docs/adr/`, `docs/diagramas/`, `evidencias/`, `proto/`).
2. Búsqueda de referencias para trabajos relacionados (sistemas de recomendación de empleo), microservicios/comunicación y decisiones de arquitectura.
3. Elección del estilo de arquitectura del sistema.
4. Elección del mecanismo de comunicación entre servicios.
5. Primer contrato gRPC y primer servicio del esqueleto.
6. Creación del tablero en GitHub Projects y de los primeros issues (#1 a #4).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D1 | Usar **microservicios orientados a dominio** (Perfiles, Ofertas y Validación, Postulaciones, Ingesta Externa, Notificaciones) detrás de un API Gateway, en lugar de un monolito o SOA con ESB. | Jeremy (Arquitecto) | `docs/adr/ADR-001-estilo-arquitectura.md` — issue #1 |
| D2 | Usar **gRPC (HTTP/2 + Protocol Buffers)** para la comunicación síncrona interna, **REST/JSON** solo hacia el cliente web y **mensajería AMQP** para notificaciones e ingesta de ofertas externas. | Kenny (Líder de Desarrollo) | `docs/adr/ADR-002-mecanismo-comunicacion.md` — issue #4 |
| D3 | Primer contrato: `PerfilService.VerificarElegibilidad`, que el servicio de postulaciones consultará antes de registrar una postulación. | Luis Paca | `proto/bolsa_uteq.proto` — issue #2 |
| D4 | El esqueleto se implementa en **Python** con `grpcio`; los datos del padrón van en memoria (solo para la demo de E1). | Heiner | `src/servicio_perfiles/servidor_perfiles.py`, `requirements.txt` — issue #3 |
| D5 | Las referencias se guardan en `docs/referencias.bib` (formato biblatex), según la estructura mínima exigida. | Kenny | issue #5 |

### Problemas resueltos
- `referencias.bib` se había creado en la raíz del repositorio; se movió a `docs/` para cumplir la estructura pedida (commit `6bb3142`).
- Los primeros commits se subieron antes de abrir los issues en GitHub; se vincularon manualmente los hashes en cada issue para conservar la trazabilidad.
  
### Pendientes para la próxima sesión
- [ ] Implementar `servicio_postulaciones` como cliente gRPC del servicio de perfiles.
- [ ] Coordinar la entrevista con un responsable real del dominio (UTEQ) y preparar el acta.
- [ ] Elaborar los diagramas C4 (nivel 1 y 2) en draw.io.
- [ ] Completar el README con las instrucciones de ejecución y de compilación.
- [ ] Crear los issues restantes de E1 y E2 en el tablero.

---

## Sesión 2 — 18/11/2026

- **Hora:** 19:15 – 22:30 (aprox.)
- **Modalidad:** Virtual — Discord (sala de estudio 3) / WhatsApp y Excalidraw
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Sesión colaborativa de bosquejo arquitectónico inicial en Excalidraw (captura a las `19:20` en `evidencias/sesion_diseno_01.jpeg`), debatiendo base de datos única vs. base de datos por servicio, uso de `gRPC` y cifrado `TLS`.
2. Configuración de permisos de escritura en el tablero público de GitHub Projects para todos los colaboradores.
3. Planificación de tareas restantes de E1 y creación de los primeros issues de E2 con etiquetas y responsables (#6, #7, #8 y #10).
4. Inicio del diagrama de contexto C4 Nivel 1 en `draw.io` (issue #8).
5. Creación de la plantilla base compilable del informe técnico en `docs/main.tex` vinculada a `docs/referencias.bib` (issue #10).
6. Revisión del avance del cliente gRPC (`servicio_postulaciones`) y coordinación del levantamiento real de información.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D6 | Habilitar permisos de escritura (*Write*) en el tablero público de GitHub Projects para todo el equipo y clasificar los issues con etiquetas (`E1`, `[E2]`). | Jeremy (Arquitecto) | Tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ` — issues #6, #7, #8, #10 |
| D7 | Estandarizar el flujo de trabajo creando siempre el issue antes del `commit` para incluir `(Refs #N)` o `(Closes #N)` en el mensaje y automatizar la trazabilidad. | Todo el equipo | Issue #10 |
| D8 | Estructurar el informe técnico principal en `docs/main.tex` con `biblatex` (estilo IEEE) enlazado a `docs/referencias.bib`, incluyendo portada oficial, roles y cronograma E1–E4. | Luis Paca | `docs/main.tex` — issue #10 |
| D9 | Planificar en el tablero las tareas base de Docker y pruebas de integración para la Entrega 2 (E2) en estado `Todo`. | Jeremy y Heiner | Issues #6 y #7 |

### Problemas resueltos
- Los colaboradores no visualizaban el tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ` en el selector *Projects* al abrir un issue; se habilitaron los permisos en el tablero y se enlazó el proyecto al repositorio, logrando vincular correctamente el issue #10.
- Se verificó el remoto configurado en Git (`git remote -v`) para evitar confusión entre el repositorio de `PE-U1` (`Heiner-ZZZ`) y el repositorio del proyecto `TA-PFC-E1` (`JeremyJaramillo72`).

### Pendientes para la próxima sesión
- [ ] Completar y exportar el diagrama C4 Nivel 1 (issue #8) y elaborar el diagrama C4 Nivel 2 (Contenedores).
- [ ] Implementar `servicio_postulaciones` (cliente gRPC) y obtener las 3 capturas de ejecución con usuario, equipo y fecha/hora visibles.
- [ ] Recolectar y subir la evidencia de levantamiento real (acta firmada de entrevista o resultados de encuesta a >= 15 personas) en `evidencias/`.
- [ ] Realizar la sesión de bosquejo arquitectónico en equipo y subir las 2 fotografías en `evidencias/`.
- [ ] Crear los issues pendientes de E2 en el tablero para Kenny y Luis Paca.

---

## Sesión 3 — 19/11/2026

- **Hora:** 09:30 – 11:30 (aprox.)
- **Modalidad:** Virtual — Discord / WhatsApp
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Integración en `docs/main.tex` de la vista de contexto C4 Nivel 1 (`docs/figuras/c4-nivel1-contexto.png`), el modelo híbrido de comunicación (ADR-002) y el análisis CAP/PACELC.
2. Síntesis formal de `ADR-001` y `ADR-002` y documentación del contrato `proto/bolsa_uteq.proto` junto con las 3 capturas reales del esqueleto gRPC.
3. Compilación verificada de `docs/main.pdf` con `pdflatex` + `biber` (estilo IEEE).
4. Coordinación de entregables del Día 3 (C4 Nivel 2, manejo de fallos/duplicados gRPC y pruebas automatizadas con medición de latencia).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D10 | Consolidar las secciones de arquitectura (C4-N1, comunicación, CAP/PACELC, ADR) y el esqueleto funcional con sus evidencias dentro de `docs/main.tex`, compilando `docs/main.pdf` para validación continua. | Luis Paca | `docs/main.tex`, `docs/main.pdf` — issue #16 |
| D11 | Mantener consistencia fuerte (`CP / PC-EC`) para Perfiles y Postulaciones y consistencia eventual (`AP / PA-EL`) para Catálogo de Ofertas/Scraping y Notificaciones. | Todo el equipo | `docs/main.tex` (Tabla 3) — issue #16 |
| D12 | Avanzar en paralelo el Día 3 con C4 Nivel 2 (Jeremy), manejo de fallos gRPC y control de duplicados (Kenny) y suite de pruebas automatizadas con medición de latencia (Heiner). | Todo el equipo | Tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ` |

### Problemas resueltos
- Al compilar `docs/main.tex` con `pdflatex` + `babel-spanish`, `\,\%` dentro del modo matemático en `RNF-02` generaba errores `Incompatible glue units` y la columna `ISO/IEC 25010` provocaba un desbordamiento en la Tabla 1; se movió `\,\%` fuera del modo matemático y se fijó ancho explícito (`p{3.6cm}`), logrando 0 errores y 9/9 citas IEEE resueltas.

### Pendientes para la próxima sesión
- [ ] Integrar el diagrama C4 Nivel 2 (Contenedores) y los resultados de pruebas unitarias y de latencia en `docs/main.tex`.
- [ ] Completar el levantamiento real de información (encuesta o entrevista UTEQ) y subir la evidencia correspondiente en `evidencias/`.
- [ ] Realizar la sesión de bosquejo colaborativo y cargar las 2 fotografías del bosquejo en `evidencias/`.

---

## Sesión 4 — 19/11/2026

- **Hora:** 19:45 – 20:35
- **Modalidad:** Trabajo técnico en repositorio local y seguimiento en GitHub Projects
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Auditoría de avance del repositorio `origin/main` frente a los requisitos de `TA-PFC-E1` tras el cierre de los issues `#14`, `#15` (capturas gRPC subidas a las `00:41`, commit `e7b9a68`) y `#16`.
2. Apertura del Issue `#17` en estado `In Progress` para ampliar la validación de resiliencia/carga gRPC e integrar las secciones arquitectónicas pendientes de E1.
3. Implementación de pruebas de carga concurrente (`50` clientes simultáneos frente a `RNF-01`), tolerancia a fallos (`UNAVAILABLE` y `DEADLINE_EXCEEDED`) y entradas borde en `tests/test_integracion_perfiles_grpc.py`.
4. Ejecución y captura verificada de la suite completa (`14/14` pruebas `OK`) en `evidencias/captura_pruebas_unitarias.png`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D13 | Ampliar el módulo existente `tests/test_integracion_perfiles_grpc.py` (sin duplicar archivos de prueba) para validar `RNF-01` bajo 50 clientes concurrentes (`p95 = 227.031 ms <= 300 ms`), tolerancia a fallos (`UNAVAILABLE` en servidor y cliente, `DEADLINE_EXCEEDED` a `100 ms`) y entradas vacías. | Heiner | `tests/test_integracion_perfiles_grpc.py`, `evidencias/captura_pruebas_unitarias.png` — commit `c47aae1`, issue #17 |
| D14 | Unificar por completo los identificadores sintéticos (`0000000001`–`0000000003`) en `src/servicio_perfiles/servidor_perfiles.py` para garantizar consistencia con `cliente_postulaciones.py` y las pruebas automatizadas sin usar numeración similar a cédulas reales. | Heiner | `src/servicio_perfiles/servidor_perfiles.py` — commit `c47aae1`, issue #17 |

### Problemas resueltos
- Al ejecutar `unittest` sobre `origin/main`, `test_consulta_graduado_habilitado` fallaba con `KeyError: '0000000001'` debido a que en `src/servicio_perfiles/servidor_perfiles.py` aún quedaba `"1207458912"`; se corrigió a `"0000000001"` y pasaron los `14/14` casos (`OK` en `2.890 s`).
- Se ajustó el servidor local de pruebas con `max_workers=50` y una llamada previa de calentamiento (*warm-up*) para medir de forma estable la latencia concurrente sin sesgo de inicialización en frío del *thread pool*.

### Pendientes para la próxima sesión
- [ ] Completar la segunda parte del issue `#17`: integrar C4 Nivel 2, *Justificación de la arquitectura distribuida*, *Trabajos relacionados* y métricas reales de pruebas en `docs/main.tex`, además de corregir el formato y añadir la guía de compilación LaTeX en `README.md`.
- [ ] Coordinar con el equipo las evidencias y secciones restantes de E1 (levantamiento real, 2 fotografías con bosquejo de arquitectura, análisis de riesgos con `FORM-AC-01`, declaración de uso de IA, tabla de aportes, compilación final de `docs/main.pdf` y video).

---

## Sesión 5 — 19/11/2026

- **Hora:** 22:20 – 23:45 (captura de evidencia a las `23:38`, 1 h 14 min de sesión activa)
- **Modalidad:** Virtual — Discord (videollamada en sala de estudio 3) y pizarra compartida Excalidraw
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Sesión colaborativa de refinamiento del bosquejo arquitectónico hacia el Diagrama C4 Nivel 2 (Contenedores) en Excalidraw (`evidencias/sesion_diseno_02.jpeg`, `19/11/2026 23:38`).
2. Delimitación del límite del sistema distribuido (`Bolsa de Empleo UTEQ`), definiendo `App Web (SPA)` → `HTTPS/TLS` → `API Gateway (REST/Enrutamiento/RBAC)`.
3. Definición de los contenedores de microservicios (`Servicio Perfiles`, `Servicios Postulaciones` en `Python/gRPC` y `Servicios Ofertas Scraping`), cada uno con su almacén `PostgreSQL` aislado (`DB Perfiles`, `DB Postulación`, `DB Ofertas`).
4. Integración del `Broker AMQP (RabbitMQ)` conectado hacia `Servicios Notificaciones (Consumidor Asíncrono)` y enlaces con los tres sistemas externos (`Padrón / Identidad UTEQ`, `Servicio de Correo SMTP` y `Portales Externos`).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D14b | Aprobar en equipo el bosquejo refinado de contenedores C4 Nivel 2 con bases `PostgreSQL` por dominio, `gRPC/TLS` interno y mensajería asíncrona `RabbitMQ/AMQP`, consolidando las dos fotografías de diseño colaborativo para el repositorio. | Todo el equipo | `evidencias/sesion_diseno_01.jpeg` (`18/11 19:20`), `evidencias/sesion_diseno_02.jpeg` (`19/11 23:38`) — issue #19, commit `0948b75` |

### Problemas resueltos
- Se resolvieron en vivo las dudas planteadas en el bosquejo del `18/11` (base de datos aislada por microservicio en lugar de BD única, separación del `API Gateway`, uso de `gRPC` interno y cifrado `TLS`), alineando el diseño antes de su exportación definitiva en `draw.io`.

### Pendientes para la próxima sesión
- [ ] Subir ambas fotografías de sesiones de diseño a `evidencias/` (issue #19) e integrar el Diagrama C4 Nivel 2 en `docs/main.tex`.

---

## Sesión 6 — 20/11/2026

- **Hora:** 16:00 – 16:20
- **Modalidad:** Trabajo técnico en repositorio local y verificación QA sobre `origin/main`
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Revisión de los últimos avances del equipo en `origin/main`: robustecimiento gRPC con `INVALID_ARGUMENT`, formato `GRAD-TEST-NNN` e idempotencia `RNF-05` (commit `fcd9b07`, issue `#18`) y carga de fotografías de sesiones de diseño con bosquejo C4 (commit `0948b75`, issue `#19`).
2. Redacción en `docs/main.tex` de *Trabajos relacionados* (4 estudios del `.bib`), *Justificación de la arquitectura distribuida* (monolito vs. microservicios frente a `RNF-01`–`RNF-06`), integración del *Diagrama de Contenedores C4 Nivel 2* (`docs/figuras/c4-nivel2-contenedores.png`) y subsección de resultados medidos de la suite `unittest` (`evidencias/captura_pruebas_unitarias.png`).
3. Auditoría de los 11 DOIs de `docs/referencias.bib` contra Crossref y prueba de compilación limpia de `docs/main.tex` (`pdflatex -> biber -> pdflatex -> pdflatex`) sin generar aún el `docs/main.pdf` definitivo.
4. Corrección del formato en `README.md` e incorporación de la guía de compilación LaTeX para cierre del issue `#17`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D15 | Integrar en `docs/main.tex` la vista de contenedores C4 Nivel 2, la justificación distribuida, los cuatro trabajos relacionados y los resultados reales de `unittest`, manteniendo coherencia directa con `ADR-001/002`, la Tabla de comunicación y `CAP/PACELC`. | Heiner | `docs/main.tex` — issue #17 |
| D16 | Corregir el bloque de código sin cerrar en `README.md` y documentar la secuencia exacta `pdflatex -> biber -> pdflatex -> pdflatex` con dependencias, dejando la generación y subida final de `docs/main.pdf` para cuando el equipo cierre todas las secciones pendientes. | Heiner | `README.md` — issue #17 |

### Problemas resueltos
- En `README.md`, el bloque ` ```text ` de la estructura de carpetas no tenía cierre y rompía la visualización de toda la guía de ejecución del esqueleto; se corrigió el cierre y se añadió la sección de compilación LaTeX.
- Durante la compilación de prueba en carpeta temporal se detectaron desbordamientos horizontales (`Overfull \hbox`) en expresiones `\texttt{...}` largas de C4-N2 y justificación; se ajustó el formato y separación silábica logrando `0` errores y `11/11` citas IEEE verificadas por Crossref.

### Pendientes para la próxima sesión
- [ ] Completar las secciones restantes de `docs/main.tex`: *Resumen ejecutivo*, *Objetivos*, *Análisis de riesgos técnicos* (con `FORM-AC-01`), *Tabla de aportes individuales* y *Declaración de uso de IA*.
- [ ] Incorporar la evidencia de levantamiento real de información (entrevista o encuesta UTEQ) en `evidencias/` y vincularla con los requisitos del informe.
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min), compilar el `docs/main.pdf` definitivo y preparar el PDF de una sola página para el SGA.

---

## Sesión 7 — 20/11/2026

- **Hora:** 20:45 – 23:45 (aprox., ~3 horas de trabajo técnico y documentación)
- **Modalidad:** Trabajo técnico en repositorio local y seguimiento en GitHub Projects
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Sincronización del repositorio local con `origin/main` (commit `fb5933f`), apertura y vinculación del **Issue `#23`** en el tablero público `TA-PFC-E1 - Bolsa de Empleos UTEQ`.
2. Corrección de la portada oficial de `docs/main.tex`: actualización del nombre oficial de la facultad (`Facultad de Ciencias de la Computación`), verificación del código unificado de la asignatura (`ISR-701` coincidente con `README.md` y `BITACORA.md`) y establecimiento de la fecha exacta de entrega (`29 de noviembre de 2026`).
3. Elaboración completa de la **Sección 3 (`Objetivos`)** en `docs/main.tex`: redacción del objetivo general del sistema distribuido y estructuración de cuatro objetivos específicos medibles (`OE-01` a `OE-04`) con sus indicadores cuantitativos de verificación al cierre del periodo en la tabla `tab:objetivos` (`tabularx` + `booktabs`), alineados con los 10 RF, los 6 RNF (ISO/IEC 25010) y el cronograma de entregas E1–E4.
4. Redacción y ajuste de la sección **Declaración de uso de inteligencia artificial** en `docs/main.tex`, detallando el empleo de Google Gemini (versión Gemini 4, noviembre de 2026) como apoyo editorial y de formato (detección de faltas ortográficas, signos de puntuación, claridad de redacción, revisión de sintaxis LaTeX y alineación de tablas y matrices).
5. Validación iterativa de compilación completa en `docs/` mediante `pdflatex -> biber -> pdflatex -> pdflatex`, verificando `0` errores, `11/11` citas IEEE resueltas, ausencia de desbordes horizontales en las secciones redactadas y limpieza de archivos temporales.
6. Auditoría y saneamiento de `BITACORA.md`: eliminación de dobles acentos graves sueltos en la primera y última línea del archivo, revisión de las marcas de tiempo reales en `evidencias/sesion_diseno_01.jpeg` (`18/11/2026 19:20`) y `evidencias/sesion_diseno_02.jpeg` (`19/11/2026 23:38`), ajuste cronológico de las sesiones de diseño y registro detallado de la jornada de documentación para el cierre del Issue `#23`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D17 | Actualizar la portada oficial (`Facultad de Ciencias de la Computación`, `29 de noviembre de 2026`), incorporar la Sección 3 (`Objetivo general` y `OE-01`–`OE-04` con indicadores cuantitativos en `tab:objetivos`) y redactar la `Declaración de uso de inteligencia artificial` en `docs/main.tex`. | Luis Paca | `docs/main.tex` — issue #23 |
| D18 | Sanear el formato Markdown de `BITACORA.md`, alinear las horas de las sesiones de diseño colaborativo con las evidencias fotográficas (`18/11 19:20` y `19/11 23:38`) y consolidar el cierre del Issue `#23` en un commit atómico junto con `docs/main.tex`. | Luis Paca | `BITACORA.md`, `evidencias/sesion_diseno_01.jpeg`, `evidencias/sesion_diseno_02.jpeg` — issue #23 |

### Problemas resueltos
- Se eliminaron los dobles acentos graves sueltos al inicio (línea 1) y al final (línea 193) de `BITACORA.md`, que impedían el renderizado correcto del encabezado H1 y del cierre del documento en GitHub.
- Se corrigió el desfase horario de la Sesión 2 (`18/11`) y se incorporó la sesión nocturna de diseño colaborativo del `19/11` (`22:20 – 23:45`) para guardar correspondencia exacta con las horas visibles en `evidencias/sesion_diseno_01.jpeg` (`19:20`) y `evidencias/sesion_diseno_02.jpeg` (`23:38`).
- Se verificó mediante compilación completa (`pdflatex -> biber -> pdflatex -> pdflatex`) que `docs/main.tex` compila con `0` errores y `11/11` referencias IEEE resueltas tras las adiciones del Issue `#23`.

### Pendientes para la próxima sesión
- [ ] Completar las secciones restantes de `docs/main.tex`: *Resumen ejecutivo*, *Análisis de riesgos técnicos* (con `FORM-AC-01`) y *Tabla de aportes individuales*.
- [ ] Incorporar la evidencia de levantamiento real de información (entrevista o encuesta UTEQ) en `evidencias/` y vincularla con los requisitos del informe.
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min), compilar el `docs/main.pdf` definitivo para entrega y preparar el PDF de una sola página para el SGA.

---

## Sesión 8 — 21/11/2026

- **Hora:** 19:20 – 20:05 (aprox.)
- **Modalidad:** Trabajo técnico en repositorio local y seguimiento en GitHub Projects
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Sincronización con `origin/main` tras la integración del *Análisis de riesgos técnicos* derivado de `FORM-AC-01` por Jeremy (commit `85c601d`, issue `#21`) y la actualización de metadatos en `README.md` por Kenny (commit `f5eac9c`, issue `#22`), y apertura del **Issue `#25`** en el tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ`.
2. Redacción de la **Sección 1 (Resumen ejecutivo)** en `docs/main.tex`, verificada exactamente en `346` palabras dentro del rango obligatorio de 300 a 400 palabras.
3. Incorporación en la **Sección 11 (Plan del proyecto)** de la captura completa del tablero público en GitHub Projects (`evidencias/tablero_github_projects.png`, mostrando las 20 tareas de `E1` y la planificación inicial de `E2`).
4. Creación y verificación de `docs/hoja_sga.tex` (documento de exactamente 1 sola página para carga en el SGA con la URL pública completa del repositorio en una sola línea clicable).
5. Verificación de compilación limpia de `docs/main.tex` (`pdflatex -> biber -> pdflatex -> pdflatex`, `0` errores, `13/13` citas IEEE resueltas), dejando la *Tabla de aportes individuales* reservada para el consolidado final de commits del equipo.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D19 | Incorporar en `docs/main.tex` la Sección 1 (Resumen ejecutivo de 346 palabras verificadas) y la evidencia completa del tablero GitHub Projects en la Sección 11, dejando la *Tabla de aportes individuales* para el consolidado final antes del cierre. | Luis Paca | `docs/main.tex`, `evidencias/tablero_github_projects.png` — issue #25 |
| D20 | Generar la hoja formal de una sola página (`docs/hoja_sga.tex`) verificada en 1 página exacta con la URL completa del repositorio en una sola línea para la entrega en el SGA. | Luis Paca | `docs/hoja_sga.tex`, `docs/hoja_sga.pdf` — issue #25 |

### Problemas resueltos
- Se verificó la cuenta activa de Git (`Luis-paca <161657721+Luis-paca@users.noreply.github.com>`) para completar 4 días distintos de actividad bajo una sola cuenta (`17`, `18`, `20` y `21/11`).
- Se documentó en `README.md` y en esta bitácora que el commit `395b1ad` (19/11/2026, Issue `#16`) de Luis Alberto Paca Pilataza se registró desde su cuenta secundaria `@Luispaca2002` por una credencial local previa en `.gitconfig`, ya desvinculada y unificada a `@Luis-paca`.
- Se validó la compilación sin errores de `docs/main.tex` (`13/13` citas IEEE resueltas con `pdflatex -> biber -> pdflatex -> pdflatex`) y de `docs/hoja_sga.tex` (exactamente 1 página con la URL completa en una sola línea).

### Pendientes para la próxima sesión
- [ ] Consolidar la *Tabla de aportes individuales* en `docs/main.tex` con todos los commits e issues finales del equipo antes de la entrega definitiva.
- [ ] Incorporar la evidencia de levantamiento real de información (entrevista o encuesta UTEQ) en `evidencias/` si resta por subir.
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min).
- [ ] Compilar y subir las versiones definitivas de `docs/main.pdf` y `docs/hoja_sga.pdf` tras confirmar el cierre total del equipo.

---

## Sesión 9 — 21/11/2026

- **Hora:** 20:30 – 22:35 (aprox., ~2 horas de trabajo)
- **Modalidad:** Trabajo técnico en repositorio local, revisión de grabaciones en Google Drive y seguimiento en GitHub Projects
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Sincronización del repositorio con `origin/main` (`21268da`) y apertura del **Issue `#26`** para consolidar la **Evidencia de autoría 1 (Levantamiento real de información)** y su trazabilidad hacia `docs/main.tex`.
2. Revisión y auditoría directa de los audios, videos y documentos originales de las entrevistas del dominio Bolsa de Empleos UTEQ alojados en Google Drive: Ing. Washington Casanova (`26/06/2025`, `13:42`), Ing. Roberto Suárez (`28/06/2025`, con consentimiento verbal expreso literal), Geovanny Ochoa (`28/06/2025`) y la sesión de validación de requisitos con el Product Owner (`30/08/2025`, `Requisitos_01.opus` y `Requisitos_02.opus`).
3. Elaboración de las cuatro transcripciones limpias y estructuradas con marcas de tiempo verificadas `[mm:ss]` en `evidencias/levantamiento/`, junto con el índice y la matriz de trazabilidad hacia los 10 RF y 6 RNF en `evidencias/levantamiento/README.md`.
4. Verificación en modo incógnito de los 12 enlaces públicos de Google Drive (`HTTP 200`, sin requerir inicio de sesión) y enlace de la evidencia desde `README.md`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D21 | Alojar las grabaciones binarias de voz/video externamente en Google Drive y versionar en el repositorio público únicamente las transcripciones limpias en Markdown sin datos sensibles y los enlaces públicos verificados (cumpliendo «cuyo enlace va en el repositorio» sin exponer archivos binarios en el historial Git). | Heiner | `evidencias/levantamiento/`, `README.md` — issue #26 |
| D22 | Conservar íntegras las fechas originales reales de las grabaciones (junio y agosto de 2025) y estructurar la matriz de trazabilidad explícita de los 10 RF (`RF-01`–`RF-10`) y 6 RNF (`RNF-01`–`RNF-06`) hacia citas y marcas de tiempo verificables de las entrevistas. | Heiner | `evidencias/levantamiento/README.md` — issue #26 |

### Problemas resueltos
- Se eliminaron del área local los archivos binarios `.m4a` y `.opus` antes de subir al repositorio público tras verificar que no existía autorización firmada para incrustar archivos de voz en GitHub, reemplazándolos por sus enlaces directos en Google Drive verificados con `HTTP 200` en modo incógnito.
- Se depuraron errores de OCR y marcas de agua automáticas de los PDFs originales al redactar las transcripciones fieles auditadas directamente contra los audios, verificando ausencia total de números de cédula o teléfonos privados.

### Pendientes para la próxima sesión
- [ ] Completar la segunda parte del Issue `#26` en `docs/main.tex`: actualizar la Sección 2 (*Contexto y problema*) con los hallazgos y consecuencias medibles reales de las entrevistas, agregar la tabla de trazabilidad RF/RNF en la Sección 5 (*Especificación de requisitos*) y validar compilación limpia (`pdflatex -> biber -> pdflatex -> pdflatex`).
- [ ] Consolidar con el equipo la *Tabla de aportes individuales*, grabar y enlazar el video de presentación (5–7 min) en `README.md` y generar los PDFs definitivos (`docs/main.pdf` y `docs/hoja_sga.pdf`).

---

## Sesión 10 — 21/11/2026

- **Hora:** 23:00 – 23:20
- **Modalidad:** Trabajo técnico en repositorio local (cierre de Issue `#26`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Integración en la **Sección 2 (`Contexto y problema`)** de `docs/main.tex` de los hallazgos reales y consecuencias medibles extraídas de las entrevistas `E1`–`E4` (costos/tiempos manuales de \$600/mes frente a ~2 h y \$0,10 con *web scraping* + ETL para 1.000 ofertas, expiración de vacantes a 2–3 meses, ~20 carpetas sin filtro por vacante, rechazo de CVs multipágina y baja de correos estudiantiles UTEQ a los ~5 años).
2. Incorporación en la **Sección 5 (`Especificación de requisitos`)** de `docs/main.tex` de la subsección de trazabilidad (`Tabla~\ref{tab:trazabilidad-requisitos}`) vinculando los 10 RF (`RF-01`–`RF-10`) y los 6 RNF (`RNF-01`–`RNF-06`) con fuentes y marcas de tiempo reales, incluyendo nota metodológica sobre la evolución y refinamiento desde el levantamiento inicial (junio–agosto 2025) hasta la arquitectura distribuida de `ISR-701`.
3. Validación completa de compilación de `docs/main.tex` mediante `pdflatex -> biber -> pdflatex -> pdflatex` en carpeta temporal para confirmar 0 errores y 0 citas indefinidas antes de cerrar el **Issue `#26`**.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D23 | Explicitar tanto en `evidencias/levantamiento/README.md` como en la Sección 5 de `docs/main.tex` la nota metodológica de evolución y acotación de requisitos desde las entrevistas iniciales hacia la especificación distribuida ISO/IEC 25010, asegurando trazabilidad transparente para E1 y la verificación oral. | Heiner | `docs/main.tex`, `evidencias/levantamiento/README.md` — issue #26 |

### Problemas resueltos
- Se ajustó la matriz de trazabilidad en `docs/main.tex` con formato compacto (`\footnotesize` y anchos explícitos en `tabularx`) para evitar desbordamientos horizontales o verticales y asegurar compilación limpia con `pdflatex` + `biber`.
- Se reemplazaron las 4 apariciones restantes de «egresado/egresados» por «graduado/graduados» en `docs/main.tex`, cumpliendo directamente la indicación terminológica del Product Owner en `Requisitos_01.opus` (`[04:10–04:19]`).

### Pendientes para la próxima sesión
- [ ] Consolidar la *Tabla de aportes individuales* en `docs/main.tex` (Issue `#25`).
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min) y compilar las versiones definitivas de `docs/main.pdf` y `docs/hoja_sga.pdf`.

---

## Sesión 11 — 02/12/2026

- **Hora:** 21:30 – 23:30 (aprox.)
- **Modalidad:** Trabajo técnico en repositorio local y coordinación virtual para arranque de la Entrega 2 (`TA-PFC-E2`)
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Cierre formal de la Entrega 1 (`v1.0-E1`) y división de *issues* de la Entrega 2 (`TA-PFC-E2`) y planificación inicial de `E3` en el tablero público `TA-PFC-E1 - Bolsa de Empleos UTEQ`.
2. Sincronización con `origin/main` integrando la estructura base de 7 microservicios, `.env.example`, `ADR-003`, `ADR-004` y `ADR-005` (Jeremy, `#27`, commits `b9b01d5` y `dea8391`) y la ampliación de `proto/bolsa_uteq.proto` con `OfertaService.VerificarVacante` (Kenny, `#31`, commit `9203f25`).
3. Actualización de `docs/main.tex` a su **Versión 2.0** (Entrega 2): portada oficial actualizada (`5 de diciembre de 2026`, roles sin cambios), corrección de los 6 desbordes de margen (`Overfull \hbox`) heredados de E1 y ampliación explícita de la subsección de costos y compromisos operativos de distribuir el sistema.
4. Redacción de la nueva sección **Registro de cambios respecto de la Entrega 1** en `docs/main.tex`, documentando tanto las decisiones modificadas (con vínculo directo a `ADR-003`, `ADR-004`, `ADR-005` y `ADR-006`) como las alternativas evaluadas en `FORM-TL-02` que no se aplicaron (Keycloak, Kafka/`grpc-gateway` y Kubernetes en E2) con su justificación técnica.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D24 | Evolucionar el informe acumulativo `docs/main.tex` a Versión 2.0 manteniendo trazabilidad explícita de todos los cambios desde `v1.0-E1` en la tabla `tab:registro-cambios-e2` y ampliando el análisis de costos de distribución. | Luis Paca | `docs/main.tex`, `ADR-003` a `ADR-005` — issue #38 |
| D25 | Eliminar completamente los 6 avisos `Overfull \hbox` de `docs/main.tex` mediante ajustes de preámbulo (`\emergencystretch`) y anchos en `tab:riesgos` y `tab:aportes`, estableciendo como estándar de E2 compilar con `0` errores y `0` desbordes. | Luis Paca | `docs/main.tex` — issue #38 |

### Problemas resueltos
- Al sincronizar con `origin/main` (`9203f25`), los PDFs locales sin seguimiento (`docs/main.pdf` y `docs/hoja_sga.pdf`) colisionaban con los versionados en `31f624c`; se retiraron los locales previos y se aplicó *fast-forward* limpio.
- Se eliminaron los 6 `Overfull \hbox` detectados en `docs/main.tex` (líneas de justificación, `tab:riesgos`, plan del proyecto, `tab:aportes` y bibliografía), validando compilación limpia con `pdflatex -> biber -> pdflatex -> pdflatex`.

### Pendientes para la próxima sesión
- [ ] Documentar en `docs/main.tex` la arquitectura C4 Nivel 3, *database per service*, rutas de Kong API Gateway y reglas OpenAPI 3 tras el cierre de `#28`, `#29` y `#31` (Issue `#39`).
- [ ] Documentar la estrategia de contenerización (`Dockerfile` *multi-stage* y `docker-compose.yml`) en el informe acumulativo (Issue `#20`).
- [ ] Integrar capturas de la prueba de concepto (`docker compose up`, validación `openapi.yaml`, llamadas con/sin token), actualizar `docs/hoja_sga.tex` y verificar mínimo 10 páginas nuevas para E2 (Issue `#40`).

---

## Sesión 12 — 02/12/2026

- **Hora:** 15:30 – 23:40
- **Modalidad:** Trabajo técnico en repositorio local, consulta de retroalimentación docente y verificación bibliográfica en Crossref (Entrega 2 — `TA-PFC-E2`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Revisión integral de la retroalimentación docente de `TA-PFC-E1` y sincronización con los avances iniciales de la Entrega 2 en `origin/main` (`ADR-003` a `ADR-005`, `OfertaService.VerificarVacante` en `proto/bolsa_uteq.proto`, `api/openapi.yaml` y la versión 2.0 base de `docs/main.tex`), estructurando el trabajo de calidad para los Issues `#35`, `#36`, `#37` y `#7`.
2. Consulta bibliográfica en revistas IEEE indexadas (2021–2025) y verificación directa contra la API oficial de Crossref (`https://api.crossref.org/works/<doi>`) de cinco nuevos artículos científicos sobre seguridad inter-servicios (`haindl2024security`), pruebas de robustez de servicios REST (`laranjeiro2021rest`), inyección de fallos en microservicios (`yu2025fault`), control de alta disponibilidad en contenedores (`ramasamy2023hacm`) y observabilidad forense en infraestructuras contenerizadas (`monteiro2023observability`), ampliando `docs/referencias.bib` de 13 a **18 referencias** verificadas (`17` artículos con DOI exacto).
3. Implementación del verificador QA automatizado `scripts/verificar_referencias_doi.py` y su suite de pruebas `tests/test_referencias_bib.py` para auditar de forma reproducible los metadatos DOI contra Crossref y la cobertura bidireccional `18/18` con `docs/main.tex`, blindando al equipo frente al criterio de piso de referencias en E2–E4.
4. Actualización de `docs/main.tex` sobre la versión 2.0 del informe para atender las observaciones de E1 dentro del Issue `#35`: proyección cuantitativa de las consecuencias del problema al semestre `SPA 2026-2027` (Sección 2), refuerzo de criterios de aceptación observables y comprobables en los 10 RF (`RF-01`–`RF-10`), incorporación de la necesidad de origen de las entrevistas (`E1`–`E4`) directamente en la Tabla de RNF (`RNF-01`–`RNF-06`) e integración orgánica de las 5 nuevas citas IEEE (`18/18` citas resueltas).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D26 | Ampliar `docs/referencias.bib` a 18 referencias con cinco artículos IEEE (2021–2025), automatizar la auditoría de metadatos DOI contra Crossref en `scripts/verificar_referencias_doi.py` y `tests/test_referencias_bib.py`, y alinear los criterios comprobables de `RF-01`–`RF-10` y el vínculo entrevista–RNF con `ADR-003`, `ADR-004` y `proto/bolsa_uteq.proto`. | Heiner | `docs/referencias.bib`, `scripts/verificar_referencias_doi.py`, `tests/test_referencias_bib.py`, `docs/main.tex` — issue #35 |

### Problemas resueltos
- Se contrastaron en vivo contra Crossref los 17 DOIs de artículos indexados en `docs/referencias.bib` mediante `scripts/verificar_referencias_doi.py` y `tests/test_referencias_bib.py` (`23/23` pruebas `OK`), confirmando 0 discrepancias en DOI, título, revista, año y apellidos de autores.
- Se sincronizaron los ajustes del Issue `#35` sobre el commit `83c2f13` de `docs/main.tex` v2.0 sin sobrescribir la portada, el registro de cambios ni la subsección de costos de distribución, verificando compilación limpia (`pdflatex -> biber -> pdflatex -> pdflatex`) con `0` errores, `0` `Overfull \hbox` y `18/18` citas IEEE resueltas.

### Pendientes para la próxima sesión
- [ ] Auditar y validar sin errores `/api/openapi.yaml` con captura fechada y pruebas automatizadas de esquema y `ErrorResponse` (Issue `#36`).
- [ ] Documentar en `docs/main.tex` la política parametrizada de resiliencia (*timeouts*, reintentos, *circuit breaker*), la matriz completa `RF-01..RF-10 <-> microservicio <-> REST/gRPC/AMQP` y la actualización de CAP/PACELC y riesgos E2 (Issue `#37`).
- [ ] Implementar la suite de pruebas de integración entre contenedores Docker y validación de contratos API/gRPC (Issue `#7`).

---

## Sesión 13 — 03/12/2026

- **Hora:** 17:10 – 18:10
- **Modalidad:** Trabajo técnico en repositorio local y auditoría QA del contrato OpenAPI 3 (Issue `#36`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Revisión de la alineación de los issues `#36`, `#37` y `#7` con el enunciado de `TA-PFC-E2`, verificando que no se solapen con los issues de documentación (`#39`, `#40` y `#20`) y reordenando el trabajo: `#36` hoy, `#37` el viernes y `#7` cuando exista el entorno con `docker compose up`.
2. Auditoría de `api/openapi.yaml` (18 rutas y 24 operaciones) con `openapi-spec-validator`: 0 errores de especificación OpenAPI 3.0.3 y 7 pruebas de `tests/test_contrato_openapi.py` en estado `OK`.
3. Implementación de la suite QA complementaria `tests/test_auditoria_openapi_qa.py` (5 pruebas): esquema `ErrorResponse` estricto y sus 9 respuestas estándar, cabeceras `X-Correlation-ID`, `Location` e `Idempotency-Key`, cobertura de `RF-01` a `RF-10`, coherencia con `ADR-003`, `ADR-004`, `proto/bolsa_uteq.proto` y `.env.example`, y rechazo de payloads inválidos en 7 esquemas de solicitud.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D27 | Mantener sin cambios `api/openapi.yaml` (0 errores) y agregar pruebas QA independientes de las de Kenny, junto con una captura fechada de la validación; el enum `EstadoPostulacion` de cuatro estados se documentará de forma coherente en `docs/main.tex` al redactar el Issue `#37`. | Heiner | `tests/test_auditoria_openapi_qa.py`, `evidencias/captura_validacion_openapi.png` — issue #36 |

### Problemas resueltos
- Se instalaron en Python 3.12 las dependencias de `requirements.txt` (`openapi-spec-validator` y `openapi-schema-validator`) que faltaban en el equipo, y se confirmó `api/openapi.yaml: OK` con código de salida 0.

### Pendientes para la próxima sesión
- [ ] Redactar en `docs/main.tex` la resiliencia (*timeouts*, reintentos y *circuit breaker*), la matriz completa `RF-01..RF-10 <-> microservicio <-> REST/gRPC/AMQP` y la actualización de CAP/PACELC y riesgos de E2 (Issue `#37`).
- [ ] Implementar las pruebas de integración y conformidad contrato-PoC contra `docker compose up` cuando el entorno esté disponible (Issue `#7`).

---

## Sesión 14 — 03/12/2026

- **Hora:** 22:30 – 23:10
- **Modalidad:** Trabajo técnico en documentación LaTeX acumulativa de E2 (`Refs #39`)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Sincronización con `origin/main` (`2f6823f`) incorporando `ADR-006` (`4e323dd`), el contrato `api/openapi.yaml` validado (`c0d6f45`) y los avances de `servicio-identidad` y `c4-nivel3-componentes.drawio`.
2. Redacción en `docs/main.tex` de la sección **Arquitectura de microservicios (Entrega 2)**: contexto C4 Nivel 3 (con marcador controlado pendiente de exportar `figuras/c4-nivel3-componentes.png` en `#28`), justificación de la descomposición de 5 a 7 microservicios por áreas de negocio y tabla de propiedad de datos *database per service* (`ADR-003`).
3. Redacción de la sección **API Gateway (Kong declarativo)**: tabla completa de las 18 rutas públicas y 24 operaciones de `api/openapi.yaml` mapeadas a sus cinco microservicios de destino, flujo de autenticación JWT `RS256`/JWKS con defensa en profundidad, límites de tasa (`100 req/min` autenticado y `10 req/min` en `login` sobre `redis-gateway` con `fault_tolerant: true`) y manejo controlado `502/503/504` (`ADR-006`).
4. Redacción de la sección **Contrato del API REST (OpenAPI 3)**: convenciones de diseño (nombres en plural, `/api/v1`, paginación `contenido`+`pagina`, esquema único `ErrorResponse` con `400`, `BearerAuth`, `X-Correlation-ID` e `Idempotency-Key`), detalle con ejemplos JSON de tres *endpoints* representativos (`POST /api/v1/auth/login`, `GET /api/v1/ofertas` y `POST /api/v1/postulaciones`) e integración de la captura de validación sin errores (`evidencias/captura_validacion_openapi.png`).
5. Actualización de la sección **Registros de decisiones de arquitectura (ADR)** con la síntesis fiel de `ADR-003`, `ADR-004`, `ADR-005` y `ADR-006`, además de actualizar la referencia de commit de `ADR-006` (`4e323dd`) en `tab:registro-cambios-e2`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D28 | Integrar en `docs/main.tex` las secciones de microservicios, Kong API Gateway, contrato OpenAPI 3 (con `captura_validacion_openapi.png`) y la síntesis de `ADR-003`–`ADR-006` manteniendo `#39` abierto hasta incorporar la figura exportada de C4 Nivel 3 (`#28`) y la alineación final con `gateway/kong.yml` (`#29`). | Luis Paca | `docs/main.tex`, `BITACORA.md` — `Refs #39` |

### Problemas resueltos
- Se preservó la numeración de la Sección 7 referenciada en `tab:registro-cambios-e2` ubicando los nuevos capítulos arquitectónicos de E2 a partir de la Sección 9 (tras el modelo C4 base de E1), evitando solapamientos con el alcance del Issue `#37` (resiliencia, matriz RF y actualización CAP/riesgos).
- Se ajustaron los anchos de columnas de las tres tablas nuevas y el ancho de línea de los bloques JSON para mantener `0` errores de compilación, `0` `Overfull \hbox` y `18/18` citas IEEE verificadas por `tests/test_referencias_bib.py`.

### Pendientes para la próxima sesión
- [x] Incorporar la figura exportada `docs/figuras/c4-nivel3-componentes.png` (`#28`), verificar alineación con `gateway/kong.yml` (`#29`) y cerrar el Issue `#39`.
- [x] Documentar estrategia de contenerización (`Dockerfile` *multi-stage*, `docker-compose.yml`, redes, volúmenes, `.env.example`, *healthchecks*), comunicación asíncrona (RabbitMQ/Outbox/DLQ) y seguridad entre servicios (Issue `#20`).
- [x] Consolidar evidencias finales de la PoC, sesiones de diseño, tabla de aportes E1+E2, hoja SGA de 1 página y compilación final de `docs/main.pdf` (Issue `#40`).

---

## Sesión 15 — 04/12/2026

- **Hora:** 19:30 – 20:15
- **Modalidad:** Trabajo técnico en repositorio local, aseguramiento de calidad documental y verificación cruzada E2 (Issue `#37`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Implementación de la suite automatizada `tests/test_coherencia_arquitectura_e2.py` para verificar de forma determinista y sin red externa la coherencia transversal entre `api/openapi.yaml`, `gateway/kong.yml`, `docker-compose.yml`, `.env.example`, `proto/bolsa_uteq.proto`, `docs/eventos/*.schema.json`, los `Dockerfile` de los siete microservicios y `docs/main.tex`.
2. Actualización integral de `docs/main.tex` para el Issue `#37`: alineación de `RF-06` con los 4 estados reales de `EstadoPostulacion` en OpenAPI, incorporación de las secciones **Resiliencia y tolerancia a fallos en llamadas síncronas críticas** (`tab:resiliencia-e2`) y **Matriz de trazabilidad integral (Entrega 2)** (`tab:trazabilidad-e2`), ampliación de **Análisis CAP y PACELC** (`tab:cap-pacelc`) a los siete microservicios de `ADR-003` con consecuencias visibles en pantalla, e incorporación de los riesgos técnicos `R7`–`R10` propios de E2 (`tab:riesgos`).
3. Validación de compilación limpia de `docs/main.tex` (`pdflatex` + `biber`) sin desbordes horizontales (`Overfull \hbox`) ni citas sin resolver, junto con la ejecución completa de las suites `unittest` en `tests/`.

### Decisiones tomadas

| # | Decisión | Responsable | Evidencia / Issue |
|---|---|---|---|
| D29 | Centralizar la verificación cruzada entre OpenAPI, Kong, Docker Compose, `.env.example`, gRPC, esquemas AMQP y `docs/main.tex` en `tests/test_coherencia_arquitectura_e2.py` y consolidar la matriz de resiliencia, trazabilidad, CAP/PACELC (7 servicios) y riesgos `R7`–`R10` en `docs/main.tex`. | Heiner | `tests/test_coherencia_arquitectura_e2.py`, `docs/main.tex` — issue `#37` |

### Problemas resueltos
- Se eliminó la discrepancia residual de `RF-06` en `docs/main.tex` frente al enum `EstadoPostulacion` de `api/openapi.yaml` (`ENVIADA`, `EN_REVISION`, `SELECCIONADA`, `CERRADA`) y se verificó la cobertura completa de rutas REST, redes privadas `internal: true` y esquemas `docs/eventos/*.schema.json`.

### Pendientes para la próxima sesión
- [ ] Ejecutar y verificar las pruebas de integración entre contenedores Docker levantados (`docker compose --profile completo up -d --build`) dentro del Issue `#7`.

---

## Sesión 16 — 04/12/2026

- **Hora:** 18:10 – 22:25
- **Modalidad:** Trabajo técnico incremental en repositorio local (`#39` y `#20`)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Cierre del Issue `#39` (`5383c32`): actualización de portada con docente y paralelo "A", adición de `\usepackage{csquotes}`, tabla concreta de costos de distribuir (`tab:costos-distribucion`), incrustación del diagrama C4 Nivel 3 (`docs/figuras/c4-nivel3-componentes.png`) y alineación exacta de `tab:rutas-gateway` y sus políticas con `gateway/kong.yml` y `gateway/README.md`.
2. Creación y validación (`json.tool` y `jsonschema` `draft/2020-12`) del catálogo de eventos AMQP en `docs/eventos/`: `README.md` y seis esquemas (`oferta_aprobada`, `oferta_cerrada`, `oferta_externa_importada`, `postulacion_registrada`, `postulacion_estado_cambiado` y `auditoria_registrada`) en dos commits incrementales (`487033a`, `a632f45`).
3. Atención a la recomendación personal de E1 incorporando la entrevista y minutos exactos (`E1`–`E4`) dentro de cada historia `RF-01`–`RF-10`, junto con las secciones de **Comunicación asincrónica (RabbitMQ 3.13)** (`tab:eventos-amqp`, Outbox, colas durables y DLQ) y **Seguridad entre servicios y gestión de secretos** (`RS256`, Argon2id, `config.py` *fail-fast* y cero secretos en Git) (`b616e81`).
4. Redacción de la sección **Estrategia de contenerización con Docker** (`tab:contenerizacion-docker`) cruzada con los siete `Dockerfile` *multi-stage*, `gateway/Dockerfile`, `.dockerignore`, `.env.example` y `docker-compose.yml` (17 contenedores, 9 redes con 7 `internal: true`, 10 volúmenes nombrados y arranque por `condition: service_healthy`), cerrando el Issue `#20`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D30 | Publicar los seis contratos de eventos AMQP bajo JSON Schema `draft/2020-12` en `docs/eventos/` alineados a `tests/test_coherencia_arquitectura_e2.py` y cerrar los apartados de comunicación asíncrona, seguridad inter-servicios y contenerización Docker en `docs/main.tex` manteniendo `0 Overfull \hbox`. | Luis Paca | `docs/eventos/*`, `docs/main.tex`, `BITACORA.md` — issues `#39` y `#20` |

### Problemas resueltos
- Se ajustó `producer` en `docs/eventos/auditoria_registrada.schema.json` a `const: "servicio-ofertas"` para satisfacer el validador de envoltura común en `tests/test_coherencia_arquitectura_e2.py` (6/6 esquemas `PASS`).
- Se reemplazaron tokens monolíticos largos por `\path{...}` en las nuevas secciones de `docs/main.tex`, conservando `0` errores, `0` `Overfull \hbox` y `18/18` citas IEEE resueltas.

### Pendientes para la próxima sesión
- [x] Actualizar `docs/hoja_sga.tex` a versión 2.0 (1 sola página, URL sin `.git`) e integrar en `docs/main.tex` la sección de Prueba de Concepto Funcional con las 2 fotografías de diseño, las 4 capturas obligatorias y el tablero GitHub Projects actualizado (`#40`).
- [x] Consolidar tabla de aportes E1+E2, declaración de uso de IA, verificación final de compilación (`docs/main.pdf` y `docs/hoja_sga.pdf`) y cierre de `BITACORA.md` (`Closes #40`).

---

## Sesión 17 — 05/12/2026

- **Hora:** 15:25 – 16:40
- **Modalidad:** Trabajo técnico en repositorio local, pruebas de conformidad `servicio-ofertas`/AMQP y suite E2E contra Kong (`#7`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Implementación de `tests/test_conformidad_ofertas_y_eventos_qa.py` para verificar sin red externa los modelos Pydantic y serializadores de `servicio-ofertas`, las respuestas `ErrorResponse` en vivo (`400`, `401`, `403`, `404`, `405`, `409`, `500`, `503`), los constructores Outbox `oferta_aprobada` / `oferta_cerrada` contra `docs/eventos/*.schema.json` y el esquema SQL `src/servicio_ofertas/esquema.sql`.
2. Implementación de la suite E2E `tests/test_integracion_stack_e2_qa.py` y del verificador CLI `scripts/verificar_stack_e2.py` para validar en vivo contra el stack contenerizado detrás de Kong (`http://localhost:8000`) el rechazo `401` sin token, `/.well-known/jwks.json`, rotación de `refreshToken`, el flujo RBAC completo (`403 GRADUADO` → `201 EMPRESA` → `201 ADMIN` → `200 listado` → `204 cierre`), propagación de `X-Correlation-ID` y rechazo `400` de payloads inválidos.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D31 | Integrar verificación contractual de `servicio-ofertas` + eventos Outbox AMQP (`test_conformidad_ofertas_y_eventos_qa.py`), pruebas E2E contra Kong (`test_integracion_stack_e2_qa.py`) y verificador CLI (`scripts/verificar_stack_e2.py`) con salida estructurada para las capturas obligatorias del API Gateway. | Heiner | `tests/test_conformidad_ofertas_y_eventos_qa.py`, `tests/test_integracion_stack_e2_qa.py`, `scripts/verificar_stack_e2.py` — issue `#7` |

### Problemas resueltos
- Se verificó la conformidad exacta entre `src/servicio_ofertas/` (`esquemas.py`, `errores.py`, `eventos.py`, `esquema.sql`), `api/openapi.yaml` y los esquemas JSON de eventos `oferta.aprobada` y `oferta.cerrada`.
- Se levantó el stack Docker Compose completo y se validaron `5/5` pruebas E2E en vivo contra Kong (`test_integracion_stack_e2_qa.py`), generando las capturas fechadas `evidencias/captura_qa_gateway_sin_token.png`, `evidencias/captura_qa_gateway_con_token.png` y `evidencias/captura_pruebas_e2e_kong.png` (`hp\heiner`, `HP`, `2026-12-05`).

### Pendientes para la próxima sesión
- [x] Consolidar evidencias y hoja SGA en el cierre documental de Entrega 2 (`#40`).

---

## Sesión 18 — 05/12/2026

- **Hora:** 07:25 – 21:05
- **Modalidad:** Cierre documental, integración de evidencias E2 y compilación final (`Closes #40`)
- **Presentes:** Luis Alberto Paca Pilataza (coordinación síncrona con Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera y Heiner Ariel Zambrano Ronquillo)

### Temas tratados
1. Actualización y compilación verificada de `docs/hoja_sga.tex` y `docs/hoja_sga.pdf` a Entrega 2 (`TA-PFC-E2`, versión 2.0, docente y paralelo "A", exactamente 1 sola página y URL completa sin `.git` en una línea, `1eec404`).
2. Integración en `docs/main.tex` de la sección **Prueba de concepto funcional y evidencias de ejecución (Entrega 2)**: bosquejo a mano (`e2_sesion_diseno_01.jpeg`), segunda sesión colaborativa en Discord con los 4 integrantes (`e2_sesion_diseno_02.jpeg`), despliegue `docker compose up` con `14/14` contenedores `healthy` incluyendo `servicio-identidad`, `servicio-perfiles`, `servicio-ofertas` y `servicio-postulaciones` (`captura_docker_healthy.png`), llamadas reales vía Kong con JWT `RS256` (`200`) y sin token (`401 ErrorResponse`), suite E2E en vivo (`captura_pruebas_e2e_kong.png`) y enlace al video oficial de E2 (`https://youtu.be/HctNI_bXYZE`, `a8527e2`).
3. Auditoría integral de coherencia y tipografía de `docs/main.tex` (`359188e`): actualización del Resumen ejecutivo, `OE-02`, `tab:comunicacion` (`ADR-004`) y `tab:cronograma` (Semana 6), corrección de 10 verbos HTTP en `\path{...}`, ajustes de cortes con `\allowbreak` en `tab:descomposicion-microservicios`, `tab:comunicacion` y `tab:eventos-amqp`, URL en una sola línea en la portada y eliminación de muletillas residuales.
4. Actualización de `evidencias/tablero_github_projects.png` con los issues E1 y E2 en `Done` y la planificación de E3 (`#41`–`#43`) en `Todo`, adición de `tab:aportes-e2` con todos los commits e issues reales de E2 de los cuatro integrantes, actualización de la Declaración de uso de IA y compilación limpia definitiva de `docs/main.pdf`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D32 | Cerrar la Entrega 2 (`TA-PFC-E2`, versión 2.0) con `docs/main.pdf` compilado en limpio (`pdflatex -> biber -> pdflatex -> pdflatex`, `0` errores, `0 Overfull \hbox`, `18/18` citas IEEE, +29 páginas nuevas sobre E1), `docs/hoja_sga.pdf` de 1 página (subido por un único integrante al SGA) y tablero actualizado en `evidencias/tablero_github_projects.png`. | Luis Paca / Equipo EJPZ | `docs/main.tex`, `docs/main.pdf`, `docs/hoja_sga.pdf`, `evidencias/tablero_github_projects.png`, `BITACORA.md` — `Closes #40` |

### Problemas resueltos
- Se eliminaron todas las discrepancias residuales de E1 en el documento acumulativo (Resumen ejecutivo, `OE-02`, protocolo Kong→FastAPI en `tab:comunicacion` y fechas de Semana 6 en `tab:cronograma`), garantizando consistencia total con `ADR-003`–`ADR-006`, `gateway/kong.yml` y `docker-compose.yml`.
- Se confirmó la compilación reproducible desde cero con `0` errores, `0` citas indefinidas y `0` desbordes horizontales (`Overfull \hbox`), así como el cumplimiento de `tests/test_referencias_bib.py`.

### Pendientes para la próxima entrega (E3)
- [ ] Implementar la lógica de negocio de los tres servicios reservados en modo `PLACEHOLDER_E3` bajo `--profile completo` (`servicio-ingesta`, `servicio-notificaciones` y `servicio-reportes`).
- [ ] Iniciar las tareas de Entrega 3 asignadas en `Todo` en GitHub Projects (`#41`, `#42` y `#43`).

---

## Sesión 19 — 08/12/2026 (Inicio de Práctica Experimental `GA-SUM-03 / PE-U2`)

- **Hora:** 21:55 – 23:10
- **Modalidad:** Reunión virtual de planificación del equipo y trabajo técnico en repositorio local
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo y Luis Alberto Paca Pilataza

### Temas tratados
1. Revisión de las observaciones del docente en `TA-PFC-E2` y planificación de la práctica `GA-SUM-03 / PE-U2` sobre el repositorio oficial del PFC, acordando trabajo diario progresivo desde hoy martes `08/12` y registro en esta bitácora al cierre de cada jornada.
2. Definición de `servicio-ofertas` como microservicio principal para la demostración y los experimentos, y acuerdo de las columnas exactas de `data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv` para su procesamiento automático en `analysis/`.
3. Optimización de `src/servicio_ofertas/Dockerfile` (imagen oficial con versión fija `python:3.12.8-slim-bookworm`, copia previa de `requirements.txt` para conservar la caché de capas, usuario `appuser` `10001` y verificación de salud), creación de `src/servicio_ofertas/Dockerfile.single` para el experimento B1 y actualización de `.dockerignore` (commit `8d14970`).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D33 | Distribuir sin traslape de archivos los tres experimentos y el análisis reproducible: B1 e infraestructura Docker/Portainer (Jeremy), B2 y manejo `503` del servicio con contrato en `docs/api/` (Kenny), B3 y colección de Postman automatizada (Heiner), y scripts de `analysis/`, `SHA256SUMS`, diagrama e informe en `docs/` (Luis Paca). | Todo el equipo | `BITACORA.md` |
| D34 | Separar la copia de `requirements.txt` del código fuente en `src/servicio_ofertas/Dockerfile` e incorporar `Dockerfile.single` sobre `python:3.12.8-bookworm` para comparar construcción en una y varias etapas en igualdad de condiciones. | Jeremy | `src/servicio_ofertas/Dockerfile`, `src/servicio_ofertas/Dockerfile.single`, `src/servicio_ofertas/.dockerignore` — commit `8d14970` |

### Problemas resueltos
- En el `Dockerfile` previo de `servicio-ofertas` se copiaba toda la carpeta del servicio antes de ejecutar `pip install`, lo que invalidaba la capa de dependencias ante cualquier cambio de una línea en `app.py`; al copiar primero solo `requirements.txt` quedó corregida la reutilización de caché para B1.
- Se verificó con `docker build` local el arranque e importación de ambas variantes bajo `UID 10001` (`appuser`), pasando el tamaño de `1,59 GB` en una etapa a `305 MB` en varias etapas con un contexto de construcción de `44,86 kB`.

### Pendientes para la próxima sesión (09/12/2026)
- [ ] Integrar `portainer` en `docker-compose.yml`, retirar `container_name` de `servicio-ofertas` para habilitar `--scale servicio-ofertas=3` y ajustar la resolución DNS en Kong (Jeremy).
- [ ] Ajustar la captura de `PoolTimeout` hacia respuesta `503` en `servicio-ofertas`, sincronizar `docs/api/openapi.yaml` y revisar `.env.example` (Kenny).
- [ ] Publicar en `docs/api/` la colección de Postman actualizada con pruebas automáticas y verificación de rechazo `401` sin token (Heiner).
- [ ] Formular objetivos e hipótesis previas en `docs/informe_pe_u2.tex` y programar `analysis/generar_resultados.py` junto con `experimentos/auditar_entorno_hashes.py` (Luis Paca).

---

## Sesión 20 — 09/12/2026 (Estructura IEEE, hipótesis aprobadas y bibliografía 2022–2026 de `GA-SUM-03 / PE-U2`)

- **Hora:** 18:17 – 21:17 (3 horas)
- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Auditoría técnica de solo lectura del repositorio sincronizado con `origin/main` en `f8b59e9`, comprobando la estructura de `docker-compose.yml`, `gateway/kong.yml`, `src/servicio_ofertas/`, las entregas previas (`FORM-TL-02` y `FORM-TL-03` / `GA-TL-03/`), la disponibilidad local de herramientas (`Git`, `Python 3.12.10`, `Matplotlib 3.11.2`, `Docker`, `pdflatex`, `biber`) y la inexistencia de datos experimentales formales en `data/`.
2. Creación y revisión bibliográfica estricta de `docs/referencias_pe_u2.bib` en el período `2022–2026` (sin modificar `docs/referencias.bib` de E1/E2): se conservaron 6 artículos verificados (`blinowski2022`, `ramasamy2023hacm`, `monteiro2023observability`, `haindl2024security`, `yu2025fault`, `zheng2026tolerance`) y se sustituyeron las 3 referencias de `2021` (`waseem2021`, `aksakalli2021`, `laranjeiro2021rest`) por 3 artículos de revistas indexadas verificados individualmente mediante `https://doi.org/`, Crossref y editoriales oficiales: `rosa2025docker` (*Empirical Software Engineering*, 2025), `xie2024pbscaler` (*IEEE Trans. Services Computing*, 2024) y `zhang2026failure` (*ACM TOSEM*, 2026).
3. Estructuración de `docs/informe_pe_u2.tex` con las 12 secciones de la rúbrica en estilo IEEE (`biblatex`/`biber`), conservando los umbrales originales de `H1`, `H2` y `H3`, registrando la cronología real respecto a la comprobación preliminar de la Sesión 19, documentando la amenaza a la validez interna en B1 por imágenes base distintas (`slim-bookworm` frente a `bookworm`) con respaldo en `rosa2025docker`, alineando objetivos y protocolo experimental a los encabezados oficiales de `data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv`, y verificando la pertinencia semántica de cada cita.
4. Compilación preliminar de `docs/informe_pe_u2.pdf` (`pdflatex` + `biber` × 4 pasadas) verificando `0` errores, `0` citas indefinidas, `0` desbordes horizontales (`Overfull \hbox`), ausencia de referencias anteriores a `2022` y compatibilidad intacta con `tests/test_referencias_bib.py` sobre la Entrega 2.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D35 | Mantener `docs/referencias_pe_u2.bib` independiente de `docs/referencias.bib` con 9 artículos indexados exclusivamente del período `2022–2026` (0 referencias anteriores a 2022), alinear `docs/informe_pe_u2.tex` a los encabezados CSV acordados sin alterarlos unilateralmente y registrar las evidencias complementarias requeridas para `H2` (`503` y esquema `ErrorResponse`) y `H3` (`errores_pct` frente a `HTTP 5xx`) como propuestas de coordinación con el equipo. | Luis Paca | `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `docs/referencias_pe_u2.bib`, `BITACORA.md` |

### Problemas resueltos
- Se eliminó el riesgo de observaciones por antigüedad en las tres referencias de `2021` sustituyéndolas por artículos indexados `2024–2026` verificados contra Crossref y sus editoriales oficiales, y se evitó romper la validación `1:1` entre `docs/main.tex` y `docs/referencias.bib`.
- Se identificaron y documentaron como puntos pendientes de coordinación cinco condiciones técnicas relevantes antes de ejecutar B2 y B3: captura de `PoolTimeout` hacia `503` en `src/servicio_ofertas/errores.py`, ventana `--interval=10s` del `HEALTHCHECK` y uso de `docker kill` con `restart: unless-stopped`, evidencia complementaria para el tiempo de respuesta `503`, ajuste de `RATE_LIMIT_AUTH_PER_MIN` en Kong y verificación del balanceo DNS y desglose de `errores_pct` frente a `HTTP 5xx`.

### Pendientes para el siguiente avance (09/12/2026 — Commit 2)
- [ ] Implementar `analysis/generar_resultados.py` compatible con los encabezados oficiales de `data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv`, y `experimentos/auditar_entorno_hashes.py`, validándolos localmente sin fabricar datos experimentales.

---

## Sesión 21 — 09/12/2026 (Scripts de análisis estadístico, gráficos y auditoría SHA-256 — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, segundo avance del `09/12/2026`)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Implementación de `analysis/generar_resultados.py` con biblioteca estándar (`pathlib`, `csv`, `statistics`, `math`, `argparse`) y `matplotlib` (`Agg`), alineado a los encabezados oficiales de `data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv`. El script valida estrictamente antes de escribir salidas: presencia obligatoria de variantes `single-stage` y `multi-stage` (≥ 3 repeticiones cada una) en B1; presencia de los dos escenarios obligatorios (detención de `bd-ofertas` y muerte abrupta/reinicio del proceso principal, con ≥ 5 repeticiones cada uno) en B2; y comparación de 1 frente a 3 réplicas (≥ 3 repeticiones, ≥ 500 solicitudes, ≥ 20 clientes y avisos ante desviaciones respecto a 600 solicitudes o 20 clientes) en B3, usando `statistics.stdev` muestral y sin equiparar `errores_pct` a errores exclusivamente `HTTP 5xx`.
2. Implementación de `experimentos/auditar_entorno_hashes.py` con tres modos (`--entorno`, `--generar-sha256` y `--verificar-sha256`): inventario real del equipo sin lectura de `.env` ni secretos, detección segura de Docker detenido, cálculo binario `SHA-256` exclusivamente para los tres CSV oficiales en formato estándar de dos espacios, bloqueo de sobrescritura silenciosa (`--forzar`) y verificación `OK`/`ERROR`/`FALTANTE` con códigos de salida automatizables.
3. Ejecución de pruebas locales obligatorias (`py_compile`, `--help`, `--entorno`, ejecución desde CMD de Windows y comportamiento sin CSV reales) y pruebas unitarias controladas con datos sintéticos en un directorio temporal externo al repositorio eliminado al finalizar, confirmando cero artefactos sintéticos y ausencia de `data/SHA256SUMS` definitivo en el repositorio.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D36 | Exigir validación atómica y semántica en `analysis/generar_resultados.py` (variantes `single-stage`/`multi-stage` en B1, dos escenarios obligatorios con 5 repeticiones en B2 y 1 frente a 3 réplicas con advertencias de carga en B3) y restringir `experimentos/auditar_entorno_hashes.py` a los tres CSV oficiales sin generar `data/SHA256SUMS` definitivo hasta disponer de los datos reales. | Luis Paca | `analysis/generar_resultados.py`, `experimentos/auditar_entorno_hashes.py` |

### Problemas resueltos
- Se aseguró la salida UTF-8 sin errores desde CMD de Windows y el manejo controlado del estado detenido del daemon de Docker en `--entorno`.
- Se confirmó en pruebas aisladas el rechazo de variantes genéricas en B1, escenarios incompletos en B2, encabezados alterados, `NaN`, negativos, duplicados y alteraciones de un solo byte en la verificación `SHA-256`.

### Pendientes para la próxima sesión (10/12/2026)
- [ ] Elaborar el diagrama de despliegue y avanzar la documentación técnica prevista para el jueves `10/12/2026` conforme al cronograma de `GA-SUM-03 / PE-U2`.
- [ ] Ejecutar `analysis/generar_resultados.py` y generar/verificar `data/SHA256SUMS` una vez que estén disponibles los tres archivos CSV reales (`data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv`).

---

## Sesión 22 — 10/12/2026 (Diagrama de despliegue, arquitectura, implementación, OpenAPI y protocolo experimental — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, tercer avance del `10/12/2026`)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Auditoría de commits previos y estado del repositorio:** comprobación en solo lectura del repositorio sincronizado en `origin/main` (`000440c`), confirmando la publicación de los dos commits previos (`c2ba9fd` y `7ecc8e3`) y revisando los nuevos aportes del equipo (`7945fa4`, `b18d9b6`, `c2b2137` y `44dfde8`), verificando que aún no existen los CSV experimentales reales en `data/` ni `data/SHA256SUMS`.
2. **Elaboración, simplificación visual y exportación del diagrama de despliegue:** diseño en `docs/diagramas/arquitectura_pe_u2.drawio` (53 elementos y 27 conexiones ortogonales) del despliegue real contrastado contra `docker-compose.yml`, `gateway/kong.yml` y `src/servicio_ofertas/Dockerfile` (subconjunto PE-U2, escalado `1` ↔ `3` réplicas de `servicio-ofertas`, servicios activos de E2, servicios `PLACEHOLDER_E3` bajo `--profile completo`, redes `net_edge`, `net_servicios` y 7 redes `internal: true`, y volúmenes `rw`/`:ro`); posterior simplificación a una paleta sobria de cinco categorías, corrección de superposiciones de etiquetas (`HTTP :8000`, título `SUT PE-U2`, `jwt_public.pem (:ro)`, `TCP :5432` sobre `net_db_ofertas`, cilindros de volúmenes y `gRPC :50051`) y exportación manual en modo claro realizada por el autor en `docs/figuras/arquitectura_pe_u2.png` (`4084 × 2972 px`).
3. **Documentación de arquitectura, implementación, OpenAPI y protocolo experimental:** actualización de `docs/informe_pe_u2.tex` (versión 0.2) incorporando el diagrama definitivo en página horizontal (`pdflscape`), tablas de contenedores, redes y volúmenes, análisis línea por línea con fragmentos literales de `src/servicio_ofertas/Dockerfile`, `docker-compose.yml`, `gateway/kong.yml` y `gateway/Dockerfile`, tabla de correspondencia estática entre `src/servicio_ofertas/`, `docs/api/openapi.yaml` y `FORM-TL-03` (diferenciando inspección estática de pruebas Postman en vivo), y protocolo experimental con el inventario real de esta estación obtenido mediante `python experimentos/auditar_entorno_hashes.py --entorno` (sin atribuir estas características a los equipos de B1, B2 y B3).
4. **Compilación y verificaciones finales:** compilación en cuatro pasadas (`pdflatex` + `biber`) de `docs/informe_pe_u2.pdf` verificando `0` errores, `0` citas indefinidas, `0` referencias indefinidas, `0 Overfull \hbox`, revisión visual completa de las páginas del PDF (incluida la página horizontal del diagrama), preservación de las nueve referencias `2022–2026` y regresión limpia de `tests/test_referencias_bib.py`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D37 | Consolidar el diagrama de despliegue simplificado a cinco categorías (`docs/diagramas/arquitectura_pe_u2.drawio` y exportación manual `docs/figuras/arquitectura_pe_u2.png` de `4084 × 2972 px`), incrustarlo en página horizontal dentro de `docs/informe_pe_u2.tex` (v0.2) junto con el análisis de `Dockerfile`/`docker-compose.yml`/`kong.yml`, la tabla de correspondencia OpenAPI y el protocolo experimental auditado, manteniendo explícitamente separada la inspección estática de la ejecución en vivo pendiente. | Luis Paca | `docs/diagramas/arquitectura_pe_u2.drawio`, `docs/figuras/arquitectura_pe_u2.png`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `BITACORA.md` |

### Problemas resueltos
- Se redujo la saturación cromática inicial del diagrama a cinco tonos suaves con fondo blanco (`background="#FFFFFF"`) y se ajustaron las holguras de etiquetas y cilindros tras inspeccionar una primera exportación en modo oscuro (`1024 × 710 px`), logrando una exportación manual definitiva en modo claro de `4084 × 2972 px` plenamente legible en página horizontal.
- Se documentaron sin alterar archivos de compañeros las observaciones abiertas para coordinación previa a B2/B3 (`RATE_LIMIT_AUTH_PER_MIN=100`, ventana `--interval=10s` del `HEALTHCHECK`, evidencias complementarias para latencia `503` y desglose `5xx`, discrepancia menor de `JWT_PRIVATE_KEY_PATH` en `.env.example`, `X-Replica-Host` en `cors.exposed_headers` y cobertura de `POST /revisiones` en la colección Postman).

### Pendientes para el viernes 11/12/2026
- [ ] Recibir los CSV experimentales reales (`data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv`) junto con los inventarios `--entorno` de los equipos donde se ejecuten B1, B2 y B3 y las evidencias/capturas en vivo (Portainer y Postman).
- [ ] Ejecutar `analysis/generar_resultados.py` para generar automáticamente las tablas LaTeX (`docs/tablas/`) y gráficos (`analysis/` y `docs/figuras/`), y generar/verificar `data/SHA256SUMS` mediante `experimentos/auditar_entorno_hashes.py`.
- [ ] Integrar en `docs/informe_pe_u2.tex` los resultados reales, la discusión crítica y las conclusiones cuantificadas de `H1`, `H2` y `H3`.

---

## Sesión 23 — 09/12/2026 (Colección y entorno Postman automatizados para el sistema contenerizado — `GA-SUM-03 / PE-U2`)

- **Hora:** 21:30 – 22:45
- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Actualización de `docs/api/bolsa_uteq_pe_u2.postman_collection.json` y `docs/api/bolsa_uteq_pe_u2.postman_environment.json` apuntando al sistema contenerizado en `http://localhost:8000` (Kong API Gateway, `servicio-identidad` y `servicio-ofertas`).
2. Incorporación de 9 peticiones ordenadas para el *Collection Runner* con pruebas automáticas (`pm.test`): rechazo `401 Unauthorized` sin token JWT verificando los 7 campos de `ErrorResponse`, inicio de sesión `RS256` guardando `accessToken` y `refreshToken` en el entorno, ciclo CRUD completo de ofertas (`POST 201`, `GET` listado paginado `200`, `GET` detalle `200`, `PUT 200`, `DELETE 204`) y pruebas negativas (`400 Bad Request` y `409 Conflict` sobre vacante cerrada), además de verificar `X-Correlation-ID` y `X-Replica-Host`.
3. Validación estricta de esquemas contra `LoginRequest` y `OfertaRequest` en `api/openapi.yaml` (`jsonschema`) y uso exclusivo de credenciales de plantilla de `.env.example` (`CHANGE_ME_*`).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D38 | Publicar la colección y el entorno Postman `PE-U2` en `docs/api/` con 9 peticiones automatizadas, cobertura CRUD completa de `servicio-ofertas`, caso obligatorio `401` sin token y validación de esquemas alineada al contrato vigente de `api/openapi.yaml`. | Heiner | `docs/api/bolsa_uteq_pe_u2.postman_collection.json`, `docs/api/bolsa_uteq_pe_u2.postman_environment.json` — commit `c2b2137` |

### Problemas resueltos
- Se depuraron los campos heredados de `GA-TL-03` (`salarioReferencial`, `vacantesDisponibles`, `correoContacto`) que ya no forman parte de `OfertaRequest` (`extra="forbid"`) en `src/servicio_ofertas/esquemas.py` y `docs/api/openapi.yaml`, asegurando 0 fallos de validación contractual.

### Pendientes para la próxima sesión (10/12/2026)
- [ ] Implementar el script `experimentos/b3_escalado.py` para automatizar las corridas de escalado horizontal (1 frente a 3 réplicas).

---

## Sesión 24 — 10/12/2026 (Implementación del script del experimento B3: carga concurrente y orquestación Docker 1–3 réplicas — `GA-SUM-03 / PE-U2`)

- **Hora:** 12:15 – 14:50
- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Implementación del núcleo de carga concurrente en `experimentos/b3_escalado.py` (motor multihilo con `httpx` y soporte opcional para `hey -o csv`), cálculo de latencia media, percentil 95 (`p95`) por interpolación lineal, rendimiento (`RPS`), porcentaje de errores con desglose de códigos HTTP y escritura exacta al formato de `data/b3_escalado.csv` (commit `0eb8501`).
2. Incorporación de la orquestación con Docker Compose (`1` y `3` réplicas de `servicio-ofertas` esperando estado `running` y `healthy`), control previo de límite de tasa en Kong (`X-RateLimit-Limit-Minute`), siembra automática de ofertas `APROBADA` en `bd-ofertas`, verificación de reparto real por `X-Replica-Host` (con recarga suave de Kong ante caché DNS) y fase de calentamiento descartada.
3. Ejecución de pruebas fuera de línea (`py -3.12 experimentos/b3_escalado.py --verificar`), simulación concurrente de 20 hilos contra servidor HTTP/1.1 (`0,0 %` de errores y reparto equitativo entre 3 réplicas) y verificación de compatibilidad del CSV frente a `procesar_b3` de `analysis/generar_resultados.py`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D39 | Dividir la entrega de `experimentos/b3_escalado.py` en dos hitos incrementales (núcleo de carga/exportación CSV y orquestación Docker 1–3 réplicas con verificación de `X-Replica-Host` y control previo de límite `429`), manteniendo compatibilidad exacta con `analysis/generar_resultados.py`. | Heiner | `experimentos/b3_escalado.py` — commit `0eb8501` y actualización de orquestación del `10/12/2026` |

### Problemas resueltos
- Se ajustó la prueba local en Windows (`HTTP/1.1`, `Connection: close` y `request_queue_size = 64`) para validar 20 clientes simultáneos sin descartes de cola TCP, confirmando `0,0 %` de errores y compatibilidad directa con `procesar_b3`.

### Pendientes para la próxima sesión
- [ ] Levantar Docker Desktop con `RATE_LIMIT_AUTH_PER_MIN=20000` temporal en `.env`, ejecutar `experimentos/b3_escalado.py` para generar `data/b3_escalado.csv` real y tomar las capturas `ev05_heiner_b3_carga_replicas.png` y `ev06_heiner_postman_tests_ok.png`.
- [ ] Redactar `docs/seccion_discusion_pe_u2.tex` una vez publicados los CSV de B1, B2 y B3.

---

## Sesión 25 — 11/12/2026 (Evidencia personal de despliegue reproducible desde clon limpio — `GA-SUM-03 / PE-U2`)

- **Hora final observada en evidencia principal:** 09:48 (11/12/2026)
- **Modalidad:** Práctica individual de verificación de reproducibilidad en equipo local Windows (`DESKTOP-OSLA9DF`, usuario `desktop-osla9df\junior25`)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Preparación del entorno y verificación de estado inicial limpio:** se verificó la activación del motor de Docker Desktop y se comprobó mediante `docker ps -a --filter "name=bolsa-"` y `docker volume ls --filter "name=bolsa-uteq"` la ausencia de contenedores y volúmenes previos del proyecto en la estación local.
2. **Clonación limpia y validación de configuración:** se creó la carpeta temporal independiente `C:\temp_pe_u2_clon`, se clonó desde GitHub el repositorio grupal en `C:\temp_pe_u2_clon\bolsa-uteq-clon` sobre el commit exacto `eb689f3` (`eb689f3c66d238661353d40dbc5f92fdbbae5a74`), se verificó mediante `git status` la rama `main` con árbol de trabajo limpio (`working tree clean`), se generó `.env` a partir de `.env.example` sin exponer credenciales y se validó el descriptor de orquestación con `docker compose config --quiet` (código de salida `0`).
3. **Construcción, despliegue y comprobación de salud de los 15 contenedores:** se ejecutó `docker compose up -d --build`, observándose la descarga (`Pulled`) de 4 imágenes base (`postgres:16-alpine`, `portainer/portainer-ce:2.21.5-alpine`, `redis:7-alpine`, `rabbitmq:3.13-management-alpine`), la construcción (`Built`) de 5 imágenes propias (`kong-gateway`, `servicio-identidad`, `servicio-perfiles`, `servicio-ofertas`, `servicio-postulaciones`), la creación (`Created`) de 9 redes Docker y 11 volúmenes nombrados y el arranque (`Started`/`Healthy`) de los contenedores. Mediante `whoami`, `hostname`, `date /t`, `time /t` (`09:48` del `11/12/2026`) y `docker compose ps` se verificaron los **15 contenedores en estado `healthy`** (7 bases de datos PostgreSQL 16, 4 microservicios implementados, Kong Gateway, Redis, RabbitMQ y Portainer).
4. **Registro de evidencias reales:** se incorporaron en el repositorio principal la evidencia obligatoria `docs/figuras/evidencias_pe_u2/ev07_luis_clon_limpio_cmd.png` y las dos evidencias complementarias `docs/figuras/evidencias_pe_u2/ev07a_luis_clon_preparacion.png` y `docs/figuras/evidencias_pe_u2/ev07b_luis_construccion_despliegue.png`. Se dejó constancia de que esta verificación corresponde a la reproducibilidad del despliegue base desde cero y no a la ejecución de los experimentos B1, B2 y B3.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D40 | Reorganizar el orden de los avances del `11/12/2026` ante la ausencia pendiente de `data/b2_fallos.csv` y `data/b3_escalado.csv`, publicando primero la evidencia personal de despliegue reproducible desde un clon limpio (`eb689f3`, 15 contenedores `healthy`) y postergando la generación de tablas, gráficos y `data/SHA256SUMS` hasta contar con los tres CSV experimentales reales. | Luis Paca | `docs/figuras/evidencias_pe_u2/ev07_luis_clon_limpio_cmd.png`, `docs/figuras/evidencias_pe_u2/ev07a_luis_clon_preparacion.png`, `docs/figuras/evidencias_pe_u2/ev07b_luis_construccion_despliegue.png`, `BITACORA.md` |

### Pendientes para los siguientes avances del 11/12/2026 (Commits 5 y 6)
- [ ] Al publicarse `data/b2_fallos.csv` (Kenny) y `data/b3_escalado.csv` (Heiner), ejecutar `python analysis/generar_resultados.py`, generar y verificar `data/SHA256SUMS` y capturar la segunda evidencia personal de verificación analítica/SHA-256 (Commit 5).
- [ ] Integrar los resultados reales, la discusión (`docs/seccion_discusion_pe_u2.tex`), las conclusiones cuantificadas, las evidencias y la actualización de `README.md` en el informe definitivo `docs/informe_pe_u2.pdf` (Commit 6).

---

## Sesión 26 — 11/12/2026 (Ejecución real del experimento B3, verificación Postman en vivo y evidencias — `GA-SUM-03 / PE-U2`)

- **Hora:** 15:00 – 18:00 y 20:00 – 20:35 *(pausa intermedia entre 18:00 y 20:00 por corte de suministro eléctrico)*
- **Modalidad:** Ejecución experimental en equipo local Windows (`HP`, usuario `hp\heiner`) con Docker Desktop `29.6.1` y Postman
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. **Auditoría del entorno y levantamiento completo del despliegue:** registro del entorno real mediante `python experimentos/auditar_entorno_hashes.py --entorno` (`Windows 11`, `12th Gen Intel(R) Core(TM) i7-1255U`, `12` núcleos lógicos, `15.68 GB` RAM, `Docker 29.6.1`, `Docker Compose v5.2.0`), ajuste temporal de `RATE_LIMIT_AUTH_PER_MIN=20000` en el `.env` local (restaurado a `100` al concluir las pruebas) y despliegue saludable de los `17` contenedores en `docker compose up -d --build`.
2. **Corrección de sonda DNS en `experimentos/b3_escalado.py` y ejecución oficial de B3:** se detectó que, al escalar de `3` a `1` réplica, la caché DNS de Kong retenía direcciones previas generando `502`/`504`; se reforzó `verificar_reparto_replicas` en `experimentos/b3_escalado.py` para exigir `0` errores HTTP y recargar Kong cuando exista caché obsoleta. Con la corrección aplicada se obtuvieron las `6` corridas oficiales (`600` solicitudes, `20` clientes simultáneos, `0,00 %` de errores en ambos niveles):
   - `1` réplica (`n=3`): latencia media `122,01 ± 17,11 ms`, media `p95` `199,18 ± 59,46 ms`, rendimiento `114,91 ± 12,50 RPS`, errores `0,00 %`.
   - `3` réplicas (`n=3`, reparto `~200/200/200` por contenedor en `X-Replica-Host`): latencia media `120,25 ± 15,14 ms`, media `p95` `260,89 ± 44,21 ms`, rendimiento `106,66 ± 4,78 RPS`, errores `0,00 %`.
3. **Validación automática de Postman (`Collection Runner`) y archivo crudo:** verificación completa en vivo de `docs/api/bolsa_uteq_pe_u2.postman_collection.json` contra `http://localhost:8000` con `34/34` aserciones aprobadas (`Failed: 0`, `Errors: 0`) y validación del CSV crudo mediante `analysis/generar_resultados.py --experimentos B3 --solo-validar`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D41 | Reforzar `verificar_reparto_replicas` en `experimentos/b3_escalado.py` para exigir `0` errores HTTP y limpiar caché DNS de Kong al escalar entre `1` y `3` réplicas, y publicar el CSV crudo `data/b3_escalado.csv` junto con las capturas fechadas `ev05_heiner_b3_carga_replicas.png` y `ev06_heiner_postman_tests_ok.png`. | Heiner | `experimentos/b3_escalado.py`, `data/b3_escalado.csv`, `docs/figuras/evidencias_pe_u2/ev05_heiner_b3_carga_replicas.png`, `docs/figuras/evidencias_pe_u2/ev06_heiner_postman_tests_ok.png` |

### Problemas resueltos
- Se eliminó la contaminación por caché DNS de Kong al reducir réplicas (`3 → 1`) exigiendo verificación `HTTP 200` limpia en `X-Replica-Host` y recarga declarativa automática de Kong antes de las mediciones, pasando de `66,67 %` de errores `502`/`504` a `0,00 %` en todas las corridas.
- Se verificó la compatibilidad exacta de `data/b3_escalado.csv` con `analysis/generar_resultados.py` sin editar ninguna celda manualmente y se restauró `RATE_LIMIT_AUTH_PER_MIN=100` en `.env` local.

### Pendientes para el cierre de la jornada
- [ ] Redactar `docs/seccion_discusion_pe_u2.tex` con el contraste de hipótesis B1–B3, decisiones para el PFC y amenazas a la validez una vez publicado `data/b2_fallos.csv`.

---

## Sesión 27 — 11/12/2026 (Documentación PE-U2 en README, integración de evidencias, entorno B1 y observaciones metodológicas — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, segundo avance documental del `11/12/2026`, reorganizado ante la ausencia pendiente de los CSV de B2 y B3)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Verificación inicial y reorganización de avances:** se comprobó en solo lectura la sincronización del repositorio (`HEAD` y `origin/main` en `7ce5837`, árbol limpio) y la disponibilidad actual de insumos experimentales (`data/b1_multistage.csv` publicado en `4f796be`; `data/b2_fallos.csv`, `data/b3_escalado.csv` y `docs/seccion_discusion_pe_u2.tex` aún pendientes). En consecuencia, se reorganizó el quinto avance para completar la documentación técnica, las evidencias publicadas y el entorno de B1, reservando el procesamiento conjunto de los tres CSV, tablas/gráficos finales, `data/SHA256SUMS`, `EV08` y conclusiones cuantificadas para el Commit 6.
2. **Actualización formal de `README.md`:** se preservó íntegramente la documentación de entregas anteriores y se incorporó el apartado completo de `GA-SUM-03 / PE-U2` (objetivo, arquitectura y enlaces al diagrama editable/exportado, distribución de los 15 contenedores base, requisitos y dependencias verificadas, procedimiento paso a paso desde clon limpio y detención sin eliminar volúmenes, comandos exactos de `b1_multistage.py`, `b2_fallos.py`, `b3_escalado.py`, `generar_resultados.py` y `auditar_entorno_hashes.py`, contrato OpenAPI y colección Postman, compilación LaTeX, estructura de directorios y tabla de las seis evidencias disponibles), distinguiendo los procedimientos documentados de las actividades ya ejecutadas.
3. **Incorporación del entorno B1 e integración de las seis evidencias reales en `docs/informe_pe_u2.tex`:** se actualizó la Tabla 5 (`tab:entorno-auditado`) separando las cuatro estaciones de trabajo e incorporando los datos del equipo B1 compartidos por Luis Jeremy Jaramillo Acosta mediante captura de pantalla de su asistente reportando `experimentos/auditar_entorno_hashes.py --entorno` (Windows 11 `10.0.26200`, AMD Ryzen 7 7435HS de 16 núcleos lógicos, `15.82 GB` RAM, Python `3.14.5`, Docker `29.9.3` y Docker Compose `v5.7.0`), declarando explícitamente su procedencia y manteniendo pendientes las estaciones de B2 y B3. Asimismo, se integraron con numeración, etiquetas, explicación y atribución las seis capturas publicadas (`EV01`, `EV02a` y `EV07` en la Sección 2.5 junto con la documentación de la práctica de clon limpio sobre `eb689f3`; `EV02b` en la Sección 4.3; y `EV07a`/`EV07b` en el Anexo A).
4. **Identificación de limitaciones y observaciones metodológicas de B1 y B2:** se conservaron íntegras las hipótesis `H1`–`H3` y sus umbrales originales, dejando registradas en el informe las limitaciones de B1 (diferencia entre imágenes base `bookworm` y `slim-bookworm`, posible dispersión por descargas iniciales en la primera compilación sin caché y convención `MB` decimal en `docker images` frente a `MiB` binario en `data/b1_multistage.csv`) y la observación técnica abierta en B2 (inconsistencia entre referencias previas a `docker kill` y el envío interno de `SIGKILL` al `PID 1` en `experimentos/b2_fallos.py`, manteniendo el mecanismo pendiente de validación experimental por Kenny España y reservando su corrección definitiva y la distinción `SIGTERM` frente a `SIGKILL` para el Commit 6).
5. **Actualización de tabla de aportes, declaración de IA y compilación del informe:** se actualizó la tabla de aportes (`tab:aportes-pe-u2`) con los 17 commits técnicos reales publicados al `11/12/2026` (excluyendo *merges*, incorporando los cuatro avances previos `c2ba9fd`, `7ecc8e3`, `1c8abeb` y `7ce5837` sin anticipar hashes futuros), se actualizó la declaración de uso de IA y se recompiló `docs/informe_pe_u2.pdf` en cuatro pasadas (`pdflatex` + `biber`) con verificación visual de las páginas nuevas y modificadas.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D42 | Reorganizar el quinto avance (`Commit 5`) para incorporar la documentación de `GA-SUM-03 / PE-U2` en `README.md`, las especificaciones del equipo B1 de Jeremy con procedencia declarada, las seis evidencias reales publicadas, la documentación de reproducibilidad desde clon limpio, las observaciones metodológicas de B1/B2 y la tabla de aportes actualizada en `docs/informe_pe_u2.pdf`, reservando para el `Commit 6` el procesamiento estadístico conjunto de los tres CSV, tablas/gráficos finales, `data/SHA256SUMS`, `EV08`, la discusión de Heiner, el ajuste definitivo del protocolo B2 y las conclusiones cuantificadas. | Luis Paca | `README.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `BITACORA.md` |

### Problemas resueltos
- Se aseguró la separación estricta entre las cuatro estaciones de trabajo en `tab:entorno-auditado` sin reutilizar especificaciones de un integrante para otro y declarando la fuente exacta de los datos de Jeremy.
- Se documentó con rigor la inconsistencia técnica detectada en el mecanismo de inyección de fallos de B2 sin alterar el script de Kenny ni afirmar mecanismos no validados en ejecución real.

### Pendientes para el Commit 6 (cierre experimental)
- [ ] Recibir `data/b2_fallos.csv`, evidencias `EV03`–`EV04`, validación definitiva del mecanismo de fallo B2 y datos `--entorno` de la estación de Kenny España.
- [ ] Recibir `data/b3_escalado.csv`, evidencias `EV05`–`EV06`, `docs/seccion_discusion_pe_u2.tex` y datos `--entorno` de la estación de Heiner Zambrano.
- [ ] Ejecutar `python analysis/generar_resultados.py`, generar y verificar `data/SHA256SUMS`, obtener la evidencia personal `EV08`, integrar resultados reales, discusión, corrección definitiva de B2 y conclusiones cuantificadas en `docs/informe_pe_u2.pdf`.

---

## Sesión 28 — 11/12/2026 (Integración de resultados reales de B3, evidencias EV05/EV06, entorno de Heiner y trazabilidad post-merge — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, tercer avance del `11/12/2026`, Commit 6 intermedio previo al cierre experimental con B2 en Commit 7)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Verificación inicial posterior a la resolución del conflicto de `BITACORA.md`:** se comprobó en solo lectura la sincronización del repositorio (`HEAD` y `origin/main` en `9f36dc6`, árbol limpio), confirmando la publicación del Commit 5 (`1b096ea`), la conservación de las 27 sesiones y 42 decisiones sin marcadores de conflicto y la disponibilidad de `data/b1_multistage.csv` (`4f796be`) y `data/b3_escalado.csv` (`ff831ae`), permaneciendo pendientes `data/b2_fallos.csv` (Kenny España) y `docs/seccion_discusion_pe_u2.tex` (Heiner Zambrano).
2. **Incorporación del entorno real de Heiner e integración de `EV05` y `EV06`:** se completó la Estación 4 de la Tabla 5 (`tab:entorno-auditado`) en `docs/informe_pe_u2.tex` con los datos reportados por Heiner Ariel Zambrano Ronquillo en la Sesión 26 (`Windows 11`, `12th Gen Intel(R) Core(TM) i7-1255U` de 12 núcleos lógicos, `15.68 GB` RAM, equipo `HP`, usuario `hp\heiner`, `Docker 29.6.1`, `Docker Compose v5.2.0`), declarando su procedencia y sin estimar la versión de Python ni la compilación exacta de Windows no transcritas. Se integraron intactas las evidencias `EV06` en la Sección 3.3 (*Collection Runner* de Postman: `34/34` aserciones aprobadas, `0` fallos, `0` errores) y `EV05` en la Sección 5.3 (dejando constancia de la limitación formal de ausencia de barra de tareas de Windows en `EV05`).
3. **Verificación y documentación de los resultados parciales de B3:** se contrastaron directamente los registros de `data/b3_escalado.csv` y `EV05` (`600` solicitudes, `20` clientes, `3` repeticiones por nivel; `1` réplica: latencia media `122,01 ± 17,11 ms`, media de `p95` por repetición `199,18 ± 59,46 ms`, `114,91 ± 12,50 RPS`, `0 %` errores; `3` réplicas: latencia media `120,25 ± 15,14 ms`, media de `p95` por repetición `260,89 ± 44,21 ms`, `106,66 ± 4,78 RPS`, `0 %` errores; reducción de latencia media `≈ 1,44 %`, incremento de media `p95` `≈ 30,98 %`, disminución de rendimiento `≈ 7,18 %`, `3.600/3.600` respuestas `HTTP 200` y `0 %` de errores `HTTP 5xx`). Se mantuvo intacta `H3` y se documentó honestamente que no se cumple globalmente en `p95` ni `RPS` aunque sí en ausencia de errores `5xx`, diferenciando la media de `p95` por repetición de un percentil global e incorporando los hechos técnicos verificados (`8a69dc6`, recarga de Kong, `RATE_LIMIT_AUTH_PER_MIN=20000` restaurado a `100`, reparto `X-Replica-Host` y calentamiento descartado).
4. **Corrección de trazabilidad, tabla de aportes y `README.md`:** se actualizaron exclusivamente las referencias al quinto avance propio de `Sesión 26 / D41` a `Sesión 27 / D42` (conservando `Sesión 26 / D41` para Heiner), se incorporaron los commits reales `1b096ea` (Luis), `322318a` (Jeremy, `tests/test_coherencia_pe_u2.py`) y `8a69dc6`/`ff831ae` (Heiner) en `tab:aportes-pe-u2` sin contabilizar los *merges* `000440c` ni `9f36dc6`, y se actualizó únicamente la sección `PE-U2` de `README.md` (estado de B1/B3/B2, Postman `34/34`, enlaces `EV05`/`EV06`, corrección DNS, `tests/test_coherencia_pe_u2.py` con su dependencia `PyYAML`, análisis reproducible y distinción de `docker compose stop`).
5. **Compilación y revisión visual:** se recompiló `docs/informe_pe_u2.pdf` (versión 0.4 preliminar) en cuatro pasadas (`pdflatex` + `biber`), verificando cero errores, cero referencias/citas indefinidas, cero desbordamientos y legibilidad de las páginas actualizadas.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D43 | Consolidar en el Commit 6 intermedio la integración de los resultados parciales verificados de B3 (documentando el incumplimiento global de `H3` sin modificar la hipótesis), las evidencias `EV05`/`EV06`, el entorno real de Heiner, la corrección de trazabilidad `Sesión 27 / D42` y la actualización de `README.md` e `informe_pe_u2.pdf` (v0.4 preliminar), reservando el cierre experimental integral (B2, tablas/gráficos automáticos definitivos, `data/SHA256SUMS`, `EV08`, discusión de Heiner y conclusiones cuantificadas) para el Commit 7. | Luis Paca | `README.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `BITACORA.md` |

### Problemas resueltos
- Se corrigieron las referencias documentales del quinto avance tras la renumeración de `BITACORA.md` en el *merge* `9f36dc6`, asegurando correspondencia exacta (`Sesión 26 / D41` para Heiner; `Sesión 27 / D42` y `Sesión 28 / D43` para Luis).
- Se eliminaron del informe y de `README.md` las frases que todavía marcaban B3 y Postman como pendientes de ejecución en vivo, manteniendo únicamente B2 y el cierre integral como pendientes reales.

### Pendientes para el Commit 7 (cierre experimental integral)
- [ ] Recibir `data/b2_fallos.csv`, evidencias `EV03`–`EV04`, validación definitiva del mecanismo de inyección B2 y salida `--entorno` de Kenny España, junto con `docs/seccion_discusion_pe_u2.tex` de Heiner Zambrano.
- [ ] Ejecutar la validación integral de los tres CSV, generar automáticamente las tablas LaTeX (`docs/tablas/`) y gráficos definitivos (`analysis/` y `docs/figuras/`), generar y verificar `data/SHA256SUMS` y obtener la evidencia personal `EV08`.
- [ ] Integrar B2, la corrección definitiva del protocolo B2, la discusión de Heiner y las conclusiones cuantificadas definitivas de `H1`, `H2` y `H3` en `docs/informe_pe_u2.pdf`.

---

## Sesión 29 — 12/12/2026 (Registro del procesamiento experimental del 11/12 e integración de resultados B1–B3, protocolo B2 y trazabilidad SHA-256 — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, primer avance del `12/12/2026`, Commit 7 de integración experimental; las tareas del cierre del `11/12` fueron ejecutadas personalmente por el autor y la integración documental del `12/12` contó con asistencia supervisada de IA Antigravity)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **A. Actividades ejecutadas personalmente por Luis Alberto Paca Pilataza el viernes `11/12/2026` (`23:45:50`, commit `9efa55a`):**
   - Validación integral de los tres CSV reales (`data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv`) mediante `python analysis/generar_resultados.py --solo-validar` (resultado `OK` en los tres bloques).
   - Generación automática mediante `python analysis/generar_resultados.py` de las tres tablas LaTeX (`docs/tablas/tabla_b1.tex`, `tabla_b2.tex`, `tabla_b3.tex`) y los doce archivos gráficos (`fig_b1_multistage`, `fig_b2_recuperacion` y `fig_b3_escalado` en formatos `PDF` y `PNG` en `analysis/` y `docs/figuras/`).
   - Generación y verificación criptográfica del manifiesto `data/SHA256SUMS` mediante `python experimentos/auditar_entorno_hashes.py --generar-sha256` y `--verificar-sha256` (`OK` en los 3 CSV), publicando los 20 archivos correspondientes en el commit `9efa55a`.
2. **B. Actividades de integración documental del sábado `12/12/2026` (con asistencia supervisada de IA Antigravity):**
   - **Entorno experimental de Kenny y protocolo B2:** incorporación en la Tabla 5 (`tab:entorno-auditado`) de los datos reales de la Estación 3 proporcionados por Kenny Isaías España Vera mediante mensaje con la salida reportada de `auditar_entorno_hashes.py --entorno` (`2026-12-12T02:31:25Z`, Windows 10 `10.0.19045`, AMD Ryzen 3 7320U de 8 núcleos lógicos, `7.24 GB` RAM, Python `3.12.5`, Docker `29.4.3`, Compose `v5.1.3`, 2 CPU / ~3 GB RAM en Docker Desktop), declarando explícitamente su procedencia; actualización de todas las menciones a B2 en `docs/informe_pe_u2.tex` para documentar el mecanismo realmente ejecutado en `4856733` (`os.kill(1, signal.SIGTERM)` al PID 1 de Uvicorn activando `restart: unless-stopped`), diferenciándolo de `SIGKILL` y manteniendo intacta `H2`.
   - **Integración de resultados B1–B3, tablas, gráficos, `EV03`/`EV04` y `data/SHA256SUMS`:** inclusión directa mediante `\input` de las tres tablas generadas (empleando una envoltura local segura de ancho en `docs/informe_pe_u2.tex` para ajustar `tabla_b3.tex` sin alterar sus datos ni regenerar los archivos de `9efa55a`), integración de los tres gráficos vectoriales `PDF` intactos (manteniendo constancia de las observaciones visuales menores), incrustación de las capturas originales `EV03` y `EV04` de Kenny, redacción descriptiva de B1 (`80,85 %` tamaño, `95,96 %` caché *multi-stage*, `92,08 %` *single-stage* con denominadores y unidades `MiB`/`MB` declarados), B2 (`5/5` `HTTP 503`, `ErrorResponse` 7 campos en `EV03`, `22.448,88 ± 21.870,05 ms` en `caida_bd` conservando Rep. 2 de `60.075,94 ms` `healthy`; `RestartCount` `0→5` y `8.038,02 ± 989,52 ms` `< 15 s` en `caida_microservicio`, declarando la ausencia de latencia `503` y `Retry-After` y el uso de `SIGTERM`) y B3 (`-1,44 %` latencia media, `+30,98 %` media `p95` por repetición, `-7,18 %` RPS, `3.600/3.600` `HTTP 200` y `0 %` errores `5xx`), e incorporación de la tabla de trazabilidad `data/SHA256SUMS`.
   - **Actualización de aportes, `README.md`, declaración de IA y compilación:** incorporación de `4856733`, `dac869c`, `a39cc95` (Kenny) y `9efa55a` (Luis, 20 archivos) en `tab:aportes-pe-u2` (excluyendo *merges*), actualización de la sección `PE-U2` de `README.md` y compilación/revisión visual de `docs/informe_pe_u2.pdf` (versión `0.5`, `12/12/2026`).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D44 | Organizar la jornada del `12/12/2026` en cuatro avances progresivos (Commit 7: integración experimental B1–B3, entorno B2, `EV03`/`EV04`, tablas/gráficos y `SHA256SUMS`; Commit 8: discusión integrada y conclusiones definitivas; Commit 9: evidencia personal `EV08` en CMD y complementarias; Commit 10: video, hoja SGA y cierre), conservando intactos los archivos generados en `9efa55a` y resolviendo el ancho de `tabla_b3.tex` mediante envoltura desde `docs/informe_pe_u2.tex`. | Luis Paca | `README.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `BITACORA.md` |

### Problemas resueltos
- Se eliminó toda contradicción documental sobre el estado de B2 en portada, coordinación, arquitectura, implementación, protocolo, resultados y tabla de aportes, manteniendo intactas las limitaciones reales de comprobabilidad de `H2`.
- Se integró `docs/tablas/tabla_b3.tex` mediante `\input` con ajuste automático a `\textwidth` desde el preámbulo del documento principal sin modificar ni regenerar los archivos publicados en `9efa55a`.

### Pendientes para los siguientes avances del 12/12/2026 (Commits 8, 9 y 10)
- [ ] **Commit 8:** integrar `docs/seccion_discusion_pe_u2.tex` (Heiner Zambrano), contrastar definitivamente `H1`, `H2` y `H3` y redactar las conclusiones cuantificadas finales.
- [ ] **Commit 9:** obtener personalmente en CMD la evidencia obligatoria `ev08_luis_analysis_sha256_latex.png`, incorporar las tres capturas complementarias del `11/12` (`ev08a`–`ev08c`) y documentarlas en el informe.
- [ ] **Commit 10:** incorporar el enlace del video de presentación, generar la hoja SGA y ejecutar la revisión final de entrega.

---

## Sesión 30 — 12/12/2026 (Conclusiones cuantificadas de H1–H3, implicaciones para el PFC y correcciones técnicas/editoriales — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, segundo avance del `12/12/2026`, Commit 8 con asistencia supervisada de IA Antigravity)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Verificación inicial posterior al Commit 7:** se comprobó en solo lectura la sincronización del repositorio (`HEAD` y `origin/main` en `0fd4734`, árbol limpio, sin nuevos commits remotos), la integridad `OK` 3/3 de `data/SHA256SUMS` y la ausencia vigente de `docs/seccion_discusion_pe_u2.tex` (Heiner Zambrano), conservando intacta la Sección 6 como pendiente de su aporte sin crear ni atribuir texto ajeno.
2. **Redacción de conclusiones cuantificadas y evaluación de hipótesis (Sección 8 de `docs/informe_pe_u2.tex`):** se incorporó en tercera persona una tabla de contraste y el análisis cuantificado completo sin alterar los umbrales originales, sujeto a revisión cuando se integre la discusión de Heiner:
   - **H1 (B1):** umbrales observados alcanzados con salvedades metodológicas (`1516,78` → `290,51 MiB`, `-80,85 %` ≥ `45 %`; caché *multi-stage* `52,32 ± 7,03 s` → `2,11 ± 0,08 s`, `-95,96 %` ≥ `70 %`; *single-stage* `-92,08 %`), precisando que la reducción de tamaño no puede atribuirse únicamente a *multi-stage* por el cambio de imagen base (`bookworm` vs `slim-bookworm`), diferenciando `MiB` de `MB`/`GB` y ponderando la dispersión inicial sin caché como posible efecto de red no medido.
   - **H2 (B2):** respaldo parcial bajo las condiciones realmente ensayadas (`caida_bd`: `5/5` `HTTP 503`, `SERVICIO_NO_DISPONIBLE`, 7 campos de `ErrorResponse` en `EV03`, `4 unhealthy`/`1 healthy`, `22.448,88 ± 21.870,05 ms` conservando Rep. 2 de `60.075,94 ms`; `caida_microservicio`: `RestartCount` `0→5`, `8.038,02 ± 989,52 ms`, `5/5 < 15 s`), declarando las seis delimitaciones (sin latencia `HTTP 503`, umbral `≤ 2,5 s` no comprobado, sin `Retry-After`, uso de `SIGTERM` y no `SIGKILL`, recuperación de BD ≠ latencia `503`, y umbral `15 s` aplicable únicamente a `caida_microservicio`).
   - **H3 (B3):** no se cumple globalmente (`1` réplica: media `p95` `199,18 ms` y `114,91 RPS`; `3` réplicas: media `p95` `260,89 ms` y `106,66 RPS`; `p95` `+30,98 %`, RPS `-7,18 %`, latencia media `-1,44 %`, `3.600/3.600` `HTTP 200`, `0 %` errores `HTTP 5xx` y reparto `X-Replica-Host`), distinguiendo explicaciones plausibles (contención en anfitrión único, BD compartida, sobrecarga de Kong) de causas comprobadas y reiterando que `p95` representa la media por repetición.
   - **Implicaciones y recomendaciones para el PFC:** vinculación con los siete ejes del proyecto *Bolsa de Empleos para Graduados UTEQ* y recomendaciones futuras claramente diferenciadas de lo ya implementado.
3. **Correcciones técnicas y editoriales sobre la versión 0.5:**
   - **Socket Docker (`:ro`):** aclarado en las Secciones 2.3, 2.4, 2.5, 3.2, Tablas 1 y 3, Figura 3 y `README.md` que montar `/var/run/docker.sock:ro` solo restringe el sistema de archivos y no vuelve de solo lectura las operaciones de la API del *daemon* Docker (sin modificar `docker-compose.yml`).
   - **Umbral de `15 s` de H2:** delimitado explícitamente en la descripción y pie de la Figura 8 (`fig_b2_recuperacion.pdf`, conservado intacto) y en la Sección 8 que el umbral corresponde exclusivamente a `caida_microservicio` y no a `caida_bd`.
   - **Legibilidad de `tabla_b3.tex`:** incorporada la macro local `\inputTablaB3Legible` en el preámbulo de `docs/informe_pe_u2.tex` para envolver `\multicolumn{7}{l}` en `p{0.96\textwidth}`, recuperando el tamaño tipográfico completo sin alterar `docs/tablas/tabla_b3.tex` ni `analysis/generar_resultados.py`.
   - **Revisión editorial y actualización documental:** corrección ortográfica (`autorecuperación` → `autorrecuperación`), actualización de títulos y estados (portada versión `0.6`, Tabla 11 de `verificación experimental prevista` a `verificación experimental ejecutada`, Tabla 5 a `0fd4734`), conversión de referencias cruzadas a `\label`/`\ref`, incorporación de `0fd4734` en `tab:aportes-pe-u2`, actualización de la declaración de IA y de la sección `PE-U2` en `README.md`.
4. **Verificación de pruebas y compilación:** inspección del motivo por el cual `tests/test_referencias_bib.py` reporta `skipped=1` (guarda deliberada `@unittest.skipUnless(os.environ.get("VERIFY_CROSSREF_ONLINE") == "1", ...)` sobre la consulta en vivo a Crossref para `docs/referencias.bib` de E1/E2, sin alterar la prueba) y compilación limpia en cuatro pasadas (`pdflatex` → `biber` → `pdflatex` → `pdflatex`) con inspección visual de `docs/informe_pe_u2.pdf` (versión `0.6`).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D45 | Avanzar en el Commit 8 incorporando las conclusiones cuantificadas y el contraste de `H1`–`H3` (sujetas a revisión al recibirse `docs/seccion_discusion_pe_u2.tex` de Heiner Zambrano, conservando la Sección 6 pendiente sin atribuir trabajo ajeno) junto con las correcciones técnicas y editoriales sobre la versión `0.5` (`docker.sock:ro`, delimitación del umbral de `15 s` de H2, mejora de legibilidad de `tabla_b3.tex` desde el preámbulo sin tocar archivos generados y referencias cruzadas automáticas). | Luis Paca | `README.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `BITACORA.md` |

### Problemas resueltos
- Se eliminó la reducción tipográfica innecesaria de la Tabla 9 (`docs/tablas/tabla_b3.tex`) permitiendo el salto de línea local de su fila de variación desde el preámbulo de `docs/informe_pe_u2.tex` sin modificar el archivo generado en `9efa55a`.
- Se corrigieron las afirmaciones imprecisas sobre el montaje `/var/run/docker.sock:ro` y sobre el alcance del umbral de `15 s` en B2, así como los títulos desactualizados y el error ortográfico detectados en la revisión de la versión `0.5`.

### Pendientes para el cierre de la entrega (Commits 9 y 10 e integración de discusión)
- [ ] Integrar `docs/seccion_discusion_pe_u2.tex` cuando Heiner Zambrano lo publique en remoto y alinear la Sección 8 con dicha discusión.
- [ ] **Commit 9:** obtener personalmente en CMD la evidencia obligatoria `ev08_luis_analysis_sha256_latex.png`, incorporar las tres capturas complementarias del `11/12` (`ev08a`–`ev08c`) y documentarlas en el informe.
- [ ] **Commit 10:** incorporar el enlace del video de presentación, generar la hoja SGA y ejecutar la revisión final de entrega.

---

## Sesión 31 — 12/12/2026 (Redacción modular de la Discusión y Amenazas a la Validez — `GA-SUM-03 / PE-U2`)

- **Hora:** 17:00 – 18:00 *(1 hora, con intermitencias y problemas de suministro eléctrico)*
- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Revisión de los tres conjuntos de datos crudos verificados con `data/SHA256SUMS` (`data/b1_multistage.csv`, `data/b2_fallos.csv` y `data/b3_escalado.csv`), las tablas LaTeX en `docs/tablas/` y la estructura de `docs/informe_pe_u2.tex` junto con `docs/referencias_pe_u2.bib`.
2. Redacción del archivo modular `docs/seccion_discusion_pe_u2.tex` (publicado en el commit `0d1f42c`) para su inserción mediante `\input{seccion_discusion_pe_u2}` en la Sección 7: contraste cuantitativo de hipótesis (`H1` alcanzada con salvedades, `H2` con respaldo parcial y `H3` no cumplida globalmente), cinco decisiones de contenerización y despliegue para el PFC hacia Entrega 3, y análisis más tabla resumen de seis amenazas a la validez (`tab:amenazas-validez`).
3. Compilación de prueba fuera del repositorio (`pdflatex` → `biber` → `pdflatex` → `pdflatex`) sobre una copia temporal de `docs/informe_pe_u2.tex` para validar el archivo modular antes de subirlo, logrando `0` errores, `0 Overfull \hbox`, `0` citas indefinidas y `0` referencias indefinidas.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D46 | Publicar la discusión crítica y las amenazas a la validez en el archivo modular `docs/seccion_discusion_pe_u2.tex` con cifras reales de B1–B3, citas verificadas de `docs/referencias_pe_u2.bib` y `0 Overfull \hbox`, manteniendo intacto `docs/informe_pe_u2.tex` para su integración limpia en el cierre documental. | Heiner | `docs/seccion_discusion_pe_u2.tex` — commit `0d1f42c` |

### Problemas resueltos
- Se eliminó un desborde de línea detectado en compilación de prueba (`Overfull \hbox` de `58,99 pt` en `PoolError/OperationalError`) incorporando `\allowbreak`, y se concluyó la entrega modular dentro de la hora disponible pese a los cortes eléctricos intermitentes.

### Pendientes para el cierre del 12/12/2026
- [ ] Integración de `\input{seccion_discusion_pe_u2}` en `docs/informe_pe_u2.tex` y compilación final por Luis Paca.
- [ ] Participación con cámara y voz en el video de respaldo del equipo (ejecución en Postman y explicación de resultados B3).

---

## Sesión 32 — 12/12/2026 (Integración modular de la discusión de Heiner y evidencias personales EV08–EV08c de reproducibilidad — `GA-SUM-03 / PE-U2`)

- **Hora observada en evidencia principal `EV08`:** identificación `18:47`, captura con reloj de Windows `18:49` (`12/12/2026`)
- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, Commit 9 — ejecución personal de verificación en Windows CMD por Luis Alberto Paca Pilataza y asistencia documental supervisada de IA Antigravity)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **A. Actividades ejecutadas personalmente por Luis Alberto Paca Pilataza (`12/12/2026`, `18:47`–`18:49`, `DESKTOP-OSLA9DF` / `desktop-osla9df\junior25`):**
   - Ejecución personal en Windows CMD de `whoami`, `hostname`, `date /t` y `time /t` (`18:47`), `python analysis/generar_resultados.py` (validación `OK` de B1–B3 y generación determinista de los `15` archivos), `python experimentos/auditar_entorno_hashes.py --verificar-sha256` (`3/3 OK` contra `data/SHA256SUMS`) y compilación reproducible en cuatro pasadas (`pdflatex` → `biber` → `pdflatex` → `pdflatex`) de `docs/informe_pe_u2.pdf` (`40 páginas`, `3.357.500 bytes`), capturada con el reloj de Windows (`18:49`) en `docs/figuras/evidencias_pe_u2/ev08_luis_analysis_sha256_latex.png`.
   - Aporte de las tres capturas originales del `11/12/2026` (`23:50`) acreditando la validación inicial, generación de `data/SHA256SUMS` y creación del commit `9efa55a` (`ev08a_luis_validacion_resultados.png`, `ev08b_luis_generacion_sha256.png`, `ev08c_luis_commit_resultados.png`).
2. **B. Actividades de auditoría e integración documental del `12/12/2026` (con asistencia supervisada de IA Antigravity):**
   - **Auditoría inicial y contraste de `docs/seccion_discusion_pe_u2.tex`:** verificación en solo lectura de la sincronización en `c4b11aa` (Commit 8 `66fa77d` de Luis; `0d1f42c` y `c4b11aa` de Heiner), validación de las `9/9` citas en `docs/referencias_pe_u2.bib`, comprobación de todas las métricas frente a los CSV e integración directa mediante `\input{seccion_discusion_pe_u2}` en la Sección 6 de `docs/informe_pe_u2.tex` conservando intacto el archivo original de Heiner (`@Heiner-ZZZ`), añadiendo únicamente una nota editorial externa sobre `--retries=6` (`60 s`) en `HEALTHCHECK` y el carácter plausible de la descarga inicial en B1.
   - **Integración de evidencias `EV08`–`EV08c` y análisis de archivos regenerados:** ubicación de las cuatro capturas como PNG válidos en `docs/figuras/evidencias_pe_u2/`, integración de `EV08` en la Sección 5.4 y de `EV08a`–`EV08c` en el nuevo Anexo B; verificación mediante `git diff` de que las 3 tablas y 6 PNG regenerados son idénticos byte a byte y los 6 PDF varían únicamente en `6 bytes` del metadato `/CreationDate` (`20261211234318` → `20261212184805/06`) sin modificar ni revertir archivos versionados ni alterar CSV/`SHA256SUMS`.
   - **Cierre documental de Commit 9 y compilación `v0.8`:** actualización de portada a versión `0.8`, eliminación de todas las menciones obsoletas sobre discusión y `EV08` pendientes, actualización de `tab:aportes-pe-u2` (`66fa77d`, `0d1f42c`, `c4b11aa`), declaración de uso de IA y `README.md` (enlaces a las 14 evidencias), recompilación en cuatro pasadas (`pdflatex` → `biber` → `pdflatex` → `pdflatex`), limpieza de los 8 auxiliares temporales de LaTeX en `docs/` y verificación visual del PDF.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D47 | Integrar `docs/seccion_discusion_pe_u2.tex` (`0d1f42c`, Heiner Zambrano) en la Sección 6 mediante `\input` preservando intacto su contenido y autoría, incorporar la evidencia principal personal `EV08` (`12/12/2026 18:47–18:49`) en la Sección 5.4 y las tres complementarias del `11/12` (`EV08a`–`EV08c`) en el Anexo B, actualizar `README.md` y el informe a versión `0.8` dejando pendiente únicamente el cierre administrativo del Commit 10. | Luis Paca | `docs/figuras/evidencias_pe_u2/ev08*.png`, `README.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `BITACORA.md` |

### Problemas resueltos
- Se constató byte a byte que la regeneración de `analysis/generar_resultados.py` durante `EV08` produce tablas y PNG idénticos y únicamente actualiza 6 bytes de `/CreationDate` en los 6 PDF vectoriales, comprobando la reproducibilidad determinista sin alterar CSV ni `data/SHA256SUMS`.
- Se retiraron todas las referencias obsoletas a la discusión de Heiner y a `EV08` como pendientes, consolidando el informe técnico completo en versión `0.8` previo al cierre administrativo.

### Pendiente únicamente para el Commit 10 (cierre administrativo y entrega final)
- [ ] **Commit 10:** grabar e incorporar el enlace real del video de presentación del equipo, generar `docs/hoja_sga.pdf` y realizar la revisión final de entrega en el SGA.

---

## Sesión 33 — 12/12/2026 (Preparación de cierre documental, declaración de IA, hoja SGA independiente de PE-U2 y auditoría final — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, preparación del cierre documental Commit 10 con asistencia supervisada de IA)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Auditoría inicial y verificación integral del repositorio:** se confirmó en solo lectura la sincronización de `main` y `origin/main` en el Commit 9 (`701a8df`, `12/12/2026 19:09:01`, `8` archivos), sin nuevos aportes remotos de compañeros; se validaron los tres CSV (`analysis/generar_resultados.py --solo-validar`), la integridad `3/3 OK` de `data/SHA256SUMS` (`--verificar-sha256`), las `14` capturas (`EV01`–`EV08c`), las `3` tablas, los `12` gráficos y `docs/seccion_discusion_pe_u2.tex`. Se confirmó que los `6` archivos `fig_b*.pdf` modificados localmente por la ejecución personal de `EV08` difieren únicamente en `6 bytes` del metadato `/CreationDate` y permanecen sin revertir ni incluir en el commit.
2. **Actualización de la Declaración de uso de IA y tabla de aportes en `docs/informe_pe_u2.tex`:** se reemplazó la lista extensa de la Sección 10 por un único párrafo formal en tercera persona sobre el uso de inteligencia artificial generativa Gemini como herramienta de apoyo en revisión/corrección del documento LaTeX y asistencia en scripts (sin inventar versión del modelo y conservando intactos los registros históricos de `BITACORA.md`). Se actualizó la Tabla 14 (`tab:aportes-pe-u2`) al commit `701a8df` con los `30` commits técnicos reales del equipo (`9` Jeremy, `5` Kenny, `7` Heiner, `9` Luis + cierre documental en preparación, excluyendo los *merges* `000440c` y `9f36dc6`), y se incorporó la nota del video de presentación grupal (5–7 min, pendiente de enlace definitivo).
3. **Creación y compilación de la hoja de entrega SGA independiente (`docs/hoja_sga_pe_u2.{tex,pdf}`):** tras detectar que `docs/hoja_sga.{tex,pdf}` corresponde a la Entrega 2 (`TA-PFC-E2`, `5/12/2026`) y contar con autorización expresa, se elaboró y compiló `docs/hoja_sga_pe_u2.tex` / `docs/hoja_sga_pe_u2.pdf` con el encabezado institucional tipográfico UTEQ de una sola página exacta, los datos académicos reales, los cuatro integrantes, el resumen de entregables `PE-U2` y la URL completa del repositorio en una sola línea, preservando intactas las entregas anteriores.
4. **Actualización de `README.md` y compilación `v0.9`:** se actualizó exclusivamente la sección `GA-SUM-03 / PE-U2` de `README.md` (objetivos experimentales, enlaces a `docs/informe_pe_u2.pdf` y `docs/hoja_sga_pe_u2.{tex,pdf}`, apartado de video pendiente, enlaces a las `14` evidencias y tabla de aportes individuales) y se compilaron `docs/informe_pe_u2.pdf` (versión `0.9`, manteniendo esta versión hasta disponer del enlace real del video) y `docs/hoja_sga_pe_u2.pdf` (1 página) con revisión visual y limpieza de auxiliares.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D48 | Crear la hoja de entrega SGA específica de `PE-U2` en `docs/hoja_sga_pe_u2.{tex,pdf}` (1 página exacta con diseño institucional tipográfico) preservando intacta `docs/hoja_sga.{tex,pdf}` de `TA-PFC-E2`, actualizar la Sección 10 de `docs/informe_pe_u2.tex` a la declaración académica breve en tercera persona (Gemini) y consolidar `README.md` y `docs/informe_pe_u2.pdf` en versión `0.9` a la espera únicamente del enlace definitivo del video de presentación. | Luis Paca | `docs/hoja_sga_pe_u2.tex`, `docs/hoja_sga_pe_u2.pdf`, `README.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `BITACORA.md` |

### Problemas resueltos
- Se preservó intacta la hoja SGA de la Entrega 2 (`docs/hoja_sga.{tex,pdf}`) mediante la creación del archivo independiente `docs/hoja_sga_pe_u2.{tex,pdf}` de exactamente una página y URL completa en una sola línea.
- Se sintetizó la Sección 10 del informe en un solo párrafo académico formal manteniendo la trazabilidad histórica completa en `BITACORA.md`.

### Pendiente único antes de cerrar la versión definitiva `1.0` y publicar Commit 10
- [ ] Incorporar el enlace definitivo y accesible del video de presentación grupal (`5–7 min`) en `README.md`, `docs/informe_pe_u2.tex` (actualizando a versión `1.0`) y `docs/hoja_sga_pe_u2.tex` si corresponde, antes del Commit 10 y la comprobación desde clon limpio.

---

## Sesión 34 — 12/12/2026 (Cierre definitivo Versión 1.0, transparencias de distribución, estación B1 actualizada, declaración de IA unificada, video y hoja SGA — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual en repositorio local (`GA-SUM-03 / PE-U2`, preparación del Commit 11 de cierre definitivo con asistencia supervisada de Google Antigravity con Gemini)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Auditoría inicial y sincronización manual al commit `c2793c6`:** tras el Commit 10 (`761e915`, `21:29:27`, 4 archivos) y el `git pull --ff-only origin main` ejecutado manualmente por el estudiante, se confirmaron los dos nuevos commits de Luis Jeremy Jaramillo Acosta (`5b791ca`: enlace al video de respaldo en `README.md`; `c2793c6`: preservación `CRLF` en `data/*.csv` mediante `.gitattributes` para verificación `SHA256SUMS` multiplataforma). Se comprobó además que `docs/hoja_sga_pe_u2.tex` y `docs/hoja_sga_pe_u2.pdf` existen localmente sin restricción de `.gitignore`, pero quedaron sin seguimiento en `761e915`, por lo que se prepararon para su inclusión obligatoria en el Commit 11.
2. **Actualización de la estación B1 de Jeremy e incorporación de nuevos hashes:** se actualizó la Estación 1 en la Sección 4.1 y Tabla 5 (`tab:entorno-auditado`) de `docs/informe_pe_u2.tex` con la salida directa actualizada de `python experimentos/auditar_entorno_hashes.py --entorno` ejecutado en la estación B1 por Luis Jeremy Jaramillo Acosta (`Windows 11 10.0.26200-SP0`, `AMD Ryzen 7 7435HS`, `16` núcleos lógicos, `15.82 GB`, `Python 3.14.5`, `Docker 29.9.3 build 5457199`, `Docker Compose v5.7.0`, `Daemon activo: Server 29.9.3, OS Docker Desktop`), sustituyendo la mención anterior a captura de asistente y diferenciando esta comprobación posterior de las corridas originales de B1. En la Tabla 14 (`tab:aportes-pe-u2`) se actualizaron los `33` commits técnicos publicados hasta `c2793c6` (`11` Jeremy con `5b791ca` y `c2793c6`, `5` Kenny, `7` Heiner, `10` Luis con `761e915`, excluyendo los *merges* `000440c` y `9f36dc6`) sin inventar el hash del Commit 11.
3. **Incorporación de las transparencias de distribución y revisión de `HEALTHCHECK`:** se añadió la subsección obligatoria *Transparencias de distribución aplicadas al PFC* en la Sección 7 (*Relación con los conceptos de la Unidad 2*) cubriendo acceso/ubicación (`http://localhost:8000/api/v1/ofertas` vía Kong sin exponer puerto interno `8003`), replicación (`upstream-ofertas` `round-robin`, `X-Replica-Host`, `3.600/3.600 HTTP 200`), reubicación/portabilidad (`Dockerfile` multi-etapa, Docker Compose, clon limpio `EV07`–`EV07b`, diferenciada de la migración en caliente no ensayada), fallos parcial (`8,04 s` ante `SIGTERM`, `bd-ofertas` como SPOF con `HTTP 503`, sin atribuir a B3 pruebas de caída de réplica bajo carga) y relación escalabilidad–disponibilidad (`+30,98 %` media `p95`, `-7,18 %` RPS, `0 %` `5xx`). Se verificó que `docs/seccion_discusion_pe_u2.tex` aún conserva `retries=3` al no existir un nuevo commit de Heiner publicado en `origin/main`, por lo que se mantuvo intacto su archivo y se preservó la nota de contraste editorial aclarando `interval=10s`, `retries=6` sin presentarlo como tiempo exacto garantizado de recuperación.
4. **Unificación de la declaración de IA, enlace del video, cierre Versión 1.0 y validaciones finales:** se unificó la Sección 10 (*Declaración de uso de inteligencia artificial*) en un único párrafo formal en tercera persona mencionando `Google Antigravity con inteligencia artificial generativa Gemini` (sin inventar versión no verificada del modelo, coherente con Sesiones 29, 30, 32 y 33, y respetando la distribución de roles del equipo). Se verificaron los metadatos públicos del video `https://youtu.be/5oW-XKHsL7s` (`HTTP 200`, modalidad no listada accesible sin permisos, título de `GA-PE-U2`, duración `359 s` = `5 min 59 s`) y se incorporó en portada, Sección 9, `README.md` y `docs/hoja_sga_pe_u2.tex`. Se cerraron `docs/informe_pe_u2.{tex,pdf}` y `docs/hoja_sga_pe_u2.{tex,pdf}` en **Versión 1.0** (`GA-SUM-03 / PE-U2` — `GA-PE-U2`), se ejecutaron `--solo-validar` y `--verificar-sha256` (`3/3 OK` sin regenerar artefactos), se compilaron ambos PDF y se revisaron visualmente.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D49 | Cerrar el informe técnico (`docs/informe_pe_u2.{tex,pdf}`) y la hoja de entrega SGA independiente (`docs/hoja_sga_pe_u2.{tex,pdf}`, 1 página exacta) en **Versión 1.0** (`GA-SUM-03 / PE-U2` — `GA-PE-U2`), incorporando el enlace del video grupal (`https://youtu.be/5oW-XKHsL7s`, `5 min 59 s`), la subsección obligatoria de transparencias de distribución, la salida directa actualizada de la estación B1 de Jeremy, la declaración unificada de uso de IA (`Google Antigravity con Gemini`) y la tabla de aportes actualizada a `33` commits técnicos al `c2793c6`, conservando intactos `docs/seccion_discusion_pe_u2.tex` (con la nota de contraste `HEALTHCHECK`), `docs/hoja_sga.{tex,pdf}` de Entrega 2 y los datos sellados en `data/SHA256SUMS`. | Luis Paca | `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `docs/hoja_sga_pe_u2.tex`, `docs/hoja_sga_pe_u2.pdf`, `README.md`, `BITACORA.md` |

### Problemas resueltos
- Se detectó que `docs/hoja_sga_pe_u2.{tex,pdf}` habían quedado fuera del Commit 10 (`761e915`) por ser archivos no versionados (`??`), preparándose su incorporación explícita junto con los cuatro archivos documentales modificados en el Commit 11.
- Se alineó completamente la Sección 10 (*Declaración de uso de IA*) con el historial real de las Sesiones 29, 30, 32 y 33 sin alterar sesiones históricas ni inventar versiones de modelo.
- Se incorporó el análisis explícito de las transparencias de distribución y su relación empírica con B1–B3 exigido por la rúbrica de la Unidad 2.

### Pendientes posteriores al Commit 11
- [ ] Realizar manualmente `git add` (incluyendo obligatoriamente `docs/hoja_sga_pe_u2.tex` y `docs/hoja_sga_pe_u2.pdf`), `git commit` y `git push` del Commit 11 y verificar su publicación efectiva en `origin/main` y desde un clon limpio.
- [ ] Coordinar con Heiner Zambrano si publica posteriormente la corrección menor de `retries=3` → `retries=6` en `docs/seccion_discusion_pe_u2.tex` (ya mitigada mediante la nota de contraste editorial en la Sección 6).

---

## Sesión 35 — 12/12/2026 (Integración final de correcciones de Heiner `d2a9299`, actualización de `EV06`, alineación de aportes a 35 commits y consolidación definitiva — `GA-SUM-03 / PE-U2`)

- **Modalidad:** Trabajo técnico individual de integración documental en repositorio local (`GA-SUM-03 / PE-U2` / `GA-PE-U2`, preparación del Commit 12 con asistencia supervisada de Google Antigravity con Gemini; los cambios técnicos de `d2a9299` fueron ejecutados y publicados por Heiner Ariel Zambrano Ronquillo)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. **Verificación del estado sincronizado (`e7e8bd2` y `d2a9299`) y de la hoja SGA en GitHub:** se comprobó mediante auditoría de solo lectura que `HEAD` local, `origin/main` y el remoto real en GitHub coinciden en `d2a9299`. Se confirmó la publicación efectiva del Commit 11 (`e7e8bd2`, `22:36:39 -0500`, 6 archivos, incluyendo `docs/hoja_sga_pe_u2.tex` y `docs/hoja_sga_pe_u2.pdf` de 1 página exacta) y del commit de Heiner Ariel Zambrano Ronquillo (`d2a9299`, `22:39:07 -0500`: alineación de `HEALTHCHECK` `retries=6` en `docs/seccion_discusion_pe_u2.tex` y actualización de `docs/figuras/evidencias_pe_u2/ev06_heiner_postman_tests_ok.png`).
2. **Integración de la corrección `HEALTHCHECK` y eliminación de nota editorial obsoleta:** conservando intacto `docs/seccion_discusion_pe_u2.tex`, se verificó su alineación con `interval=10s` y `retries=6` de `src/servicio_ofertas/Dockerfile` y `docker-compose.yml`. Se retiró del informe principal la nota de contraste sobre `retries=3`, conservando únicamente la precisión metodológica de que los aproximadamente `60 s` representan una ventana estimada de detección antes de declarar `unhealthy` y no un tiempo exacto garantizado de recuperación ni una relación causal demostrada para la segunda repetición de B2.
3. **Actualización documental de `EV06` y tabla de aportes (`35` commits técnicos):** tras inspeccionar visualmente la nueva `ev06_heiner_postman_tests_ok.png` (`1365 × 767 px`, corrida Postman `10:31:00 PM`, `34/34` aserciones aprobadas, `Failed: 0`, `Errors: 0`, `2 s 107 ms`, promedio `57 ms`, ventana CMD `hp\heiner`/`HP` `12/12/2026 22:36` y reloj `22:37`), se actualizaron el texto de la Sección 3.3, el pie de figura con el hash `d2a9299` (preservando la distinción respecto a la corrida original del `11/12/2026` en `ff831ae`) y las referencias de `README.md`. Se sincronizaron las tablas de aportes del informe (Tabla 14) y de `README.md` al corte `d2a9299` con el conteo real verificado de **`35` commits técnicos publicados** (`11` Jeremy, `5` Kenny, `8` Heiner, `11` Luis, excluyendo *merges* `000440c` y `9f36dc6`), sin inventar el hash del Commit 12.
4. **Recompilación definitiva, simplificación de la hoja SGA, revisión visual y auditoría de coherencia:** se ejecutaron `analysis/generar_resultados.py --solo-validar` y `experimentos/auditar_entorno_hashes.py --verificar-sha256` (`3/3 OK` sin regenerar artefactos), se recompiló `docs/informe_pe_u2.pdf` en cuatro pasadas (`pdflatex` → `biber` → `pdflatex` × 2, Versión `1.0`, `43` páginas, `0` errores y `0 Overfull`), y se simplificó y recompiló `docs/hoja_sga_pe_u2.{tex,pdf}` eliminando completamente la tabla de entregables verificables para conservar una presentación formal y equilibrada de exactamente una página con encabezado institucional UTEQ, datos académicos y docente, código `GA-SUM-03 / PE-U2 (GA-PE-U2)`, grupo EJPZ, los cuatro integrantes, Versión `1.0`, fecha límite (`12 de diciembre de 2026, 23:59`), URL completa del repositorio en una línea clicable y enlace del video grupal. Se inspeccionaron visualmente ambos PDF y se verificó la coherencia entre `README.md`, `BITACORA.md`, `informe_pe_u2.{tex,pdf}` y `hoja_sga_pe_u2.pdf`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D50 | Integrar el commit `d2a9299` de Heiner Zambrano (`HEALTHCHECK retries=6` en `docs/seccion_discusion_pe_u2.tex` y captura `EV06` actualizada con identificación `hp\heiner`/`HP` y fecha `12/12/2026`), retirar la nota editorial obsoleta sobre `retries=3` manteniendo la precisión metodológica sobre la ventana estimada de detección de ~`60 s`, actualizar la Tabla 14 y `README.md` al corte `d2a9299` (`35` commits técnicos: `11` Jeremy, `5` Kenny, `8` Heiner, `11` Luis), recompilar `docs/informe_pe_u2.pdf` (Versión `1.0`) y simplificar `docs/hoja_sga_pe_u2.{tex,pdf}` (1 página exacta sin tabla de entregables, fecha límite `12/12/2026 23:59`), conservando intactas las entregas anteriores y `data/SHA256SUMS`. | Luis Paca | `README.md`, `BITACORA.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `docs/hoja_sga_pe_u2.tex`, `docs/hoja_sga_pe_u2.pdf` |

### Problemas resueltos
- Se eliminó el desfase posterior al Commit 11 entre `docs/informe_pe_u2.pdf` y las correcciones publicadas por Heiner en `d2a9299`, dejando el informe compilado, `README.md`, `BITACORA.md`, la hoja SGA simplificada y las 14 evidencias completamente alineados.

### Pendientes finales tras preparar Commit 12
- [ ] Ejecutar manualmente `git add`, `git commit` y `git push` de los seis archivos documentales del Commit 12 (`README.md`, `BITACORA.md`, `docs/informe_pe_u2.tex`, `docs/informe_pe_u2.pdf`, `docs/hoja_sga_pe_u2.tex`, `docs/hoja_sga_pe_u2.pdf`) y verificar la publicación en `origin/main` y en clon limpio.
