from __future__ import annotations


class ConnectorError(RuntimeError):
    pass


class ConnectorConfigError(ConnectorError):
    pass


class RetryableConnectorError(ConnectorError):
    def __init__(self, message: str, retry_after_seconds: float | None = None):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class FatalConnectorError(ConnectorError):
    pass
