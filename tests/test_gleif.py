import json
from pathlib import Path

import pytest

from src.clients.gleif import GLEIFClient, parse_entity


FIXTURE = Path(__file__).parent / "fixtures" / "gleif_barclays_live_2026-12-22.json"


def test_recorded_official_gleif_response_parses_real_entities():
    records = json.loads(FIXTURE.read_text(encoding="utf-8"))["data"]
    entities = [parse_entity(record, "2026-12-22T00:00:00+00:00") for record in records]
    assert len(entities) == 2
    assert entities[0].legal_name == "BARCLAYS BANK PLC"
    assert entities[0].lei == "2549003Q5J2G7ALNU316"
    assert entities[0].jurisdiction == "GB"
    assert entities[0].retrieved_at == "2026-12-22T00:00:00+00:00"


def test_recorded_response_exposes_real_parent_relationship_links():
    records = json.loads(FIXTURE.read_text(encoding="utf-8"))["data"]
    links = records[1]["relationships"]["direct-parent"]["links"]
    assert links["lei-record"].endswith("/direct-parent")
    assert "ultimate-parent" in records[1]["relationships"]


def test_invalid_country_and_lei_are_rejected_before_network_access():
    client = GLEIFClient(session=object())
    with pytest.raises(ValueError):
        client.search("BARCLAYS BANK PLC", country="GBR")
    with pytest.raises(ValueError):
        client.get_record("not-an-lei")
