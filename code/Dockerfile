# QLScout artifact image (build from code/):
#   docker build -t qlscout .
#   docker run --rm qlscout                                 # level 1: recompute every statistical test of the paper
#   docker run --rm -it -v "$PWD/work/qlscout:/qlscout/work/qlscout" qlscout bash
# CodeQL is pinned to 2.27.4, the version of every experiment; its bundle ships the JDK used for Java databases.
FROM python:3.12-slim

ARG CODEQL_VERSION=2.27.4
RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL "https://github.com/github/codeql-action/releases/download/codeql-bundle-v${CODEQL_VERSION}/codeql-bundle-linux64.tar.gz" \
    | tar -xz -C /opt
ENV CODEQL_PATH=/opt/codeql/codeql

WORKDIR /qlscout
COPY pyproject.toml README.md ./
COPY qlscout ./qlscout
COPY tests ./tests
COPY repro ./repro
RUN pip install --no-cache-dir -e ".[dev]"
# QLCoder's published per-CVE results and benchmark metadata, at the commit pinned in baselines.py
RUN python -m qlscout.experiments fetch-baselines qlcoder

CMD ["python", "-m", "qlscout.experiments.stats_report", "--out", "/tmp/stats.json"]
