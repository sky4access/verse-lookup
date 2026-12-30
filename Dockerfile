FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY books.py lookup.py markup.py parser.py bootstrap.py server.py ./
COPY static ./static

ENV HOST=0.0.0.0
ENV PORT=8080
ENV BIBLE_DIR=/data
ENV PYTHONUNBUFFERED=1

EXPOSE 8080

CMD ["python", "server.py"]
