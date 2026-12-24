FROM node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293 AS build
# Build-time public API URL (inlined by Next.js). Declare explicitly so
# staging same-origin builds (NEXT_PUBLIC_NLGCP_API_URL=".") actually bake in;
# previously the compose build arg was silently ignored (WS2 fix).
ARG NEXT_PUBLIC_NLGCP_API_URL=""
ENV NEXT_PUBLIC_NLGCP_API_URL=${NEXT_PUBLIC_NLGCP_API_URL}
WORKDIR /app
COPY apps/web/package*.json ./
RUN npm ci
COPY apps/web ./
RUN npm run build

FROM node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
# Phase 5D: the runtime never invokes npm/corepack/yarn (CMD is
# `node server.js`); remove them and their vulnerable bundled deps
# (cross-spawn/tar/brace-expansion/…) from the shipped image, and apply
# the targeted Alpine security upgrades available in the repos.
RUN apk upgrade --no-cache busybox busybox-binsh ssl_client libcrypto3 libssl3 musl musl-utils zlib \
    && rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack \
       /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack \
       /usr/local/bin/yarn /usr/local/bin/yarnpkg
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
