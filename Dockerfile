FROM python:3.13-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python3 -m spacy download en_core_web_sm

COPY app .
RUN rmdir /app/pubsub_mock 2>/dev/null || true

EXPOSE 5000
WORKDIR /
CMD ["python", "-m", "app.main"]
