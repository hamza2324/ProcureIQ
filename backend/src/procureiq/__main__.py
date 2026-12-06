"""Single-command local application launcher; no secrets or Docker required."""

import argparse
import os
import shutil
import socket
import subprocess
import threading
import webbrowser
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config


def main():
    parser = argparse.ArgumentParser(description="Start the complete local ProcureIQ application")
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    for port in range(args.port, args.port + 20):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            args.port = port
            break
    else:
        raise SystemExit("No free local port available; stop an old instance or choose --port.")
    root = Path(__file__).resolve().parents[3]
    os.chdir(root)
    Path("data").mkdir(exist_ok=True)
    command.upgrade(Config("alembic.ini"), "head")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if npm is None:
        raise SystemExit("Node.js and npm are required. Install Node.js 24 and run again.")
    if not Path("apps/web/node_modules").exists():
        subprocess.run([npm, "ci", "--prefix", "apps/web"], check=True)
    output = Path("apps/web/dist/index.html")
    inputs = [*Path("apps/web/src").rglob("*"), Path("apps/web/package-lock.json")]
    if not output.exists() or any(
        p.is_file() and p.stat().st_mtime > output.stat().st_mtime for p in inputs
    ):
        subprocess.run([npm, "run", "build", "--prefix", "apps/web"], check=True)
    url = f"http://127.0.0.1:{args.port}/ProcureIQ/#/app"
    print(f"ProcureIQ: {url}\nNo access key required. Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(2, lambda: webbrowser.open(url)).start()
    uvicorn.run("procureiq.main:app", host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
