FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY lamevents_simple.py explain.py test_lamevents_simple.py pytest.ini ./
EXPOSE 8000
CMD ["uvicorn", "lamevents_simple:app", "--host", "0.0.0.0", "--port", "8000"]
