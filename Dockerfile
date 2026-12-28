FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# Search model for the study guide (ADR-0003). Its own layer, so code changes don't download it again.
COPY scripts/__init__.py scripts/fetch_embedding_model.py scripts/
RUN python -m scripts.fetch_embedding_model

COPY . .
RUN useradd --create-home appuser && mkdir -p /app/data && chown -R appuser /app
USER appuser

# Railway injects $PORT; default to 8501 locally.
EXPOSE 8501
CMD ["sh", "-c", "streamlit run app.py --server.port=${PORT:-8501} --server.address=0.0.0.0"]
