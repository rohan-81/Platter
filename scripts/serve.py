"""Production WSGI server trusting reverse-proxy HTTPS headers."""

import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from config.wsgi import application
from waitress import serve

serve(
    application,
    host="0.0.0.0",
    port=int(os.getenv("PORT", "10000")),
    threads=int(os.getenv("WEB_THREADS", "4")),
    trusted_proxy="*",
    trusted_proxy_count=1,
    trusted_proxy_headers={"x-forwarded-proto", "x-forwarded-for"},
    clear_untrusted_proxy_headers=True,
)
