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

FROM node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
