FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
COPY agent ./agent
COPY api ./api
COPY evals ./evals

RUN pip install --no-cache-dir --quiet .

EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
