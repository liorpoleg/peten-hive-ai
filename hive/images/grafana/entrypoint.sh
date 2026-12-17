#!/bin/sh
# GF_SECURITY_ADMIN_PASSWORD only applies when the grafana database is first created, so on
# upgraded installs (existing grafana volume) the admin would keep its old password. Reset it on
# every start so the configured password always works.
if [ -n "$GF_SECURITY_ADMIN_PASSWORD" ]; then
  grafana cli --homepath /usr/share/grafana admin reset-admin-password "$GF_SECURITY_ADMIN_PASSWORD" || true
fi
exec /run.sh "$@"
