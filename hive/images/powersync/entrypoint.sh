#!/bin/sh
set -e

# Derive the JWKS key from HIVE_SECRET_KEY (base64url encoding)
# -w 0 is load-bearing: base64 wraps at 76 columns by default, so any HIVE_SECRET_KEY
# longer than ~56 bytes yields a key containing a newline. That newline lands inside the
# `sed -e "s|...|$PS_JWKS_KEY|g"` expression below and breaks it ("unterminated `s' command"),
# powersync crashloops, and because sites.conf names powersync as a static upstream, nginx
# then refuses to start and takes all of Hive down with it.
export PS_JWKS_KEY=$(printf '%s' "$HIVE_SECRET_KEY" | base64 -w 0 | tr '+/' '-_' | tr -d '=')

# Substitute env vars into the config template
: "${HIVE_CORE_DATABASE_NAME:=core}"
: "${HIVE_POWERSYNC_STORAGE_DB:=powersync_storage}"

sed -e "s|\${HIVE_CORE_DATABASE_PASSWORD}|${HIVE_CORE_DATABASE_PASSWORD}|g" \
    -e "s|\${HIVE_CORE_DATABASE_NAME}|${HIVE_CORE_DATABASE_NAME}|g" \
    -e "s|\${HIVE_POWERSYNC_STORAGE_DB}|${HIVE_POWERSYNC_STORAGE_DB}|g" \
    -e "s|\${PS_JWKS_KEY}|${PS_JWKS_KEY}|g" \
    /config/powersync.yaml.template > /tmp/powersync.yaml

# Assemble sync config from per-app stream files
{
  echo "config:"
  echo "  edition: 3"
  echo ""
  echo "streams:"
  for f in /config/streams/*.yaml; do
    # Indent each stream file by 2 spaces to nest under "streams:"
    sed 's/^/  /' "$f"
    echo ""
  done
} > /tmp/sync-config.yaml

# Expand stream shorthands, using function-call syntax for forward-compatibility
# with potential native PowerSync support
IS_STAFF="auth.parameter('clearance') >= 3"
IS_STUDENT="(auth.parameter('clearance') >= 1 AND auth.parameter('clearance') < 3)"
sed -e "s|is_staff()|${IS_STAFF}|g" \
    -e "s|is_student()|${IS_STUDENT}|g" \
    -i /tmp/sync-config.yaml

if [ "${1:-start}" = "start" ]; then
  cron
fi

exec node /app/service/lib/entry.js "${1:-start}" -c /tmp/powersync.yaml
