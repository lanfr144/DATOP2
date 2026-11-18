FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m app && chown -R app /app
USER app
# Port of the web interface, from .env (FRONTEND_PORT), 8501 by default
ENV FRONTEND_PORT=8501
EXPOSE ${FRONTEND_PORT}
# Streamlit's own health endpoint (python: the slim image has neither curl nor wget)
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=5 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ[\"FRONTEND_PORT\"]}/_stcore/health', timeout=2)"
CMD ["sh", "-c", "streamlit run app.py --server.port ${FRONTEND_PORT} --server.address 0.0.0.0 --server.headless true --server.maxUploadSize ${MAX_PHOTO_MB:-5} --browser.gatherUsageStats false"]
