FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim
WORKDIR /app

COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --no-install-project

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/src:/app/src/test/backend"
COPY . .
EXPOSE 8000
CMD ["uvicorn", "src.test.backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]