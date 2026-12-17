#!/bin/sh
set -e
export NODE_OPTIONS=--max-old-space-size-percentage=80
# the live service is already on the prometheus port, so drop it or compact can't start alongside it
grep -v 'prometheus_port' /tmp/powersync.yaml > /tmp/compact.yaml
exec node /app/service/lib/entry.js compact -c /tmp/compact.yaml
