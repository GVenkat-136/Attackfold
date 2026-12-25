#!/usr/bin/env bash
# Builds the images that Sweeps run in.
set -euo pipefail
cd "$(dirname "$0")/.."
docker build --quiet -t attackfold/fetch:1 workers/sandbox/image >/dev/null
docker build --quiet -t attackfold/secrets-gitleaks:8.30.1 scanners/secrets-gitleaks >/dev/null
docker build --quiet -t attackfold/deps-trivy:0.77.0 scanners/deps-trivy >/dev/null
docker build --quiet -t attackfold/secrets-trufflehog:3.101.0 scanners/secrets-trufflehog >/dev/null
docker build --quiet -t attackfold/code-opengrep:2.2.0 scanners/code-opengrep >/dev/null
