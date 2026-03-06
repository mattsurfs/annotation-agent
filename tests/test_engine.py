from app.analysis.engine import group_changes


def test_group_changes_empty():
    grouped = group_changes([], 48)
    assert grouped == []
