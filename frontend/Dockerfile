# syntax=docker/dockerfile:1
# ── Stage 1: build the static assets ────────────────────────────────────────
FROM node:22-alpine AS build
WORKDIR /app

# Install deps from the lockfile first (cached unless the lockfile changes).
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# The API base URL is baked into the bundle at build time. Default "" makes the
# SPA issue same-origin requests (/api/v1/...), which nginx proxies to the
# backend. Override with --build-arg VITE_API_URL=https://api.example.com to
# point at a separately-hosted API instead.
ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# ── Stage 2: serve with nginx ───────────────────────────────────────────────
FROM nginx:1.27-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
