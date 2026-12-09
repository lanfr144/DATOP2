# Image de l'API : le PAQUET est installé dans site-packages (pip install ., sans -e).
# Le conteneur ne dépend donc plus du dossier source.
FROM python:3.12-slim AS app
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir . && mkdir -p /data/photos
EXPOSE 8080
CMD ["uvicorn", "bookandride_api.main:app", "--host", "0.0.0.0", "--port", "8080"]

# Étape de test (docker compose --profile test run --rm tests) : même paquet + pytest + les tests.
FROM app AS test
RUN pip install --no-cache-dir ".[dev]"
COPY tests ./tests
CMD ["pytest", "-q"]
