# Pinned by digest: Trivy releases were tampered with in March 2026.
FROM aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36 AS engine

FROM python:3.12-alpine
RUN apk add --no-cache git && adduser -D -u 10001 scanner && mkdir /db && chown scanner /db
COPY --from=engine /usr/local/bin/trivy /usr/local/bin/trivy
COPY wrapper.py converter.py update.py /app/
USER 10001
ENTRYPOINT ["timeout", "330", "python", "-I", "/app/wrapper.py"]
