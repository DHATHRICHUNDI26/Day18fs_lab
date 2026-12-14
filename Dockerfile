
FROM python:3.11-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy dependency definitions
COPY pyproject.toml uv.lock README.md ./

# Copy application source
COPY src ./src

# Install the application and production dependencies
RUN uv sync --frozen --no-dev

# Use the project virtual environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "day18lab.main:app", "--host", "0.0.0.0", "--port", "8000"]
