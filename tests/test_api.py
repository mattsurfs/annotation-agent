from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.core.init_db import init_db
from app.main import app


client = TestClient(app)


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_health():
    init_db()
    res = client.get('/api/health')
    assert res.status_code == 200
    assert res.json()['status'] == 'ok'


def test_sync_and_annotations():
    reset_db()
    res = client.post('/api/sync/run')
    assert res.status_code == 200
    payload = res.json()
    assert payload['rows_ingested'] > 0
    assert payload['annotations_created'] >= 0

    ann = client.get('/api/annotations')
    assert ann.status_code == 200
    annotations = ann.json()
    assert isinstance(annotations, list)

    checkpoints = client.get('/api/sync-checkpoints')
    assert checkpoints.status_code == 200
    ck = checkpoints.json()
    assert len(ck) >= 2


def test_incremental_sync_uses_checkpoints():
    reset_db()
    first = client.post('/api/sync/run').json()
    second = client.post('/api/sync/run').json()
    assert first['rows_ingested'] > 0
    assert second['rows_ingested'] == 0


def test_live_sync_returns_clear_config_error():
    reset_db()
    res = client.post('/api/sync/run?source=live')
    assert res.status_code == 400
    assert "Missing" in res.json()["detail"]


def test_drilldown_endpoints():
    reset_db()
    client.post('/api/sync/run')
    summary = client.get('/api/scopes/summary?scope_level=account')
    assert summary.status_code == 200
    rows = summary.json()
    assert isinstance(rows, list)

    changes = client.get('/api/changes/recent?scope_level=account')
    assert changes.status_code == 200
    change_rows = changes.json()
    assert isinstance(change_rows, list)

    campaign_summary = client.get('/api/scopes/summary?scope_level=campaign')
    assert campaign_summary.status_code == 200
    assert isinstance(campaign_summary.json(), list)
