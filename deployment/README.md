# Deployment

Set `APP_ENV=production`, a strong unique `SECRET_KEY`, and a production `DATABASE_URL`. Run the Docker image with a persistent database volume or an external PostgreSQL service. Terminate HTTPS at a trusted reverse proxy and configure secure cookies. Do not commit `.env` or credentials.

For schema evolution, use Alembic/Flask-Migrate migrations before deploying model changes. The current development factory calls `create_all()` for a clean first run; it is not a production migration strategy.
