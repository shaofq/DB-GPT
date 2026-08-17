import os

import pytest

from dbgpt.configs.model_config import KNOWLEDGE_UPLOAD_ROOT_PATH
from dbgpt.util.file_client import FileClient, _safe_path


def test_safe_path_allows_files_under_upload_root(tmp_path, monkeypatch):
    target = os.path.join(KNOWLEDGE_UPLOAD_ROOT_PATH, "conv-1", "data.csv")
    assert _safe_path(target) == os.path.realpath(target)


def test_safe_path_resolves_relative_key_against_upload_root():
    assert _safe_path("conv-1/data.csv") == os.path.realpath(
        os.path.join(KNOWLEDGE_UPLOAD_ROOT_PATH, "conv-1", "data.csv")
    )


@pytest.mark.parametrize(
    "file_key",
    ["/etc/passwd", "../../../../etc/passwd", ""],
)
def test_safe_path_rejects_paths_outside_allowed_roots(file_key):
    with pytest.raises(ValueError):
        _safe_path(file_key)


def test_read_file_rejects_traversal():
    client = FileClient()
    with pytest.raises(ValueError):
        client.read_file(conv_uid="conv-1", file_key="/etc/passwd")


@pytest.mark.asyncio
async def test_delete_file_rejects_traversal():
    client = FileClient()
    with pytest.raises(ValueError):
        await client.delete_file(conv_uid="conv-1", file_key="/etc/hosts")


@pytest.mark.asyncio
async def test_write_file_strips_directory_components(tmp_path):
    class _FakeUploadFile:
        filename = "../../evil.txt"

        async def read(self):
            return b"payload"

    client = FileClient()
    _, upload_path = await client.write_file(
        conv_uid="conv-write-test", doc_file=_FakeUploadFile()
    )
    try:
        assert os.path.basename(upload_path) == "evil.txt"
        assert os.path.dirname(upload_path) == os.path.realpath(
            os.path.join(KNOWLEDGE_UPLOAD_ROOT_PATH, "conv-write-test")
        )
    finally:
        if os.path.exists(upload_path):
            os.remove(upload_path)
