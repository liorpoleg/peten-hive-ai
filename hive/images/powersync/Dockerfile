FROM hive/powersync-base

COPY --chmod=755 entrypoint.sh /entrypoint.sh
COPY powersync.yaml.template /config/powersync.yaml.template
COPY streams/ /config/streams/
COPY --chmod=755 compact.sh /scripts/compact.sh
COPY crontab /etc/cron.d/powersync

ENTRYPOINT ["/entrypoint.sh"]
