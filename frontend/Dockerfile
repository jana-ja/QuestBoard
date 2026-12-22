# syntax=docker/dockerfile:1

# --- Build stage: turn the React app into static files ------------------------
# $BUILDPLATFORM: run on the machine's own architecture. The result is plain
# HTML/JS/CSS and fits every platform, so there is no need for slow emulation.
FROM --platform=$BUILDPLATFORM node:26.15.1-slim AS builder

WORKDIR /app

# Dependencies first, so this layer stays cached until the lockfile changes.
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm \
    npm ci

COPY . .
RUN npm run build

# --- Runtime stage: Caddy serves the files, no Node at runtime ----------------
FROM caddy:2.11.9-alpine

# Links the package in the registry to this repository.
LABEL org.opencontainers.image.source=https://github.com/jana-ja/QuestBoard

# The Caddyfile is mounted from infra/Caddyfile (see infra/compose.yaml),
# so changing the routing does not require rebuilding the image.
COPY --from=builder /app/dist /srv
