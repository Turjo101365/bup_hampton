"""Ingesting makes documents readable for everyone who asks, so it needs the operator key and stays in the knowledge base."""
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import auth, rag_routes


@pytest.fixture
def api(tmp_path, monkeypatch):
    root = tmp_path / "rag_data"
    (root / "rules").mkdir(parents=True)
    (tmp_path / "private").mkdir()
    seen = []

    class Store:
        async def persist_all(self):
            pass

    class Pipeline:
        data_dir = root
        store = Store()

        def ingest(self, data_dir, force):
            seen.append(data_dir)
            return {"ok": True}

    class Settings:
        operator_key = SecretStr("test-key")

    monkeypatch.setattr(rag_routes, "get_rag_pipeline", lambda dsn=None: Pipeline())
    monkeypatch.setattr(auth, "get_settings", lambda: Settings())
    app = FastAPI()
    app.include_router(rag_routes.router)
    client = TestClient(app)
    return client, seen, root


def post(client, data_dir=None, key="test-key"):
    return client.post("/api/rag/ingest", json={"data_dir": data_dir}, headers={"X-Operator-Key": key} if key else {})


def test_needs_the_operator_key(api):
    client, seen, _ = api
    assert post(client, key=None).status_code == 401
    assert post(client, key="wrong").status_code == 401
    assert seen == []


def test_reads_the_knowledge_base_and_its_folders(api):
    client, seen, root = api
    assert post(client).status_code == 200
    assert post(client, "rules").status_code == 200
    assert seen == [root.resolve(), (root / "rules").resolve()]


@pytest.mark.parametrize("path", ["../private", "/etc", "missing"])
def test_other_folders_are_refused(api, path):
    client, seen, _ = api
    assert post(client, path).status_code == 404
    assert seen == []


def test_the_folder_check_accepts_the_root_only_as_itself(tmp_path):
    with pytest.raises(HTTPException):
        rag_routes._knowledge_folder(tmp_path / "a", "../a2")
