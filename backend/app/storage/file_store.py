from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Any

from app.config import DOCUMENTS_DIR


class FileStore:
    def __init__(self, root: Path = DOCUMENTS_DIR):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def create_document_dir(self) -> tuple[str, Path]:
        document_id = str(uuid.uuid4())
        path = self.root / document_id
        path.mkdir(parents=True, exist_ok=False)
        (path / "pages").mkdir()
        return document_id, path

    def path(self, document_id: str) -> Path:
        path = (self.root / document_id).resolve()
        if not str(path).startswith(str(self.root.resolve())):
            raise ValueError("Invalid document id")
        return path

    def write_json(self, document_id: str, name: str, data: Any) -> None:
        (self.path(document_id) / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def read_json(self, document_id: str, name: str, default: Any = None) -> Any:
        file = self.path(document_id) / name
        if not file.exists():
            return default
        return json.loads(file.read_text(encoding="utf-8"))

    def cleanup_document(self, document_id: str) -> None:
        shutil.rmtree(self.path(document_id), ignore_errors=True)
