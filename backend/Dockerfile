FROM python:3.14-slim
WORKDIR /srv
# Un worker por defecto: el limitador de autenticación vive en memoria del
# proceso. FORWARDED_ALLOW_IPS debe declararse sólo con los proxies propios.
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    WEB_CONCURRENCY=1 \
    FORWARDED_ALLOW_IPS=127.0.0.1
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 libgdk-pixbuf-2.0-0 \
    libffi8 libcairo2 fonts-dejavu-core shared-mime-info \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini .
COPY scripts/release.sh ./scripts/release.sh
RUN useradd -r -u 10001 lis \
    && chmod +x ./scripts/release.sh \
    && chown -R lis /srv
USER lis
EXPOSE 8000
# El arranque normal no migra ni provisiona: eso lo hace scripts/release.sh
# como paso de despliegue explícito y una sola vez por versión.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --proxy-headers --forwarded-allow-ips \"${FORWARDED_ALLOW_IPS:-127.0.0.1}\" --workers \"${WEB_CONCURRENCY:-1}\""]
