"""Explicit local operator provisioning. Keys are shown only to the operator."""

import argparse
import hashlib
import secrets
from pathlib import Path

from sqlalchemy.orm import Session

from procureiq.config import Settings
from procureiq.database import Workspace, make_engine
from procureiq.records import AccessKey


def provision(engine, name, role="administrator"):
    token = secrets.token_urlsafe(32)
    with Session(engine) as db:
        workspace = Workspace(name=name)
        db.add(workspace)
        db.flush()
        db.add(
            AccessKey(
                digest=hashlib.sha256(token.encode()).hexdigest(),
                workspace_id=workspace.id,
                role=role,
                name=name,
            )
        )
        db.commit()
    return token


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="Local demo")
    parser.add_argument("--output", type=Path, help="Local secret file; never commit")
    args = parser.parse_args()
    token = provision(make_engine(Settings().database_url), args.name)
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(token)
        print("Access key written to the requested local file. Keep it private.")
    else:
        print(token)
