# One image for the free Hugging Face Space: HAPI FHIR (in memory), the API and the built UI.
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM hapiproject/hapi:v8.12.0-2 AS hapi

FROM eclipse-temurin:21-jre
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /usr/local/bin/uv
RUN userdel -r ubuntu && useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    UV_PYTHON_INSTALL_DIR=/home/user/.python \
    UV_COMPILE_BYTECODE=1
WORKDIR /home/user/app

COPY --chown=user --from=hapi /app/main.war hapi/main.war
COPY --chown=user backend/pyproject.toml backend/uv.lock backend/
RUN cd backend && uv sync --frozen --no-dev --python 3.13
COPY --chown=user backend/app backend/app
COPY --chown=user --from=web /web/dist frontend/dist
COPY --chown=user deploy/start.sh start.sh

ENV STT_MODEL=whisper-large-v3 \
    LLM_MODEL=openai/gpt-oss-120b \
    FHIR_BASE_URL=http://127.0.0.1:8080/fhir \
    RXNORM_BASE_URL=https://rxnav.nlm.nih.gov/REST \
    DATABASE_PATH=/tmp/consultscribe/app.db \
    AUDIO_DIR=/tmp/consultscribe/audio \
    FRONTEND_DIST=/home/user/app/frontend/dist

EXPOSE 7860
CMD ["sh", "start.sh"]
