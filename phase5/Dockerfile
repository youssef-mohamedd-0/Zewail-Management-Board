FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src

EXPOSE 5000
CMD ["sh", "-c", "python -m flask --app src:create_app init-db && python -m flask --app src:create_app seed-demo && exec python -m flask --app src:create_app run --host=0.0.0.0 --port=5000"]
