FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATA_DIR=/data \
    MEDIA_DIR=/media \
    PUID=1000 \
    PGID=1000 \
    TZ=Europe/Berlin

RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app ./app
COPY examples/*.gif ./examples/
COPY docker-entrypoint.sh /usr/local/bin/

# The container starts as root only to give /data and /media to PUID:PGID (the host user), then the
# entrypoint drops to that user. Running it with `--user` works as well, if the folders are writable for that user.
RUN useradd --system --uid 1000 pixel \
 && mkdir -p /data /media \
 && chown pixel /data /media
VOLUME ["/data", "/media"]
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/options')" || exit 1
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
