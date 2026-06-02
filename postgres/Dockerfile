FROM postgres:latest

# Install build dependencies and pgvector
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    build-essential \
    postgresql-server-dev-all \
    && git clone --branch v0.8.0 https://github.com/pgvector/pgvector.git /tmp/pgvector \
    && cd /tmp/pgvector \
    && make \
    && make install \
    && apt-get purge -y git build-essential \
    && apt-get autoremove -y \
    && rm -rf /tmp/pgvector /var/lib/apt/lists/*
