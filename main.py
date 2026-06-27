"""
Entry point for the Task Manager backend.

Starts two servers:
  • HTTP  (PORT_HTTP,  default 8080) — redirects every request to HTTPS
  • HTTPS (PORT_HTTPS, default 8443) — the main FastAPI app

Self-signed certs are auto-generated in ./certs/ on first run.
Override with SSL_KEY_PATH / SSL_CERT_PATH to use real certificates.

Usage:
    python main.py
"""

import os
import threading

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse

load_dotenv()

PORT_HTTPS   = int(os.getenv("PORT_HTTPS",   "8443"))
PORT_HTTP    = int(os.getenv("PORT_HTTP",    "8080"))
SSL_KEY_PATH = os.getenv("SSL_KEY_PATH",  "")
SSL_CERT_PATH= os.getenv("SSL_CERT_PATH", "")
DATA_FILE    = os.getenv("DATA_FILE",     "") or None
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]
HOST         = os.getenv("HOST", "0.0.0.0")


# ── Build the main app ────────────────────────────────────────────────────────

from app import create_app

app = create_app(data_file=DATA_FILE, cors_origins=CORS_ORIGINS)


# ── HTTP → HTTPS redirect mini-app ───────────────────────────────────────────

redirect_app = FastAPI(docs_url=None, redoc_url=None)

@redirect_app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def redirect_to_https(request: Request, path: str):
    https_url = str(request.url).replace(
        f"http://", f"https://", 1
    ).replace(f":{PORT_HTTP}", f":{PORT_HTTPS}", 1)
    return RedirectResponse(url=https_url, status_code=301)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _run_redirect_server() -> None:
    uvicorn.run(redirect_app, host=HOST, port=PORT_HTTP, log_level="warning")


def _resolve_certs() -> tuple[str, str]:
    """Return (key_path, cert_path) — generate self-signed if not provided."""
    if SSL_KEY_PATH and SSL_CERT_PATH:
        return SSL_KEY_PATH, SSL_CERT_PATH

    from app.certs import ensure_certs
    key, cert = ensure_certs()
    return str(key), str(cert)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    key_path, cert_path = _resolve_certs()

    print(f"  HTTP  redirect : http://{HOST}:{PORT_HTTP}")
    print(f"  HTTPS API      : https://{HOST}:{PORT_HTTPS}")
    print(f"  Swagger UI     : https://localhost:{PORT_HTTPS}/docs")
    print(f"  ReDoc          : https://localhost:{PORT_HTTPS}/redoc")
    if DATA_FILE:
        print(f"  Persistence    : {DATA_FILE}")
    else:
        print("  Persistence    : in-memory only")
    print()

    # HTTP redirect runs in a background daemon thread
    redirect_thread = threading.Thread(target=_run_redirect_server, daemon=True)
    redirect_thread.start()

    # HTTPS server runs in the main thread
    uvicorn.run(
        app,
        host=HOST,
        port=PORT_HTTPS,
        ssl_keyfile=key_path,
        ssl_certfile=cert_path,
        log_level="info",
    )
