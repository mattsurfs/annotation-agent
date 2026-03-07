from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.connectors.base import IngestResult
from app.connectors.errors import ConnectorConfigError, FatalConnectorError, RetryableConnectorError
from app.core.settings import settings
from app.models import ChangeEvent


RETRYABLE_GRPC_CODES = {
    "UNAVAILABLE",
    "DEADLINE_EXCEEDED",
    "RESOURCE_EXHAUSTED",
    "INTERNAL",
    "ABORTED",
}


class GoogleAdsAPIConnector:
    def _require_config(self) -> dict[str, str]:
        missing = []
        required = {
            "developer_token": settings.google_ads_developer_token,
            "client_id": settings.google_ads_client_id,
            "client_secret": settings.google_ads_client_secret,
            "refresh_token": settings.google_ads_refresh_token,
            "customer_id": settings.google_ads_customer_id,
        }
        for k, v in required.items():
            if not v:
                missing.append(k)
        if missing:
            raise ConnectorConfigError(f"Missing Google Ads config values: {', '.join(missing)}")

        cfg = {
            "developer_token": required["developer_token"],
            "client_id": required["client_id"],
            "client_secret": required["client_secret"],
            "refresh_token": required["refresh_token"],
            "use_proto_plus": True,
        }
        if settings.google_ads_login_customer_id:
            cfg["login_customer_id"] = settings.google_ads_login_customer_id
        return cfg

    @staticmethod
    def _parse_dt(value: str) -> datetime:
        normalized = value.replace(" ", "T")
        return datetime.fromisoformat(normalized)

    @staticmethod
    def _scope_from_resource(customer_id: str, resource_name: str) -> tuple[str, str, str | None, str | None]:
        if "/adGroupCriteria/" in resource_name:
            composite = resource_name.rsplit("/", 1)[-1]
            parts = composite.split("~")
            if len(parts) == 2:
                return "keyword", parts[1], "ad_group", parts[0]
            return "keyword", composite, "account", customer_id
        if "/adGroups/" in resource_name:
            return "ad_group", resource_name.rsplit("/", 1)[-1], "account", customer_id
        if "/campaigns/" in resource_name:
            return "campaign", resource_name.rsplit("/", 1)[-1], "account", customer_id
        return "account", customer_id, None, None

    @staticmethod
    def _classify_google_ads_error(exc: Exception) -> Exception:
        code_name = None
        failure = getattr(exc, "failure", None)
        if failure and getattr(failure, "errors", None):
            first_err = failure.errors[0]
            maybe_code = getattr(first_err.error_code, "grpc_status_code", None)
            if maybe_code is not None:
                code_name = str(maybe_code)

        message = str(exc)
        if code_name and any(x in code_name for x in RETRYABLE_GRPC_CODES):
            return RetryableConnectorError(f"Google Ads transient error: {message}")

        if "RESOURCE_EXHAUSTED" in message or "UNAVAILABLE" in message:
            return RetryableConnectorError(f"Google Ads transient error: {message}")

        if "AUTHENTICATION" in message or "PERMISSION_DENIED" in message or "invalid_grant" in message:
            return ConnectorConfigError(f"Google Ads authentication/config error: {message}")

        return FatalConnectorError(f"Google Ads ingestion failed: {message}")

    def ingest(self, db: Session, batch_id: str, since_cursor: str | None = None) -> IngestResult:
        try:
            from google.ads.googleads.client import GoogleAdsClient
            from google.ads.googleads.errors import GoogleAdsException
        except ImportError as exc:  # pragma: no cover
            raise ConnectorConfigError("Missing dependency google-ads. Install with `pip install .[live]`.") from exc

        cfg = self._require_config()

        if since_cursor:
            since_dt = datetime.fromisoformat(since_cursor)
        else:
            since_dt = datetime.utcnow() - timedelta(days=7)
        since_str = since_dt.strftime("%Y-%m-%d %H:%M:%S")

        query = f"""
            SELECT
              change_event.change_date_time,
              change_event.change_resource_type,
              change_event.change_resource_name,
              change_event.resource_change_operation,
              change_event.user_email,
              change_event.client_type
            FROM change_event
            WHERE change_event.change_date_time > '{since_str}'
            ORDER BY change_event.change_date_time ASC
            LIMIT 10000
        """

        try:
            client = GoogleAdsClient.load_from_dict(cfg)
            ga_service = client.get_service("GoogleAdsService")
            stream = ga_service.search(customer_id=settings.google_ads_customer_id.replace("-", ""), query=query)
        except GoogleAdsException as exc:  # pragma: no cover
            raise self._classify_google_ads_error(exc) from exc
        except Exception as exc:  # pragma: no cover
            raise self._classify_google_ads_error(exc) from exc

        rows = 0
        next_cursor = since_cursor
        for row in stream:
            event = row.change_event
            event_ts = self._parse_dt(str(event.change_date_time))
            scope_level, scope_id, parent_level, parent_id = self._scope_from_resource(
                settings.google_ads_customer_id.replace("-", ""), str(event.change_resource_name)
            )
            change_type = f"{event.change_resource_type.name.lower()}_{event.resource_change_operation.name.lower()}"
            payload = {
                "resource_name": str(event.change_resource_name),
                "user_email": str(event.user_email),
                "client_type": event.client_type.name.lower(),
            }

            exists = (
                db.query(ChangeEvent)
                .filter(
                    ChangeEvent.timestamp == event_ts,
                    ChangeEvent.scope_level == scope_level,
                    ChangeEvent.scope_id == scope_id,
                    ChangeEvent.change_type == change_type,
                )
                .first()
            )
            if exists:
                next_cursor = max(next_cursor or event_ts.isoformat(), event_ts.isoformat())
                continue

            db.add(
                ChangeEvent(
                    timestamp=event_ts,
                    scope_level=scope_level,
                    scope_id=scope_id,
                    parent_scope_level=parent_level,
                    parent_scope_id=parent_id,
                    entity_name=scope_id,
                    change_type=change_type,
                    change_payload=payload,
                    batch_id=batch_id,
                )
            )
            rows += 1
            next_cursor = max(next_cursor or event_ts.isoformat(), event_ts.isoformat())

        return IngestResult(rows_ingested=rows, next_cursor=next_cursor)
