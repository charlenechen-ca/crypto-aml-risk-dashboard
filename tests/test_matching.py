import shutil
from pathlib import Path

import pytest

from src.clients.ofac import load_entries
from src.matching import name_score, normalize_name, screen_name


FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def official_entries(tmp_path, monkeypatch):
    cache = tmp_path / "ofac"
    cache.mkdir()
    shutil.copy(FIXTURES / "ofac_sdn_official_sample.csv", cache / "sdn.csv")
    shutil.copy(FIXTURES / "ofac_alt_official_sample.csv", cache / "alt.csv")
    monkeypatch.setenv("KYB_CACHE_DIR", str(tmp_path))
    return load_entries()


def test_official_aliases_join_to_primary_record(official_entries):
    assert len(official_entries) == 2
    assert official_entries[0].name == "AEROCARIBBEAN AIRLINES"
    assert official_entries[0].entry_type == "Entity"
    assert "AERO-CARIBBEAN" in official_entries[0].aliases


def test_exact_primary_name_and_alias_are_candidates(official_entries):
    primary = screen_name("AEROCARIBBEAN AIRLINES", official_entries, threshold=85)
    alias = screen_name("AERO CARIBBEAN", official_entries, threshold=85)
    assert primary[0].score == 100
    assert primary[0].match_basis == "Primary name"
    assert alias[0].score == 100
    assert alias[0].match_basis == "Published alias"


def test_normalization_and_subset_cap_are_conservative():
    assert normalize_name("Aero-Caribbean") == "aero caribbean"
    assert name_score("AERO CARIBBEAN", "AERO-CARIBBEAN") == 100
    assert name_score("BANK", "INTERNATIONAL BANKING AND FINANCIAL SERVICES COMPANY") < 100


def test_empty_cache_cannot_be_presented_as_a_clear_screen():
    with pytest.raises(ValueError, match="Load the OFAC"):
        screen_name("AEROCARIBBEAN AIRLINES", [], threshold=85)
