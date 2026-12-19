FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_ENV=production
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
RUN mkdir -p /app/instance
COPY . .
EXPOSE 8000
CMD ["gunicorn", "--chdir", "src", "run:app", "--bind", "0.0.0.0:8000", "--workers", "2"]
