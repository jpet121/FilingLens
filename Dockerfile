FROM python:3.14-slim-bookworm@sha256:e60ad028afdcdd14772a3d46decf0eaf616720f9102aeb4397a2045ff6718c3d

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    FILINGLENS_MODE=production FILINGLENS_HOME=/var/lib/filinglens \
    FILINGLENS_SCHEMA=filinglens FILINGLENS_WORKER_ENABLED=0 \
    FILINGLENS_SEMANTIC_MODEL=/opt/filinglens-model FILINGLENS_APP_PORT=8443
WORKDIR /app
COPY requirements-lock.txt ./
RUN python -m pip install --no-cache-dir -r requirements-lock.txt
COPY filinglens ./filinglens
COPY static ./static
COPY templates ./templates
COPY scripts/model_setup.py ./scripts/model_setup.py
COPY LICENSE THIRD_PARTY_NOTICES.md ./
RUN python scripts/model_setup.py --model-dir /opt/filinglens-model \
    && groupadd --gid 10001 filinglens \
    && useradd --uid 10001 --gid 10001 --no-create-home filinglens \
    && mkdir -p /var/lib/filinglens \
    && chown 10001:10001 /var/lib/filinglens
USER 10001:10001
EXPOSE 8443
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD ["python", "-m", "filinglens.serve", "health"]
CMD ["python", "-m", "filinglens.serve"]
