from __future__ import annotations

from app.connectors.ga4_api import GA4APIConnector
from app.connectors.google_ads_api import GoogleAdsAPIConnector
from app.connectors.mock_ga4 import MockGA4Connector
from app.connectors.mock_google_ads import MockGoogleAdsConnector


class ConnectorFactory:
    @staticmethod
    def make(source: str):
        if source == "mock":
            return MockGoogleAdsConnector(), MockGA4Connector()
        if source == "live":
            return GoogleAdsAPIConnector(), GA4APIConnector()
        raise ValueError(f"Unsupported source: {source}")
