"""API REST de servicio-perfiles y arranque del servidor gRPC y del consumidor de eventos.

Ejecución desde la raíz, con las variables de .env.example definidas en el entorno:
    python -m uvicorn servicio_perfiles.app:crear_app --factory --app-dir src --port 8002
"""
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.concurrency import run_in_threadpool

from . import base_datos
from .config import Configuracion, cargar_configuracion
from .consumidor import Consumidor
from .errores import ArchivoDemasiadoGrande, SolicitudInvalida, registrar_manejadores, respuesta_error
from .esquemas import PerfilRequest
from .grpc_servidor import crear_servidor
from .seguridad import ClavePublica, Usuario, dependencia_usuario, exigir_rol
from .servicio import TAMANO_MAXIMO_CV, ServicioPerfiles

logger = logging.getLogger("servicio_perfiles")
CABECERA_CORRELACION = "X-Correlation-ID"
RUTA = "/api/v1/perfiles"


def _correlation_id(valor) -> str:
    try:
        return str(uuid.UUID(valor))
    except (ValueError, TypeError):
        return str(uuid.uuid4())


async def leer_pdf(request: Request) -> bytes:
    """Lee el cuerpo application/pdf cortando apenas supera 5 MB, sin cargar más en memoria."""
    tipo = request.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if tipo != "application/pdf":
        raise SolicitudInvalida([{"campo": "Content-Type", "mensaje": "Debe ser application/pdf."}])
    declarado = request.headers.get("Content-Length")
    if declarado and declarado.isdigit() and int(declarado) > TAMANO_MAXIMO_CV:
        raise ArchivoDemasiadoGrande()
    contenido = bytearray()
    async for parte in request.stream():
        contenido += parte
        if len(contenido) > TAMANO_MAXIMO_CV:
            raise ArchivoDemasiadoGrande()
    if not contenido:
        raise SolicitudInvalida([{"campo": "cuerpo", "mensaje": "El archivo está vacío."}])
    return bytes(contenido)


def crear_app(config: Configuracion | None = None, *, procesos_fondo: bool = True) -> FastAPI:
    """procesos_fondo=False omite gRPC y RabbitMQ; lo usan las pruebas de la API REST."""
    config = config or cargar_configuracion()
    pool = base_datos.crear_pool(config)
    servicio = ServicioPerfiles(pool)
    consumidor = Consumidor(config, {"postulacion.registrada": servicio.registrar_postulacion})
    usuario_actual = dependencia_usuario(config, ClavePublica(config.ruta_clave_publica))
    UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]

    @asynccontextmanager
    async def ciclo_de_vida(_app):
        pool.open(wait=True, timeout=15)
        servidor_grpc = None
        try:
            base_datos.preparar(pool, config)
            if procesos_fondo:
                servidor_grpc, puerto = crear_servidor(servicio, config.grpc_puerto)
                servidor_grpc.start()
                logger.info("PerfilService gRPC escuchando en el puerto %s", puerto)
                consumidor.iniciar()
            yield
        finally:
            if servidor_grpc is not None:
                servidor_grpc.stop(grace=3).wait()
            consumidor.detener()
            pool.close()

    # El contrato oficial es api/openapi.yaml; no se publica uno generado.
    app = FastAPI(title="servicio-perfiles", lifespan=ciclo_de_vida, openapi_url=None)
    registrar_manejadores(app)

    @app.middleware("http")
    async def correlacion(request: Request, call_next):
        request.state.correlation_id = _correlation_id(request.headers.get(CABECERA_CORRELACION))
        try:
            respuesta = await call_next(request)
        except Exception:
            logger.exception("Error no controlado correlation_id=%s", request.state.correlation_id)
            respuesta = respuesta_error(request, 500)
        respuesta.headers[CABECERA_CORRELACION] = request.state.correlation_id
        return respuesta

    @app.get(RUTA + "/me")
    def obtener_mi_perfil(usuario: UsuarioActual) -> dict:
        return servicio.obtener_propio(usuario)

    @app.put(RUTA + "/me")
    def guardar_mi_perfil(usuario: UsuarioActual, datos: PerfilRequest) -> dict:
        return servicio.guardar_propio(usuario, datos.habilidades, datos.disponible)

    @app.put(RUTA + "/me/cv", status_code=204)
    async def subir_mi_cv(usuario: UsuarioActual, request: Request) -> Response:
        # El rol se revisa antes de leer el archivo para no recibir 5 MB de quien no puede subirlo.
        exigir_rol(usuario, "GRADUADO")
        contenido = await leer_pdf(request)
        await run_in_threadpool(servicio.guardar_cv, usuario, contenido)
        return Response(status_code=204)

    @app.get(RUTA + "/me/favoritos")
    def listar_favoritos(
        usuario: UsuarioActual,
        page: Annotated[int, Query(ge=1)] = 1,
        size: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> dict:
        return servicio.listar_favoritos(usuario, page, size)

    @app.put(RUTA + "/me/favoritos/{ofertaId}", status_code=204)
    def agregar_favorito(usuario: UsuarioActual, ofertaId: uuid.UUID) -> Response:
        servicio.agregar_favorito(usuario, ofertaId)
        return Response(status_code=204)

    @app.delete(RUTA + "/me/favoritos/{ofertaId}", status_code=204)
    def quitar_favorito(usuario: UsuarioActual, ofertaId: uuid.UUID) -> Response:
        servicio.quitar_favorito(usuario, ofertaId)
        return Response(status_code=204)

    @app.get(RUTA + "/{graduadoId}")
    def obtener_perfil(usuario: UsuarioActual, graduadoId: uuid.UUID) -> dict:
        return servicio.obtener_de_graduado(usuario, graduadoId)

    @app.get(RUTA + "/{graduadoId}/cv")
    def descargar_cv(usuario: UsuarioActual, graduadoId: uuid.UUID) -> Response:
        contenido = servicio.descargar_cv(usuario, graduadoId)
        return Response(
            contenido,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="cv-{graduadoId}.pdf"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.get("/health")
    def health() -> dict:
        base_datos.comprobar(pool)
        return {"status": "UP", "servicio": "servicio-perfiles", "baseDatos": "UP"}

    return app
