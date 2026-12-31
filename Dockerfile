# Stage 1: Build the React frontend
FROM node:24-slim AS frontend-build
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Production Django + Waitress + WeasyPrint image
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend \
    PORT=10000 \
    XDG_CACHE_HOME=/app/.local

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz0b \
    libharfbuzz-subset0 \
    libgdk-pixbuf-2.0-0 \
    libglib2.0-0 \
    shared-mime-info \
    fontconfig \
    fonts-noto-core \
    && rm -rf /var/lib/apt/lists/* \
    && fc-cache -fv

WORKDIR /app

COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock

COPY backend/ ./backend/
COPY --from=frontend-build /frontend/dist ./frontend/dist

RUN useradd --create-home --shell /bin/sh platter \
    && mkdir -p /app/.local/static /app/.local/mail \
    && chown -R platter:platter /app

USER platter

EXPOSE 10000

CMD ["sh", "-c", "python backend/manage.py migrate --noinput && waitress-serve --listen=0.0.0.0:${PORT:-10000} --threads=4 config.wsgi:application"]
