from fastapi.testclient import TestClient

from app.core.init_db import init_db
from app.main import app


client = TestClient(app)


def test_health():
    init_db()
    res = client.get('/api/health')
    assert res.status_code == 200
    assert res.json()['status'] == 'ok'


def test_sync_and_annotations():
    init_db()
    res = client.post('/api/sync/run')
    assert res.status_code == 200
    payload = res.json()
    assert payload['rows_ingested'] > 0
    assert payload['annotations_created'] >= 0

    ann = client.get('/api/annotations')
    assert ann.status_code == 200
    annotations = ann.json()
    assert isinstance(annotations, list)
