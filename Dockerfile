# dockerfile
FROM node:18-alpine AS node_builder
WORKDIR /app/frontend

COPY app/frontend/package*.json ./
RUN apk add --no-cache python3 make g++ \
    && npm ci

COPY app/frontend .
RUN npm run build

FROM python:3.13-alpine
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python3 -m spacy download en_core_web_sm

COPY app .

COPY --from=node_builder /app/frontend/dist frontend/dist

RUN rmdir /app/pubsub_mock 2>/dev/null || true

EXPOSE 5000
WORKDIR /
CMD ["python", "-m", "app.main"]
