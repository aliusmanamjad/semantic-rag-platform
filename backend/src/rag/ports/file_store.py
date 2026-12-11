"""File-store port: implementations live in the framework-facing app layer."""

from __future__ import annotations

import hashlib
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Protocol

from rag.domain.errors import ValidationError
from rag.domain.files import PDF_SIGNATURE, content_path, safe_suffix


@dataclass(frozen=True)
class StoredFile:
    """Result of a streaming write; `already_present` enables exact dedupe."""

    relative_path: str
    sha256: str
    size: int
    head: bytes
    already_present: bool


class FileStore(Protocol):
    """Store original bytes immutably under a content-addressed path."""

    def save_stream(
        self,
        stream: BinaryIO,
        *,
        max_bytes: int,
        chunk_bytes: int,
        suffix: str = ".pdf",
    ) -> StoredFile:
        """Stream to temporary storage, hash all bytes, then atomically publish."""
        ...


class LocalFileStore:
    """One-filesystem implementation using `.part` temporaries and `os.replace`."""

    def __init__(self, root: Path, staging_dir: Path) -> None:
        self._root = root
        self._staging = staging_dir

    def save_stream(
        self,
        stream: BinaryIO,
        *,
        max_bytes: int,
        chunk_bytes: int,
        suffix: str = ".pdf",
    ) -> StoredFile:
        extension = safe_suffix(suffix)
        self._staging.mkdir(parents=True, exist_ok=True)
        temporary = self._staging / f"{uuid.uuid4()}.part"
        digest = hashlib.sha256()
        size = 0
        head = b""
        try:
            with temporary.open("xb") as destination:
                while chunk := stream.read(chunk_bytes):
                    size += len(chunk)
                    if size > max_bytes:
                        raise ValidationError("The uploaded file exceeds the size limit.")
                    if len(head) < len(PDF_SIGNATURE):
                        head += chunk[: len(PDF_SIGNATURE) - len(head)]
                    digest.update(chunk)
                    destination.write(chunk)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise

        value = digest.hexdigest()
        relative = content_path(value, extension)
        final = self._root / relative
        final.parent.mkdir(parents=True, exist_ok=True)
        present = final.exists()
        if present:
            temporary.unlink(missing_ok=True)
        else:
            os.replace(temporary, final)
        return StoredFile(
            relative_path=relative.as_posix(),
            sha256=value,
            size=size,
            head=head,
            already_present=present,
        )
