# Fetches a repository, and runs the proxy that is its only way out.
FROM python:3.12-alpine
RUN apk add --no-cache git && adduser -D -u 10001 fetch \
    && mkdir /src && chown 10001:10001 /src
COPY fetch.py proxy.py /app/
USER 10001
