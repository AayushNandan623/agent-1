FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

# Copy source code
COPY agentwatch/ agentwatch/

EXPOSE 8000

CMD ["uvicorn", "agentwatch.main:app", "--host", "0.0.0.0", "--port", "8000"]
