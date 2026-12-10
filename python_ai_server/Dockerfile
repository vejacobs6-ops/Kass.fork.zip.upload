# KOMMANDRA AI - container image
# Build:  docker build -t kommandra .
# Run:    docker run -p 8000:8000 -e KOMMANDRA_PASSWORD=yourpassword -v kommandra_data:/app/data kommandra
FROM python:3.12-slim

ARG INSTALL_LLAMA=false
RUN if [ "$INSTALL_LLAMA" = "true" ]; then pip install --no-cache-dir llama-cpp-python; fi

WORKDIR /app
COPY config.py engine.py security.py server.py dashboard.html login.html requirements.txt start.sh ./

RUN useradd --create-home kommandra \
    && mkdir -p /app/data /app/models \
    && chown -R kommandra:kommandra /app
USER kommandra

ENV KOMMANDRA_HOST=0.0.0.0 \
    KOMMANDRA_PORT=8000 \
    KOMMANDRA_SETTINGS=/app/data/settings.json \
    PYTHONUNBUFFERED=1

VOLUME ["/app/data", "/app/models"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health')"

CMD ["python", "server.py"]
