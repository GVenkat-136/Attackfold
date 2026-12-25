FROM ghcr.io/gitleaks/gitleaks:v8.30.1 AS engine

FROM python:3.12-alpine
RUN apk add --no-cache git && adduser -D -u 10001 scanner
COPY --from=engine /usr/bin/gitleaks /usr/local/bin/gitleaks
COPY wrapper.py converter.py gitleaks.toml /app/
USER 10001
ENTRYPOINT ["timeout", "330", "python", "-I", "/app/wrapper.py"]
