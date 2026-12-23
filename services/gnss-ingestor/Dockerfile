FROM golang:1.24-alpine@sha256:8bee1901f1e530bfb4a7850aa7a479d17ae3a18beb6e09064ed54cfd245b7191 AS build
WORKDIR /src
COPY services/gnss-ingestor/go.mod ./services/gnss-ingestor/
COPY services/gnss-ingestor ./services/gnss-ingestor
WORKDIR /src/services/gnss-ingestor
RUN go build -trimpath -ldflags='-s -w' -o /out/gnss-ingestor ./cmd/ingestor

FROM alpine:3.22@sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f
RUN addgroup -S nlgcp && adduser -S -G nlgcp nlgcp
COPY --from=build /out/gnss-ingestor /usr/local/bin/gnss-ingestor
USER nlgcp
EXPOSE 8081
ENTRYPOINT ["/usr/local/bin/gnss-ingestor"]
