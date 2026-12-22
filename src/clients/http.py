"""HTTP session defaults, bounded retries, and source-specific errors."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class SourceError(RuntimeError):
    """A public data source could not complete a valid request."""


class ConfigurationError(RuntimeError):
    """A required source credential has not been configured."""


def build_session():
    retry = Retry(
        total=2,
        connect=2,
        read=2,
        backoff_factor=0.4,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update(
        {
            "Accept": "application/vnd.api+json, application/json",
            "User-Agent": "KYB-Ownership-Integrity-Monitor/1.0 (portfolio project)",
        }
    )
    return session
