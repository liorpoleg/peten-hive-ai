# This file was seperated from the rest of the core build
# to be able to build it seperately. This allows gathering the
# dependencies in the internet and still build it offline
FROM python:3.13-slim-bullseye AS base

# Debian bullseye is EOL; deb.debian.org no longer serves bullseye-security packages.
# Fall back to the pinned snapshot mirror the image already references in commented-out form.
RUN sed -i \
  -e 's|^deb http://deb\.debian\.org|# deb http://deb.debian.org|' \
  -e 's|^# deb http://snapshot\.debian\.org|deb http://snapshot.debian.org|' \
  /etc/apt/sources.list \
  && echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99snapshot

# Need a compiler to build pg for python
RUN apt-get update && apt-get install -y \
  libpq-dev \
  gcc \
  && rm -rf /var/lib/apt/lists/*

# Set workdir inside docker
WORKDIR /

# Install python packages using UV
ENV PATH="/.venv/bin:$PATH"
ENV UV_HTTP_TIMEOUT=120
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /bin/
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project
