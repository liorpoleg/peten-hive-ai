FROM journeyapps/powersync-service:latest
USER root
RUN apk add --no-cache cronie && ln -s /usr/sbin/crond /usr/sbin/cron
