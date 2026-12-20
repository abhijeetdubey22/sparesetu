"""Local & Render/Railway entrypoint for SpareSetu (Vercel uses pyproject.toml -> app_server:handler)."""
from app_server import run_server

if __name__ == "__main__":
    run_server()
