FROM trufflesecurity/trufflehog@sha256:690ced359cf0dbb746e191ec3e418e0624aeb7af919944128137ce5220e0bdbf AS engine

FROM python:3.12-alpine
RUN apk add --no-cache git ca-certificates && adduser -D -u 10001 scanner
# Unmodified, and run only as a separate program: it is licensed under AGPL-3.0.
COPY --from=engine /usr/bin/trufflehog /usr/local/bin/trufflehog
COPY wrapper.py converter.py /app/
USER 10001
ENTRYPOINT ["timeout", "330", "python", "-I", "/app/wrapper.py"]
