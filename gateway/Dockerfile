# Imagen oficial de Kong Gateway OSS 3.7.1 (versión fija, modo declarativo)
FROM kong:3.7.1

USER root

# Plugin propio ligero para que 401/403/429/502/503/504 coincidan con ErrorResponse de openapi.yaml
COPY plugins/bolsa-error-formatter /usr/local/share/lua/5.1/kong/plugins/bolsa-error-formatter
COPY kong.yml /etc/kong/kong.yml.tpl
COPY entrypoint.sh /usr/local/bin/kong-bolsa-entrypoint.sh

RUN sed -i 's/\r$//' /usr/local/bin/kong-bolsa-entrypoint.sh \
    && chmod +x /usr/local/bin/kong-bolsa-entrypoint.sh \
    && mkdir -p /var/run/bolsa-secrets \
    && chown 10001:10001 /var/run/bolsa-secrets \
    && chmod 755 /var/run/bolsa-secrets \
    && chown -R kong:kong /etc/kong /usr/local/share/lua/5.1/kong/plugins/bolsa-error-formatter

USER kong

ENV KONG_DATABASE=off \
    KONG_PROXY_LISTEN="0.0.0.0:8000" \
    KONG_ADMIN_LISTEN="127.0.0.1:8001" \
    KONG_PLUGINS="bundled,bolsa-error-formatter" \
    KONG_DNS_ORDER="LAST,A,CNAME,SRV" \
    KONG_DNS_STALE_TTL="4" \
    KONG_DNS_NOT_FOUND_TTL="5" \
    KONG_PROXY_ACCESS_LOG=/dev/stdout \
    KONG_PROXY_ERROR_LOG=/dev/stderr

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --retries=6 --start-period=15s \
  CMD kong health || exit 1

ENTRYPOINT ["/usr/local/bin/kong-bolsa-entrypoint.sh"]
