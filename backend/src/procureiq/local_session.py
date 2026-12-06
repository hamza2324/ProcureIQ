"""Loopback-only desktop session: no user-facing keys or provisioning commands."""

import hashlib
import secrets
import time
from types import SimpleNamespace
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy.orm import Session

from procureiq.database import Workspace


class DesktopSessions:
    def __init__(self, engine, enabled, trusted_clients=None):
        self.engine = engine
        self.enabled = enabled
        self.trusted_clients = set(trusted_clients or ["127.0.0.1", "::1", "testclient"])
        self.sessions = {}

    def check_local(self, request):
        if (
            not self.enabled
            or not request.client
            or request.client.host not in self.trusted_clients
        ):
            raise HTTPException(403, "Desktop mode is available only on this computer")
        origin = request.headers.get("origin")
        if origin and urlparse(origin).hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise HTTPException(403, "Untrusted origin")
        host = request.url.hostname
        if host not in {"127.0.0.1", "localhost", "::1", "testserver"}:
            raise HTTPException(403, "Untrusted host")

    def resolve(self, request):
        token = request.cookies.get("procureiq_session", "")
        record = self.sessions.get(hashlib.sha256(token.encode()).hexdigest())
        if not record or record["expires"] < time.time():
            return None
        self.check_local(request)
        return SimpleNamespace(
            workspace_id=record["workspace_id"], role="administrator", name="Local operator"
        )

    def router(self):
        router = APIRouter(prefix="/api/v1/auth")

        @router.post("/desktop")
        def desktop(request: Request, response: Response):
            self.check_local(request)
            with Session(self.engine) as db:
                workspace = db.get(Workspace, "desktop-local")
                if workspace is None:
                    workspace = Workspace(id="desktop-local", name="My procurement workspace")
                    db.add(workspace)
                    db.commit()
            token = secrets.token_urlsafe(32)
            # Sessions expire after twelve hours; restart clears all desktop sessions.
            self.sessions = {k: v for k, v in self.sessions.items() if v["expires"] > time.time()}
            self.sessions[hashlib.sha256(token.encode()).hexdigest()] = {
                "workspace_id": "desktop-local",
                "expires": time.time() + 43200,
            }
            response.set_cookie(
                "procureiq_session",
                token,
                httponly=True,
                samesite="strict",
                max_age=43200,
                path="/",
            )
            return {"name": "Local operator", "mode": "desktop", "workspace_id": "desktop-local"}

        @router.post("/logout")
        def logout(request: Request, response: Response):
            token = request.cookies.get("procureiq_session", "")
            self.sessions.pop(hashlib.sha256(token.encode()).hexdigest(), None)
            response.delete_cookie("procureiq_session", path="/")
            return {"status": "signed_out"}

        return router
