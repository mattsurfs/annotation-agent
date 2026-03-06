from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.analysis.recommendations import build_recommendations
from app.analysis.stats import bootstrap_mean_pvalue, proportion_z_test
from app.core.settings import settings
from app.models import AnnotationBatch, AnnotationImpact, ChangeEvent, GA4Timeseries


@dataclass
class Window:
    start: datetime
    end: datetime
    events: list[ChangeEvent]


def group_changes(events: list[ChangeEvent], window_hours: int) -> list[Window]:
    if not events:
        return []
    events = sorted(events, key=lambda e: e.timestamp)
    windows: list[Window] = []
    current = [events[0]]
    start = events[0].timestamp
    end = start + timedelta(hours=window_hours)

    for event in events[1:]:
        if event.timestamp <= end:
            current.append(event)
        else:
            windows.append(Window(start=start, end=end, events=current))
            current = [event]
            start = event.timestamp
            end = start + timedelta(hours=window_hours)
    windows.append(Window(start=start, end=end, events=current))
    return windows


def _avg(points: list[GA4Timeseries], metric: str) -> float:
    vals = [getattr(p, metric) for p in points]
    return sum(vals) / len(vals) if vals else 0.0


def _filter_points(points: list[GA4Timeseries], start: date, end: date) -> list[GA4Timeseries]:
    return [p for p in points if start <= p.date <= end]


def _window_dates(anchor: date, available_dates: list[date]) -> tuple[date, date, date, date]:
    min_days = settings.min_window_days
    earliest = min(available_dates)
    latest = max(available_dates)

    post_start = anchor
    post_end = min(anchor + timedelta(days=min_days - 1), latest)
    baseline_end = max(anchor - timedelta(days=1), earliest)
    baseline_start = max(baseline_end - timedelta(days=min_days - 1), earliest)
    return baseline_start, baseline_end, post_start, post_end


def _rate_inputs(points: list[GA4Timeseries]) -> tuple[float, float, float, float]:
    clicks = sum((p.spend / p.cpc) if p.cpc > 0 else 0 for p in points)
    impressions = sum(((p.spend / p.cpc) / p.ctr) if p.cpc > 0 and p.ctr > 0 else 0 for p in points)
    conversions = sum(((p.spend / p.cpc) * p.conv_rate) if p.cpc > 0 else 0 for p in points)
    return conversions, clicks, clicks, impressions


def _metric_impact(metric: str, baseline: list[GA4Timeseries], post: list[GA4Timeseries]) -> tuple[float, float, float, float, bool]:
    base_val = _avg(baseline, metric)
    post_val = _avg(post, metric)
    delta_pct = ((post_val - base_val) / base_val * 100) if base_val else 0.0

    if metric in {"conv_rate", "ctr"}:
        conv_a, clicks_a, clicks_a2, impr_a = _rate_inputs(baseline)
        conv_b, clicks_b, clicks_b2, impr_b = _rate_inputs(post)
        if metric == "conv_rate":
            p = proportion_z_test(conv_a, clicks_a, conv_b, clicks_b)
        else:
            p = proportion_z_test(clicks_a2, impr_a, clicks_b2, impr_b)
    else:
        base_values = [getattr(x, metric) for x in baseline]
        post_values = [getattr(x, metric) for x in post]
        p = bootstrap_mean_pvalue(base_values, post_values)

    significant = p < settings.alpha
    return base_val, post_val, delta_pct, p, significant


def generate_annotations(db: Session, ingest_batch_id: str) -> int:
    events = (
        db.query(ChangeEvent)
        .filter(ChangeEvent.batch_id == ingest_batch_id)
        .order_by(ChangeEvent.timestamp.asc())
        .all()
    )
    points = db.query(GA4Timeseries).order_by(GA4Timeseries.date.asc()).all()
    if not events or not points:
        return 0

    windows = group_changes(events, settings.grouping_window_hours)
    available_dates = [p.date for p in points]
    produced = 0

    for idx, window in enumerate(windows, start=1):
        baseline_start, baseline_end, post_start, post_end = _window_dates(window.start.date(), available_dates)
        baseline_pts = _filter_points(points, baseline_start, baseline_end)
        post_pts = _filter_points(points, post_start, post_end)
        if not baseline_pts or not post_pts:
            continue

        metric_names = ["roas", "conv_rate", "cpa", "spend", "ctr", "cpc", "revenue"]
        impacts = []
        metric_map = {}
        for m in metric_names:
            base, post, delta, pval, sig = _metric_impact(m, baseline_pts, post_pts)
            metric_map[m] = {"base": base, "post": post, "delta": delta, "p": pval, "sig": sig}
            impacts.append(
                AnnotationImpact(
                    batch_id=f"{ingest_batch_id}-ann-{idx}",
                    metric_name=m,
                    baseline_value=base,
                    post_value=post,
                    delta_pct=delta,
                    p_value=pval,
                    significant=sig,
                )
            )

        roas_impact = metric_map["roas"]
        if not (roas_impact["sig"] and abs(roas_impact["delta"]) >= settings.min_effect_roas_pct):
            continue

        type_counts: dict[str, int] = defaultdict(int)
        for e in window.events:
            type_counts[e.change_type] += 1

        grouped_changes = [{"change_type": k, "count": v} for k, v in type_counts.items()]
        recs = build_recommendations(
            list(type_counts.keys()),
            roas_delta_pct=metric_map["roas"]["delta"],
            spend_delta_pct=metric_map["spend"]["delta"],
        )
        summary = (
            f"On {window.start.date()} to {window.end.date()}, grouped changes were associated with "
            f"{metric_map['conv_rate']['delta']:.1f}% conversion rate change, "
            f"{metric_map['spend']['delta']:.1f}% spend change, and ROAS from "
            f"{metric_map['roas']['base']:.2f} to {metric_map['roas']['post']:.2f} "
            f"(p={metric_map['roas']['p']:.3f})."
        )

        batch = AnnotationBatch(
            batch_id=f"{ingest_batch_id}-ann-{idx}",
            start_date=window.start.date(),
            end_date=window.end.date(),
            grouped_changes=grouped_changes,
            confidence=1 - metric_map["roas"]["p"],
            summary=summary,
            recommendations=recs,
        )
        db.add(batch)
        for impact in impacts:
            db.add(impact)
        produced += 1

    return produced
