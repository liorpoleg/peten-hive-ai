FROM python:3.12.6-bullseye AS wheel-builder

COPY autocheck-framework /src/autocheck
COPY hive-ai-autocheck /src/hive-ai-autocheck
RUN python -m pip wheel --no-deps --wheel-dir /wheels /src/autocheck \
    && python -m pip wheel --no-deps --wheel-dir /wheels /src/hive-ai-autocheck

FROM python:3.12.6-bullseye

RUN mkdir /mnt/autocheck /test
COPY autocheck-framework/sources.list /etc/apt/sources.list
RUN apt-get update \
    && apt-get install -y --no-install-recommends p7zip-full unrar cmake clang \
    && rm -rf /var/lib/apt/lists/*

COPY autocheck-framework/autocheck/requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt

COPY --from=wheel-builder /wheels /tmp/wheels
RUN python -m pip install --no-cache-dir /tmp/wheels/*.whl \
    && rm -rf /tmp/wheels

WORKDIR /test
ENV CLONE_SEGEL_REPO=false
ENTRYPOINT ["pytest", "-p", "autocheck.plugin"]
