import os
import tempfile
from typing import List

import aiofiles
from fastapi import File, UploadFile

from dbgpt.configs.model_config import DATA_DIR, KNOWLEDGE_UPLOAD_ROOT_PATH


def _allowed_roots() -> List[str]:
    """Directories the file client is allowed to touch."""
    return [
        os.path.realpath(p)
        for p in (KNOWLEDGE_UPLOAD_ROOT_PATH, DATA_DIR, tempfile.gettempdir())
    ]


def _safe_path(file_key: str) -> str:
    """Resolve ``file_key`` and ensure it stays inside an allowed root.

    Raises:
        ValueError: If the path escapes every allowed root.
    """
    if not file_key:
        raise ValueError("File key cannot be empty")
    real_path = os.path.realpath(
        file_key
        if os.path.isabs(file_key)
        else os.path.join(KNOWLEDGE_UPLOAD_ROOT_PATH, file_key)
    )
    for root in _allowed_roots():
        if real_path == root or real_path.startswith(root + os.sep):
            return real_path
    raise ValueError("Invalid file path")


class FileClient:
    def read_file(self, conv_uid, file_key, is_oss: bool = False):
        # File path
        with open(_safe_path(file_key), "rb") as file:
            content = file.read()
        return content

    async def write_file(
        self,
        conv_uid,
        doc_file: UploadFile = File(...),
        is_increment: bool = False,
    ):
        file_key = f"{conv_uid}"
        # Save the uploaded file
        upload_dir = os.path.join(KNOWLEDGE_UPLOAD_ROOT_PATH, file_key)
        os.makedirs(upload_dir, exist_ok=True)
        file_name = os.path.basename(doc_file.filename or "")
        if not file_name or file_name in (".", ".."):
            raise ValueError("Invalid file name")
        upload_path = _safe_path(os.path.join(upload_dir, file_name))
        async with aiofiles.open(upload_path, "wb") as f:
            await f.write(await doc_file.read())

        return False, upload_path

    async def delete_file(self, conv_uid, file_key, is_oss: bool = False):
        # File path
        path = _safe_path(file_key)
        if os.path.exists(path):
            os.remove(path)
