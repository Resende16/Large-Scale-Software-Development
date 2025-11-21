FROM python:3.13-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python3 -m spacy download en_core_web_sm
COPY app.py .
COPY src ./src
EXPOSE 5000
CMD ["python", "app.py"]
