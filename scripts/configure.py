"""Create development-only settings for a database the operator already owns."""

import os
from getpass import getpass
from pathlib import Path
from secrets import token_urlsafe

root = Path(__file__).resolve().parent.parent
database = os.environ.get("DATABASE_URL") or getpass("Development PostgreSQL URL: ")
if not database.startswith(("postgres://", "postgresql://")) or any(
    c in database for c in ["\n", "\r", "'"]
):
    raise SystemExit("Use a PostgreSQL URL with percent-encoded credentials.")
path = root / ".env"
with path.open("x", encoding="utf-8") as f:
    path.chmod(0o600)
    f.write(f"""LOCAL_DEV=1
SECRET_KEY={token_urlsafe(64)}
DATABASE_URL='{database}'
ALLOWED_HOSTS=127.0.0.1,localhost
APP_URL=http://localhost:3000
""")
(root / ".local/static").mkdir(exist_ok=True, parents=True)
