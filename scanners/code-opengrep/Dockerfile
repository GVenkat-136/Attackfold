# Each download is pinned: a checksum for the engine, a commit for the rules.
FROM scratch AS engine-arm64
ADD --chmod=755 --checksum=sha256:135a399a546e555f386dec49fd66ccd4a569245d0e304b0109974c98d97470ca https://github.com/opengrep/opengrep/releases/download/v2.2.0/opengrep_linux_aarch64 /opengrep

FROM scratch AS engine-amd64
ADD --chmod=755 --checksum=sha256:c5c4eaa125fb86348107e90faedee4fb8dfcd69b02eede3d035a7dd798e73a74 https://github.com/opengrep/opengrep/releases/download/v2.2.0/opengrep_linux_x86 /opengrep

FROM engine-${TARGETARCH} AS engine

FROM scratch AS elttam
ADD https://github.com/elttam/semgrep-rules.git#244268562cc92d33f54b8a60a187df5520f91b26 /

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --no-create-home scanner
COPY --from=engine /opengrep /usr/local/bin/opengrep
COPY --from=elttam /rules /app/rules/elttam
COPY --from=elttam /LICENSE /app/rules/elttam-LICENSE
# This one does not load, and would fail the whole scan.
RUN rm /app/rules/elttam/generic/jsp-likely-xss.yaml
COPY rules /app/rules/attackfold
COPY wrapper.py converter.py semgrepignore /app/
USER 10001
ENTRYPOINT ["timeout", "330", "python", "-I", "/app/wrapper.py"]
