FROM golang:1.26-alpine@sha256:4d2cf55d41880773be5cf6ad35fbdd53d3555d44e476a7892594482eac973bbe AS build
WORKDIR /src
COPY services/gnss-ingestor/go.mod ./services/gnss-ingestor/
COPY services/gnss-ingestor ./services/gnss-ingestor
WORKDIR /src/services/gnss-ingestor
RUN go build -trimpath -ldflags='-s -w' -o /out/gnss-ingestor ./cmd/ingestor

FROM alpine:3.22@sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f
RUN addgroup -S nlgcp && adduser -S -G nlgcp nlgcp
# Phase 5D: targeted Alpine security upgrades available in the repos
# (busybox/libssl family + zlib) without changing the pinned base digest.
RUN apk upgrade --no-cache busybox busybox-binsh ssl_client libcrypto3 libssl3 zlib
COPY --from=build /out/gnss-ingestor /usr/local/bin/gnss-ingestor
USER nlgcp
EXPOSE 8081
ENTRYPOINT ["/usr/local/bin/gnss-ingestor"]
