"""Local preview of built SPA and DRF on one origin."""

from pathlib import Path
import os, sys, subprocess

root = Path(__file__).resolve().parent.parent
os.chdir(root)
sys.path.insert(0, str(root / "backend"))
os.environ.setdefault("XDG_CACHE_HOME", str(root / ".local"))
from dotenv import load_dotenv

load_dotenv()
if os.getenv("LOCAL_DEV") != "1":
    raise SystemExit("Local preview only")
if (root / ".local/data/PG_VERSION").exists():
    from importlib.util import find_spec

    import fcntl

    # pg_ctl status relies on a process ID that may be in another PID namespace.
    # Probe the private socket instead. Never compete with an existing lock.
    binaries = Path(find_spec("pgserver").origin).parent / "pginstall/bin"
    data = root / ".local/data"
    socket = root / ".local/pg"
    with (root / ".local/start.lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        check = subprocess.run(
            [
                str(binaries / "pg_isready"),
                "-h",
                str(socket),
                "-U",
                "banquet",
                "-d",
                "postgres",
            ]
        )
        if check.returncode:
            if (
                check.returncode != 2
                or (data / "postmaster.pid").exists()
                or (socket / ".s.PGSQL.5432.lock").exists()
            ):
                raise SystemExit(
                    "Database not ready. Inspect the existing cluster before restarting."
                )
            subprocess.run(
                [
                    str(binaries / "pg_ctl"),
                    "-D",
                    str(data),
                    "-o",
                    f"-k {socket} -h ''",
                    "-l",
                    str(root / ".local/postgres.log"),
                    "start",
                ],
                check=True,
            )
from config.wsgi import application
from waitress import serve

serve(application, host="0.0.0.0", port=3000, threads=8)
