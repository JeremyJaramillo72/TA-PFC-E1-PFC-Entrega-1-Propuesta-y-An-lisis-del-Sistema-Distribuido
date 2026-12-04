#!/bin/sh
set -eu

TEMPLATE="/etc/kong/kong.yml.tpl"
RENDERED="/tmp/kong-rendered.yml"

JWT_ISSUER="${JWT_ISSUER:-https://identidad.bolsaempleo.uteq.edu.ec}"
JWT_PUBLIC_KEY_PATH="${JWT_PUBLIC_KEY_PATH:-/var/run/bolsa-secrets/jwt_public.pem}"
REDIS_GATEWAY_HOST="${REDIS_GATEWAY_HOST:-redis-gateway}"
REDIS_GATEWAY_PORT="${REDIS_GATEWAY_PORT:-6379}"
REDIS_GATEWAY_PASSWORD="${REDIS_GATEWAY_PASSWORD:-}"
RATE_LIMIT_AUTH_PER_MIN="${RATE_LIMIT_AUTH_PER_MIN:-100}"
RATE_LIMIT_LOGIN_PER_MIN="${RATE_LIMIT_LOGIN_PER_MIN:-10}"

echo "[kong-gateway] Esperando clave pública RSA en ${JWT_PUBLIC_KEY_PATH}..."
TRIES=0
while [ ! -s "${JWT_PUBLIC_KEY_PATH}" ]; do
  TRIES=$((TRIES + 1))
  if [ "${TRIES}" -ge 60 ]; then
    echo "[kong-gateway] ERROR: No se encontró la clave pública RSA tras 60 s." >&2
    exit 1
  fi
  sleep 1
done

INDENTED_PEM="/tmp/jwt_pub_indented.pem"
sed 's/^/          /' "${JWT_PUBLIC_KEY_PATH}" > "${INDENTED_PEM}"

awk -v iss="${JWT_ISSUER}" \
    -v rhost="${REDIS_GATEWAY_HOST}" \
    -v rport="${REDIS_GATEWAY_PORT}" \
    -v rpass="${REDIS_GATEWAY_PASSWORD}" \
    -v rlauth="${RATE_LIMIT_AUTH_PER_MIN}" \
    -v rllogin="${RATE_LIMIT_LOGIN_PER_MIN}" \
    -v pemfile="${INDENTED_PEM}" '
  /__JWT_PUBLIC_KEY_INDENTED__/ {
    while ((getline line < pemfile) > 0) print line
    close(pemfile)
    next
  }
  {
    gsub(/__JWT_ISSUER__/, iss)
    gsub(/__REDIS_GATEWAY_HOST__/, rhost)
    gsub(/__REDIS_GATEWAY_PORT__/, rport)
    gsub(/__REDIS_GATEWAY_PASSWORD__/, rpass)
    gsub(/__RATE_LIMIT_AUTH_PER_MIN__/, rlauth)
    gsub(/__RATE_LIMIT_LOGIN_PER_MIN__/, rllogin)
    print
  }
' "${TEMPLATE}" > "${RENDERED}"

rm -f "${INDENTED_PEM}"

export KONG_DECLARATIVE_CONFIG="${RENDERED}"
echo "[kong-gateway] Validando configuración declarativa..."
kong config parse "${RENDERED}"

echo "[kong-gateway] Iniciando Kong Gateway OSS en modo declarativo..."
exec /docker-entrypoint.sh kong docker-start
