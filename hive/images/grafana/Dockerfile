FROM grafana/grafana:12.0.2
COPY ./datasources.yml /etc/grafana/provisioning/datasources/datasources.yml
COPY ./providers.yml /etc/grafana/provisioning/dashboards/providers.yml
COPY ./dashboards /dashboards
COPY --chmod=755 ./entrypoint.sh /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
