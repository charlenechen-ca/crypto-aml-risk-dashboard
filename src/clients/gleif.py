"""GLEIF LEI search and published parent-relationship retrieval."""

from src.clients.http import SourceError, build_session
from src.models import EntityBundle, EntityRecord, utc_now_iso


BASE_URL = "https://api.gleif.org/api/v1"


def parse_entity(record, retrieved_at=None):
    attributes = record["attributes"]
    entity = attributes["entity"]
    address = entity.get("legalAddress") or {}
    legal_form = entity.get("legalForm") or {}
    registered_at = entity.get("registeredAt") or {}
    return EntityRecord(
        lei=record.get("id") or attributes.get("lei", ""),
        legal_name=(entity.get("legalName") or {}).get("name", ""),
        status=entity.get("status", ""),
        jurisdiction=entity.get("jurisdiction", ""),
        category=entity.get("category", ""),
        legal_form=legal_form.get("id", "") if isinstance(legal_form, dict) else str(legal_form),
        registration_authority=registered_at.get("id", "") if isinstance(registered_at, dict) else "",
        registration_id=entity.get("registeredAs", ""),
        city=address.get("city", ""),
        country=address.get("country", ""),
        source_url=(record.get("links") or {}).get("self", ""),
        retrieved_at=retrieved_at or utc_now_iso(),
    )


class GLEIFClient:
    def __init__(self, session=None, timeout=30):
        self.session = session or build_session()
        self.timeout = timeout

    def _get(self, url, params=None, allow_404=False):
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
        except Exception as error:
            raise SourceError(f"GLEIF request failed: {error}") from error
        if allow_404 and response.status_code == 404:
            return None
        if response.status_code != 200:
            raise SourceError(f"GLEIF returned HTTP {response.status_code}.")
        try:
            return response.json()
        except ValueError as error:
            raise SourceError("GLEIF returned an invalid JSON response.") from error

    def search(self, legal_name, country="", limit=10):
        legal_name = " ".join(legal_name.split()).strip()
        if len(legal_name) < 2:
            raise ValueError("Enter at least two characters for the legal name.")
        if country and (len(country) != 2 or not country.isalpha()):
            raise ValueError("Country must be a two-letter ISO code, such as GB or US.")
        payload = self._get(
            f"{BASE_URL}/lei-records",
            params={
                "filter[entity.legalName]": legal_name,
                "page[size]": max(1, min(int(limit), 20)),
                **({"filter[entity.legalAddress.country]": country.upper()} if country else {}),
            },
        )
        records = payload.get("data", [])
        if not isinstance(records, list):
            raise SourceError("GLEIF response did not contain a record list.")
        retrieved_at = utc_now_iso()
        return [parse_entity(record, retrieved_at) for record in records]

    def get_record(self, lei):
        normalized = lei.strip().upper()
        if len(normalized) != 20 or not normalized.isalnum():
            raise ValueError("LEI must contain exactly 20 letters or digits.")
        return self._get(f"{BASE_URL}/lei-records/{normalized}")["data"]

    def _related_entity(self, record, relationship_name):
        relationship = (record.get("relationships") or {}).get(relationship_name)
        if not relationship:
            return None
        url = (relationship.get("links") or {}).get("lei-record")
        if not url:
            return None
        payload = self._get(url, allow_404=True)
        return parse_entity(payload["data"]) if payload else None

    def get_bundle(self, lei):
        record = self.get_record(lei)
        return EntityBundle(
            subject=parse_entity(record),
            direct_parent=self._related_entity(record, "direct-parent"),
            ultimate_parent=self._related_entity(record, "ultimate-parent"),
            source_records={"subject": record},
        )
