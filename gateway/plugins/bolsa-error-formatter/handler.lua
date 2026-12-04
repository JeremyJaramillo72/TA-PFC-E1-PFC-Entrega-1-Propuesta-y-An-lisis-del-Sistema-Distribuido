local cjson = require "cjson.safe"

local ErrorFormatterHandler = {
  PRIORITY = 10,
  VERSION = "1.0.0",
}

local ERROR_CATALOG = {
  [401] = {
    codigo = "NO_AUTENTICADO",
    mensaje = "Credenciales o token no válidos.",
  },
  [403] = {
    codigo = "ACCESO_DENEGADO",
    mensaje = "No tiene permiso para realizar esta operación.",
  },
  [404] = {
    codigo = "RECURSO_NO_ENCONTRADO",
    mensaje = "La ruta solicitada no existe en el API Gateway.",
  },
  [429] = {
    codigo = "LIMITE_EXCEDIDO",
    mensaje = "Demasiadas solicitudes; intente más tarde.",
    retry_after = true,
  },
  [502] = {
    codigo = "SERVICIO_NO_DISPONIBLE",
    mensaje = "El servicio destino no está disponible temporalmente.",
    retry_after = true,
  },
  [503] = {
    codigo = "SERVICIO_NO_DISPONIBLE",
    mensaje = "El servicio no está disponible temporalmente.",
    retry_after = true,
  },
  [504] = {
    codigo = "ERROR_INESPERADO",
    mensaje = "El servicio destino agotó el tiempo de espera en el Gateway.",
  },
}

local function fallback_uuid()
  local raw = ngx.var.request_id or ""
  if #raw == 32 then
    return string.format(
      "%s-%s-4%s-8%s-%s",
      raw:sub(1, 8),
      raw:sub(9, 12),
      raw:sub(14, 16),
      raw:sub(18, 20),
      raw:sub(21, 32)
    )
  end
  return "00000000-0000-4000-8000-000000000000"
end

function ErrorFormatterHandler:header_filter(conf)
  local status = kong.response.get_status()
  local entry = ERROR_CATALOG[status]
  if not entry then
    return
  end

  -- Solo reformatea respuestas originadas en Kong (no sobrescribe ErrorResponse del upstream)
  local source = kong.response.get_source()
  if source == "service" then
    return
  end

  ngx.ctx.bolsa_format_error = true
  kong.response.set_header("Content-Type", "application/json; charset=utf-8")
  kong.response.clear_header("Content-Length")

  if entry.retry_after and not kong.response.get_header("Retry-After") then
    kong.response.set_header("Retry-After", tostring(conf.retry_after_seconds or 30))
  end

  local cid = kong.response.get_header("X-Correlation-ID")
    or kong.request.get_header("X-Correlation-ID")
    or fallback_uuid()
  kong.response.set_header("X-Correlation-ID", cid)
  ngx.ctx.bolsa_cid = cid
end

function ErrorFormatterHandler:body_filter(conf)
  if not ngx.ctx.bolsa_format_error then
    return
  end

  local eof = ngx.arg[2]
  if not eof then
    ngx.arg[1] = nil
    return
  end

  local status = kong.response.get_status()
  local entry = ERROR_CATALOG[status] or {
    codigo = "ERROR_INESPERADO",
    mensaje = "Error inesperado en la pasarela.",
  }

  local payload = {
    timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ"),
    status = status,
    codigo = entry.codigo,
    mensaje = entry.mensaje,
    path = kong.request.get_path(),
    correlationId = ngx.ctx.bolsa_cid or "00000000-0000-0000-0000-000000000000",
    detalles = cjson.empty_array,
  }

  ngx.arg[1] = cjson.encode(payload)
end

return ErrorFormatterHandler
