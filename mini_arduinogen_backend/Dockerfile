FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential curl libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -g 1000 appuser && \
    useradd -u 1000 -g appuser -m -s /bin/bash appuser

RUN mkdir -p /app/backend /app/uploads /app/data /app/firmware && \
    chmod -R 777 /app && chown -R appuser:appuser /app

COPY --chown=appuser:appuser backend/requirements.txt ./backend/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r backend/requirements.txt

COPY --chown=appuser:appuser backend/ ./backend/
COPY --chown=appuser:appuser start.sh /app/start.sh
RUN chmod +x /app/start.sh

USER appuser
ENV PYTHONPATH=/app

EXPOSE 8000 8001

CMD ["/app/start.sh"]
