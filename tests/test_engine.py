from datetime import date

from app.analysis.engine import _weekday_alignment, group_changes
from app.models import GA4Timeseries


def test_group_changes_empty():
    grouped = group_changes([], 48)
    assert grouped == []


def test_weekday_alignment_guardrail():
    baseline = [
        GA4Timeseries(date=date(2026, 3, 2), scope_level="account", scope_id="a", revenue=1, spend=1, cpc=1, ctr=0.1, cpa=1, conv_rate=0.1, roas=1),
        GA4Timeseries(date=date(2026, 3, 3), scope_level="account", scope_id="a", revenue=1, spend=1, cpc=1, ctr=0.1, cpa=1, conv_rate=0.1, roas=1),
    ]
    post = [
        GA4Timeseries(date=date(2026, 3, 9), scope_level="account", scope_id="a", revenue=1, spend=1, cpc=1, ctr=0.1, cpa=1, conv_rate=0.1, roas=1),
        GA4Timeseries(date=date(2026, 3, 10), scope_level="account", scope_id="a", revenue=1, spend=1, cpc=1, ctr=0.1, cpa=1, conv_rate=0.1, roas=1),
    ]
    assert _weekday_alignment(baseline, post)
