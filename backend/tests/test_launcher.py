import sys

import pytest
from procureiq import __main__ as launcher


def test_one_command_launcher_migrates_then_serves_loopback(monkeypatch):
    events = []
    monkeypatch.setattr(sys, "argv", ["procureiq", "--no-browser", "--port", "18763"])
    monkeypatch.setattr(
        launcher.command, "upgrade", lambda config, revision: events.append(("migrate", revision))
    )
    monkeypatch.setattr(launcher.shutil, "which", lambda value: "npm")
    monkeypatch.setattr(launcher.subprocess, "run", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        launcher.uvicorn, "run", lambda *args, **kwargs: events.append(("serve", kwargs))
    )
    launcher.main()
    assert events[0] == ("migrate", "head")
    assert events[-1][1]["host"] == "127.0.0.1"
    assert events[-1][1]["port"] == 18763


def test_launcher_reports_missing_node(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["procureiq", "--no-browser"])
    monkeypatch.setattr(launcher.command, "upgrade", lambda *args: None)
    monkeypatch.setattr(launcher.shutil, "which", lambda value: None)
    with pytest.raises(SystemExit, match="Node.js"):
        launcher.main()
