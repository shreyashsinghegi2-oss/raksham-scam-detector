# Serves the committed NumPy-only model in deploy/model/, so this builds from a clean clone with no dataset.
# To train from your own copy of the dataset instead, use Dockerfile.full (see the README).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY deploy/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt uvicorn

# deploy/api/index.py finds the model at ../model, so keep the same layout under /app.
COPY deploy/api ./api
COPY deploy/model ./model

RUN useradd --create-home app && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"
CMD ["uvicorn", "--app-dir", "api", "index:app", "--host", "0.0.0.0", "--port", "8000"]
