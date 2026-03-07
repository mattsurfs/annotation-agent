from __future__ import annotations

import os
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.connectors.base import IngestResult
from app.connectors.errors import ConnectorConfigError, FatalConnectorError, RetryableConnectorError
from app.core.settings import settings
from app.models import GA4Timeseries


class GA4APIConnector:
    def _require_config(self) -> str:
        if not settings.ga4_property_id:
            raise ConnectorConfigError("Missing GA4_PROPERTY_ID for live ingestion.")
        if settings.google_application_credentials:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.google_application_credentials
        if not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            raise ConnectorConfigError("Missing GOOGLE_APPLICATION_CREDENTIALS service-account JSON path.")
        return settings.ga4_property_id

    @staticmethod
    def _classify_ga4_error(exc: Exception) -> Exception:
        msg = str(exc)
        retry_tokens = ["TooManyRequests", "ResourceExhausted", "ServiceUnavailable", "DeadlineExceeded"]
        if any(t in msg for t in retry_tokens):
            return RetryableConnectorError(f"GA4 transient error: {msg}")
        if "PermissionDenied" in msg or "Unauthenticated" in msg:
            return ConnectorConfigError(f"GA4 authentication/config error: {msg}")
        return FatalConnectorError(f"GA4 ingestion failed: {msg}")

    def ingest(self, db: Session, since_cursor: str | None = None) -> IngestResult:
        try:
            from google.analytics.data_v1beta import BetaAnalyticsDataClient
            from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest
        except ImportError as exc:  # pragma: no cover
            raise ConnectorConfigError(
                "Missing dependency google-analytics-data. Install with `pip install .[live]`."
            ) from exc

        property_id = self._require_config()
        start = date.fromisoformat(since_cursor) + timedelta(days=1) if since_cursor else (date.today() - timedelta(days=30))
        end = date.today()
        if start > end:
            return IngestResult(rows_ingested=0, next_cursor=since_cursor)

        try:
            client = BetaAnalyticsDataClient()
            request = RunReportRequest(
                property=f"properties/{property_id}",
                dimensions=[Dimension(name="date")],
                metrics=[
                    Metric(name="totalRevenue"),
                    Metric(name="advertiserAdCost"),
                    Metric(name="advertiserAdClicks"),
                    Metric(name="advertiserAdImpressions"),
                    Metric(name="conversions"),
                ],
                date_ranges=[DateRange(start_date=start.isoformat(), end_date=end.isoformat())],
                limit=100000,
            )
            report = client.run_report(request)
        except Exception as exc:  # pragma: no cover
            raise self._classify_ga4_error(exc) from exc

        rows = 0
        next_cursor = since_cursor
        for r in report.rows:
            row_date = date.fromisoformat(
                f"{r.dimension_values[0].value[0:4]}-{r.dimension_values[0].value[4:6]}-{r.dimension_values[0].value[6:8]}"
            )
            revenue = float(r.metric_values[0].value or 0)
            spend = float(r.metric_values[1].value or 0)
            clicks = float(r.metric_values[2].value or 0)
            impressions = float(r.metric_values[3].value or 0)
            conversions = float(r.metric_values[4].value or 0)

            cpc = spend / clicks if clicks > 0 else 0.0
            ctr = clicks / impressions if impressions > 0 else 0.0
            cpa = spend / conversions if conversions > 0 else 0.0
            conv_rate = conversions / clicks if clicks > 0 else 0.0
            roas = revenue / spend if spend > 0 else 0.0

            existing = (
                db.query(GA4Timeseries)
                .filter(
                    GA4Timeseries.date == row_date,
                    GA4Timeseries.scope_level == "account",
                    GA4Timeseries.scope_id == property_id,
                )
                .first()
            )
            if existing:
                existing.revenue = revenue
                existing.spend = spend
                existing.cpc = cpc
                existing.ctr = ctr
                existing.cpa = cpa
                existing.conv_rate = conv_rate
                existing.roas = roas
            else:
                db.add(
                    GA4Timeseries(
                        date=row_date,
                        scope_level="account",
                        scope_id=property_id,
                        parent_scope_level=None,
                        parent_scope_id=None,
                        revenue=revenue,
                        spend=spend,
                        cpc=cpc,
                        ctr=ctr,
                        cpa=cpa,
                        conv_rate=conv_rate,
                        roas=roas,
                    )
                )
                rows += 1
            next_cursor = max(next_cursor or row_date.isoformat(), row_date.isoformat())

        return IngestResult(rows_ingested=rows, next_cursor=next_cursor)
