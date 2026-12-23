FROM python:3.12-slim

WORKDIR /app

COPY app/ .

USER 10001:10001

EXPOSE 8080

CMD ["python", "-m", "http.server", "8080"]
