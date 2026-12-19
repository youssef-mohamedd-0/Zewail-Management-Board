"""Entry point: ``python run.py`` (APP_ENV selects the config, default development)."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
