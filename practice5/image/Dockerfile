FROM python:3.12-slim@sha256:4840d514c583a4d3d8cad3940e68dee6f0f6f3635c12fcd0a3d74c21a5b93a54
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates libstdc++6 libgomp1 && rm -rf /var/lib/apt/lists/*
COPY kingfisher /usr/local/bin/kingfisher
RUN chmod +x /usr/local/bin/kingfisher && kingfisher --version
