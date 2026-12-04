"""Private object storage. Keys are generated internally; user text never forms a path."""

import hashlib
import os
import re
import shutil
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path

KEY_PATTERN = re.compile(r"^(quarantine|objects)/[0-9a-f]{32}$")


class ObjectTooLargeError(Exception):
    pass


@dataclass(frozen=True)
class StoredObject:
    size_bytes: int
    sha256: str


def new_key(area: str) -> str:
    return f"{area}/{uuid.uuid4().hex}"


class LocalStorage:
    """Development adapter: a private folder outside any web-served directory."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()

    def path(self, key: str) -> Path:
        if not KEY_PATTERN.fullmatch(key):
            raise ValueError("invalid object key")
        return self.root / key

    async def write(self, key: str, chunks: AsyncIterator[bytes], *, limit: int) -> StoredObject:
        """Stream to disk, publishing the object only once it has arrived completely."""
        target = self.path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(f"{target.name}.{uuid.uuid4().hex}.part")
        digest, size = hashlib.sha256(), 0
        try:
            with partial.open("xb") as handle:
                async for chunk in chunks:
                    size += len(chunk)
                    if size > limit:
                        raise ObjectTooLargeError
                    digest.update(chunk)
                    handle.write(chunk)
            os.replace(partial, target)
        finally:
            partial.unlink(missing_ok=True)
        return StoredObject(size, digest.hexdigest())

    def copy(self, source: str, target: str) -> None:
        destination = self.path(target)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.path(source), destination)

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)

    def exists(self, key: str) -> bool:
        return self.path(key).is_file()
