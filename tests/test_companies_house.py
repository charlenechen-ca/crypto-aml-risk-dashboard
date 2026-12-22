import pytest

from src.clients.companies_house import CompaniesHouseClient
from src.clients.http import ConfigurationError


def test_missing_key_is_an_explicit_configuration_state(monkeypatch):
    monkeypatch.delenv("CH_API_KEY", raising=False)
    client = CompaniesHouseClient(session=object())
    assert not client.configured
    with pytest.raises(ConfigurationError):
        client.get_bundle("00000000")


def test_invalid_company_number_is_rejected(monkeypatch):
    monkeypatch.delenv("CH_API_KEY", raising=False)
    client = CompaniesHouseClient(session=object())
    with pytest.raises(ValueError):
        client.get_bundle("not a company number!")
