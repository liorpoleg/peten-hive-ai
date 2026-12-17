# This file was seperated from the rest of the frontend build
# to be able to build it seperately. This allows gathering the
# dependencies in the internet and still build it offline

# Install dependencies only when needed
FROM node:24.3.0-alpine AS base
# Check https://github.com/nodejs/docker-node/tree/b4117f9333da4138b03a546ec926ef50a31506c3#nodealpine to understand why libc6-compat might be needed.
RUN apk add --no-cache libc6-compat

WORKDIR /frontend

COPY .yarn/ ./.yarn/
COPY .pnp.cjs  .pnp.loader.mjs .yarnrc.yml package.json yarn.lock ./

RUN yarn install
