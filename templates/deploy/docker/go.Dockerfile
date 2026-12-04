# Generado por rapid deploy scaffold: imagen multi-stage, usuario sin privilegios y healthcheck.
# Ajusta la versión de Go a la del proyecto y el paquete principal a tu aplicación.
FROM golang:1.25-alpine AS build
WORKDIR /src
COPY go.mod go.sum* ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/app <<MAIN_PACKAGE>>

FROM alpine:3.22
RUN adduser -D -u 10001 app
ENV PORT=<<PORT>>
COPY --from=build /out/app /usr/local/bin/app
USER app
EXPOSE <<PORT>>
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -q -O /dev/null "http://127.0.0.1:${PORT}<<HEALTH_PATH>>" || exit 1
CMD ["app"]
