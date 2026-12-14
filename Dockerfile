FROM node:22-bookworm-slim AS frontend
WORKDIR /web
COPY frontend/package*.json ./
RUN --mount=type=secret,id=proxy_ca \
    if [ -r /run/secrets/proxy_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/proxy_ca; fi; \
    npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
WORKDIR /app
COPY pyproject.toml ./
COPY --chown=10001:10001 mavih/ ./mavih/
RUN --mount=type=secret,id=proxy_ca \
    if [ -r /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; \
    pip install --no-cache-dir . && mkdir /app/data && chown 10001:10001 /app/data
COPY --from=frontend /web/dist /app/frontend/dist
COPY --chmod=0555 scripts/container.sh /app/container.sh
ENV PORT=3000
USER 10001:10001
EXPOSE 3000
ENTRYPOINT ["sh", "/app/container.sh"]
