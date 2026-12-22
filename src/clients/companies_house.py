"""Optional Companies House live API integration; credentials stay in env vars."""

import os

from src.clients.http import ConfigurationError, SourceError, build_session
from src.models import utc_now_iso


BASE_URL = "https://api.company-information.service.gov.uk"


class CompaniesHouseClient:
    def __init__(self, api_key=None, session=None, timeout=30):
        self.api_key = api_key if api_key is not None else os.getenv("CH_API_KEY", "")
        self.session = session or build_session()
        self.timeout = timeout

    @property
    def configured(self):
        return bool(self.api_key and self.api_key.strip())

    def _get(self, path):
        if not self.configured:
            raise ConfigurationError(
                "Companies House is not configured. Set CH_API_KEY in the runtime environment."
            )
        try:
            response = self.session.get(
                f"{BASE_URL}{path}",
                auth=(self.api_key, ""),
                timeout=self.timeout,
            )
        except Exception as error:
            raise SourceError(f"Companies House request failed: {error}") from error
        if response.status_code != 200:
            raise SourceError(
                f"Companies House returned HTTP {response.status_code}; verify the company number and API key."
            )
        try:
            return response.json()
        except ValueError as error:
            raise SourceError("Companies House returned an invalid JSON response.") from error

    def get_bundle(self, company_number):
        normalized = company_number.strip().upper()
        if not normalized or len(normalized) > 10 or not normalized.isalnum():
            raise ValueError("Enter a valid Companies House company number.")
        profile = self._get(f"/company/{normalized}")
        psc = self._get(f"/company/{normalized}/persons-with-significant-control")
        return {
            "profile": profile,
            "psc": psc.get("items", []),
            "retrieved_at": utc_now_iso(),
            "source_urls": [
                f"{BASE_URL}/company/{normalized}",
                f"{BASE_URL}/company/{normalized}/persons-with-significant-control",
            ],
        }
