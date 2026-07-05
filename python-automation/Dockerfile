FROM python:3.13-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --system --no-create-home runner && \
    mkdir -p /app/logs /app/uploads && \
    chown -R runner:runner /app

USER runner

CMD ["python", "-u", "scheduler.py"]
