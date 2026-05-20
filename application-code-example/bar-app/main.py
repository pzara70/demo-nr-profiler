from uvicorn import run
from src.app import app

# This is the entrypoint for local development, and can be executed with:
# poetry run python main.py
if __name__ == "__main__":
    run("src.app:app", host="0.0.0.0", port=8000, reload=False, env_file=".env")
