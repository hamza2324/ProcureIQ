"""Internal content-addressed storage; callers must enforce workspace authorization."""

import hashlib
import re
from pathlib import Path
from typing import Protocol


class Storage(Protocol):
    def put(self, content: bytes) -> str: ...
    def get(self, key: str) -> bytes: ...


class LocalStorage:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def _path(self, key: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{64}", key):
            raise ValueError("Invalid storage key")
        target = (self.root / key[:2] / key).resolve()
        if not target.is_relative_to(self.root):
            raise ValueError("Storage path escapes root")
        return target

    def put(self, content: bytes) -> str:
        key = hashlib.sha256(content).hexdigest()
        target = self._path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation prevents overwriting immutable content.
        try:
            with target.open("xb") as stream:
                stream.write(content)
        except FileExistsError:
            if target.read_bytes() != content:
                raise OSError("Stored content integrity failure") from None
        return key

    def get(self, key: str) -> bytes:
        content = self._path(key).read_bytes()
        if hashlib.sha256(content).hexdigest() != key:
            raise OSError("Stored content integrity failure")
        return content
