"""Internal content-addressed storage; callers must enforce workspace authorization."""

import hashlib
import os
import re
import tempfile
from pathlib import Path
from typing import Protocol


class Storage(Protocol):
    def put(self, content: bytes) -> str: ...
    def get(self, key: str) -> bytes: ...


class LocalStorage:
    def __init__(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.root = root.resolve()

    def _path(self, key: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{64}", key):
            raise ValueError("Invalid storage key")
        parent = self.root / key[:2]
        parent.mkdir(exist_ok=True)
        resolved_parent = parent.resolve()
        if not resolved_parent.is_relative_to(self.root):
            raise ValueError("Storage path escapes root")
        target = resolved_parent / key
        if target.is_symlink():
            raise ValueError("Storage path escapes root")
        return target

    def put(self, content: bytes) -> str:
        key = hashlib.sha256(content).hexdigest()
        target = self._path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if self.get(key) != content:
                raise OSError("Stored content integrity failure")
            return key
        # Publish a complete fsynced blob atomically, never a partial final file.
        descriptor, temporary = tempfile.mkstemp(prefix=".upload-", dir=target.parent)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temporary, target)
            except FileExistsError:
                self.get(key)
        finally:
            os.unlink(temporary)
        return key

    def get(self, key: str) -> bytes:
        content = self._path(key).read_bytes()
        if hashlib.sha256(content).hexdigest() != key:
            raise OSError("Stored content integrity failure")
        return content
